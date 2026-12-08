"""Support, the after-call notes of the model-led contacts desk: a call's transcript as recorded, the reason and outcome
codes, the checks of what a reader found in a call, and the notes saved, for the widened Call Summary.

The transcript is served line by line, numbered from 1, each line with its time from the start and its speaker (the
adviser, the caller or a third party). The system does not read the words: the reason for the call, the records it
names, the commitments the adviser made and what was left open are the reader's work. Given the records a reader cites
and the lines it finds commitments and promises of money or goods on, the system works out what its records give: the
call's duration, whether the caller's identity was checked before the first account detail, any part not recorded, a
third party on the line, each record held or not and the customer's or another's (with the record itself, so a figure
can be held to it), the order on the linked ticket against the orders cited, the follow-up recorded from the call for
each commitment line, and the refund request or credit record behind each promise of money or goods.

The save of a note is a draft. Nothing here records a note or a follow-up on a ticket, refunds, credits or replaces
anything, or names or scores an adviser.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, reg
from .support_shared import (clean_proposal, customer_name, join, long_time, minutes_seconds, offset, one, plural, upper)

FIELD = "drafts_call_note"
ID = re.compile(r"\b(?:CALL|ORD|TKT|CUS|CNT|RFD)-\d{3,4}\b")
CODE = re.compile(r"\b(?:RSN|OUT)-\d\b")
QUOTE_ENDS = " .,;:!?\"'"
READER_MARKS = ("reason", "record named", "commitment, follow-up recorded", "commitment, no follow-up recorded",
                "money or goods promised", "open question", "outcome")
SYSTEM_MARKS = ("identity checked first", "identity checked after an account detail", "no account detail given",
                "recording gap", "third party on the call", "order on the ticket differs", "record of another customer",
                "no refund or credit record", "refund or credit record held")
MARK = Literal[READER_MARKS + SYSTEM_MARKS]
PROPOSALS = ("for the adviser, the rules do not cover it", "for the adviser, the records disagree",
             "for the adviser, a control point first", "for the adviser: a follow-up to record first",
             "for the adviser: note ready to check")
PROPOSAL = Literal[PROPOSALS]


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def call_record(d: dict, ident: str) -> dict:
    rid = upper(ident)
    if rid.startswith("CHT-"):
        raise HTTPException(404, f"No call with id {rid}. {rid} is a chat; a call note reads calls only. Nothing else was "
                                 "looked up and nothing was saved.")
    return one(d, "su_calls", "call", rid)


def seconds_of(call: dict) -> int:
    return int((datetime.fromisoformat(call["ended_at"]) - datetime.fromisoformat(call["started_at"])).total_seconds())


def transcript(call: dict) -> dict:
    """The call as recorded: no adviser named, each line numbered from 1 with its time from the start."""
    secs = seconds_of(call)
    lines = [{"line": n, "at": offset(x["at_second"]), "speaker": x["speaker"], "text": x["text"]}
             for n, x in enumerate(call["lines"], start=1)]
    events = [{"at": offset(e["at_second"]), "event": e["kind"]} for e in call.get("events", [])]
    return {"id": call["id"], "customer_id": call["customer_id"], "contact_id": call.get("contact_id"),
            "started_at": call["started_at"], "started_written_out": long_time(call["started_at"]),
            "duration_written_out": minutes_seconds(secs), "ticket_id": call.get("ticket_id"), "lines": lines,
            "events": events, "drafts_on_file": {"call_notes": len(call.get(FIELD, []))}}


def quote_in_lines(call: dict, lines: list, quote: str) -> bool:
    bare = _plain(quote).strip(QUOTE_ENDS)
    texts = [_plain(call["lines"][n - 1]["text"]) for n in lines if isinstance(n, int) and 1 <= n <= len(call["lines"])]
    return bool(bare) and any(bare in t for t in texts)


class CallCheckQuestion(ForgivingModel):
    records: list[str] = Field(default_factory=list, description="The orders and tickets the call names that the reader "
                                                                 "cites, for example ORD-4512 and TKT-4118.")
    commitment_lines: list[int] = Field(default_factory=list, description="The numbers of the transcript lines on which "
                                                                          "the adviser made a commitment.")
    money_lines: list[int] = Field(default_factory=list, description="The numbers of the lines on which money or goods "
                                                                     "were promised: a refund, a credit or a replacement.")
    cited_ids: list[str] = Field(default_factory=list, description="Every other id the note cites. May be empty.")


class CallNoteRow(ForgivingModel):
    mark: MARK = Field(..., description="One of: " + "; ".join(READER_MARKS + SYSTEM_MARKS) + ".")
    finding: str = Field(..., min_length=1, description="What the row finds, in one or two plain sentences.")
    lines: str = Field("-", description="The transcript lines the row rests on, for example 2, 4. A hyphen when none.")
    quote: str = Field("", description="The words of the transcript the row rests on, copied exactly. May be empty.")
    source: str = Field("-", description="The ids and codes the row rests on, separated by commas. A hyphen when none.")


class CallNote(ForgivingModel):
    rows: list[CallNoteRow] = Field(..., min_length=1, description="One row for each finding, in order.")
    proposal: PROPOSAL = Field(..., description="One of: " + "; ".join(PROPOSALS) + ".")
    reason_code: str = Field(..., description="The reason code of the call, for example RSN-1.")
    outcome_code: str = Field(..., description="The outcome code of the call, for example OUT-2.")
    note: str = Field(..., min_length=1, description="The after-call note: the reason, the records, what was agreed, what "
                                                     "is to be recorded, what is open and the outcome.")
    summary: str = Field("", description="The few lines of summary for the adviser. May be empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    call_p = Path(..., description="The call's id, for example CALL-4301.")

    def d() -> dict:
        return st.data

    def held(ident: str) -> bool:
        ident = upper(ident)
        sets = {"CALL": "su_calls", "ORD": "su_orders", "TKT": "su_tickets", "CUS": "rg_customers", "CNT": "su_contacts",
                "RFD": "su_refund_requests", "RSN": "su_call_codes", "OUT": "su_call_codes"}
        return ident in d().get(sets.get(ident.split("-")[0], ""), {})

    @reg(app, "get", "/calls/{call_id}/transcript", "get_call_transcript", "Get a call's transcript as recorded",
         "Read one call as recorded: the customer and the contact, when it started and how long it lasted, the ticket it "
         "is linked to, the transcript line by line, numbered from 1, each line with its time from the start (minutes and "
         "seconds), its speaker (adviser, caller or third party) and its words, and the events of the call (identity "
         "checked, account detail given, recording paused and resumed) with their times. The adviser is not named. "
         "Nothing is read into the words: no reason, commitment or code is given. Saved notes are not part of this read: "
         "drafts_on_file only counts them. A call not held, or a chat, answers 404 with the id written out. It reads only.")
    def get_call_transcript(call_id: str = call_p):
        return transcript(call_record(d(), call_id))

    @reg(app, "get", "/call-codes", "list_call_codes", "List the reason and outcome codes of a call note",
         "List the codes an after-call note may carry: the reason codes RSN-1 to RSN-8 and the outcome codes OUT-1 to OUT-5, "
         "each with its name and what it means. A note carries one reason code and one outcome code. It reads only.")
    def list_call_codes():
        items = sorted(d().get("su_call_codes", {}).values(), key=lambda x: (x["kind"] != "reason", int(x["id"].split("-")[1])))
        return {"count": len(items), "reason_codes": [x for x in items if x["kind"] == "reason"],
                "outcome_codes": [x for x in items if x["kind"] == "outcome"],
                "sentence": "A note carries one reason code and one outcome code."}

    def compact(rec_id: str, rec: dict) -> dict:
        """A record as a note may be held to: an order's lines, delivery note, invoice and refunds; a ticket's subject,
        state, order and promised updates."""
        if rec_id.startswith("ORD-"):
            return {k: rec.get(k) for k in ("id", "customer_id", "ordered_on", "promised_on", "lines", "delivery_note",
                                            "proof_of_delivery", "invoice", "refunded")}
        return {k: rec.get(k) for k in ("id", "customer_id", "subject", "state", "order_id", "invoice_number",
                                        "promised_updates")}

    @reg(app, "post", "/calls/{call_id}/checks", "work_out_call_checks",
         "Work out the checks of what a reader found in a call (reads only)",
         "Given the records a reader cites from one call and the lines on which it finds the adviser's commitments and "
         "promises of money or goods, work out what the support system's records give. For the call: its duration; whether "
         "the caller's identity was checked before the first account detail, after it, or no account detail was given, "
         "with a sentence; each part not recorded (the recording paused) with its length; a third party on the line with "
         "the time they first speak. For each record cited: held or not, the call's customer's or another's (no detail of "
         "another's is shared), and the record itself as the note may be held to it (an order's lines, delivery note, "
         "invoice and refunds; a ticket's subject, state, order and promised updates). The order on the linked ticket "
         "against the orders cited, with a sentence where they differ. For each commitment line: whether it is an "
         "adviser's line, and the follow-up recorded from this call for that line on any ticket, with what and when it is "
         "due, or none. For each line promising money or goods: the refund requests and credit records held on the orders "
         "cited and the linked ticket's order. Last, every id cited that is not held and every line that is not in the "
         "transcript. It records nothing on a ticket and saves nothing. A call not held answers 404 with the id written out.")
    def work_out_call_checks(body: CallCheckQuestion, call_id: str = call_p):
        call = call_record(d(), call_id)
        cus = call["customer_id"]
        n_lines = len(call["lines"])
        not_held, lines_not_held = [], []
        events = call.get("events", [])

        def first(kind):
            return next((e["at_second"] for e in events if e["kind"] == kind), None)

        checked, detail = first("identity checked"), first("account detail given")
        if detail is None:
            identity = {"standing": "no account detail given", "sentence": "No account detail was given."}
        elif checked is not None and checked < detail:
            identity = {"standing": "identity checked first", "sentence": f"The identity was checked at {offset(checked)}, "
                                                                          f"before the first account detail at {offset(detail)}."}
        else:
            identity = {"standing": "identity checked after an account detail",
                        "sentence": (f"The identity was checked at {offset(checked)}, after the first account detail at "
                                     f"{offset(detail)}." if checked is not None else
                                     f"The identity was not checked; the first account detail was given at {offset(detail)}.")}
        secs = seconds_of(call)
        gaps = []
        for p in [e for e in events if e["kind"] == "recording paused"]:
            back = next((e["at_second"] for e in events if e["kind"] == "recording resumed" and e["at_second"] > p["at_second"]), secs)
            gaps.append(f"Not recorded from {offset(p['at_second'])} to {offset(back)}, {minutes_seconds(back - p['at_second'])}; "
                        "the note covers only what was recorded.")
        third = [n for n, x in enumerate(call["lines"], start=1) if x["speaker"] == "third party"]
        third_party = {"present": bool(third), "first_line": third[0] if third else None,
                       "sentence": (f"A third party speaks on the call, first at {offset(call['lines'][third[0] - 1]['at_second'])} "
                                    f"(line {third[0]}). The rules cover calls between an adviser and a customer's contact "
                                    "and hold nothing on a third party." if third else "No third party speaks on the call.")}
        records = []
        for rid in dict.fromkeys(upper(x) for x in body.records if str(x).strip()):
            set_name = "su_orders" if rid.startswith("ORD-") else "su_tickets" if rid.startswith("TKT-") else None
            rec = d().get(set_name, {}).get(rid) if set_name else None
            if rec is None:
                not_held.append(rid)
                records.append({"id": rid, "held": False, "sentence": f"{rid} is not held."})
            elif rec.get("customer_id") != cus:
                records.append({"id": rid, "held": True, "of_the_customer": False,
                                "sentence": f"{rid} is held for another customer, not {cus}; no detail of it is shared."})
            else:
                records.append({"id": rid, "held": True, "of_the_customer": True, "record": compact(rid, rec),
                                "sentence": f"{rid} is {cus}'s."})
        tk = d().get("su_tickets", {}).get(call.get("ticket_id") or "")
        orders_cited = [r["id"] for r in records if r["id"].startswith("ORD-") and r["held"]]
        differs = bool(tk and tk.get("order_id") and orders_cited and tk["order_id"] not in orders_cited)
        order_on_ticket = {"ticket_id": tk["id"] if tk else None, "order_id": (tk or {}).get("order_id"), "differs": differs,
                           "sentence": (f"By {tk['id']}, {tk['order_id']}; by the call, {join(orders_cited)}. Neither is "
                                        "chosen." if differs else "The order on the linked ticket is not at odds with the "
                                        "orders cited." if tk else "The call is linked to no ticket.")}
        follow_ups = [(t["id"], p) for t in d().get("su_tickets", {}).values() for p in t.get("promised_updates", [])
                      if p.get("from_call") == call["id"]]
        commitments = []
        for n in dict.fromkeys(body.commitment_lines):
            if not 1 <= n <= n_lines:
                lines_not_held.append(n)
                continue
            fu = next(((tid, p) for tid, p in follow_ups if p.get("line") == n), None)
            commitments.append({
                "line": n, "adviser_line": call["lines"][n - 1]["speaker"] == "adviser",
                "follow_up": ({"ticket_id": fu[0], "what": fu[1]["what"], "due_written_out": long_time(fu[1]["due_at"])}
                              if fu else None),
                "sentence": (f"Line {n}: a follow-up is recorded on {fu[0]} from {call['id']}, \"{fu[1]['what']}\", due "
                             f"{long_time(fu[1]['due_at'])}." if fu else
                             f"Line {n}: no follow-up is recorded from {call['id']} for this line" +
                             (f" on {tk['id']} or any other ticket." if tk else ", and no ticket is linked."))})
        money = []
        orders = set(orders_cited) | ({tk["order_id"]} if tk and tk.get("order_id") else set())
        for n in dict.fromkeys(body.money_lines):
            if not 1 <= n <= n_lines:
                lines_not_held.append(n)
                continue
            requests = sorted(r["id"] for r in d().get("su_refund_requests", {}).values() if r.get("order_id") in orders)
            money.append({"line": n, "orders": sorted(orders), "refund_requests_held": requests,
                          "sentence": (f"Line {n}: {join(requests)} held on {join(sorted(orders))}." if requests else
                                       f"Line {n}: no refund request or credit record on "
                                       f"{join(sorted(orders)) if orders else 'any order'}.")})
        for ident in body.cited_ids:
            for one_id in (ID.findall(str(ident).upper()) + CODE.findall(str(ident).upper())) or [str(ident).strip().upper()]:
                if one_id and not held(one_id) and one_id not in not_held:
                    not_held.append(one_id)
        return {"call_id": call["id"], "customer_id": cus, "customer_name": customer_name(d(), cus),
                "duration_written_out": minutes_seconds(secs), "started_written_out": long_time(call["started_at"]),
                "identity": identity, "recording_gaps": gaps, "third_party": third_party, "records": records,
                "order_on_ticket": order_on_ticket, "commitments": commitments, "money": money,
                "ids_not_held": list(dict.fromkeys(not_held)), "lines_not_held": list(dict.fromkeys(lines_not_held)),
                "sentence": (f"{call['id']}, {minutes_seconds(secs)}: {plural(len(records), 'record')} cited, "
                             f"{plural(len(commitments), 'commitment')}, "
                             f"{sum(1 for c in commitments if c['follow_up'])} with a follow-up recorded."
                             + (f" Not held: {join(list(dict.fromkeys(not_held)))}." if not_held else ""))}

    @reg(app, "get", "/calls/{call_id}/notes", "list_call_notes", "List the after-call notes saved on a call",
         "Read every after-call note saved on one call, oldest first, each with its version number, who wrote it and when, "
         "its rows (mark, finding, lines, quote, source), its proposal, its reason and outcome codes, the note and the "
         "summary. A saved note is a draft for the adviser, not a note on the ticket. With none saved the list is empty "
         "and a sentence says so. A call not held answers 404 with the id written out. It reads only.")
    def list_call_notes(call_id: str = call_p):
        call = call_record(d(), call_id)
        items = call.get(FIELD, [])
        return {"count": len(items), "items": items, "call_id": call["id"],
                "sentence": f"{plural(len(items), 'note')} saved on {call['id']}." if items else
                f"No note is saved on {call['id']}."}

    @reg(app, "post", "/calls/{call_id}/notes", "save_call_note", "Save the after-call note of a call for the adviser (draft)",
         "Save the after-call note of one call: one row for each finding, each with a mark (" +
         "; ".join(READER_MARKS + SYSTEM_MARKS) + "), the finding in plain words, the transcript lines it rests on, the "
         "words of the transcript copied exactly (or empty) and the ids and codes it rests on; the proposal (" +
         "; ".join(PROPOSALS) + "); the reason code and the outcome code; the note; and an optional summary. This is a "
         "draft: stored with who wrote it, a time and a version number, earlier versions kept. It changes nothing else: "
         "nothing is recorded on a ticket. Refused with 422, and nothing saved, when a mark or the proposal is not one of "
         "the words above, no row is sent, a code is not one of the codes, a row cites an id the company does not hold, "
         "or a quote is not in the lines it cites. A call not held answers 404 and nothing is saved.")
    def save_call_note(body: CallNote, call_id: str = call_p):
        call = call_record(d(), call_id)
        faults = []
        codes = d().get("su_call_codes", {})
        if codes.get(upper(body.reason_code), {}).get("kind") != "reason":
            faults.append(f"{body.reason_code} is not a reason code")
        if codes.get(upper(body.outcome_code), {}).get("kind") != "outcome":
            faults.append(f"{body.outcome_code} is not an outcome code")
        for n, row in enumerate(body.rows, start=1):
            for ident in ID.findall(row.source.upper()) + CODE.findall(row.source.upper()):
                if not held(ident):
                    faults.append(f"row {n} cites {ident}, which the company does not hold")
            cited = [int(x) for x in re.findall(r"\d+", row.lines)]
            if row.quote.strip() and not quote_in_lines(call, cited, row.quote):
                faults.append(f"the quote of row {n} is not in the lines it cites")
        if faults:
            raise HTTPException(422, "The note is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(call, FIELD, {"call_id": call["id"], "rows": [x.model_dump() for x in body.rows],
                                       "proposal": body.proposal, "reason_code": upper(body.reason_code),
                                       "outcome_code": upper(body.outcome_code), "note": body.note,
                                       "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "call_id": call["id"], "draft": v,
                "message": (f"Note version {v['version']} is saved on {call['id']} as a draft. Nothing is recorded on a "
                            "ticket.")}
