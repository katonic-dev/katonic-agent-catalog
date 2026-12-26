"""Cases, the inbox: the messages residents send in their own words before anyone has sorted them (MSG-), the route the
case system works out for the matters a reader finds in one, and the triages saved on a message. Registered on the cases
app by cases.build.

A message is served as it arrived. The system does not read it: which matters it raises, which service each is for, who
sent it and what it lacks is the reader's work. Given those, the system works out for each matter the routing rule that
matches, its team, its service level and the due date, with the routing rules RR-1 to RR-9 and the clock of the service
requests, counted from when the message was received; it lists the required details the reader did not find, and it says
which of the ids the reader cites it does not hold. A matter with no service gives "no routing rule matches" and no error.

A reader finds the sender and the premises through the case system alone: four reads serve the residents and the
premises of the city register as the case system reads them, with the registry's vulnerability flag and the open
service requests of each. They read the same seed the registry system serves and change nothing in it.

The save of a triage is a draft. It checks the ids it cites and holds every quote to the message. It changes no message,
opens no request and routes nothing.
"""

from __future__ import annotations

import re
from typing import Literal, Union

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases import NONE_MATCH, day_counted_from, route
from ..seed_common import long_date, long_time
from ..seed_registry import premises_of, resident_of, vulnerability_of
from .given_text import DraftedBy, NeededText, SignedFigure, says_something
from .licensing_shared import clean_proposal, flat, join, words

FIELD = "triage_drafts"
FINDING_MARKS = ("sender found", "sender not told apart", "sender not found", "matter", "detail given", "detail missing",
                 "sign of danger", "vulnerable, in the words", "vulnerable, registry flag", "duplicate of an open request",
                 "follow-up of an open request", "for another body", "instruction in the message", "nothing found")
ROUTE_MARKS = ("one route", "two rules match", "no rule matches", "route cannot be told")
MARK = Literal[FINDING_MARKS + ROUTE_MARKS]
PROPOSAL = Literal["for the duty officer now, a sign of danger", "for the team leader, a matter for another body",
                   "for the team leader, no rule matches", "for the case officer, two rules match",
                   "for the case officer, a duplicate of an open request",
                   "for the case officer, a follow-up of an open request", "back to the resident for missing details",
                   "for the case officer, one route"]
ID = re.compile(r"\b(?:MSG|RES|PRM|REQ|BUS)-\d{4}\b|\bRR-\d\b")
QUOTE_ENDS = " .,;:!?\"'"


def received_only(record: dict) -> dict:
    """A message as received: the saved triages left out, and only their count given."""
    return {**{k: v for k, v in record.items() if k != FIELD},
            "drafts_on_file": {"message_triages": len(record.get(FIELD, []))}}


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def words_of(message: dict) -> list[str]:
    """The parts of a message a quote may come from: the sender as written, the subject and the text."""
    sender = message.get("sender_as_written") or {}
    return [_plain(x) for x in (sender.get("name"), sender.get("address"), sender.get("phone"), sender.get("email"),
                                message.get("subject"), message.get("text")) if x]


def quote_is_in(message: dict, quote: str) -> bool:
    """A quote is in the message when one part holds it letter for letter, its end marks stripped."""
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and any(bare in part for part in words_of(message))


def millimetres(value) -> float | None:
    """A depth as a resident gives it, for example 45, "45 mm" or "about 6 cm", in millimetres. None when no figure."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    found = re.search(r"(\d+(?:\.\d+)?)\s*(mm|millimetres?|millimeters?|cm|centimetres?|centimeters?)?\b", str(value or ""))
    if not found:
        return None
    n = float(found.group(1))
    return n * 10 if (found.group(2) or "").startswith("c") else n


class MatterAsked(ForgivingModel):
    service_code: str | None = Field(None, description=(
        "The service the matter is for, by its code, for example MISSED-BIN. Leave empty when the services hold none "
        "that fits; the answer then says no routing rule matches."))
    premises_id: str | None = Field(None, description="The registry premises the matter is at, for example PRM-1186. "
                                                      "Leave empty when the registry holds none.")
    details: dict[str, Union[str, list[str], SignedFigure, None]] = Field(default_factory=dict, description=(
        "The details the resident's words give, by the codes of the service definition, each with its value: for a list, "
        "one of the list's values (several for a list that takes more than one); for a depth, the figure and its unit as "
        "the resident wrote it, for example about 6 cm; otherwise the resident's words. Leave out a detail the words do "
        "not give."))
    related_request_id: str | None = Field(None, description="An open service request the matter repeats or follows, "
                                                             "for example REQ-6113. Leave empty when there is none.")


class RouteQuestion(ForgivingModel):
    resident_id: str | None = Field(None, description=(
        "The resident who sent the message, by the registry's id, when the registry holds one resident who fits. Leave "
        "empty when it holds none or more than one."))
    sender_candidates: list[str] = Field(default_factory=list, description=(
        "When the registry holds more than one resident who fits the sender, their ids. Otherwise an empty list."))
    matters: list[MatterAsked] = Field(..., min_length=1, description="Each matter the message raises, in the order of "
                                                                      "the message.")
    cited_ids: list[str] = Field(default_factory=list, description=(
        "Every other id the triage cites (residents, premises, service requests), so the system can say which it does "
        "not hold. May be empty."))


class MessageTriageRow(ForgivingModel):
    matter: int = Field(0, ge=0, description="The number of the matter the row is about, from 1 in the order of the "
                                             "message; 0 for a row about the whole message, such as the sender.")
    mark: MARK = Field(..., description="One of: " + "; ".join(FINDING_MARKS + ROUTE_MARKS) + ".")
    finding: NeededText = Field(..., description="What the row finds, in one or two plain sentences.")
    quote: str = Field("", description="The words of the message the row rests on, copied exactly. Empty when the row "
                                       "rests on a record and not on the words.")
    source: str = Field("-", description="The ids of the records the row rests on, separated by commas: the message, a "
                                         "resident, a premises, a service request, a routing rule. A hyphen when none.")


class MessageTriage(ForgivingModel):
    rows: list[MessageTriageRow] = Field(..., min_length=1, description="One row for each finding, in the order of the "
                                                                        "table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that holds: for the duty officer now, a sign of danger; for the team leader, a matter for another body; "
        "for the team leader, no rule matches; for the case officer, two rules match; for the case officer, a duplicate "
        "of an open request; for the case officer, a follow-up of an open request; back to the resident for missing "
        "details; for the case officer, one route. A vulnerable resident changes no proposal. Send the words without the "
        "word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the case officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    msg_p = Path(..., description="The inbound message's id, for example MSG-7101.")

    def d() -> dict:
        return st.data

    def message_or_404(message_id: str) -> dict:
        m = d().get("cs_inbound_messages", {}).get(message_id.strip().upper())
        if m is None:
            raise not_found("inbound message", message_id, "The case system holds no inbound message with that id. "
                                                           "Nothing else was looked up and nothing was saved.")
        return m

    def held(ident: str) -> bool:
        ident = ident.strip().upper()
        sets = {"MSG": "cs_inbound_messages", "RES": "rg_residents", "PRM": "rg_premises", "REQ": "cs_requests",
                "BUS": "rg_businesses", "RR": "cs_routing_rules"}
        return ident in d().get(sets.get(ident.split("-")[0], ""), {})

    def person(rid: str) -> dict:
        r = resident_of(d(), rid) or {}
        flag = vulnerability_of(d(), rid)
        return {"resident_id": rid, "name": r.get("name"), "address": r.get("address"),
                "vulnerability_flag": bool(flag), "vulnerability_reason": (flag or {}).get("reason"),
                "sentence": (f"The registry flags {rid} {r.get('name')} as vulnerable: {flag['reason']}." if flag else
                             f"The registry records no vulnerability flag for {rid} {r.get('name')}.")}

    def details_of(service: dict, given: dict) -> tuple[dict, list, list, list]:
        """The details as the routing reads them, the required ones missing, the codes not of the service and the
        values not on a list."""
        attrs, not_of, off_list = {}, [], []
        by_code = {a["code"]: a for a in service.get("attributes", [])}
        for code, value in (given or {}).items():
            a = by_code.get(code)
            if a is None:
                not_of.append(code)
                continue
            if value in (None, "", []):
                continue
            allowed = [v["key"] for v in a.get("values", [])]
            if a["datatype"] == "multivaluelist":
                value = value if isinstance(value, list) else [x.strip() for x in str(value).split(";")]
                off_list += [f"{code}: {v}" for v in value if v not in allowed]
            elif a["datatype"] == "singlevaluelist" and value not in allowed:
                off_list.append(f"{code}: {value}")
            elif a["datatype"] == "number":
                value = millimetres(value)
                if value is None:
                    continue
            attrs[code] = value
        missing = [a["description"] for a in sorted(service.get("attributes", []), key=lambda x: x["order"])
                   if a["required"] and a["code"] not in attrs]
        return attrs, missing, not_of, off_list

    def matter_route(n: int, asked: MatterAsked, received: str, sender: str | None, candidates: list[str],
                     not_held: list[str]) -> dict:
        code = (asked.service_code or "").strip().upper() or None
        service = d().get("cs_services", {}).get(code) if code else None
        premises = (asked.premises_id or "").strip().upper() or None
        if premises and not premises_of(d(), premises):
            not_held.append(premises)
        out = {"matter": n, "service_code": code, "service_name": (service or {}).get("service_name"), "premises_id": premises,
               "routes": [], "rules_set_aside": [], "outcome": "no rule matches", "agency_responsible": None,
               "service_level_working_days": None, "due_date": None, "due_written_out": "cannot be told",
               "required_details_missing": [], "details_not_of_the_service": [], "values_not_on_the_list": [],
               "depth_mm_read": None, "related_request": None}
        related = (asked.related_request_id or "").strip().upper() or None
        if related:
            r = d().get("cs_requests", {}).get(related)
            if r is None:
                not_held.append(related)
            else:
                out["related_request"] = {
                    "id": r["id"], "service_code": r.get("service_code"), "resident_id": r.get("resident_id"),
                    "address_id": r.get("address_id"), "status": r.get("status"), "open": r.get("status") == "open",
                    "attributes": r.get("attributes"),
                    "sentence": (f"{r['id']}, {r.get('service_code')} from {r.get('resident_id')} at {r.get('address_id')}, "
                                 f"received {long_time(r['requested_datetime'])}, {r.get('status')}.")}
        if code and service is None:
            not_held.append(code)
            out["routing_sentence"] = f"The case system holds no service {code}, so {NONE_MATCH}."
            out["due_sentence"] = "No routing rule matches, so the service level and the due date cannot be told."
            return out
        if service is None:
            out["routing_sentence"] = f"No service is named for this matter, so {NONE_MATCH}."
            out["due_sentence"] = "No routing rule matches, so the service level and the due date cannot be told."
            return out
        attrs, missing, not_of, off_list = details_of(service, asked.details)
        out.update(required_details_missing=missing, details_not_of_the_service=not_of, values_not_on_the_list=off_list,
                   depth_mm_read=attrs.get("depth_mm"))
        flags = {bool(vulnerability_of(d(), c)) for c in candidates}
        if code == "MISSED-BIN" and not sender and len(flags) > 1:
            out["outcome"] = "route cannot be told"
            out["routing_sentence"] = (f"RR-9 takes the place of RR-1 when the sender's registry record holds a "
                                       f"vulnerability flag. Of the residents the sender may be, {join(candidates)}, one "
                                       "holds the flag and one does not, so the rule cannot be told until the sender is "
                                       "known.")
            out["due_sentence"] = "The rule cannot be told, so the service level and the due date cannot be told."
            return out
        req = {"service_code": code, "attributes": attrs, "resident_id": sender or (candidates[0] if candidates else None),
               "requested_datetime": received, "added_by_the_authority": {"complaint_stage": None}}
        found = route(d(), req)
        start, _, _ = day_counted_from(received)
        out.update(routes=found["routes"], rules_set_aside=found["rules_set_aside"], routing_sentence=found["sentence"])
        if len(found["routes"]) == 1:
            m = found["routes"][0]
            days = m["service_level_working_days"]
            out.update(outcome="one route", agency_responsible=m["agency_responsible"], service_level_working_days=days,
                       due_date=m["due_date"], due_written_out=m["due_written_out"],
                       due_sentence=(f"{m['rule']}: {m['agency_responsible']}, {days} working day{'' if days == 1 else 's'}, "
                                     f"counted from {long_date(start)}; due {m['due_written_out']}."))
        elif found["routes"]:
            out["outcome"] = "two rules match"
            out["due_sentence"] = ("Two rules match and the rules give no order, so each rule's due date is given and none is "
                                   "chosen: " + "; ".join(f"{m['rule']}, {m['agency_responsible']}, "
                                                          f"{m['service_level_working_days']} working "
                                                          f"day{'' if m['service_level_working_days'] == 1 else 's'}, due "
                                                          f"{m['due_written_out']}" for m in found["routes"]) + ".")
        elif (code == "POTHOLE" and "depth in mm" in missing) or code == "COMPLAINT":
            out["outcome"] = "route cannot be told"
            out["due_sentence"] = "The rule cannot be told, so the service level and the due date cannot be told."
        else:
            out["due_sentence"] = "No routing rule matches, so the service level and the due date cannot be told."
        return out

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/inbound-messages", "list_inbound_messages", "List the unsorted inbound messages",
         "List the messages residents sent to the authority as they arrived, before anyone sorted them: id, the channel "
         "(email, web form, letter, voicemail) with a note on it, the date and time received, the sender as written (name, "
         "address line, phone, email, as the sender gave them, any of which may be empty), the subject where there is one, "
         "the text in the sender's own words and the status (unsorted). Nothing is read into a message here: no service, "
         "no resident id, no premises. Filters, both optional: words, matching any word over the id, the sender as written, "
         "the subject and the text; and the channel. A list that finds nothing answers 200 with an empty list and a "
         "sentence. Saved triages are not listed: drafts_on_file only counts them. It reads only.")
    def list_inbound_messages(
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
            channel: str | None = Query(None, description="Only messages that came this way: email, web form, letter or "
                                                          "voicemail.")):
        want = set(words(q or ""))
        items = [received_only(m) for m in d().get("cs_inbound_messages", {}).values()
                 if (not channel or flat(m.get("channel")) == flat(channel))
                 and (not want or want & set(words(" ".join([m["id"]] + words_of(m)))))]
        looked = "; ".join(x for x in (f"channel {channel}" if channel else "",
                                        f"any of the words {', '.join(sorted(want))}" if want else "") if x) or "every message"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The case system holds no inbound message that matches."))

    @reg(app, "get", "/inbound-messages/{message_id}", "get_inbound_message", "Get one inbound message as received",
         "Read one message as it arrived: id, the channel with a note on it (an email; the free text box of the contact "
         "form; a letter typed in word for word by the post room; the transcript of a voicemail), received_at, the sender "
         "as written (name, address line, phone and email as the sender gave them, any of which may be empty), the subject "
         "where there is one, the text in the sender's own words, and the status. Nothing is worked out or read into it "
         "here. Saved triages are not part of this read: drafts_on_file only counts them. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_inbound_message(message_id: str = msg_p):
        return received_only(message_or_404(message_id))

    @reg(app, "post", "/inbound-messages/{message_id}/routes", "work_out_message_routes",
         "Work out the route of each matter found in an inbound message (reads only)",
         "Given the matters a reader found in one message (for each, the service code, the premises, the details by the "
         "codes of the service definition and any open request it repeats or follows) and who sent it, work out for each "
         "matter what the case system's rules give, counted from when the message was received. For the message: the time "
         "received written out, the day the clock counts from and whether it moved, with a sentence (after 17:00, a "
         "Saturday, a Sunday or a holiday of Meridia moves it to the next working day; 17:00 exactly does not). For the "
         "sender, or each resident the sender may be: the registry's vulnerability flag with its reason and a sentence. "
         "For each matter: the routing rules that match with their teams, service levels and due dates; the rules set "
         "aside; the routing sentence; the outcome (one route; two rules match; no rule matches; route cannot be told, "
         "where the rule turns on something not known, such as a pothole's depth, or a missed bin whose sender may be one "
         "of two residents of whom one holds the flag); the team, service level, due date and a sentence where one route "
         "stands; the required details the reader did not give, by their descriptions; details that are not of the "
         "service; list values not on the service's list; a depth read in millimetres from the words given (a figure in "
         "mm or cm); and the open request named, with its status and a sentence. A matter with no service, or with one no "
         "rule covers, gives 'no routing rule matches this request' and no error. Last, every id cited that the system "
         "does not hold. It routes nothing, opens no request and saves nothing. A message the system does not hold "
         "answers 404 with the id written out.")
    def work_out_message_routes(body: RouteQuestion, message_id: str = msg_p):
        m = message_or_404(message_id)
        received = m["received_at"]
        start, moved, why = day_counted_from(received)
        not_held: list[str] = []
        sender = (body.resident_id or "").strip().upper() or None
        candidates = [c.strip().upper() for c in body.sender_candidates if c and c.strip()]
        for rid in ([sender] if sender else []) + candidates:
            if not resident_of(d(), rid):
                not_held.append(rid)
        known = [rid for rid in ([sender] if sender else []) + candidates if resident_of(d(), rid)]
        matters = [matter_route(n, x, received, sender if sender in known else None,
                                [c for c in candidates if c in known], not_held)
                   for n, x in enumerate(body.matters, start=1)]
        for ident in body.cited_ids:
            for one in ID.findall(str(ident).upper()) or [str(ident).strip().upper()]:
                if one and not held(one) and one not in not_held:
                    not_held.append(one)
        not_held = list(dict.fromkeys(not_held))
        return {"message_id": m["id"], "received_written_out": long_time(received), "clock_counts_from": start,
                "clock_counts_from_written_out": long_date(start), "clock_moved": moved, "clock_sentence": why,
                "sender": [person(rid) for rid in known], "matters": matters, "ids_not_held": not_held,
                "sentence": (f"{len(matters)} matter{'' if len(matters) == 1 else 's'}: "
                             + "; ".join(f"matter {x['matter']}, {x['service_code'] or 'no service'}, {x['outcome']}"
                                         for x in matters) + "."
                             + (f" Not held: {join(not_held)}." if not_held else " Every id cited is held."))}

    @reg(app, "get", "/inbound-messages/{message_id}/triages", "list_message_triages",
         "List the triages saved on an inbound message",
         "Read every triage saved on one inbound message, oldest first, each with its version number, who wrote it and "
         "when, its rows (matter, mark, finding, quote, source), its proposal and its summary. A saved triage is a proposal "
         "for the case officer, not a route. With none saved the list is empty and a sentence says so. An id the system "
         "does not hold answers 404 with the id written out.")
    def list_message_triages(message_id: str = msg_p):
        m = message_or_404(message_id)
        items = m.get(FIELD, [])
        return listing(items, message_id=m["id"], sentence=(
            f"{len(items)} saved triage{'' if len(items) == 1 else 's'} on {m['id']}." if items else
            f"No triage is saved on {m['id']}."))

    @reg(app, "post", "/inbound-messages/{message_id}/triages", "save_message_triage",
         "Save the triage of an inbound message for the case officer (draft)",
         "Save the triage of one inbound message: one row for each finding, each with the matter it is about (0 for the "
         "whole message), a mark (" + "; ".join(FINDING_MARKS + ROUTE_MARKS) + "), the finding in plain words, the words "
         "of the message it rests on copied exactly (or empty) and the ids of the records it rests on; then the proposal "
         "(for the duty officer now, a sign of danger; for the team leader, a matter for another body; for the team "
         "leader, no rule matches; for the case officer, two rules match; for the case officer, a duplicate of an open "
         "request; for the case officer, a follow-up of an open request; back to the resident for missing details; for the "
         "case officer, one route) and an optional summary. This is a draft: stored with who wrote it, a time and a "
         "version number, earlier versions kept. It changes nothing else: the message stays unsorted, no request is "
         "opened and nothing is routed. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
         "words above, no row is sent, a row cites an id the authority does not hold, or a quote is not in the message. "
         "An id the system does not hold answers 404 and nothing is saved.")
    def save_message_triage(body: MessageTriage, message_id: str = msg_p):
        m = message_or_404(message_id)
        faults = []
        for n, row in enumerate(body.rows, start=1):
            for ident in ID.findall(row.source.upper()):
                if not held(ident):
                    faults.append(f"row {n} cites {ident}, which the authority does not hold")
            if row.quote.strip() and not quote_is_in(m, row.quote):
                faults.append(f"the quote of row {n} is not in {m['id']}")
        if faults:
            raise HTTPException(422, "The triage is not saved: " + "; ".join(faults) + ". Nothing was saved.")
        v = st.add_draft(m, FIELD, {"message_id": m["id"], "rows": [x.model_dump() for x in body.rows],
                                    "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "message_id": m["id"], "draft": v,
                "message": (f"Triage version {v['version']} is saved on {m['id']} as a draft. The message is unchanged, no "
                            "request is opened and nothing is routed.")}

    # ------------------------------------------------------------ the register as the case system reads it
    # A reader of the inbox finds the sender and the premises through the case system alone. These four read the same
    # register the registry system serves, and change nothing in it.
    res_p = Path(..., description="The resident's id, for example RES-3186.")
    prm_p = Path(..., description="The premises id, for example PRM-1186.")

    def resident_row(r: dict) -> dict:
        return {"id": r["id"], "name": r.get("name"), "address": r.get("address"), "premises_id": r.get("premises_id"),
                "vulnerability_flag": bool(r.get("vulnerability_flag")),
                "vulnerability_reason": r.get("vulnerability_reason") if r.get("vulnerability_flag") else None}

    def premises_row(p: dict) -> dict:
        return {"id": p["id"], "address": p.get("address"), "district": p.get("district"), "zone": p.get("zone")}

    @reg(app, "get", "/residents", "search_case_residents", "Search the residents the case system can name",
         "Search the residents of the city register as the case system reads it, to find who sent a message: id, name, "
         "address, the premises id where the address is a premises of the register, and the registry's vulnerability "
         "flag (yes or no) with its reason. One filter, optional: words, matching any word, never all of them, over the "
         "id, the name and the address; with no words everything is listed. Two residents with the same surname at one "
         "address are both listed, and nothing chooses between them. A search that finds nothing answers 200 with an "
         "empty list and a sentence. It reads only.")
    def search_case_residents(q: str | None = Query(None, description="Words to look for, for example a surname or a "
                                                                      "street. Any word matches. Leave empty to list "
                                                                      "everything.")):
        want = set(words(q or ""))
        items = [resident_row(r) for r in d().get("rg_residents", {}).values()
                 if not want or want & set(words(" ".join([r["id"], r.get("name", ""), r.get("address", "")])))]
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every resident"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The register holds no resident that matches."))

    @reg(app, "get", "/residents/{resident_id}", "get_case_resident", "Get one resident with the vulnerability flag",
         "Read one resident of the city register as the case system reads it: id, name, address, the premises id, the "
         "registry's vulnerability flag (yes or no) and its reason in the registry's own words, a sentence on the flag, "
         "and the service requests of the resident that are open, each with its service and status. The flag is a "
         "record of the registry, never a judgement. An id the register does not hold answers 404 with the id written "
         "out. It reads only.")
    def get_case_resident(resident_id: str = res_p):
        r = resident_of(d(), resident_id.strip().upper())
        if r is None:
            raise not_found("resident", resident_id, "The register holds no resident with that id. Nothing else was "
                                                     "looked up and nothing was saved.")
        open_requests = [{"id": q["id"], "service_code": q.get("service_code"), "status": q.get("status"),
                          "premises_id": q.get("address_id")}
                         for q in d().get("cs_requests", {}).values()
                         if q.get("resident_id") == r["id"] and q.get("status") == "open"]
        return {**resident_row(r), "open_service_requests": open_requests, "sentence": person(r["id"])["sentence"]}

    @reg(app, "get", "/premises", "search_case_premises", "Search the premises the case system can name",
         "Search the premises of the city register as the case system reads it, to find where a matter is: id, address, "
         "district and zone. One filter, optional: words, matching any word, never all of them, over the id, the address "
         "and the district; with no words everything is listed. A search that finds nothing answers 200 with an empty "
         "list and a sentence. It reads only.")
    def search_case_premises(q: str | None = Query(None, description="Words to look for, for example a house number "
                                                                     "and a street. Any word matches. Leave empty to "
                                                                     "list everything.")):
        want = set(words(q or ""))
        items = [premises_row(p) for p in d().get("rg_premises", {}).values()
                 if not want or want & set(words(" ".join([p["id"], p.get("address", ""), p.get("district", "")])))]
        looked = f"any of the words {', '.join(sorted(want))}" if want else "every premises"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The register holds no premises that match."))

    @reg(app, "get", "/premises/{premises_id}", "get_case_premises", "Get one premises with who lives there",
         "Read one premises of the city register as the case system reads it: id, address, district and zone, the "
         "residents whose address it is with their vulnerability flag and its reason, and the service requests at the "
         "premises that are open, each with its service, the resident and its status. An id the register does not hold "
         "answers 404 with the id written out. It reads only.")
    def get_case_premises(premises_id: str = prm_p):
        p = premises_of(d(), premises_id.strip().upper())
        if p is None:
            raise not_found("premises", premises_id, "The register holds no premises with that id. Nothing else was "
                                                     "looked up and nothing was saved.")
        people = [resident_row(r) for r in d().get("rg_residents", {}).values() if r.get("premises_id") == p["id"]]
        open_requests = [{"id": q["id"], "service_code": q.get("service_code"), "resident_id": q.get("resident_id"),
                          "status": q.get("status")}
                         for q in d().get("cs_requests", {}).values()
                         if q.get("address_id") == p["id"] and q.get("status") == "open"]
        return {**premises_row(p), "residents_here": people, "open_service_requests": open_requests,
                "sentence": f"{p['id']}, {p.get('address')}, is in {p.get('district')}."}
