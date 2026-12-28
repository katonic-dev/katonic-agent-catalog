"""Cases, part 1: residents' service requests and complaints in Open311 words, the service definitions, the routing rules
RR-1 to RR-9 with their service levels, and the triage of a request. The other parts register their operations on the same
app: replies (cases_replies), the service guide (cases_guide) and the inbox of messages residents send in their own words
(cases_inbox). Group 3 adds information requests as a part of its own.

For a request the system works out the required attributes it lacks, each routing rule that matches with its team, service
level and due date, the day the clock counts from with the reason when it moved, the other open requests from the same
resident or at the same premises, and the resident's vulnerability flag from the registry. Nothing here routes a request,
closes it or changes its status.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_cases import CLOCK_RULE, NONE_MATCH, TWO_MATCH, day_counted_from, route
from ..seed_common import long_date, long_time
from ..seed_registry import premises_of, resident_of, vulnerability_of
from . import (cases_complaints, cases_guide, cases_inbox, cases_information, cases_ombudsman, cases_release,
               cases_replies)
from . import cases_post  # the post room's items, the search of the authority's cases and the post triage
from . import cases_rulings  # the legislation, policies and rulings
from . import cases_review  # the review files a reviewing officer reads (RVF-)
from . import cases_portal  # the resident portal: a signed-in resident's requests and new request drafts
from . import cases_visits  # the visits an officer records (VIS-), the note standard and the note drafts
from . import cases_redaction  # the records in scope of a saved review, page by page, for redaction
from . import cases_member_enquiries  # the councillors' enquiries, the protocol and the briefing drafts
from . import cases_notices  # the notices about to be sent (ONT-), the languages on record and the plain drafts
from . import cases_contact  # the contact centre: the resident found, the requests, the handbook and the notes
from .given_text import DraftedBy, NeededText
from .licensing_shared import clean_proposal, flat, join, words

KEY = "cases"
TITLE = "Cases"
LINE = "Residents' service requests and complaints, routing rules, service levels, replies and the service guide."

DRAFT_SETS = {"triage_drafts": "request_triages", "reply_drafts": "case_replies"}
MARK = Literal["met", "missing", "recorded", "worth a look", "disagree", "rules silent", "nothing found"]
PROPOSAL = Literal["for the case officer, one route", "for the case officer, two rules match",
                   "for the team leader, no rule matches", "for the case officer, a duplicate of an open request",
                   "back to the resident for missing details"]


def received_only(record: dict) -> dict:
    """A request as received: the saved drafts left out, and only their count given."""
    return {**{k: v for k, v in record.items() if k not in DRAFT_SETS},
            "drafts_on_file": {label: len(record.get(field, [])) for field, label in DRAFT_SETS.items()}}


def due_of(d: dict, req: dict) -> str | None:
    """The request's due date: the one recorded, or the one the routing gives when one route stands."""
    return req.get("expected_datetime") or route(d, req)["due_date"]


def attribute_measures(d: dict, req: dict) -> tuple[list[dict], list[str]]:
    service = d.get("cs_services", {}).get(req.get("service_code"), {})
    attrs = req.get("attributes") or {}
    rows, missing = [], []
    for a in sorted(service.get("attributes", []), key=lambda x: x["order"]):
        value = attrs.get(a["code"])
        given = value not in (None, "", [])
        if a["required"] and not given:
            missing.append(a["description"])
        shown = "; ".join(value) if isinstance(value, list) else (long_date(value) if a["datatype"] == "datetime" and given
                                                                   else value)
        rows.append({"code": a["code"], "description": a["description"], "required": a["required"], "given": given,
                     "value": shown if given else None})
    return rows, missing


class TriageRow(ForgivingModel):
    finding: NeededText = Field(..., description=(
        "What the row is about, in a few words, for example: required attributes, routing rule, due date, open requests, "
        "vulnerable resident."))
    what_the_record_shows: NeededText = Field(..., description=(
        "What the request and the records show, in one line, with the dates as the system gave them. Where nothing was "
        "found, say so in plain words, for example: no open request from the resident or at the premises."))
    source: str = Field("-", description="The record the fact comes from, by id: the request, a routing rule, another request, "
                                         "the resident. A hyphen when there is none.")
    mark: MARK = Field(..., description=(
        "met when the request keeps the point; missing when a required attribute is not given; recorded for a fact as the "
        "record holds it, such as a vulnerability flag; worth a look for another open request that is not a duplicate; "
        "disagree when two rules match and neither is chosen; rules silent when no rule covers the request; nothing found "
        "when a search found nothing."))


class RequestTriage(ForgivingModel):
    rows: list[TriageRow] = Field(..., min_length=1, description="One row for each finding, in the order of the table.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the team leader, no rule matches; for the case officer, two rules match; for the case "
        "officer, a duplicate of an open request; back to the resident for missing details; for the case officer, one "
        "route. A vulnerable resident does not change the proposal. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the case officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The case system of the simulated authority, in the words of the Open311 GeoReport v2 standard (service, service "
        "code, service request, status, agency responsible, expected datetime), without any claim of conformance. It holds "
        "the services with their definitions; residents' service requests and complaints; the routing rules RR-1 to RR-9 "
        "with their teams and service levels in working days; the clock that gives each request its due date; the team's "
        "work records and the history of each case; replies sent (RPL-) and the residents' contact preferences; and the "
        "service guide SG-1 to SG-40. For each case one read works out the figures, dates and sentences under "
        "added_by_the_authority. The saves are drafts for a named official. One change, the sending of a reply, is held "
        "for the team leader. Nothing here routes or closes a request or changes its status."))
    st = ctx.store

    def d() -> dict:
        return st.data

    req_p = Path(..., description="The service request's id, for example REQ-6101.")

    def req_or_404(request_id: str) -> dict:
        r = d().get("cs_requests", {}).get(request_id.strip().upper())
        if r is None:
            raise not_found("service request", request_id, "The case system holds no service request with that id. Nothing "
                                                           "else was looked up and nothing was saved.")
        return r

    app.state.request_or_404 = req_or_404

    def other_open(req: dict) -> list[dict]:
        out = []
        for o in d().get("cs_requests", {}).values():
            if o["id"] == req["id"] or o.get("status") != "open":
                continue
            same_res = bool(req.get("resident_id")) and o.get("resident_id") == req.get("resident_id")
            same_prm = bool(req.get("address_id")) and o.get("address_id") == req.get("address_id")
            if not (same_res or same_prm):
                continue
            same_service = o.get("service_code") == req.get("service_code")
            if same_service and same_prm:
                mark = "same service at the same premises"
            elif same_res:
                mark = "same resident, same service, another premises" if same_service else "same resident, another service"
            else:
                mark = "at the same premises, another service"
            due = due_of(d(), o)
            place = o.get("address_id") or o.get("address")
            out.append({"id": o["id"], "service_code": o.get("service_code"), "resident_id": o.get("resident_id"),
                        "address_id": o.get("address_id"), "same_resident": same_res, "same_premises": same_prm,
                        "received": o.get("requested_datetime"), "received_written_out": long_time(o["requested_datetime"]),
                        "due_date": due, "due_written_out": long_date(due) if due else "cannot be told",
                        "mark_worked_out": mark,
                        "sentence": (f"{o['id']}, {o.get('service_code')} from {o.get('resident_id')}{f' at {place}' if place else ''}, "
                                     f"received {long_time(o['requested_datetime'])}, open, due "
                                     f"{long_date(due) if due else 'a date that cannot be told'}: {mark}.")})
        return out

    def triage_of(req: dict) -> dict:
        rows, missing = attribute_measures(d(), req)
        found = route(d(), req)
        start, moved, why = day_counted_from(req["requested_datetime"])
        others = other_open(req)
        dupes = [o["id"] for o in others if o["mark_worked_out"] == "same service at the same premises"]
        flag = vulnerability_of(d(), req.get("resident_id"))
        resident = resident_of(d(), req.get("resident_id")) or {}
        prem = premises_of(d(), req.get("address_id"))
        service = d().get("cs_services", {}).get(req.get("service_code"))
        due = found["due_date"]
        if found["no_rule_matches"]:
            due_sentence = "No routing rule matches, so the service level and the due date cannot be told."
        elif found["two_rules_match"]:
            due_sentence = ("Two rules match and the rules give no order, so each rule's due date is given and none is "
                            "chosen: " + "; ".join(f"{m['rule']}, {m['agency_responsible']}, {m['service_level_working_days']} "
                                                  f"working day{'' if m['service_level_working_days'] == 1 else 's'}, due "
                                                  f"{m['due_written_out']}" for m in found["routes"]) + ".")
        else:
            m = found["routes"][0]
            due_sentence = (f"{m['rule']}: {m['agency_responsible']}, {m['service_level_working_days']} working "
                            f"day{'' if m['service_level_working_days'] == 1 else 's'}, counted from {long_date(start)}; "
                            f"due {m['due_written_out']}.")
        stored = req.get("added_by_the_authority") or {}
        return {**received_only(req), "service_definition": service, "added_by_the_authority": {
            **stored,
            "day_of_the_triage": long_date(st.settings.municipality_today.isoformat()),
            "received_written_out": long_time(req["requested_datetime"]),
            "address": ({"id": prem["id"], "address": prem["address"], "district": prem["district"]} if prem else None),
            "attributes_measured": rows,
            "required_attributes_missing": missing,
            "attributes_sentence": (f"Required attributes missing: {join(missing)}." if missing else
                                    "Every required attribute of the service definition is given."),
            "routing_rules_matched": found["routes"],
            "rules_set_aside": found["rules_set_aside"],
            "routing_sentence": found["sentence"],
            "service_level_working_days": found["service_level_working_days"],
            "due_date": due,
            "due_written_out": long_date(due) if due else "cannot be told",
            "due_sentence": due_sentence,
            "clock_counts_from": start,
            "clock_counts_from_written_out": long_date(start),
            "clock_moved": moved,
            "clock_sentence": why,
            "open_requests_same_resident_or_premises": others,
            "open_requests_sentence": (" ".join(o["sentence"] for o in others) if others else
                                       f"No other open request from {req.get('resident_id')}"
                                       + (f" or at {req['address_id']}." if req.get("address_id") else ".")),
            "duplicates_of_open_requests": dupes,
            "vulnerability": flag,
            "vulnerability_sentence": (f"The registry flags {flag['resident_id']} {flag['name']} as vulnerable: "
                                       f"{flag['reason']}." if flag else
                                       f"The registry records no vulnerability flag for {req.get('resident_id')}."),
            "resident": ({"id": resident["id"], "name": resident["name"], "address": resident["address"]}
                         if resident else None),
        }}

    # ------------------------------------------------------------ services and rules
    @reg(app, "get", "/services", "list_services", "List the services with their definitions",
         "List the services a resident can report, in Open311 words: service_code, service_name, group and description, each "
         "with its service definition: the attributes in order, each with code, description, datatype (string, number, "
         "datetime, text, singlevaluelist, multivaluelist), required (yes or no), order and, for a list, its values. Seven "
         "services: MISSED-BIN, FLY-TIP, STREETLIGHT, POTHOLE, NOISE, TREE-PRIVATE and COMPLAINT. For a complaint the stage "
         "(1 or 2) is set by the authority, not by the resident. It reads only.")
    def list_services():
        items = list(d().get("cs_services", {}).values())
        return listing(items, sentence=f"The case system holds {len(items)} services.")

    @reg(app, "get", "/services/{service_code}", "get_service_definition", "Get one service with its definition",
         "Read one service and its definition: service_code, service_name, group, description and the attributes in order, "
         "each with code, description, datatype, required (yes or no), order and the values of a list. A code the system "
         "does not hold answers 404 with the code written out. It reads only.")
    def get_service_definition(service_code: str = Path(..., description="The service code, for example MISSED-BIN.")):
        s = d().get("cs_services", {}).get(service_code.strip().upper())
        if s is None:
            raise not_found("service", service_code, "The case system holds no service with that code.")
        return {"id": s["service_code"], **s}

    @reg(app, "get", "/routing-rules", "get_routing_rules", "Get the routing rules RR-1 to RR-9 and the clock",
         "Read the routing rules RR-1 to RR-9, each with its id, the service code it is for (none for RR-8, which reads the "
         "waste type of any request), the team (agency_responsible), the service level in working days and its words; and "
         "the clock. The rules give no order between them except that RR-9 takes the place of RR-1. Where two rules match and "
         "neither takes the place of the other, the read of a triage says: two rules match and the rules give no order. Where "
         "none matches it says: no routing rule matches this request. The clock: the due date is the last of the service "
         "level's working days counted after the day of receipt; a request received after 17:00, or on a Saturday, a Sunday "
         "or a holiday of Meridia, counts as received on the next working day; a request at 17:00 exactly counts that day. "
         "It routes nothing.")
    def get_routing_rules():
        items = list(d().get("cs_routing_rules", {}).values())
        return listing(items, clock=CLOCK_RULE, two_rules_sentence=TWO_MATCH, no_rule_sentence=NONE_MATCH,
                       sentence="The routing rules are RR-1 to RR-9.")

    # ------------------------------------------------------------ requests
    @reg(app, "get", "/requests", "list_service_requests", "List or search the service requests",
         "Find service requests as received, in Open311 words: id and service_request_id, service_code, service_name, "
         "requested_datetime, address_id (a premises of the registry) and the address, resident_id, the attributes, status "
         "(open or closed; the reason in status_notes), agency_responsible and expected_datetime (empty until the request is "
         "routed), the history and the team's work records, and the authority's own stage under added_by_the_authority. "
         "Filters, all optional: words, status, service code, resident, premises. The words match any word, never all of "
         "them, over the id, the service, the address, the description and the attributes; with no words everything is "
         "listed. A search that finds nothing answers 200 with an empty list and a sentence saying what was looked for. Saved "
         "drafts are not listed: drafts_on_file only counts them. It reads only.")
    def list_service_requests(
            q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything."),
            status: str | None = Query(None, description="open or closed."),
            service_code: str | None = Query(None, description="Only this service, for example POTHOLE."),
            resident_id: str | None = Query(None, description="Only requests from this resident, for example RES-3197."),
            address_id: str | None = Query(None, description="Only requests at this premises, for example PRM-1181.")):
        want = set(words(q or ""))
        items = []
        for r in d().get("cs_requests", {}).values():
            if status and flat(r.get("status")) != flat(status):
                continue
            if service_code and r.get("service_code") != service_code.strip().upper():
                continue
            if resident_id and r.get("resident_id") != resident_id.strip().upper():
                continue
            if address_id and r.get("address_id") != address_id.strip().upper():
                continue
            text = " ".join([r["id"], r.get("service_code", ""), r.get("service_name", ""), r.get("address", ""),
                             r.get("description", ""), " ".join(str(v) for v in (r.get("attributes") or {}).values())])
            if want and not want & set(words(text)):
                continue
            items.append(received_only(r))
        looked = "; ".join(x for x in (f"status {status}" if status else "", f"service {service_code}" if service_code else "",
                                        f"resident {resident_id}" if resident_id else "",
                                        f"premises {address_id}" if address_id else "",
                                        f"any of the words {', '.join(sorted(want))}" if want else "") if x) or "every request"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items else
                                        f"Looked for: {looked}. The case system holds no service request that matches."))

    @reg(app, "get", "/requests/{request_id}", "get_service_request", "Get one service request as received",
         "Read one service request as received, in Open311 words: id and service_request_id, service_code, service_name, "
         "requested_datetime, address_id and the address, resident_id, the attributes, the resident's description, status "
         "(open or closed) with status_notes, agency_responsible and expected_datetime (empty until routed), media_url, the "
         "history in order (status notes, replies sent, the resident's messages with any media_url) and the team's work "
         "records (what was done, by which crew or officer, when, any booked visit, any reason recorded). The authority's own "
         "stage, apart from the public status, sits under added_by_the_authority. Nothing is worked out here: the triage and "
         "the reply case work the figures out. Saved drafts are not part of this read: drafts_on_file only counts them. An id "
         "the system does not hold answers 404 with the id written out.")
    def get_service_request(request_id: str = req_p):
        return received_only(req_or_404(request_id))

    @reg(app, "get", "/requests/{request_id}/triage", "get_request_triage",
         "Get one service request with its routing, due date and related open requests",
         "Read one service request whole for triage, in one call. First the request as received and its service definition. "
         "Then, under added_by_the_authority (with the authority's stage): attributes_measured, each attribute given or not; "
         "required_attributes_missing, the system's list, with a sentence; routing_rules_matched, each rule that matches with "
         "its team, service level in working days and due date; rules_set_aside (RR-1 when RR-9 takes its place); "
         "routing_sentence, which says 'two rules match and the rules give no order' where two match and 'no routing rule "
         "matches this request' where none does; the service level and due_date where one route stands (cannot be told "
         "otherwise) with due_sentence; clock_counts_from, the day the clock counts from, whether it moved and the reason. A "
         "request received at 17:00 exactly is not after 17:00 and counts from the day of receipt; 17:01 and later, a "
         "Saturday, a Sunday or a holiday of Meridia move it to the next working day. Then every other open request from the "
         "same resident or at the same premises, with its service code, received time and due date, marked 'same service at "
         "the same premises' where it has the same service code at the same premises (duplicates_of_open_requests lists "
         "those), and the resident's vulnerability flag with the registry's reason. It routes nothing, closes nothing and "
         "changes no status. Saved triages are not part of this read. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_request_triage(request_id: str = req_p):
        return triage_of(req_or_404(request_id))

    @reg(app, "get", "/requests/{request_id}/triages", "list_request_triages", "List the triages saved on a request",
         "Read every triage saved on one service request, oldest first, each with its version number, who wrote it and when, "
         "its rows (finding, what the record shows, source, mark), its proposal and its summary. A saved triage is a "
         "proposal for the case officer, not a route. With none saved the list is empty and a sentence says so. An id the "
         "system does not hold answers 404 with the id written out.")
    def list_request_triages(request_id: str = req_p):
        r = req_or_404(request_id)
        items = r.get("triage_drafts", [])
        return listing(items, request_id=r["id"], sentence=(
            f"{len(items)} saved triage{'' if len(items) == 1 else 's'} on {r['id']}." if items else
            f"No triage is saved on {r['id']}."))

    @reg(app, "post", "/requests/{request_id}/triages", "save_request_triage",
         "Save a triage of a service request for the case officer (draft)",
         "Save the triage of one service request: one row for each finding, each with what the record shows, the source and "
         "a mark (met, missing, recorded, worth a look, disagree, rules silent, nothing found), then the proposal (for the "
         "case officer, one route; for the case officer, two rules match; for the team leader, no rule matches; for the case "
         "officer, a duplicate of an open request; back to the resident for missing details) and an optional summary. This "
         "is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It changes nothing else: "
         "the request is not routed, its status and its team stay as they were. Refused with 422, and nothing saved, when a "
         "mark or the proposal is not one of the words above or no row is sent. An id the system does not hold answers 404 "
         "and nothing is saved.")
    def save_request_triage(body: RequestTriage, request_id: str = req_p):
        r = req_or_404(request_id)
        v = st.add_draft(r, "triage_drafts", {"request_id": r["id"], "rows": [x.model_dump() for x in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": r["id"], "draft": v,
                "message": f"Triage version {v['version']} is saved on {r['id']} as a draft. The request itself is unchanged."}

    cases_replies.register(app, ctx)
    cases_guide.register(app, ctx)
    cases_information.register(app, ctx)
    cases_release.register(app, ctx)
    cases_complaints.register(app, ctx)
    cases_ombudsman.register(app, ctx)
    cases_inbox.register(app, ctx)
    cases_post.register(app, ctx)
    cases_rulings.register(app, ctx)
    cases_review.register(app, ctx)
    cases_portal.register(app, ctx)
    cases_visits.register(app, ctx)
    cases_redaction.register(app, ctx)
    cases_member_enquiries.register(app, ctx)
    cases_notices.register(app, ctx)
    cases_contact.register(app, ctx)
    return app
