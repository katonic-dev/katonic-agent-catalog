"""Cases, the resident portal part: what a resident who has signed in to the authority's portal may read of their own
service requests, the services a new request may be for with what each needs, one check of an answer before it is given,
and the save of a new request as a draft for the contact team. Registered on the cases app by cases.build.

Every operation takes the portal session the conversation starts with, never a resident's id. The session gives the
resident; a session the portal does not hold, or one that has ended, is refused with 403. A request that is not the
signed-in resident's is refused with 403 in the same words whether or not the system holds it, so a read says nothing
about another person's request.

The raw reads measure nothing: a request comes with its dates as received, its status as recorded and its updates in the
team's words, each with an id such as REQ-6404/2. One operation, sent as a POST, checks an answer before it is given: for
each passage of the service guide or of a request's updates it says whether the words are there letter for letter, and
for each date or number the answer means to state whether it is the system's: the day the clock counts from, the due
date by the service level, the working days left or past the due date, whether the request is overdue. It saves nothing.
The one save is a draft of a new request in the resident's words, for the contact team, which accepts it. Nothing here
files, routes, marks, changes or closes a request.
"""

from __future__ import annotations

import re

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases import GUIDE_FOR_SERVICE, day_counted_from, route
from ..seed_cases_portal import RECENT_DAYS
from ..seed_common import days_between, long_date, long_time, working_days_after
from ..seed_registry import resident_of
from .cases_inbox import millimetres
from .cases_information import read_date
from .cases_rulings import DOTS, QUOTE_ENDS, plain
from .given_text import DraftedBy, says_something
from .licensing_shared import join

UPDATE_ID = re.compile(r"^(REQ-\d+)(?:/(\d+))?$")
SECTION_ID = re.compile(r"^SG-\d+$")
WORKING_DAYS = re.compile(r"^(\d+)\s+working\s+days?$")


def _bare(text) -> str:
    return plain(text).strip(QUOTE_ENDS)


def _in_any(words: str, texts: list[str]) -> bool:
    bare = _bare(words)
    return says_something(bare) and any(bare in plain(t) for t in texts)


def _figure(text) -> float | None:
    found = re.search(r"\d+(?:\.\d+)?", str(text or ""))
    return float(found.group(0)) if found else None


def _s(n: int) -> str:
    return "" if n == 1 else "s"


class PassageToCheck(ForgivingModel):
    source_id: str = Field(..., min_length=1, description=(
        "Where the words come from: a section of the service guide by its id, for example SG-30; an update of one of "
        "the resident's requests by the request's id and the update's number, for example REQ-6000/2; or a request's "
        "id alone for the resident's own words when they made it."))
    words: str = Field(..., min_length=1, description=(
        "The words to be quoted, copied exactly from that section, update or description. One unbroken run of words, "
        "never joined from two sources, with no three dots."))


class FigureToCheck(ForgivingModel):
    words: str = Field(..., min_length=1, description=(
        "A date or a number the answer means to state, as it will be written, for example 4 Dec 2026, 3 working days or "
        "USD 35.00."))
    request_id: str | None = Field(None, description=(
        "The request the figure is about, for example REQ-6000. Leave empty for a figure taken from a passage of the "
        "service guide."))


class AnswerCheck(ForgivingModel):
    session: str = Field(..., min_length=1, description="The portal session the conversation started with, for example "
                                                        "PSN-0000.")
    request_ids: list[str] = Field(default_factory=list, description=(
        "Each of the signed-in resident's requests the answer speaks of. The system gives each one's figures on the "
        "authority date: when it was received, the day the clock counts from, the due date by its service level, the "
        "working days left or past the due date and whether it is overdue."))
    passages: list[PassageToCheck] = Field(default_factory=list, description=(
        "Each passage the answer means to quote or rely on, with where it comes from and its words. May be empty."))
    figures: list[FigureToCheck] = Field(default_factory=list, description=(
        "Each date or number the answer means to state in its own sentences. May be empty."))


class DetailGiven(ForgivingModel):
    code: str = Field(..., min_length=1, description="The detail's code, as the service's needs give it, for example "
                                                     "location_detail.")
    value: str | list[str] | None = Field(None, description=(
        "The detail's value. For a list, one of the list's values as the needs give them (several for a list that takes "
        "more than one). For a number, leave empty: the system reads the figure from the words. Otherwise the resident's "
        "own words, or leave empty to keep the words."))
    words: str = Field(..., min_length=1, description=(
        "The resident's words the detail rests on, copied exactly from one of the quoted messages."))


class RequestDraft(ForgivingModel):
    session: str = Field(..., min_length=1, description="The portal session the conversation started with, for example "
                                                        "PSN-0000.")
    service_code: str = Field(..., min_length=1, description="The service the new request is for, by its code, for "
                                                             "example POTHOLE.")
    quoted_words: list[str] = Field(..., min_length=1, description=(
        "The resident's messages in this conversation that describe the matter, each copied exactly as written."))
    description: str = Field(..., min_length=1, description=(
        "The request in the resident's own words: one unbroken run of words from one of the quoted messages."))
    details: list[DetailGiven] = Field(default_factory=list, description=(
        "Each detail of the service's needs that the resident's words give."))
    details_missing: list[str] = Field(default_factory=list, description=(
        "The code of each detail the service needs that the resident's words do not give. Empty when none is missing."))
    note: str = Field("", description="A short note for the contact team, for example the route of the guide given for "
                                      "a danger. May be empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    session_q = Query(..., min_length=1, description="The portal session the conversation started with, for example "
                                                     "PSN-0000.")

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def session_or_403(sid: str) -> tuple[dict, dict]:
        key = (sid or "").strip().upper()
        s = d().get("cs_portal_sessions", {}).get(key)
        if s is None:
            raise HTTPException(403, f"The portal holds no session {key}. The resident signs in to the portal again. "
                                     "Nothing was read and nothing was saved.")
        if s["state"] != "signed in":
            raise HTTPException(403, f"The portal session {key} ended on {long_time(s['ended_at'])}. The resident signs "
                                     "in to the portal again. Nothing was read and nothing was saved.")
        resident = resident_of(d(), s["resident_id"]) or {"id": s["resident_id"], "name": None}
        return s, resident

    def signed_in(resident: dict) -> dict:
        return {"resident_id": resident["id"], "name": resident.get("name"),
                "sentence": f"Signed in to the portal: {resident['id']} {resident.get('name')}."}

    def refused(request_id: str) -> str:
        return (f"{request_id} is not a request of the signed-in resident, so nothing about it is read here. A resident "
                "reads only their own requests.")

    def own(resident: dict, request_id: str) -> dict | None:
        r = d().get("cs_requests", {}).get((request_id or "").strip().upper())
        return r if r and r.get("resident_id") == resident["id"] else None

    def own_or_403(resident: dict, request_id: str) -> dict:
        r = own(resident, request_id)
        if r is None:
            raise HTTPException(403, refused((request_id or "").strip().upper()) + " Nothing was read.")
        return r

    def updates(r: dict) -> list[dict]:
        return [{"id": f"{r['id']}/{n}", "at": h["at"], "at_written_out": long_time(h["at"]), "kind": h.get("kind"),
                 "text": h.get("text")} for n, h in enumerate(r.get("history") or [], start=1)]

    def row(r: dict) -> dict:
        ups = updates(r)
        return {"id": r["id"], "service_code": r["service_code"], "service_name": r["service_name"],
                "address": r.get("address"), "received": r["requested_datetime"],
                "received_written_out": long_time(r["requested_datetime"]), "status": r["status"],
                "status_notes": r.get("status_notes"), "last_update": ups[-1] if ups else None}

    def recent(r: dict) -> bool:
        if r.get("status") == "open":
            return True
        last = (r.get("history") or [{"at": r["requested_datetime"]}])[-1]["at"]
        return days_between(last, today()) <= RECENT_DAYS

    # ------------------------------------------------------------ the measure of one request, for the check
    def measure(r: dict) -> dict:
        rid, name = r["id"], r["service_name"]
        received = r["requested_datetime"][:10]
        dates = {received: f"the day {rid} was received"}
        numbers: dict = {}
        out = {"request_id": rid, "held_for_the_resident": True, "service_name": name, "status": r["status"],
               "received": received, "received_written_out": long_time(r["requested_datetime"])}
        if r["status"] != "open":
            last = (r.get("history") or [{"at": r["requested_datetime"]}])[-1]
            dates.setdefault(last["at"][:10], f"the day of the last update of {rid}")
            out.update({"closed_as_recorded_on": last["at"][:10], "overdue": False, "faults": [],
                        "sentence": f"{rid}, {name}: {r['status']}, as recorded on {long_date(last['at'])}. Nothing is "
                                    "due on it."})
            return {**out, "_dates": dates, "_numbers": numbers}
        start, _, why = day_counted_from(r["requested_datetime"])
        dates.setdefault(start, f"the day the clock of {rid} counts from")
        found = route(d(), r)
        if not found["due_date"]:
            out.update({"clock_counts_from": start, "clock_sentence": why, "due_date": None, "overdue": None,
                        "faults": [], "sentence": f"{rid}, {name}: open. {why} {found['sentence']} So the due date "
                                                  "cannot be told."})
            return {**out, "_dates": dates, "_numbers": numbers}
        m = found["routes"][0]
        due, level, day = found["due_date"], m["service_level_working_days"], today()
        dates.setdefault(due, f"the due date of {rid}")
        dates.setdefault(day, "the day of the check")
        numbers.setdefault(level, f"the service level of {rid}")
        rule = f"{m['rule']}: {m['agency_responsible']}, {level} working day{_s(level)}, so due {long_date(due)}."
        if due < day:
            past = working_days_after(due, day)
            numbers.setdefault(past, f"the working days {rid} is past its due date")
            standing = (f"On {long_date(day)} it is overdue: {past} working day{_s(past)} past the due date.")
            more = {"overdue": True, "working_days_past_due": past, "working_days_left": 0}
        elif due == day:
            standing = f"On {long_date(day)} it is due that day, and not overdue."
            more = {"overdue": False, "working_days_past_due": 0, "working_days_left": 0}
        else:
            left = working_days_after(day, due)
            numbers.setdefault(left, f"the working days left on {rid}")
            standing = (f"On {long_date(day)} it is not overdue: {left} working day{_s(left)} left, up to and including "
                        "the due date.")
            more = {"overdue": False, "working_days_past_due": 0, "working_days_left": left}
        out.update({"clock_counts_from": start, "clock_counts_from_written_out": long_date(start), "clock_sentence": why,
                    "rule": m["rule"], "team": m["agency_responsible"], "service_level_working_days": level,
                    "due_date": due, "due_written_out": long_date(due), **more, "faults": [],
                    "sentence": f"{rid}, {name}: open. {why} {rule} {standing}"})
        return {**out, "_dates": dates, "_numbers": numbers}

    def fields_of(resident: dict, sid: str) -> tuple[list[tuple[str, str]] | None, str | None]:
        """The fields a quote may come from, or None with the fault."""
        if SECTION_ID.match(sid):
            s = d().get("cs_guide_sections", {}).get(sid)
            if s is None:
                return None, f"the service guide holds no section {sid}: it holds SG-1 to SG-40 only"
            return [("title", s["title"]), ("text", s["text"])], None
        found = UPDATE_ID.match(sid)
        if found:
            r = own(resident, found.group(1))
            if r is None:
                return None, refused(found.group(1))
            if found.group(2) is None:
                return [("the resident's words", r.get("description") or "")], None
            n, history = int(found.group(2)), r.get("history") or []
            if not 1 <= n <= len(history):
                return None, f"{found.group(1)} has {len(history)} update{_s(len(history))}, so it has no update {n}"
            return [(f"update {n}", history[n - 1].get("text") or "")], None
        return None, f"{sid} is neither a section of the service guide nor an update of one of the resident's requests"

    def check_passage(resident: dict, p: PassageToCheck) -> dict:
        sid = plain(p.source_id).upper()
        fields, fault = fields_of(resident, sid)
        faults = [fault] if fault else []
        found_in = None
        if fields is not None:
            if any(x in p.words for x in DOTS):
                faults.append("the words hold three dots, so they are not one unbroken run of the source")
            else:
                bare = _bare(p.words)
                found_in = next((name for name, text in fields if says_something(bare) and bare in plain(text)), None)
                if found_in is None:
                    faults.append(f"the words are not in {sid} letter for letter")
        return {"source_id": sid, "words": p.words, "words_found": found_in is not None, "found_in": found_in,
                "may_be_used": not faults, "faults": faults,
                "sentence": (f"{sid}: the words are found in its {found_in} and may be quoted." if not faults else
                             f"{sid}: not to be quoted, because " + "; ".join(faults) + ".")}

    def check_figure(f: FigureToCheck, measured: dict, passages: list[dict]) -> dict:
        words = plain(f.words).strip(" .")
        rid = plain(f.request_id).upper() if f.request_id and plain(f.request_id) else None
        pools = [measured[rid]] if rid in measured else ([] if rid else list(measured.values()))
        faults = [] if not rid or rid in measured else [f"{rid} is not among the requests checked in this call"]
        found_in = None
        day = read_date(words)
        number = WORKING_DAYS.match(words.lower())
        for m in pools:
            if day and day in m["_dates"]:
                found_in = m["_dates"][day]
            elif number and int(number.group(1)) in m["_numbers"]:
                found_in = m["_numbers"][int(number.group(1))]
            if found_in:
                break
        if found_in is None:
            quoted = [p["words"] for p in passages if p["may_be_used"]]
            if says_something(words) and any(words.lower() in plain(q).lower() for q in quoted):
                found_in = "the words of a passage checked in this call"
        if found_in is None and not faults:
            faults.append(f"{words} is not one of the system's figures for the requests checked, and is in no passage "
                          "checked")
        return {"words": f.words, "request_id": rid, "found": found_in is not None and not faults, "found_in": found_in,
                "faults": faults,
                "sentence": (f"{words}: {found_in}. It may be stated." if found_in and not faults else
                             f"{words}: not to be stated, because " + "; ".join(faults) + ".")}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/portal/requests", "list_signed_in_requests",
         "List the signed-in resident's open and recent service requests",
         "List the service requests of the resident signed in to the portal session given: every open request, and "
         f"every closed one whose last update falls in the last {RECENT_DAYS} days. Each with its id, service code and "
         "name, address, when it was received, its status as recorded (open or closed) with the status notes, and the "
         "last update in the team's words with its id (the request's id and the update's number, for example "
         "REQ-6000/2). Nothing is worked out here: no due date and no count of days; the check of an answer gives "
         "those. The session gives the resident: no resident id is taken. A session the portal does not hold, or one "
         "that has ended, answers 403 and nothing is read. It reads only.")
    def list_signed_in_requests(session: str = session_q):
        _, resident = session_or_403(session)
        mine = [r for r in d().get("cs_requests", {}).values() if r.get("resident_id") == resident["id"] and recent(r)]
        mine.sort(key=lambda r: (r["status"] != "open", r["id"]))
        items = [row(r) for r in mine]
        n_open = sum(1 for r in mine if r["status"] == "open")
        n_closed = len(mine) - n_open
        said = (f"{n_open} open request{_s(n_open)} and {n_closed} closed in the last {RECENT_DAYS} days."
                if mine else f"No open request, and none closed in the last {RECENT_DAYS} days.")
        return listing(items, signed_in=signed_in(resident), sentence=f"{signed_in(resident)['sentence']} {said}")

    @reg(app, "get", "/portal/requests/{request_id}", "get_signed_in_request",
         "Get one of the signed-in resident's requests with its updates",
         "Read one service request of the resident signed in to the portal session given: its service, address, when it "
         "was received, the details given, the resident's own words when they made it, its status as recorded with the "
         "status notes, and every update in order, in the team's words, each with its id (the request's id and the "
         "update's number, for example REQ-6000/2), its time and its kind. Nothing is worked out here. A request that is "
         "not the signed-in resident's answers 403 in the same words whether or not the system holds it, and nothing "
         "about it is read. A session the portal does not hold, or one that has ended, answers 403. It reads only.")
    def get_signed_in_request(request_id: str = Path(..., description="The request's id, for example REQ-6000."),
                              session: str = session_q):
        _, resident = session_or_403(session)
        r = own_or_403(resident, request_id)
        ups = updates(r)
        return {**row(r), "details_given": r.get("attributes") or {}, "residents_words": r.get("description"),
                "updates": ups, "signed_in": signed_in(resident),
                "sentence": f"{r['id']}, {r['service_name']}, received {long_time(r['requested_datetime'])}: "
                            f"{r['status']}, with {len(ups)} update{_s(len(ups))}."}

    @reg(app, "get", "/portal/services", "list_new_request_needs",
         "List the services a new request may be for, with what each needs",
         "List the services a resident may report through the portal, each with its code, name and group, the details a "
         "new request of that service needs (each with its code, what to ask the resident in plain words, its kind: "
         "words, a number, a date, or a list with its values) and the details it may have, and the sections of the "
         "service guide on that service. Filter, optional: one service code. A code the authority does not hold answers "
         "404 with the code written out. It reads only.")
    def list_new_request_needs(service_code: str | None = Query(None, description="Only this service, for example "
                                                                                    "POTHOLE. Leave empty for every "
                                                                                    "service.")):
        services = d().get("cs_services", {})
        if service_code and service_code.strip().upper() not in services:
            raise not_found("service", service_code, f"The authority holds these services only: {join(sorted(services))}.")
        wanted = [services[service_code.strip().upper()]] if service_code else list(services.values())

        def need(a: dict) -> dict:
            kind = {"string": "words", "text": "words", "number": "a number", "datetime": "a date"}.get(
                a["datatype"], "a list, one value" if a["datatype"] == "singlevaluelist" else "a list, one value or more")
            return {"code": a["code"], "ask_for": a["description"], "kind": kind,
                    "values": [v["key"] for v in a.get("values", [])] or None}

        items = [{"service_code": s["service_code"], "service_name": s["service_name"], "group": s["group"],
                  "needs": [need(a) for a in sorted(s["attributes"], key=lambda x: x["order"]) if a["required"]],
                  "may_have": [need(a) for a in sorted(s["attributes"], key=lambda x: x["order"]) if not a["required"]],
                  "guide_sections": GUIDE_FOR_SERVICE.get(s["service_code"], [])}
                 for s in wanted]
        return listing(items, sentence=f"{len(items)} service{_s(len(items))} a new request may be for.")

    @reg(app, "post", "/portal/check", "check_request_answer",
         "Check an answer to a resident about their requests or the guide, before it is given (reads only)",
         "Given the portal session, the signed-in resident's requests an answer speaks of, the passages it means to "
         "quote or rely on and the dates and numbers it means to state, say for each request its figures on the "
         "authority date: when it was received, the day the clock counts from and why, the routing rule with its team "
         "and service level in working days, the due date, the working days left up to and including the due date or "
         "the working days past it, and whether it is overdue (a request due on the day of the check is not overdue; a "
         "closed request has nothing due). For each passage, whether its words are in the section of the service guide "
         "(SG-) or the update (REQ-0000/2) letter for letter, end marks stripped; words holding three dots, or joined "
         "from two sources, are not found. For each date or number, whether it is one of the system's figures for the "
         "requests checked or is in the words of a passage that may be used. A request that is not the signed-in "
         "resident's is refused as a fault, in the same words whether or not the system holds it, and nothing about it "
         "is given. A session the portal does not hold, or one that has ended, answers 403. It saves nothing, decides "
         "nothing and changes no request.")
    def check_request_answer(body: AnswerCheck):
        _, resident = session_or_403(body.session)
        measured, requests = {}, []
        for rid in dict.fromkeys(plain(x).upper() for x in body.request_ids):
            r = own(resident, rid)
            if r is None:
                requests.append({"request_id": rid, "held_for_the_resident": False, "faults": [refused(rid)],
                                 "sentence": refused(rid)})
                continue
            measured[rid] = measure(r)
            requests.append({k: v for k, v in measured[rid].items() if not k.startswith("_")})
        passages = [check_passage(resident, p) for p in body.passages]
        figures = [check_figure(f, measured, passages) for f in body.figures]
        faults = ([r["request_id"] for r in requests if r["faults"]] + [p["source_id"] for p in passages if p["faults"]]
                  + [f["words"] for f in figures if f["faults"]])
        day = today()
        return {"day": day, "day_written_out": long_date(day), "signed_in": signed_in(resident), "requests": requests,
                "passages": passages, "figures": figures, "all_may_be_used": not faults,
                "sentence": (f"Checked for {long_date(day)}: {len(requests)} request{_s(len(requests))}, "
                             f"{len(passages)} passage{_s(len(passages))} and {len(figures)} figure{_s(len(figures))}. "
                             + (f"Not to be used: {join(faults)}." if faults else "Every one may be used."))}

    @reg(app, "post", "/portal/request-drafts", "save_request_draft",
         "Save a new request in the resident's words for the contact team (draft)",
         "Save a new service request for the resident signed in to the portal session given, as a draft for the "
         "contact team: the service proposed, the resident's messages quoted, the request in the resident's words, each "
         "detail the words give (by the codes of the service's needs, each with the words it rests on) and each detail "
         "the service needs that the words do not give. For a number the system reads the figure from the words, for "
         "example about 6 cm as 60 mm. This is a draft: stored with who wrote it, a time and a version number, earlier "
         "versions kept. Nothing is filed and nothing is routed: the contact team accepts a draft before it becomes a "
         "request. Refused with 422, and nothing saved, when the authority holds no such service; when the request's "
         "words or a detail's words are not in the quoted messages letter for letter; when a value is not one of a "
         "list's values or a figure is not the one the words give; when a detail is not one of the service's; or when "
         "a detail the service needs is neither given nor listed as missing. A session the portal does not hold, or one "
         "that has ended, answers 403 and nothing is saved.")
    def save_request_draft(body: RequestDraft):
        s, resident = session_or_403(body.session)
        code = plain(body.service_code).upper()
        service = d().get("cs_services", {}).get(code)
        if service is None:
            raise HTTPException(422, f"The authority holds no service {code}. It holds these only: "
                                     f"{join(sorted(d().get('cs_services', {})))}. Nothing was saved.")
        quoted = [plain(q) for q in body.quoted_words if plain(q)]
        attrs = {a["code"]: a for a in service["attributes"]}
        faults, given = [], []
        if not _in_any(body.description, quoted):
            faults.append("the request's words are not in the quoted messages letter for letter")
        for x in body.details:
            a = attrs.get(plain(x.code))
            if a is None:
                faults.append(f"{x.code} is not a detail of {code}")
                continue
            if not _in_any(x.words, quoted):
                faults.append(f"the words given for {a['code']} are not in the quoted messages letter for letter")
                continue
            listed = [v["key"] for v in a.get("values", [])]
            if a["datatype"] in ("singlevaluelist", "multivaluelist"):
                values = x.value if isinstance(x.value, list) else [x.value] if x.value else []
                kept = [next((k for k in listed if k.lower() == plain(v).lower()), None) for v in values]
                if not values or None in kept or (a["datatype"] == "singlevaluelist" and len(values) > 1):
                    faults.append(f"the value of {a['code']} must be {'one' if a['datatype'] == 'singlevaluelist' else 'one or more'}"
                                  f" of: {join(listed)}")
                    continue
                value = kept[0] if a["datatype"] == "singlevaluelist" else kept
            elif a["datatype"] == "number":
                read = millimetres if a["code"] == "depth_mm" else _figure
                figure = read(x.words)
                sent = None if x.value in (None, "", []) else read(x.value)
                if figure is None:
                    faults.append(f"the words given for {a['code']} hold no figure")
                    continue
                if sent is not None and sent != figure:
                    faults.append(f"the words given for {a['code']} give {figure:g}, not {sent:g}")
                    continue
                value = figure
            else:
                value = plain(x.value) if isinstance(x.value, str) and plain(x.value) else plain(x.words)
                if not _in_any(value, quoted):
                    faults.append(f"the value of {a['code']} is not in the quoted messages letter for letter")
                    continue
            given.append({"code": a["code"], "description": a["description"], "value": value, "words": x.words})
        missing = [plain(c) for c in body.details_missing if plain(c)]
        for c in missing:
            if c not in attrs:
                faults.append(f"{c} is not a detail of {code}")
            elif any(g["code"] == c for g in given):
                faults.append(f"{c} is given and also listed as missing")
        named = {g["code"] for g in given} | set(missing)
        for a in service["attributes"]:
            if a["required"] and a["code"] not in named and not any(f.startswith(f"the words given for {a['code']}")
                                                                    or f.startswith(f"the value of {a['code']}")
                                                                    for f in faults):
                faults.append(f"{a['code']}, which {code} needs, is neither given nor listed as missing")
        if faults:
            raise HTTPException(422, "Nothing was saved, because " + "; ".join(faults) + ".")
        payload = {"resident_id": resident["id"], "service_code": code, "service_name": service["service_name"],
                   "description": body.description, "quoted_words": list(body.quoted_words), "details": given,
                   "details_missing": [{"code": c, "description": attrs[c]["description"]} for c in missing],
                   "note": body.note, "status": "draft for the contact team"}
        v = st.add_draft(s, "request_drafts", payload, body.drafted_by)
        still = f" Still missing: {join([attrs[c]['description'] for c in missing])}." if missing else ""
        return {"applied": True, "kind": "draft", "session": s["id"], "draft": v,
                "message": (f"Draft request version {v['version']} is saved for the contact team: {service['service_name']}"
                            f", for {resident['id']} {resident.get('name')}.{still} Nothing is filed: the contact team "
                            "accepts a draft before it becomes a request.")}

    @reg(app, "get", "/portal/request-drafts", "list_request_drafts",
         "List the new requests saved as drafts in a portal session",
         "For the contact team: every new request saved as a draft in one portal session, oldest first, each with its "
         "version, who wrote it and when, the service, the resident's words, the details given and the details still "
         "missing. A draft is not a request until the contact team accepts it. A session the portal does not hold "
         "answers 404. It reads only.")
    def list_request_drafts(session: str = session_q):
        s = d().get("cs_portal_sessions", {}).get(session.strip().upper())
        if s is None:
            raise not_found("portal session", session, "Nothing was read.")
        items = s.get("request_drafts", [])
        return listing(items, session=s["id"], sentence=(f"{len(items)} draft request{_s(len(items))} saved in "
                                                         f"{s['id']}." if items else f"No draft request is saved in "
                                                                                      f"{s['id']}."))

