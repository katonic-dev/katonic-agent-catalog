"""Compliance, the privacy part: the privacy procedure, the data map, data subject requests with where the customer's
records are, counted and dated, and the drafts of an assembly."""

from __future__ import annotations

import copy
from datetime import date, timedelta
from typing import Literal

from fastapi import Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, not_found, reg
from ..named import Name
from ..seed_common import long_date
from ..seed_compliance_privacy import RESPONSE_DAYS, add_months
from ..seed_customer import contacts_of, lines_of
from .compliance_common import DRAFT_NOTE, clean_proposal, days_words, dated, n_of

ASSEMBLY_MARK = Literal["in scope", "concerns other people", "kept by law", "identity not confirmed", "procedure silent", "disagree"]
ASSEMBLY_PROPOSAL = Literal["for the privacy officer to approve the release",
                            "for the privacy officer to approve the erasure, with records kept by law",
                            "for the privacy officer, identity not confirmed", "for the privacy officer, the procedure does not cover it",
                            "for the privacy officer, with a point that needs settling first"]
APPROVE = ("for the privacy officer to approve the release", "for the privacy officer to approve the erasure, with records kept by law")
ENTRY_ORDER = ("DM-1", "DM-2", "DM-3", "DM-4", "DM-5", "DM-6")
OTHER_NUMBER = "the other number in a call record"
OTHERS_LINE = "a line of the account that another person uses"


class AssemblyRow(ForgivingModel):
    entry: str = Field(..., min_length=1, description="The entry of the data map the row is for, for example DM-2. For a row on the "
                                                      "request itself, write: the request. That row, marked disagree, says the letter asks for something "
                                                      "else than the log says, and only with it can the request be closed as the other kind. For a row on "
                                                      "the procedure, write the steps, for example PP-1 and PP-2.")
    system: str = Field("-", description="The system that holds the records, for example billing. A hyphen when the row is on no system.")
    what_it_holds: str = Field(..., min_length=1, description="What the system holds for the customer, with the system's counts.")
    retention_rule: str = Field("-", description="The retention rule of the entry and why, with the date the system gives. A hyphen when none applies.")
    proposed: str = Field("-", description="What is proposed for these records: release, release with something taken out, erase, "
                                           "keep, leave out, or nothing. A hyphen when nothing is proposed.")
    mark: ASSEMBLY_MARK = Field(..., description="in scope: the records are in scope for the release or the erasure asked for. concerns "
                                "other people: the records name or belong to another person. kept by law: the records are kept, by the "
                                "rule of the data map. identity not confirmed: nothing is assembled until identity is confirmed. "
                                "procedure silent: no step of the procedure covers the request. disagree: two records of the request "
                                "say different things.")


class Assembly(ForgivingModel):
    rows: list[AssemblyRow] = Field(..., min_length=1, description="One row for each entry of the data map where a list was returned, "
                                    "and a row of its own for each group of records that concerns other people or is kept. Where no "
                                    "list was returned, one row.")
    left_out: list[str] = Field(default_factory=list, description="What is left out of the release or the erasure, and why, one item "
                                                                  "to a line. Empty when nothing is left out.")
    proposal: ASSEMBLY_PROPOSAL = Field(..., description="One of the five proposals, without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, ASSEMBLY_PROPOSAL.__args__)


class Decision(ForgivingModel):
    approved_by: Name = Field(..., min_length=1, description="The name of the privacy officer who approved. Required. Never an agent.")
    assembly_version: int = Field(..., ge=1, description="The version of the saved assembly approved, as the save returned it.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.operator_today

    dsr_p = Path(..., description="The data subject request's id, for example DSR-5601.")

    def request_or_404(rid: str) -> dict:
        r = d()["cp_requests"].get(rid.strip().upper())
        if r is None:
            raise not_found("data subject request", rid, "The compliance system holds no data subject request with that id. Nothing "
                                                        "else was looked up and nothing was saved.")
        return r

    # ------------------------------------------------------------ identity and dates
    def holder_of(r: dict) -> dict:
        acc = d()["cu_accounts"][r["account_id"]]
        return {"account": acc, "customer": d()["cu_customers"][acc["customer_id"]]}

    def identity(r: dict) -> dict:
        c = r["identity_check"]
        holder = holder_of(r)["customer"]["name"]
        who = r["requester"]["name"]
        confirmed = c["requester_identified"] and (c["requester_is_the_account_holder"] or c["written_authority_on_file"])
        docs = c["documents_on_file"]
        if confirmed:
            sentence = (f"Confirmed: {who} is the account holder, and the identity was checked on {long_date(c['checked_on'])}."
                        if c["requester_is_the_account_holder"] else
                        f"Confirmed: {who} holds written authority from the account holder, {holder}, which is on file.")
        else:
            parts = [f"Not confirmed: {who} is not the account holder, {holder}, and no written authority from {holder} is on file."
                     if not c["requester_is_the_account_holder"] else f"Not confirmed: the identity of {who} was not checked."]
            if c["requester_identified"] and not c["requester_is_the_account_holder"]:
                parts.append(f"The requester's own identity was checked on {long_date(c['checked_on'])}: the requester is {who}.")
            parts.append("Documents on file: " + "; ".join(docs) + "." if docs else "No document is on file.")
            sentence = " ".join(parts)
        return {**copy.deepcopy(c), "account_holder": holder, "requester": who, "status": "confirmed" if confirmed else "not confirmed",
                "sentence": sentence}

    def due(r: dict) -> dict:
        when = (date.fromisoformat(r["received"]) + timedelta(days=RESPONSE_DAYS)).isoformat()
        out = dated(today(), when)
        out["sentence"] = (f"Received on {long_date(r['received'])}. The response is due {RESPONSE_DAYS} days after the request was "
                           f"received (PP-5): on {out['written_out']}, {days_words(out['days_from_the_operator_date'])}.")
        return out

    # ------------------------------------------------------------ where the records are
    def standing_counts(kept_until: list[tuple[str | None, int]]) -> dict:
        """kept_until: (the last day a record is kept, or None while the account is open, count)."""
        t = today().isoformat()
        out = {"kept_while_the_account_is_open": 0, "inside_retention": 0, "on_the_last_day": 0, "past_retention": 0}
        for until, n in kept_until:
            if until is None:
                out["kept_while_the_account_is_open"] += n
            elif until > t:
                out["inside_retention"] += n
            elif until == t:
                out["on_the_last_day"] += n
            else:
                out["past_retention"] += n
        dates = [u for u, n in kept_until if u and n]
        latest = max(dates) if dates else None
        out["latest_kept_until"] = latest
        out["latest_kept_until_written_out"] = long_date(latest) if latest else None
        return out

    def counts_sentence(c: dict) -> str:
        parts = []
        if c["kept_while_the_account_is_open"]:
            parts.append(f"kept while the account is open: {c['kept_while_the_account_is_open']:,}")
        if c["inside_retention"]:
            parts.append(f"inside retention: {c['inside_retention']:,}")
        if c["on_the_last_day"]:
            parts.append(f"on the last day of retention, kept until {long_date(today().isoformat())}, the operator date, and still kept "
                         f"(PP-8): {c['on_the_last_day']:,}")
        if c["past_retention"]:
            parts.append(f"past retention: {c['past_retention']:,}")
        held = f" The latest is kept until {long_date(c['latest_kept_until'])}." if c["latest_kept_until"] and (
            c["inside_retention"] or c["on_the_last_day"]) else ""
        text = "; ".join(parts)
        return (text[:1].upper() + text[1:] + "." if parts else "") + held

    def entry(entry_id: str, records: int, kinds: list, kept: list, others: list, open_matters: int = 0, texts: list | None = None) -> dict:
        m = d()["cp_data_map"][entry_id]
        c = standing_counts(kept)
        c["held_for_an_open_complaint_or_dispute"] = open_matters
        other_total = sum(o["count"] for o in others)
        kind_words = ", ".join(n_of(k["count"], k["kind"]) for k in kinds if k["count"]) or "no record"
        def other(o):
            verb = ("names" if o["count"] == 1 else "name") if o["reason"] == OTHER_NUMBER else ("belongs" if o["count"] == 1 else "belong")
            what = "names another person" if o["reason"] == OTHER_NUMBER else "belongs to another person"
            return (f"{o['count']:,} {verb} {what[len(what.split()[0]) + 1:]}, by {o['reason']}: {'; '.join(o['records'])}.")

        sentence = (f"{entry_id}, {m['system']}: {kind_words}." + (" " + counts_sentence(c) if records else "")
                    + (" " + " ".join(other(o) for o in others) if others else
                       (" No record is marked as naming or belonging to another person." if records else ""))
                    + (" Their notes are given as text to read. The system does not read them." if texts else "")
                    + (f" Held for an open complaint or disputed charge (PP-6): {open_matters:,}." if open_matters else ""))
        return {"entry": entry_id, "system": m["system"], "holds": m["holds"], "retention_rule": m["retention_rule"], "why": m["why"],
                "records": records, "by_kind": kinds, "retention": c, "other_people": others, "other_people_count": other_total,
                "texts_to_read": texts or [], "sentence": sentence}

    def records_of(r: dict) -> tuple[list, list]:
        cus = r["customer_id"]
        acc = d()["cu_accounts"][r["account_id"]]
        holder = d()["cu_customers"][acc["customer_id"]]["name"]
        closed = acc.get("closed_on")
        idx = d()["cp_record_index"]["customers"].get(cus, {})
        lines = lines_of(d(), acc["id"])
        contacts = contacts_of(d(), acc["id"])
        others_lines = [ln for ln in lines if ln.get("user_name") and ln["user_name"] != holder]
        out = []
        # DM-1: the customer system, read whole.
        dm1_kept = [(closed if closed else None, 1 + len(contacts))]
        others = ([{"count": len(others_lines), "reason": OTHERS_LINE,
                    "records": [f"{ln['id']} ({ln['number']}), used by {ln['user_name']}" for ln in others_lines]}] if others_lines else [])
        out.append(entry("DM-1", 1 + len(contacts),
                         [{"kind": "account", "count": 1}, {"kind": "line", "count": len(lines)}, {"kind": "contact", "count": len(contacts)}],
                         dm1_kept, others))
        # DM-2: bills, 6 years from the date of the bill.
        bills = idx.get("DM-2", [])
        months = d()["cp_data_map"]["DM-2"]["retention_months"]
        out.append(entry("DM-2", len(bills), [{"kind": "bill", "count": len(bills)}],
                         [(add_months(date.fromisoformat(b["date"]), months).isoformat(), 1) for b in bills], []))
        # DM-3: call and usage records, 12 months from the date of the call.
        groups = idx.get("DM-3", [])
        months = d()["cp_data_map"]["DM-3"]["retention_months"]
        calls = [g for g in groups if g["kind"] == "call record"]
        usage = [g for g in groups if g["kind"] != "call record"]
        own_calls = sum(g["count"] for g in calls if not g["line_used_by_another_person"])
        theirs = [g for g in calls if g["line_used_by_another_person"]]
        others = []
        if own_calls:
            others.append({"count": own_calls, "reason": OTHER_NUMBER,
                           "records": sorted({f"the call records of {g['line_id']}" for g in calls if not g["line_used_by_another_person"]})})
        if theirs:
            users = {ln["id"]: ln.get("user_name") for ln in lines}
            others.append({"count": sum(g["count"] for g in theirs), "reason": OTHERS_LINE,
                           "records": sorted({f"the call records of {g['line_id']}, used by {users.get(g['line_id'])}" for g in theirs})})
        kinds = ([{"kind": "call record", "count": sum(g["count"] for g in calls)}] if calls else [{"kind": "call record", "count": 0}]) + (
            [{"kind": "monthly usage record", "count": sum(g["count"] for g in usage)}] if usage else [])
        out.append(entry("DM-3", sum(g["count"] for g in groups), kinds,
                         [(add_months(date.fromisoformat(g["date"]), months).isoformat(), g["count"]) for g in groups], others))
        # DM-4: complaints, 3 years from the day closed. An open complaint is kept (PP-6).
        complaints = idx.get("DM-4", [])
        months = d()["cp_data_map"]["DM-4"]["retention_months"]
        texts = [{"entry": "DM-4", "ref": n["ref"], "author_role": n["author_role"], "date": n["date"], "text": n["text"]}
                 for c in complaints for n in c.get("notes", [])]
        open_ones = sum(1 for c in complaints if c.get("status") != "closed")
        out.append(entry("DM-4", len(complaints), [{"kind": "complaint", "count": len(complaints)}],
                         [(add_months(date.fromisoformat(c["closed"]), months).isoformat(), 1) for c in complaints if c.get("closed")],
                         [], open_ones, texts))
        # DM-5: orders, no period after completion.
        orders = idx.get("DM-5", [])
        out.append(entry("DM-5", len(orders), [{"kind": "order", "count": len(orders)}], [(o["date"], 1) for o in orders], []))
        # DM-6: trouble tickets, 2 years from the day closed.
        tickets = idx.get("DM-6", [])
        months = d()["cp_data_map"]["DM-6"]["retention_months"]
        out.append(entry("DM-6", len(tickets), [{"kind": "trouble ticket", "count": len(tickets)}],
                         [(add_months(date.fromisoformat(x["date"]), months).isoformat(), 1) for x in tickets], []))
        line_view = [{"id": ln["id"], "number": ln["number"], "status": ln["status"], "user_name": ln.get("user_name") or holder,
                      "used_by_the_account_holder": (ln.get("user_name") or holder) == holder} for ln in lines]
        return out, line_view

    def full(r: dict) -> dict:
        ident = identity(r)
        h = holder_of(r)
        acc = h["account"]
        base = {**{k: copy.deepcopy(v) for k, v in r.items() if k not in ("assemblies", "letter")},
                "drafts_on_file": {"assemblies": len(r.get("assemblies", []))}}
        added = {"operator_date": today().isoformat(), "identity_check": ident, "response_due": due(r),
                 "account": {"id": acc["id"], "status": acc["status"], "closed_on": acc.get("closed_on"),
                             "closed_on_written_out": long_date(acc["closed_on"]) if acc.get("closed_on") else None,
                             "account_holder": h["customer"]["name"]}}
        if ident["status"] != "confirmed":
            added.update({"where_the_records_are": None, "lines": None, "texts_to_read": [],
                          "sentence": f"{r['id']}: identity not confirmed. {ident['sentence']} No list is given: until identity is "
                                      "confirmed nothing is assembled (PP-1)."})
            return {**base, "added_by_the_operator": added}
        entries, lines = records_of(r)
        texts = [t for e in entries for t in e["texts_to_read"]]
        holding = [e["entry"] for e in entries if e["records"]]
        added.update({"where_the_records_are": entries, "lines": lines, "texts_to_read": texts,
                      "sentence": (f"{r['id']}: identity confirmed. The customer's records are held under {', '.join(holding)}"
                                   + (f"; {', '.join(e['entry'] for e in entries if not e['records'])} "
                                      f"{'holds' if len(entries) - len(holding) == 1 else 'hold'} none" if len(holding) < len(entries) else "")
                                   + ". The system counts and dates. It does not say what is released or erased, and it does not read "
                                     "the texts it gives.")})
        return {**base, "added_by_the_operator": added}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/privacy-procedure", "get_privacy_procedure", "Get the privacy procedure PP-1 to PP-8",
         "Read the operator's privacy procedure, its eight steps PP-1 to PP-8 in order, each with its id, a title and the step as "
         "one or two sentences. The answer also holds a sentence on what the procedure does not speak of. The procedure is the "
         "eight steps and nothing else: a matter none of them covers is for the privacy officer.")
    def get_privacy_procedure():
        return listing(list(d()["cp_privacy_procedure"].values()),
                       sentence="The privacy procedure is the eight steps PP-1 to PP-8 and nothing else. A matter none of them speaks "
                                "of is for the privacy officer to decide.")

    @reg(app, "get", "/data-map", "get_data_map", "Get the map of the systems that hold personal data",
         "Read the data map, DM-1 to DM-6: for each system that holds personal data, what it holds, the retention rule, the "
         "months of retention where there is a period, what the period runs from, and why the records are kept. The map names "
         "no customer. Where a customer's records are, counted and dated, is in the read of a data subject request.")
    def get_data_map():
        return listing(list(d()["cp_data_map"].values()),
                       sentence="Six systems' holdings, DM-1 to DM-6. A record is kept until the last day of its period and is past "
                                "retention from the day after.")

    @reg(app, "get", "/data-subject-requests", "list_data_subject_requests", "List the data subject requests",
         "List the data subject requests the system holds, by the date each response is due: id, requester, customer, account, "
         "the kind as logged, the date received, the response date with the days from the operator date, the identity check's "
         "status, the request's status and drafts_on_file, a count only. The list gives no record of the customer. " + DRAFT_NOTE)
    def list_data_subject_requests():
        items = []
        for r in d()["cp_requests"].values():
            items.append({"id": r["id"], "requester": r["requester"], "customer_id": r["customer_id"], "account_id": r["account_id"],
                          "kind_logged": r["kind_logged"], "received": r["received"], "response_due": due(r),
                          "identity_status": identity(r)["status"], "status": r["status"],
                          "drafts_on_file": {"assemblies": len(r.get("assemblies", []))}})
        items.sort(key=lambda x: (x["response_due"]["date"], x["id"]))
        return listing(items, sentence=f"{len(items)} data subject requests, by the date each response is due.")

    @reg(app, "get", "/data-subject-requests/{request_id}", "get_data_subject_request",
         "Get one data subject request with where the customer's records are",
         "Read one data subject request, whole, in one call. First the request as received: the requester with the relation to "
         "the account holder as given, the customer and the account by id, the kind as logged (to see data, or to erase data), the "
         "request's own text, the date received, the channel and the status. Then, under added_by_the_operator: the identity check "
         "(whether the requester was identified, whether the requester is the account holder, whether written authority is on file, "
         "the documents on file, status confirmed or not confirmed, and a sentence); the response date, 30 days after the date "
         "received, with the days from the operator date; the account's status and the day it was closed; and, only where identity "
         "is confirmed, where_the_records_are: for each entry of the data map DM-1 to DM-6, the system, what it holds, the "
         "retention rule, the count of records by kind, the counts kept while the account is open, inside retention, on the last "
         "day of retention and past it (a record on the last day of its period is still kept), the latest date any record is "
         "kept until, the count held for an open complaint or disputed charge, and the groups that name or belong to another "
         "person with the reason and the records; lines, each line of the account with its number and the person who uses it; "
         "and texts_to_read, the notes of the customer's complaints word for word. Where identity is not confirmed, no list is "
         "given and nothing is counted. The system counts and dates. It does not read the texts, it does not say what is released "
         "or erased, and it does not say whether the procedure covers the request. " + DRAFT_NOTE + " An id the system does not "
         "hold answers 404 with the id written out.")
    def get_data_subject_request(request_id: str = dsr_p):
        return full(request_or_404(request_id))

    @reg(app, "get", "/data-subject-requests/{request_id}/as-received", "get_data_subject_request_as_received",
         "Get one data subject request as it was received, with the letter",
         "Read one data subject request as it was received and nothing more: the requester with the relation to the account "
         "holder as the requester gives it, the customer and the account by id, the kind the request was logged as (to see data, "
         "or to erase data), the request's own text as it was logged, the date received, the channel, the status, and letter: "
         "the letter or the email the request arrived as, word for word, with a blank line between paragraphs. Then the identity "
         "check as the member of staff recorded it: whether the requester was identified, whether the requester is the account "
         "holder, whether written authority from the account holder is on file, the documents on file and the day it was "
         "checked. Nothing is worked out: no status of the identity check, no sentence, no response date, no record of the "
         "customer and no count of drafts. What the letter asks for, and whether the procedure covers it, is for a reader. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_data_subject_request_as_received(request_id: str = dsr_p):
        r = request_or_404(request_id)
        out = {k: copy.deepcopy(r[k]) for k in ("id", "requester", "customer_id", "account_id", "kind_logged", "text", "received",
                                                 "channel", "status")}
        out["letter"] = r.get("letter") or r["text"]
        out["identity_check"] = copy.deepcopy(r["identity_check"])
        return out

    @reg(app, "get", "/data-subject-requests/{request_id}/records-held", "count_records_held",
         "Count the records held on the customer of a data subject request",
         "Count, for one data subject request, the records the operator holds on the customer, and nothing more. Only where the "
         "identity check is confirmed: for each entry of the data map DM-1 to DM-6, the system, the count of records by kind, "
         "the counts kept while the account is open, inside retention, on the last day of retention (still kept, PP-8) and past "
         "it, the latest date any record is kept until, the count held for an open complaint or disputed charge, and the groups "
         "that name or belong to another person with the reason, the count and the records; each line of the account with its "
         "number and the person who uses it; and texts to read, the notes of the customer's complaints word for word, each with "
         "a ref. Where identity is not confirmed, nothing is counted: the lists are empty and a sentence says so (PP-1). The "
         "system counts and dates. It gives no sentence on what is released or erased and does not read the notes. An id the "
         "system does not hold answers 404 with the id written out.")
    def count_records_held(request_id: str = dsr_p):
        r = request_or_404(request_id)
        base = {"request_id": r["id"], "account_id": r["account_id"], "operator_date": today().isoformat()}
        if identity(r)["status"] != "confirmed":
            return {**base, "counted": False, "entries": [], "lines": [], "texts_to_read": [],
                    "sentence": f"The identity check of {r['id']} is not confirmed, so nothing is counted (PP-1)."}
        entries, lines = records_of(r)
        plain = [{k: copy.deepcopy(v) for k, v in e.items() if k not in ("sentence", "texts_to_read")} for e in entries]
        return {**base, "counted": True, "entries": plain, "lines": lines,
                "texts_to_read": [t for e in entries for t in e["texts_to_read"]],
                "sentence": f"The records held on the customer of {r['id']}, counted and dated for each entry of the data map."}

    @reg(app, "get", "/data-subject-requests/{request_id}/assemblies", "list_data_subject_assemblies",
         "List the assemblies saved on a data subject request",
         "Read every assembly saved on one data subject request, oldest first, each with its version number, who wrote it and "
         "when, its rows (entry, system, what it holds, retention rule, proposed, mark), what is left out and why, the proposal and "
         "the summary. A saved assembly is a draft for the privacy officer: nothing is released or erased by it. With none saved "
         "the list is empty and a sentence says so.")
    def list_data_subject_assemblies(request_id: str = dsr_p):
        r = request_or_404(request_id)
        items = r.get("assemblies", [])
        return listing(items, request_id=r["id"], sentence=(f"{len(items)} saved assembl{'y' if len(items) == 1 else 'ies'} on {r['id']}."
                                                            if items else f"No assembly is saved on {r['id']}."))

    @reg(app, "post", "/data-subject-requests/{request_id}/assemblies", "save_data_subject_assembly",
         "Save the assembly of a data subject request (draft)",
         "Save the assembly of one data subject request for the privacy officer: one row for each entry of the data map where a "
         "list was returned, and a row of its own for each group of records that concerns other people or is kept (entry, system, "
         "what it holds, retention rule, proposed, mark: in scope, concerns other people, kept by law, identity not confirmed, "
         "procedure silent, disagree); what is left out and why; the proposal; and an optional summary. This is a draft: stored "
         "with who wrote it, a time and a version number, with earlier versions kept. It releases nothing, erases nothing and "
         "writes to nobody. Refused with 409, and nothing saved, when the identity check is not confirmed and a row is marked in "
         "scope or the proposal is to approve a release or an erasure.")
    def save_data_subject_assembly(body: Assembly, request_id: str = dsr_p):
        r = request_or_404(request_id)
        if identity(r)["status"] != "confirmed":
            marked = [row.entry for row in body.rows if row.mark == "in scope"]
            if marked or body.proposal in APPROVE:
                raise conflict(f"The identity check of {r['id']} is not confirmed, so nothing is assembled (PP-1). "
                               + (f"Rows marked in scope: {', '.join(marked)}. " if marked else "")
                               + (f"The proposal is to approve: {body.proposal}. " if body.proposal in APPROVE else "") + "Nothing was saved.")
        rows = [row.model_dump() for row in body.rows]
        v = st.add_draft(r, "assemblies", {"request_id": r["id"], "rows": rows, "left_out": list(body.left_out), "proposal": body.proposal,
                                           "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": r["id"], "draft": v,
                "message": f"Assembly version {v['version']} is saved on {r['id']} as a draft. Nothing was released or erased."}

    def decide(r: dict, body: Decision, what: str) -> dict:
        if identity(r)["status"] != "confirmed":
            raise conflict(f"The identity check of {r['id']} is not confirmed. Nothing was {what}.")
        if r["status"] != "open":
            raise conflict(f"{r['id']} is {r['status']}. Nothing was {what}.")
        version = next((v for v in r.get("assemblies", []) if v["version"] == body.assembly_version), None)
        if version is None:
            raise conflict(f"No assembly of {r['id']} has version {body.assembly_version}. Nothing was {what}.")
        return version

    def on_the_request(row: dict) -> bool:
        """The row is for the request itself, not for an entry of the data map and not for a step of the procedure."""
        return " ".join(row["entry"].lower().split()).strip(" .:") in ("the request", "request", "the request itself")

    def of_the_kind_logged(r: dict, version: dict, kind: str, what: str) -> None:
        """The request is of the kind logged. Where its letter says otherwise, the assembly's row on the request is marked disagree."""
        if r["kind_logged"] != kind and not any(row["mark"] == "disagree" and on_the_request(row) for row in version["rows"]):
            raise conflict(f"{r['id']} is logged as a request {r['kind_logged']}, not {kind}, and assembly version {version['version']} "
                           f"has no row on the request itself (entry: the request) marked disagree that says the letter asks for something else. Nothing was {what}.")

    @reg(app, "post", "/data-subject-requests/{request_id}/release", "release_data_subject_response",
         "Record the privacy officer's approval of a release (change)",
         "Record that the privacy officer approved the release of a response to a request to see data, from a saved assembly, with "
         "the officer's name. This is a change for a named person: it closes the request as released and keeps who approved which "
         "version and when. It is held for the privacy officer and is not for an agent. Nothing real is sent to anyone. Refused "
         "with 409, and nothing changed, when identity is not confirmed, the request is not open, no assembly has the version "
         "given, that assembly does not propose a release, or the request is logged as a request to erase data and the assembly "
         "has no row on the request itself (entry: the request) marked disagree. A row on an entry of the data map does not count.")
    def release_data_subject_response(body: Decision, request_id: str = dsr_p):
        r = request_or_404(request_id)
        version = decide(r, body, "released")
        if version["proposal"] != APPROVE[0]:
            raise conflict(f"Assembly version {body.assembly_version} of {r['id']} does not propose a release. Nothing was released.")
        of_the_kind_logged(r, version, "to see data", "released")
        with st.lock:
            r["status"] = "released"
            r["release"] = {"approved_by": body.approved_by, "role": "the privacy officer", "on": today().isoformat(),
                            "assembly_version": body.assembly_version}
            st.save()
        return {"applied": True, "kind": "change", "request_id": r["id"], "status": r["status"], "release": r["release"],
                "message": f"The release of {r['id']} is recorded as approved by {body.approved_by}. Nothing real was sent."}

    @reg(app, "post", "/data-subject-requests/{request_id}/erasure", "erase_customer_records",
         "Record the privacy officer's approval of an erasure (change)",
         "Record that the privacy officer approved the erasure of the records a saved assembly puts in scope, with the officer's "
         "name. This is a change for a named person: it closes the request as erased and keeps who approved which version and "
         "when. It is held for the privacy officer and is not for an agent. In this demo no record of any system is deleted. "
         "Refused with 409, and nothing changed, when identity is not confirmed, the request is not open, no assembly has the "
         "version given, that assembly does not propose an erasure, or the request is logged as a request to see data and the "
         "assembly has no row on the request itself (entry: the request) marked disagree. A row on an entry of the data map does "
         "not count.")
    def erase_customer_records(body: Decision, request_id: str = dsr_p):
        r = request_or_404(request_id)
        version = decide(r, body, "erased")
        if version["proposal"] != APPROVE[1]:
            raise conflict(f"Assembly version {body.assembly_version} of {r['id']} does not propose an erasure. Nothing was erased.")
        of_the_kind_logged(r, version, "to erase data", "erased")
        with st.lock:
            r["status"] = "erased"
            r["erasure"] = {"approved_by": body.approved_by, "role": "the privacy officer", "on": today().isoformat(),
                            "assembly_version": body.assembly_version}
            st.save()
        return {"applied": True, "kind": "change", "request_id": r["id"], "status": r["status"], "erasure": r["erasure"],
                "message": f"The erasure of {r['id']} is recorded as approved by {body.approved_by}. No record was deleted in this demo."}
