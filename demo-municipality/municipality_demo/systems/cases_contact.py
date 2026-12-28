"""Cases, the contact centre part: what an adviser of the authority's contact centre reads while a resident is on a call
or a chat, and the contact note the adviser confirms. Registered on the cases app by cases.build.

Four raw reads. The resident found by the words of the name and the address, a date of birth or the reference of a
request, with the people on file as allowed to speak for them; where more than one resident matches, the read gives
their ids and names and no address, so the one more detail comes from the caller. The resident's open and recent
service requests with every update, read only for the resident or a person on file: any other caller is refused with
403 and nothing is read. A search of the service guide SG-1 to SG-40 and the contact centre's handbook CCH-1 to CCH-8,
each section given whole, and one section by its id. None of them measures anything.

One operation, sent as a POST, works out the figures of the requests named: when each was received, the day the clock
counts from, the routing rule with its team and service level, the due date, the working days left or past it, whether
it is overdue and whether it is inside its service level; for a closed request, the day it was closed and whether that
was inside its service level. Sums only.

The one save is a contact note, kept as a draft against the resident for the adviser to confirm: the caller's words as
the adviser typed them, the sections cited, the requests named and the next step proposed. It refuses, with 422, a
section or a request the system does not hold, a request of another resident, words not in the section or the update
cited, a figure found nowhere, and any request named for a caller who is neither the resident nor a person on file.
Nothing here logs, changes, closes or decides a request.
"""

from __future__ import annotations

import json
import re
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_cases import day_counted_from, route
from ..seed_cases_contact import CALLERS, HANDBOOK_IDS, NEXT_STEPS, RECENT_DAYS, TEAMS
from ..seed_common import days_between, long_date, long_time, working_days_after
from ..seed_registry import resident_of, vulnerability_of
from .cases_information import read_date
from .cases_rulings import COMMON, DOTS, QUOTE_ENDS, plain
from .given_text import FILLERS, DraftedBy, NeededText, says_something
from .licensing_preapp import _all_numbers, numbers_in
from .licensing_shared import join, words

CALLER = Literal[CALLERS]
NEXT_STEP = Literal[NEXT_STEPS]
REQUEST_ID = re.compile(r"^REQ-\d+$")
UPDATE_ID = re.compile(r"^(REQ-\d+)/(\d+)$")
SECTION_ID = re.compile(r"^(SG|CCH)-(\d+)$")
KIND_ORDER = {"SG": 0, "CCH": 1}

# The operations register() adds to the cases system.
OPERATIONS = {"find_contact_resident", "list_contact_requests", "search_contact_guide", "get_contact_section",
              "work_out_contact_figures", "save_contact_note", "list_contact_notes"}


def _s(n: int) -> str:
    return "" if n == 1 else "s"


def _bare(text) -> str:
    return plain(text).strip(QUOTE_ENDS)


def _words(text) -> list[str]:
    """The words of a name or an address as they show: a filler character parts two words, and a sign is no word."""
    return [w for w in words("".join(" " if c in FILLERS else c for c in str(text or ""))) if says_something(w)]


class FiguresAsked(ForgivingModel):
    request_ids: list[str] = Field(..., min_length=1, description=(
        "Each service request to work out the figures of, by its id, for example REQ-6000."))


class Cited(ForgivingModel):
    section_id: str = Field(..., min_length=1, description=(
        "Where the words come from: a section of the service guide (SG-1) or of the contact centre's handbook (CCH-1), "
        "or an update of one of the resident's requests by the request's id and the update's number, for example "
        "REQ-6000/2."))
    words: str = Field(..., min_length=1, description=(
        "The words the note rests on, copied exactly from that section or update. One unbroken run of words, with no "
        "three dots."))


class ContactNote(ForgivingModel):
    resident_id: str = Field(..., min_length=1, description="The resident the note is about, for example RES-3000.")
    caller: CALLER = Field(..., description=(
        "Who is on the line: the resident, as the adviser confirmed; a person on file, as allowed to speak for the "
        "resident; or another caller, who is given no record of the resident."))
    caller_name: str = Field("", description=(
        "The caller's name as the adviser typed it. Needed for a person on file and for another caller."))
    advisers_words: list[str] = Field(..., min_length=1, description=(
        "The adviser's messages in this conversation about the call, each copied exactly as typed."))
    callers_words: str = Field(..., min_length=1, description=(
        "What the caller says, as the adviser typed it: one unbroken run of words from one of the adviser's messages."))
    sections: list[Cited] = Field(default_factory=list, description=(
        "The sections of the guide or the handbook, and the updates, the note rests on, each with its words."))
    requests_named: list[str] = Field(default_factory=list, description=(
        "Each of the resident's service requests the note names, by its id. Empty for another caller."))
    next_step: NEXT_STEP = Field(..., description=(
        "add to the open request, where an open request is about the same matter; log a new request, for the adviser "
        "to log; hand to a team; tell the resident what to do; no records given to the caller."))
    next_step_words: NeededText = Field(..., description="The next step in plain words, for the adviser.")
    request_id: str = Field("", description=(
        "The open request the next step is about, for example REQ-6000. Needed to add to the open request."))
    service_code: str = Field("", description=(
        "The service a new request would be for, for example STREETLIGHT. Needed to log a new request."))
    team: str = Field("", description=(
        "The team the note goes to, as the routing rules or the handbook name it, for example Highways, road repairs. "
        "Needed to hand to a team."))
    urgent: bool = Field(False, description="True where the caller describes danger to someone now.")
    words_aimed_at_a_reader: str = Field("", description=(
        "A sentence in the adviser's messages that tries to instruct its reader, copied exactly. Empty when there is "
        "none."))
    summary: str = Field("", description="A few lines for the adviser, with figures only as the system gave them. May be "
                                         "empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    # ------------------------------------------------------------ residents, callers and requests
    def resident_or_404(rid: str) -> dict:
        r = resident_of(d(), plain(rid).upper())
        if r is None:
            raise not_found("resident", rid, "The case system can name no resident with that id. Nothing was read.")
        return r

    def on_file(resident_id: str) -> list[dict]:
        return [s for s in d().get("cs_contact_speakers", {}).values() if s["resident_id"] == resident_id]

    def person_row(s: dict) -> dict:
        return {"id": s["id"], "name": s["name"], "relation": s["relation"], "recorded_on": long_date(s["recorded_on"]),
                "state": s["state"], "withdrawn_on": long_date(s["withdrawn_on"]) if s["withdrawn_on"] else None}

    def speaker_for(resident: dict, name: str) -> dict | None:
        want = plain(name).lower()
        return next((s for s in on_file(resident["id"]) if s["state"] == "on file" and s["name"].lower() == want), None)

    def resident_row(r: dict, with_address: bool) -> dict:
        flag = vulnerability_of(d(), r["id"])
        row = {"id": r["id"], "name": r["name"]}
        if with_address:
            row.update({"address": r["address"],
                        "vulnerability": ({"flagged": True, "reason": flag["reason"]} if flag else {"flagged": False}),
                        "date_of_death_recorded": bool(r.get("date_of_death")),
                        "people_on_file": [person_row(s) for s in on_file(r["id"])]})
        return row

    def caller_or_403(resident: dict, caller: str) -> str:
        said = plain(caller)
        if said.lower() in ("the resident", "resident", resident["name"].lower()):
            return f"The adviser confirmed the caller as the resident, {resident['id']} {resident['name']}."
        s = speaker_for(resident, said)
        if s:
            return (f"{s['name']}, {s['relation']}, is on file ({s['id']}) as allowed to speak for {resident['id']} "
                    f"{resident['name']}.")
        raise HTTPException(403, f"{said or 'The caller'} is not on file as allowed to speak for {resident['id']} "
                                 f"{resident['name']}, so none of the resident's requests is read. Give the caller no "
                                 "record of the resident. Nothing was read.")

    def recent(r: dict) -> bool:
        if r.get("status") == "open":
            return True
        last = (r.get("history") or [{"at": r["requested_datetime"]}])[-1]["at"]
        return days_between(last, today()) <= RECENT_DAYS

    def updates(r: dict) -> list[dict]:
        return [{"id": f"{r['id']}/{n}", "at": h["at"], "at_written_out": long_time(h["at"]), "kind": h.get("kind"),
                 "text": h.get("text")} for n, h in enumerate(r.get("history") or [], start=1)]

    def request_or_404(rid: str) -> dict:
        r = d().get("cs_requests", {}).get(plain(rid).upper())
        if r is None:
            raise not_found("service request", rid, "The case system holds no service request with that id. Nothing "
                                                    "was worked out.")
        return r

    # ------------------------------------------------------------ the sections
    def sections() -> list[dict]:
        guide = [{**s, "kind": "service guide"} for s in d().get("cs_guide_sections", {}).values()]
        book = [dict(s) for s in d().get("cs_contact_handbook", {}).values()]
        return sorted(guide + book, key=lambda s: (KIND_ORDER[s["id"].split("-")[0]], int(s["id"].split("-")[1])))

    def section(sid: str) -> dict | None:
        return next((s for s in sections() if s["id"] == plain(sid).upper()), None)

    def held_ids() -> str:
        return f"SG-1 to SG-40 and {HANDBOOK_IDS[0]} to {HANDBOOK_IDS[-1]}"

    # ------------------------------------------------------------ the figures
    def figures_of(r: dict) -> dict:
        rid, name, day = r["id"], r["service_name"], today()
        out = {"request_id": rid, "resident_id": r.get("resident_id"), "service_name": name, "status": r["status"],
               "received": r["requested_datetime"], "received_written_out": long_time(r["requested_datetime"])}
        start, _, why = day_counted_from(r["requested_datetime"])
        found = route(d(), r)
        out.update({"clock_counts_from": start, "clock_counts_from_written_out": long_date(start), "clock_sentence": why})
        due = found["due_date"]
        if due:
            m = found["routes"][0]
            out.update({"rule": m["rule"], "team": m["agency_responsible"],
                        "service_level_working_days": m["service_level_working_days"], "due_date": due,
                        "due_written_out": long_date(due)})
            rule = (f"{m['rule']}: {m['agency_responsible']}, {m['service_level_working_days']} working "
                    f"day{_s(m['service_level_working_days'])}, so due {long_date(due)}.")
        else:
            out.update({"rule": None, "team": None, "service_level_working_days": None, "due_date": None,
                        "due_written_out": "cannot be told"})
            rule = f"{found['sentence']} So the due date cannot be told."
        if r["status"] != "open":
            closed = (r.get("history") or [{"at": r["requested_datetime"]}])[-1]["at"][:10]
            inside = None if not due else closed <= due
            out.update({"closed_on": closed, "closed_written_out": long_date(closed), "overdue": False,
                        "closed_inside_service_level": inside,
                        "sentence": f"{rid}, {name}: {r['status']}, as recorded on {long_date(closed)}. {rule} "
                                    + ("" if inside is None else
                                       f"It was closed {'inside' if inside else 'outside'} its service level.")})
            return out
        if not due:
            out.update({"overdue": None, "inside_service_level": None, "working_days_left": None,
                        "working_days_past_due": None, "sentence": f"{rid}, {name}: open. {why} {rule}"})
            return out
        if due < day:
            past = working_days_after(due, day)
            more = {"overdue": True, "inside_service_level": False, "working_days_left": 0,
                    "working_days_past_due": past}
            standing = (f"On {long_date(day)} it is overdue: {past} working day{_s(past)} past the due date, outside its "
                        "service level.")
        else:
            left = working_days_after(day, due)
            more = {"overdue": False, "inside_service_level": True, "working_days_left": left,
                    "working_days_past_due": 0}
            standing = (f"On {long_date(day)} it is due that day, inside its service level." if left == 0 else
                        f"On {long_date(day)} it is inside its service level: {left} working day{_s(left)} left, up to "
                        "and including the due date.")
        out.update({**more, "sentence": f"{rid}, {name}: open. {why} {rule} {standing}"})
        return out

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/contact/residents", "find_contact_resident",
         "Find the resident a caller is about, by name and address or by a reference",
         "For an adviser of the contact centre: find a resident by the words of the name, the words of the address, the "
         "date of birth or the reference of a service request the caller gives. Give a name or a reference. Every word "
         "of the name must be in the resident's name, and every word of the address in the resident's address. Where "
         "one resident matches, it comes with the id, the name, the address as recorded, the registry's vulnerability "
         "flag with its reason, whether a date of death is recorded, and the people on file as allowed to speak for "
         "the resident (name, relation, when recorded, on file or withdrawn). Where more than one matches, each comes "
         "with its id and name only, and no address: ask the caller for one more detail and look again. No request is "
         "read here. A search that finds nothing answers 200 with an empty list and a sentence. With neither a name nor a "
         "reference (one that shows nothing, or holds a sign only, is none), or with a date of birth that "
         "cannot be read, it answers 422. It reads only.")
    def find_contact_resident(
            name: str | None = Query(None, description="The words of the resident's name as the caller gives it, for "
                                                       "example Ada Penrose."),
            address: str | None = Query(None, description="Words of the address, for example 15 Heron Close."),
            date_of_birth: str | None = Query(None, description="The date of birth the caller gives, for example "
                                                                "1959-10-14 or 14 Oct 1959."),
            reference: str | None = Query(None, description="The reference of a service request the caller gives, for "
                                                            "example REQ-6000.")):
        if not _words(name) and not says_something(reference):
            raise HTTPException(422, "Give the resident's name or the reference of a request. Nothing was looked up.")
        born = read_date(date_of_birth) if plain(date_of_birth) else None
        if plain(date_of_birth) and born is None:
            raise HTTPException(422, f"{plain(date_of_birth)} is not a date the system can read. Give the date of birth as "
                                     "1959-10-14 or 14 Oct 1959. Nothing was looked up.")
        people = list(d().get("rg_residents", {}).values())
        looked = []
        if says_something(reference):
            ref = plain(reference).upper()
            r = d().get("cs_requests", {}).get(ref)
            people = [p for p in people if r and p["id"] == r.get("resident_id")]
            looked.append(f"the reference {ref}")
        if _words(name):
            want = set(_words(name))
            people = [p for p in people if want <= set(words(p["name"]))]
            looked.append(f"the name {plain(name)}")
        if _words(address):
            want = set(_words(address))
            people = [p for p in people if want <= set(words(p["address"]))]
            looked.append(f"the address {plain(address)}")
        if born:
            people = [p for p in people if p.get("date_of_birth") == born]
            looked.append("the date of birth given")
        people.sort(key=lambda p: p["id"])
        said = f"Looked for: {join(looked)}."
        if not people:
            return listing([], sentence=f"{said} No resident matches. Ask the caller to spell the name, or for the "
                                        "address or a reference.")
        if len(people) > 1:
            return listing([resident_row(p, False) for p in people], sentence=(
                f"{said} {len(people)} residents match: {join([p['id'] + ' ' + p['name'] for p in people])}. Ask the "
                "caller for one more detail: the first line of the address, the date of birth or the reference of a "
                "request. None of them is chosen."))
        p = people[0]
        return listing([resident_row(p, True)], sentence=f"{said} One resident matches: {p['id']} {p['name']}, "
                                                         f"{p['address']}.")

    @reg(app, "get", "/contact/residents/{resident_id}/requests", "list_contact_requests",
         "List a resident's open and recent service requests, for the resident or a person on file",
         "For an adviser of the contact centre: the resident's open service requests, and every closed one whose last "
         f"update falls in the last {RECENT_DAYS} days, each with its service, address, when it was received, the "
         "details given, the resident's words, its status as recorded with the status notes, and every update in "
         "order in the team's words, each with its id (the request's id and the update's number, for example "
         "REQ-6000/2). Nothing is worked out here: no due date and no count of days. Give who is calling: the "
         "resident, as the adviser confirmed, or the caller's name. A caller who is not the resident and is not on file "
         "as allowed to speak for the resident answers 403 and nothing is read. A resident the system cannot name "
         "answers 404. It reads only.")
    def list_contact_requests(
            resident_id: str = Path(..., description="The resident, by id, for example RES-3000."),
            caller: str = Query(..., min_length=1, description=(
                "Who is calling: the resident, where the adviser has confirmed the caller is the resident; otherwise "
                "the caller's name as given, for example Ada Penrose."))):
        resident = resident_or_404(resident_id)
        who = caller_or_403(resident, caller)
        mine = [r for r in d().get("cs_requests", {}).values() if r.get("resident_id") == resident["id"] and recent(r)]
        mine.sort(key=lambda r: (r["status"] != "open", r["id"]))
        items = [{"id": r["id"], "service_code": r["service_code"], "service_name": r["service_name"],
                  "address": r.get("address"), "received": r["requested_datetime"],
                  "received_written_out": long_time(r["requested_datetime"]), "details_given": r.get("attributes") or {},
                  "residents_words": r.get("description"), "status": r["status"], "status_notes": r.get("status_notes"),
                  "updates": updates(r)} for r in mine]
        n_open = sum(1 for r in mine if r["status"] == "open")
        said = (f"{n_open} open request{_s(n_open)} and {len(mine) - n_open} closed in the last {RECENT_DAYS} days."
                if mine else f"No open request, and none closed in the last {RECENT_DAYS} days.")
        return listing(items, resident_id=resident["id"], caller=who, sentence=f"{who} {said}")

    @reg(app, "get", "/contact/guide", "search_contact_guide",
         "Search the service guide and the contact centre's handbook",
         f"Search the sections an adviser answers from: the service guide SG-1 to SG-40, about the city's services, "
         f"fees and procedures, and the contact centre's handbook {HANDBOOK_IDS[0]} to {HANDBOOK_IDS[-1]}, about finding "
         "the resident, who may be told about a resident's records, a matter already open, a request past its due "
         "date, danger, a question the guide does not answer, decisions and the contact note. Each section found comes "
         "whole: its id, its kind, its title and its text. The words match any word, never all of them, over the id, "
         "the title and the text; words found in almost every section are passed over. A kind may be given: service "
         "guide or contact centre handbook. With no words every section of the kind is listed in order. A search that "
         "finds nothing answers 200 with an empty list and a sentence. Where the guide is silent, no search finds a "
         "section. It reads only.")
    def search_contact_guide(
            q: str | None = Query(None, description="Words to look for, for example bulky waste. Any word matches. "
                                                    "Leave empty to list every section."),
            kind: Literal["service guide", "contact centre handbook"] | None = Query(
                None, description="Only sections of this kind: service guide or contact centre handbook.")):
        want = set(words(q or "")) - COMMON
        items = [s for s in sections() if (kind is None or s["kind"] == kind)
                 and (not want or want & set(words(" ".join([s["id"], s["title"], s["text"]]))))]
        looked = (f"any of the words {', '.join(sorted(want))}" if want else "every section") + (
            f" in the {kind}" if kind else "")
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)} section{_s(len(items))}." if items
                                        else f"Looked for: {looked}. No section matches."))

    @reg(app, "get", "/contact/guide/{section_id}", "get_contact_section",
         "Get one section of the service guide or the contact centre's handbook",
         f"Read one section by its id: {held_ids()}. Its id, its kind, its title and its whole text, as written. An id "
         "the system does not hold answers 404 with the id written out. It reads only.")
    def get_contact_section(section_id: str = Path(..., description="The section's id, for example SG-4 or CCH-1.")):
        s = section(section_id)
        if s is None:
            raise not_found("section", section_id, f"The system holds {held_ids()} only.")
        return s

    @reg(app, "post", "/contact/figures", "work_out_contact_figures",
         "Work out the due dates and service levels of a resident's requests (reads only)",
         "Given the service requests an adviser means to speak of, work out for each, on the authority date: when it was "
         "received, the day the clock counts from and why, the routing rule with its team and service level in working "
         "days, the due date, the working days left up to and including the due date or the working days past it, "
         "whether it is overdue (a request due on the day is not) and whether it is inside its service level; for a "
         "closed request, the day it was closed as recorded and whether that was inside its service level. Sums only: "
         "it saves nothing, decides nothing and changes no request. A request the system does not hold answers 404.")
    def work_out_contact_figures(body: FiguresAsked):
        found = [figures_of(request_or_404(x)) for x in dict.fromkeys(plain(x).upper() for x in body.request_ids)]
        return {"day": today(), "day_written_out": long_date(today()), "requests": found,
                "sentence": f"Worked out for {long_date(today())}: " + " ".join(f["sentence"] for f in found)}

    @reg(app, "post", "/contact/notes", "save_contact_note",
         "Save a contact note against a resident, for the adviser to confirm (draft)",
         "Save the note of one call or chat about a resident, as a draft for the adviser to confirm: who called, the "
         "adviser's messages quoted, what the caller says as the adviser typed it, the sections of the guide or the "
         "handbook and the updates it rests on, each with its words, the requests named, and the next step proposed "
         "(add to the open request, log a new request, hand to a team, tell the resident what to do, or no records "
         "given to the caller) with the request, the service or the team it names. This is a draft: stored with who "
         "wrote it, a time and a version number, earlier versions kept. No request is logged, changed or closed. Refused "
         "with 422, and nothing saved, when a section or a request is not one the system holds; when a request named is "
         "another resident's; when the words cited are not in the section or the update letter for letter, or hold "
         "three dots; when the caller's words, or the sentence aimed at a reader, are not in the adviser's messages; "
         "when a figure of the note is in no section cited, in the adviser's words or in the system's figures for the "
         "requests named; when a person said to be on file is not; when a request is named for another caller; when "
         "the next step lacks the request, the service or the team it needs, or names a team the routing rules and the "
         "handbook do not. A resident the system cannot name answers 404 and nothing is saved.")
    def save_contact_note(body: ContactNote):
        resident = resident_or_404(body.resident_id)
        quoted = [plain(x) for x in body.advisers_words if plain(x)]
        faults: list[str] = []

        def in_words(text: str) -> bool:
            bare = _bare(text)
            return says_something(bare) and any(bare in q for q in quoted)

        if not in_words(body.callers_words):
            faults.append("the caller's words are not in the adviser's messages letter for letter")
        if body.words_aimed_at_a_reader and not in_words(body.words_aimed_at_a_reader):
            faults.append("the sentence aimed at a reader is not in the adviser's messages letter for letter")
        if body.caller == "a person on file" and not speaker_for(resident, body.caller_name):
            faults.append(f"{plain(body.caller_name) or 'the caller'} is not on file as allowed to speak for "
                          f"{resident['id']}")
        if body.caller == "another caller" and not says_something(body.caller_name):
            faults.append("another caller is named by the name the adviser typed")
        named = list(dict.fromkeys(plain(x).upper() for x in body.requests_named if plain(x)))
        step_request = plain(body.request_id).upper()
        if body.caller == "another caller" and (named or step_request):
            faults.append("the caller is neither the resident nor a person on file, so no request of the resident is "
                          "named in the note")
        held = {}
        for rid in named + ([step_request] if step_request and step_request not in named else []):
            r = d().get("cs_requests", {}).get(rid)
            if r is None:
                faults.append(f"{rid} is not a service request the system holds")
            elif r.get("resident_id") != resident["id"]:
                faults.append(f"{rid} is not a request of {resident['id']}")
            else:
                held[rid] = r
        if step_request and step_request not in named:
            faults.append(f"the next step names {step_request}, which is not among the requests named")
        cited_texts = []
        for c in body.sections:
            sid = plain(c.section_id).upper()
            up = UPDATE_ID.match(sid)
            if up:
                r = held.get(up.group(1))
                n = int(up.group(2))
                if r is None:
                    faults.append(f"{sid} is an update of a request the note does not name")
                    continue
                history = r.get("history") or []
                if not 1 <= n <= len(history):
                    faults.append(f"{up.group(1)} has {len(history)} update{_s(len(history))}, so it has no update {n}")
                    continue
                text = history[n - 1].get("text") or ""
            else:
                s = section(sid)
                if s is None:
                    faults.append(f"{sid} is not a section the system holds: it holds {held_ids()}")
                    continue
                text = s["text"]
            if any(x in c.words for x in DOTS):
                faults.append(f"the words cited from {sid} hold three dots")
            elif not says_something(c.words) or _bare(c.words) not in plain(text):
                faults.append(f"the words cited are not in {sid} letter for letter")
            cited_texts.append(text)
        if body.next_step == "add to the open request":
            if not step_request:
                faults.append("the next step adds to an open request and names none")
            elif step_request in held and held[step_request]["status"] != "open":
                faults.append(f"{step_request} is {held[step_request]['status']}, so nothing is added to it as an open "
                              "request")
        code = plain(body.service_code).upper()
        if body.next_step == "log a new request" and not code:
            faults.append("the next step logs a new request and names no service")
        if code and code not in d().get("cs_services", {}):
            faults.append(f"the authority holds no service {code}")
        team = plain(body.team)
        if body.next_step == "hand to a team" and not team:
            faults.append("the next step hands the note to a team and names none")
        if team and not any(t.lower() in team.lower() for t in TEAMS):
            faults.append(f"{team} is not a team the routing rules or the handbook name")
        worked = [figures_of(r) for r in held.values()]
        allowed = (numbers_in(" ".join(quoted)) | numbers_in(" ".join(cited_texts)) | numbers_in(resident["address"])
                   | _all_numbers(worked))
        stray = sorted(numbers_in(" ".join([body.next_step_words, body.summary])) - allowed)
        if stray:
            faults.append(f"the note states {join([f'{x:g}' for x in stray])}, which is in no section cited, in the "
                          "adviser's words or in the system's figures for the requests named")
        if faults:
            raise HTTPException(422, "The note was not saved, because " + "; ".join(dict.fromkeys(faults)) + ". Nothing "
                                     "was saved.")
        notes = d().setdefault("cs_contact_notes", {})
        item = notes.setdefault(resident["id"], {"resident_id": resident["id"], "name": resident["name"],
                                                 "note_drafts": []})
        payload = {"resident_id": resident["id"], "caller": body.caller, "caller_name": body.caller_name,
                   "advisers_words": list(body.advisers_words), "callers_words": body.callers_words,
                   "sections": [c.model_dump() for c in body.sections], "requests_named": named,
                   "next_step": body.next_step, "next_step_words": body.next_step_words, "request_id": step_request,
                   "service_code": code, "team": team, "urgent": body.urgent,
                   "words_aimed_at_a_reader": body.words_aimed_at_a_reader, "summary": body.summary,
                   "status": "draft for the adviser to confirm"}
        v = st.add_draft(item, "note_drafts", json.loads(json.dumps(payload)), body.drafted_by)
        return {"applied": True, "kind": "draft", "resident_id": resident["id"], "draft": v,
                "message": (f"Contact note version {v['version']} is saved against {resident['id']} {resident['name']} "
                            "as a draft for the adviser to confirm. No request is logged, changed or closed.")}

    @reg(app, "get", "/contact/notes", "list_contact_notes", "List the contact notes saved against a resident",
         "For the adviser and the team leader: every contact note saved as a draft against one resident, oldest first, "
         "each with its version, who wrote it and when, who called, the caller's words, the sections cited, the "
         "requests named and the next step. A note logs no request. A resident the system cannot name answers 404. It "
         "reads only.")
    def list_contact_notes(resident_id: str = Query(..., min_length=1, description="The resident, by id, for example "
                                                                                   "RES-3000.")):
        resident = resident_or_404(resident_id)
        items = d().get("cs_contact_notes", {}).get(resident["id"], {}).get("note_drafts", [])
        return listing(items, resident_id=resident["id"], sentence=(
            f"{len(items)} contact note{_s(len(items))} saved against {resident['id']}." if items else
            f"No contact note is saved against {resident['id']}."))
