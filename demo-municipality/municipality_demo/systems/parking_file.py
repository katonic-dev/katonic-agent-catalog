"""Parking, appeals as written: the raw reads a reader of an appeal needs, the operation that works out its figures, and
the check the save of a recommendation makes on every quote and id. Registered by parking.

The raw reads: an appeal as the motorist sent it, the statement and the text of each attachment; the officer's notes as
written at the time; the photographs' record with the time stamps and captions the officer's device recorded; the
signage record of a street, each sign and line with its wording and the dates it was installed, changed or reported
damaged, and the traffic orders in force there; the permits and blue badges by plate and zone; the pay-by-phone sessions
by street, day and plate, with the plate as it was typed; the appeal policy, ground by ground; and the texts of a list of
records in one call. None of them says whether a ground is made out.

Given the grounds a reader found and the records it cites, one operation works out the figures: the minutes between each
time the records hold (a session's end, the start of the officer's observation, a photograph's stamp, the notice) against
the grace period, whether a permit, badge or session covers the plate, the place and the time, a plate typed one
character apart from the notice's, whether a sign was recorded damaged or changed by the day of the notice, the days from
the notice to the appeal against the time limit, and the amount due at each stage. Sums, dates and look-ups only.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, model_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date, long_time, usd
from ..seed_parking import APPEAL_DAYS, CONTRAVENTIONS, RESTRICTIONS
from ..seed_parking_file import GRACE_MINUTES, REDUCED_DAYS
from .given_text import DraftedBy, NeededText, says_something
from .licensing_shared import clean_proposal, flat, join

QUOTE_ENDS = " .,;:!?\"'"
TEXT_ID = re.compile(r"\b(?:PAP|PCN|OFN|PHR|SGN|TRO|PMT|PYS)-\d{4}\b|\b(?:GR|AP)-\d\b")


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").split())


def plate_key(plate) -> str:
    return "".join(str(plate or "").upper().split())


def one_apart(a: str, b: str) -> bool:
    """Two plates that differ by one character: one changed, added or left out. Spaces and case are not characters."""
    a, b = plate_key(a), plate_key(b)
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def _clock(iso: str) -> str:
    return iso[11:16]


def _minutes(first: str, second: str) -> int:
    return int((datetime.fromisoformat(second) - datetime.fromisoformat(first)).total_seconds() // 60)


# ------------------------------------------------------------------ the records as text
def text_of(data: dict, ident: str) -> dict | None:
    """The words of one record by its id: an appeal (its parts), a notice, the officer's notes, the photographs (each a
    part), a sign or line, a traffic order, a permit or blue badge, a pay-by-phone session, or a section of the policy."""
    ident = ident.strip().upper()
    f = data.get("pk_file", {})
    if ident.startswith("PAP-"):
        a = data.get("pk_appeals", {}).get(ident)
        if a is None:
            return None
        return {"id": ident, "kind_of_record": "appeal as written", "notice_id": a["notice_id"],
                "appellant": a["appellant"], "received_on": a["received_on"],
                "received_written_out": long_date(a["received_on"]), "channel": a["channel"], "status": a["status"],
                "parts": f.get("appeals", {}).get(ident, {}).get("parts") or [
                    {"part": "statement", "kind": "the statement", "text": a["statement"]}]}
    if ident.startswith("PCN-"):
        n = data.get("pk_notices", {}).get(ident)
        if n is None:
            return None
        return {"id": ident, "kind_of_record": "penalty charge notice", "title": f"Penalty charge notice {ident}",
                "paragraphs": [f"Vehicle: {n['vehicle']}", f"Street: {n['street']}",
                               f"Contravention: {n['contravention_code']}, {n['contravention']}",
                               f"Issued: {long_time(n['issued_at'])}", f"Amount charged: {usd(n['amount_charged_usd'])}"]}
    if ident.startswith("OFN-"):
        x = f.get("notes", {}).get(ident)
        if x is None:
            return None
        return {"id": ident, "kind_of_record": "officer's notes", "notice_id": x["notice_id"], "officer": x["officer"],
                "written_on": long_date(x["written_on"]), "title": f"Officer's notes {ident}, on {x['notice_id']}",
                "paragraphs": list(x["paragraphs"])}
    if ident.startswith("PHR-"):
        x = f.get("photos", {}).get(ident)
        if x is None:
            return None
        return {"id": ident, "kind_of_record": "photographs' record", "notice_id": x["notice_id"], "device": x["device"],
                "parts": [{"part": "photo %d" % k, "text": f"{long_date(p['taken_at'])} {_clock(p['taken_at'])}. "
                                                          f"{p['caption']}"}
                          for k, p in enumerate(x["photos"], start=1)]}
    if ident.startswith("SGN-"):
        x = f.get("signs", {}).get(ident)
        if x is None:
            return None
        events = [f"{e['what'].capitalize()} on {long_date(e['on'])}. {e['note']}" for e in x["events"]]
        return {"id": ident, "kind_of_record": x["kind_of_record"], "street": x["street"],
                "title": f"{x['kind_of_record'].capitalize()} {ident}, {x['street']}",
                "paragraphs": [f"Wording: {x['wording']}", f"Installed: {long_date(x['installed_on'])}"] + events}
    if ident.startswith("TRO-"):
        x = f.get("orders", {}).get(ident)
        if x is None:
            return None
        return {"id": ident, "kind_of_record": "traffic order", "street": x["street"],
                "title": f"Traffic order {ident}, {x['street']}",
                "paragraphs": [x["words"], f"In force from {long_date(x['in_force_from'])}."]}
    if ident.startswith("PMT-"):
        p = data.get("pk_permits", {}).get(ident)
        if p is None:
            return None
        lines = [f"Vehicle: {p['vehicle']}"] + ([f"Zone: {p['zone']}"] if p.get("zone") else []) + (
            [f"Badge number: {p['badge_number']}"] if p.get("badge_number") else []) + [
            f"Valid from: {long_date(p['valid_from'])}", f"Valid to: {long_date(p['valid_to'])}"]
        return {"id": ident, "kind_of_record": p["kind"], "title": f"{p['kind'].capitalize()} {ident}", "paragraphs": lines}
    if ident.startswith("PYS-"):
        s = f.get("sessions", {}).get(ident)
        if s is None:
            return None
        return {"id": ident, "kind_of_record": "pay-by-phone session", "title": f"Pay-by-phone session {ident}",
                "paragraphs": [f"Plate as typed: {s['plate_as_typed']}", f"Street: {s['street']}, location {s['location']}",
                               f"Day: {long_date(s['started_at'])}", f"Started: {_clock(s['started_at'])}",
                               f"Ended: {_clock(s['ended_at'])}", f"Paid: {usd(s['paid_usd'])}"]}
    s = f.get("policy", {}).get(ident)
    if s is None:
        return None
    return {"id": ident, "kind_of_record": "policy section", "title": s["title"], "paragraphs": list(s["paragraphs"])}


def text_parts(item: dict) -> list[str]:
    if item.get("parts"):
        return [_plain(p["text"]) for p in item["parts"]]
    return [_plain(x) for x in [item.get("title")] + list(item.get("paragraphs") or []) if x]


def quote_is_in(item: dict, quote: str) -> bool:
    bare = _plain(quote).strip(QUOTE_ENDS)
    return says_something(bare) and any(bare in part for part in text_parts(item))


# ------------------------------------------------------------------ the save
MARK = Literal["recorded", "met", "not met", "supported", "not supported", "cannot tell", "to weigh", "none raised"]
PROPOSAL = Literal["for the appeals officer, the appeal is out of time", "for the appeals officer, cancel the notice: a ground is supported",
                   "for the appeals officer, the records cannot settle a ground",
                   "for the appeals officer, no allowed ground is raised",
                   "for the appeals officer, uphold the notice: no ground raised is supported"]


def recommendation_model(st):
    """The body of the save of a recommendation. It holds every id a row cites to the records the system holds, and every
    quote to a record the row cites."""

    class RecommendationRow(ForgivingModel):
        item: NeededText = Field(..., description="What the row is about: the notice, the time rule, a ground by its "
                                                  "id and title, a record read, mitigation, or a question.")
        what_the_records_show: NeededText = Field(..., description="What the appeal says and what the records show, "
                                                                   "in one line.")
        source: str = Field("-", description="The records the row rests on, by id. A hyphen when there is none.")
        mark: MARK = Field(..., description=(
            "recorded for the notice and a record on file; met or not met for the time rule; supported, not supported or "
            "cannot tell for a ground the appeal raises, as the records show it; to weigh for mitigation that is no "
            "ground; none raised when the appeal raises no allowed ground."))
        quote: str = Field("", description=(
            "The words of the appeal or of a record the row rests on, copied exactly from one part or one paragraph. "
            "Empty when the row rests on no words. The record is named in source."))

    class AppealRecommendation(ForgivingModel):
        rows: list[RecommendationRow] = Field(..., min_length=1, description="The rows of the table, in order.")
        proposal: PROPOSAL = Field(..., description=(
            "The first that applies: for the appeals officer, the appeal is out of time; for the appeals officer, cancel "
            "the notice: a ground is supported; for the appeals officer, the records cannot settle a ground; for the "
            "appeals officer, no allowed ground is raised; for the appeals officer, uphold the notice: no ground raised "
            "is supported. Send the words without the word Proposal in front."))
        summary: str = Field("", description="The few lines of summary for the appeals officer. May be left empty.")
        drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

        @model_validator(mode="before")
        @classmethod
        def _proposal_as_written(cls, data):
            if isinstance(data, dict) and "proposal" in data:
                data = {**data, "proposal": clean_proposal(data["proposal"], PROPOSAL.__args__)}
            return data

        @model_validator(mode="after")
        def _quotes_and_ids_held(self):
            faults = []
            for n, row in enumerate(self.rows, start=1):
                cited = list(dict.fromkeys(TEXT_ID.findall(row.source.upper())))
                held = {i: text_of(st.data, i) for i in cited}
                faults += [f"row {n} cites {i}, which the parking system does not hold" for i, t in held.items() if t is None]
                if row.quote.strip() and not any(t and quote_is_in(t, row.quote) for t in held.values()):
                    faults.append(f"the words of row {n} are not in the appeal or a record it cites")
            if faults:
                raise ValueError("The recommendation is not saved: " + "; ".join(faults) + ". Nothing was saved.")
            return self

    return AppealRecommendation


class TextList(ForgivingModel):
    ids: list[str] = Field(..., description=(
        "The records to read, by id: appeals (PAP-), notices (PCN-), officer's notes (OFN-), photographs' records (PHR-), "
        "signs and lines (SGN-), traffic orders (TRO-), permits and blue badges (PMT-), pay-by-phone sessions (PYS-) and "
        "sections of the appeal policy (GR-1 to GR-6, AP-1 to AP-4). May be empty."))


class FiguresQuestion(ForgivingModel):
    grounds: list[str] = Field(default_factory=list, description=(
        "Each ground of the policy the reader found the appeal raises, by id, for example GR-2. AP-2 for a reason the "
        "policy holds no ground for. May be empty."))
    records: list[str] = Field(default_factory=list, description=(
        "Every record the reader cites for the grounds, the plates and the records that disagree, by id, for example "
        "PYS-4291, SGN-4289 or OFN-4259. May be empty."))


# The operations register() adds to the parking system.
OPERATIONS = {"get_appeal_as_written", "get_officer_notes", "get_notice_photographs", "get_street_signage",
              "search_parking_permits", "search_pay_by_phone_sessions", "get_appeal_policy_text", "read_appeal_texts",
              "work_out_appeal_figures"}


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    appeal_p = Path(..., description="The appeal's id, for example PAP-4201.")
    notice_p = Path(..., description="The notice's id, for example PCN-4251.")

    def d() -> dict:
        return st.data

    def appeal_or_404(appeal_id: str) -> dict:
        a = d().get("pk_appeals", {}).get(appeal_id.strip().upper())
        if a is None:
            raise not_found("parking appeal", appeal_id, "The parking system holds no parking appeal with that id. Nothing "
                                                         "else was looked up and nothing was saved.")
        return a

    def notice_or_404(notice_id: str) -> dict:
        n = d().get("pk_notices", {}).get(notice_id.strip().upper())
        if n is None:
            raise not_found("penalty charge notice", notice_id, "The parking system holds no notice with that id.")
        return n

    @reg(app, "get", "/appeals/{appeal_id}/as-written", "get_appeal_as_written",
         "Get one parking appeal as the motorist sent it, with its attachments",
         "Read one appeal as it was received: id, the notice it is against, the appellant, the day received and written "
         "out, the channel, its status, and its parts in order, each with its words: the statement as the motorist wrote "
         "it, then attachment 1, attachment 2 and so on, the caption or the text of each thing attached (a photograph, a "
         "receipt, a copy of a badge or a permit). Nothing is worked out or read into it: no ground is named. A quote is "
         "taken from one part. An id the system does not hold answers 404 with the id written out.")
    def get_appeal_as_written(appeal_id: str = appeal_p):
        a = appeal_or_404(appeal_id)
        out = text_of(d(), a["id"])
        return {**out, "sentence": f"{a['id']}, against {a['notice_id']}, received {long_date(a['received_on'])} by "
                                   f"{a['channel']}: {len(out['parts'])} part{'' if len(out['parts']) == 1 else 's'}."}

    @reg(app, "get", "/notices/{notice_id}/officer-notes", "get_officer_notes",
         "Get the enforcement officer's notes on a notice, as written at the time",
         "Read the notes the enforcement officer wrote when the notice was issued (OFN-): who wrote them, the day, and each "
         "paragraph as written, with the times the officer gave. Raw records: no time is counted. A notice the system "
         "does not hold answers 404 with the id written out. It reads only.")
    def get_officer_notes(notice_id: str = notice_p):
        n = notice_or_404(notice_id)
        return text_of(d(), "OFN-" + n["id"][4:])

    @reg(app, "get", "/notices/{notice_id}/photographs", "get_notice_photographs",
         "Get the photographs' record of a notice: time stamps and captions",
         "Read the record of the photographs the officer's device took for a notice (PHR-): each photograph as a part, "
         "photo 1, photo 2 and so on, with the day and time stamp the device recorded and its caption. Raw records: no "
         "time is counted and no stamp is held to the notes. A notice the system does not hold answers 404. It reads only.")
    def get_notice_photographs(notice_id: str = notice_p):
        n = notice_or_404(notice_id)
        return text_of(d(), "PHR-" + n["id"][4:])

    @reg(app, "get", "/signage", "get_street_signage", "Get the signage record and the traffic orders of a street",
         "Read the signage record of one street: every sign and line (SGN-) with its wording, the day it was installed and "
         "each day it was surveyed, changed, reported damaged or repaired, with the note made; and the traffic orders "
         "(TRO-) of the street with the restriction in their words and the day each came into force. Raw records: it does "
         "not say whether a sign could be read on a given day. A street with no record answers 200 with empty lists and "
         "a sentence. It reads only.")
    def get_street_signage(street: str = Query(..., description="The street's name as the notice gives it, for example "
                                                                "Quay Street.")):
        f = d().get("pk_file", {})
        want = flat(street)
        signs = [text_of(d(), i) for i, x in f.get("signs", {}).items() if flat(x["street"]) == want]
        orders = [text_of(d(), i) for i, x in f.get("orders", {}).items() if flat(x["street"]) == want]
        return {"street": street, "signs_and_lines": signs, "traffic_orders": orders,
                "sentence": (f"{len(signs)} sign{'' if len(signs) == 1 else 's'} and lines and {len(orders)} traffic "
                             f"order{'' if len(orders) == 1 else 's'} on {street}." if signs or orders else
                             f"The parking system holds no signage record for {street}.")}

    @reg(app, "get", "/permits", "search_parking_permits", "Search the permits and blue badges",
         "Search the resident permits and the blue badges the parking system holds (PMT-): each with its kind, the vehicle "
         "it is held for, its zone where it has one, a badge number where it is a badge, and the days it is valid from and "
         "to, written out. Filters, each optional and used together: plate, matched whole with spaces and case ignored; "
         "zone. A search that finds nothing answers 200 with an empty list and a sentence. Raw records: it does not say "
         "whether a permit covers a notice. It reads only.")
    def search_parking_permits(plate: str | None = Query(None, description="A plate, for example PI 3307 FR."),
                               zone: str | None = Query(None, description="A permit zone, for example F.")):
        items = []
        for p in d().get("pk_permits", {}).values():
            if plate and plate_key(p["vehicle"]) != plate_key(plate):
                continue
            if zone and str(p.get("zone") or "").upper() != zone.strip().upper():
                continue
            items.append(text_of(d(), p["id"]))
        return listing(items, sentence=f"Found {len(items)}." if items else "The parking system holds no permit or badge "
                                                                             "that matches.")

    @reg(app, "get", "/pay-by-phone-sessions", "search_pay_by_phone_sessions", "Search the pay-by-phone sessions",
         "Search the pay-by-phone sessions (PYS-): each with the plate as the motorist typed it, the street and location, "
         "the day, the time it started and the time it ended, and the amount paid. Filters, each optional and used "
         "together: street; day, as YYYY-MM-DD, the day part of the notice's time of issue; plate, matched whole with "
         "spaces and case ignored, so a plate typed with another character is not found by the plate. A search that "
         "finds nothing answers 200 with an empty list and a sentence. Raw records: no time is counted. It reads only.")
    def search_pay_by_phone_sessions(
            street: str | None = Query(None, description="A street, for example Chandler Street."),
            day: str | None = Query(None, description="A day as YYYY-MM-DD, for example 2026-11-22."),
            plate: str | None = Query(None, description="A plate as typed, for example PI 8812 MD.")):
        items = []
        for i, s in d().get("pk_file", {}).get("sessions", {}).items():
            if street and flat(s["street"]) != flat(street):
                continue
            if day and s["started_at"][:10] != day.strip()[:10]:
                continue
            if plate and plate_key(s["plate_as_typed"]) != plate_key(plate):
                continue
            items.append(text_of(d(), i))
        return listing(items, sentence=f"Found {len(items)}." if items else "The parking system holds no pay-by-phone "
                                                                             "session that matches.")

    @reg(app, "get", "/appeal-policy", "get_appeal_policy_text", "Get the appeal policy, section by section",
         "Read the appeal policy as written, section by section: GR-1 to GR-6, the grounds of appeal, each with its words "
         "and the evidence it asks for; AP-1, the time rule; AP-2, mitigation, which is no ground; AP-3, the grace period "
         "after a session or a ticket ends; and AP-4, the amount due at each stage. Each with its id, title and "
         "paragraphs. A quote is taken from a title or one paragraph. It judges no appeal.")
    def get_appeal_policy_text():
        items = [text_of(d(), i) for i in d().get("pk_file", {}).get("policy", {})]
        return listing(items, sentence=f"The appeal policy has {len(items)} sections.")

    @reg(app, "post", "/appeal-texts", "read_appeal_texts",
         "Read the words of a list of appeals and records (reads only)",
         "Read the words of each record of a list in one call, in the order given, as the read of each gives it: appeals "
         "(PAP-), notices (PCN-), officer's notes (OFN-), photographs' records (PHR-), signs and lines (SGN-), traffic "
         "orders (TRO-), permits and blue badges (PMT-), pay-by-phone sessions (PYS-) and sections of the appeal policy "
         "(GR-, AP-). Each id the system does not hold is named under not_held and gives no error. An empty list gives an "
         "empty answer. It reads only and saves nothing.")
    def read_appeal_texts(body: TextList):
        items, missing = [], []
        for ident in dict.fromkeys(str(x).strip().upper() for x in body.ids if str(x).strip()):
            found = text_of(d(), ident)
            if found is None:
                missing.append(ident)
            else:
                items.append(found)
        return listing(items, not_held=missing, sentence=(f"{len(items)} read." + (
            f" The parking system holds no {join(missing)}." if missing else "")))

    @reg(app, "post", "/appeals/{appeal_id}/figures", "work_out_appeal_figures",
         "Work out the figures of a parking appeal from what a reader found (reads only)",
         "Given the grounds a reader found an appeal raises and the records it cites, work out the figures. The notice: "
         "its time and a sentence. The time rule AP-1: the days from the notice to the appeal against the 28 days. GR-1: "
         "the restriction and its hours on the street, the traffic order in force on the day, and whether the time of "
         "issue falls inside the hours. For each permit or blue badge cited: the plate it is held for, the same as the "
         "notice's or one character apart, the zone, and whether it was valid on the day and covers the place and the "
         "time. For each pay-by-phone session cited: the plate as typed, the same or one character apart, the street, "
         "and the minutes from its end to the notice and to the start of the officer's observation against the grace "
         "period of AP-3. For each sign or line cited: whether it was reported damaged or changed by the day of the "
         "notice and not repaired, with the days before the notice; and the last survey of the street before it. For the "
         "officer's notes and the photographs cited: the minutes from each time they give to the notice. GR-4: a police "
         "report of the vehicle as stolen. GR-5: the keeper. GR-6 and AP-4: the amount charged, the amount due and the "
         "amount at each stage with its last day. Last, every id given that the system does not hold. It judges nothing, "
         "marks no ground and saves nothing. An appeal the system does not hold answers 404.")
    def work_out_appeal_figures(body: FiguresQuestion, appeal_id: str = appeal_p):
        return figures(d(), appeal_or_404(appeal_id), body, st.settings.municipality_today.isoformat())


def figures(data: dict, a: dict, body: FiguresQuestion, today: str) -> dict:
    n = data["pk_notices"][a["notice_id"]]
    f = data.get("pk_file", {})
    issued, day, clock = n["issued_at"], n["issued_at"][:10], _clock(n["issued_at"])
    plate, street = n["vehicle"], n["street"]
    kind, (start, end), zone, _ = RESTRICTIONS.get(street, ("no restriction held", ("00:00", "00:00"), None, None))
    not_held: list[str] = []
    for g in dict.fromkeys(str(x).strip().upper() for x in body.grounds if str(x).strip()):
        if g not in f.get("policy", {}):
            not_held.append(g)

    k = days_between(day, a["received_on"])
    base = f"Received {long_date(a['received_on'])}, {k} days after the notice of {long_date(day)}"
    if k <= APPEAL_DAYS:
        exact = ", on the 28th day, which is in time" if k == APPEAL_DAYS else ""
        rule = {"days": k, "limit": APPEAL_DAYS, "in_time": True, "sentence": f"{base}{exact}; within 28 days."}
    else:
        rule = {"days": k, "limit": APPEAL_DAYS, "in_time": False, "sentence": f"{base}; the 28 days are over."}

    order = next((dict(id=i, **o) for i, o in f.get("orders", {}).items()
                  if o["street"] == street and o["in_force_from"] <= day), None)
    inside = start <= clock < end
    restriction = {"street": street, "kind": kind, "from": start, "to": end, "issued_clock": clock,
                   "in_force_at_issue": bool(order) and inside, "order": (order or {}).get("id"),
                   "sentence": (f"The traffic order {order['id']} in force on {long_date(day)} on {street} sets {kind} "
                                f"from {start} to {end}; the notice was issued at {clock}, "
                                f"{'inside' if inside else 'outside'} those hours." if order else
                                f"The parking system holds no traffic order in force on {street} on {long_date(day)}.")}

    notes = f.get("notes", {}).get("OFN-" + n["id"][4:])
    observed = notes["observed_from"] if notes else None
    records = []
    for ident in dict.fromkeys(str(x).strip().upper() for x in body.records if str(x).strip()):
        found = record_figures(data, ident, n, observed, kind)
        if found is None:
            not_held.append(ident)
        else:
            records.append(found)

    surveys = [s for s in data.get("pk_surveys", []) if s["street"] == street and s["surveyed_on"] <= day]
    s = max(surveys, key=lambda x: x["surveyed_on"]) if surveys else None
    survey = ({"surveyed_written_out": long_date(s["surveyed_on"]), "clear": s["clear"],
               "sentence": f"The signs and lines of {street} were surveyed on {long_date(s['surveyed_on'])}: {s['finding']}."}
              if s else {"surveyed_written_out": None, "clear": None,
                         "sentence": f"No survey of the signs and lines of {street} before the notice is held."})

    thefts = [t for t in data.get("pk_theft_reports", []) if plate_key(t["vehicle"]) == plate_key(plate)]
    theft = ({"held": True, "sentence": f"Police report {thefts[0]['reference']} gives {plate} as stolen on "
                                        f"{long_date(thefts[0]['reported_on'])}."} if thefts else
             {"held": False, "sentence": f"The parking system holds no police report of {plate} as stolen, so whether it "
                                         "had been stolen cannot be told from the records."})
    kp = next((x for x in data.get("pk_keepers", []) if plate_key(x["vehicle"]) == plate_key(plate)), None)
    keeper = ({"after_notice": None, "sentence": f"The parking system holds no keeper of {plate}."} if not kp else
              {"after_notice": False, "sentence": f"The keeper record gives the same keeper of {plate} since "
                                                  f"{long_date(kp['keeper_since'])}, before the notice."}
              if kp["keeper_since"] <= day else
              {"after_notice": True, "sentence": f"The keeper record gives a new keeper of {plate} from "
                                                 f"{long_date(kp['keeper_since'])}, after the notice."})

    due = CONTRAVENTIONS[n["contravention_code"]][1]
    charged = n["amount_charged_usd"]
    reduced_to = (date.fromisoformat(day) + timedelta(days=REDUCED_DAYS)).isoformat()
    full_to = (date.fromisoformat(day) + timedelta(days=APPEAL_DAYS)).isoformat()
    kept = a["received_on"] <= reduced_to
    stages = [{"stage": "reduced", "amount_usd": due / 2, "last_day": long_date(reduced_to)},
              {"stage": "full", "amount_usd": due, "last_day": long_date(full_to)},
              {"stage": "with a charge certificate", "amount_usd": due * 1.5, "last_day": None}]
    amounts = {"charged_usd": charged, "due_usd": due, "more_than_due": charged > due, "stages": stages,
               "reduced_kept": kept,
               "sentence": (f"{usd(charged)} charged; the amount due for {n['contravention_code']} is {usd(due)}. "
                            f"Paid by {long_date(reduced_to)}: {usd(due / 2)}; by {long_date(full_to)}: {usd(due)}; "
                            f"with a charge certificate after that: {usd(due * 1.5)}. "
                            + ("The appeal was received within 14 days, so the reduced amount stands until the appeals "
                               "officer decides." if kept else "The appeal was received after 14 days."))}
    return {
        "appeal_id": a["id"], "notice_id": n["id"], "plate": plate, "street": street, "issued_written_out": long_time(issued),
        "day_of_the_review": long_date(today), "grace_minutes": GRACE_MINUTES,
        "notice_sentence": (f"{n['id']}, issued {long_time(issued)} on {street} to {plate}: {n['contravention']}. "
                            f"{usd(charged)} charged."),
        "time_rule": rule, "restriction": restriction, "survey": survey, "theft": theft, "keeper": keeper,
        "amounts": amounts, "records": records, "grounds_given": list(dict.fromkeys(
            str(x).strip().upper() for x in body.grounds if str(x).strip())),
        "ids_not_held": list(dict.fromkeys(not_held)),
    }


def _plate_words(typed: str, plate: str) -> tuple[bool, bool, str]:
    same, near = plate_key(typed) == plate_key(plate), one_apart(typed, plate)
    words = "" if same else (f", typed one character apart from the notice's {plate}" if near else
                             f", another plate than the notice's {plate}")
    return same, near, words


def _after(m: int) -> str:
    return (f"{m} minute{'' if m == 1 else 's'} after" if m > 0 else
            f"{-m} minute{'' if m == -1 else 's'} before" if m < 0 else "at")


def record_figures(data: dict, ident: str, n: dict, observed: str | None, kind: str) -> dict | None:
    """The figures of one record cited, measured against the notice. None when the system does not hold it."""
    f = data.get("pk_file", {})
    issued, day, clock = n["issued_at"], n["issued_at"][:10], _clock(n["issued_at"])
    if ident.startswith("PMT-"):
        p = data.get("pk_permits", {}).get(ident)
        if p is None:
            return None
        same, near, words = _plate_words(p["vehicle"], n["vehicle"])
        valid = p["valid_from"] <= day <= p["valid_to"]
        zone = RESTRICTIONS.get(n["street"], (None, None, None, None))[2]
        if p["kind"] == "blue badge":
            place = kind == "a single yellow line"
        else:
            place = bool(zone) and p.get("zone") == zone
        covers_place_time = valid and place
        what = f"{p['kind'].capitalize()} {ident} for {p['vehicle']}{words}" + (
            f", zone {p['zone']}" if p.get("zone") else "") + (
            f", valid from {long_date(p['valid_from'])} to {long_date(p['valid_to'])}")
        if same and covers_place_time:
            sentence = f"{what}, covers the time of the notice."
        else:
            why = []
            if not valid:
                gap = days_between(p["valid_to"], day) if p["valid_to"] < day else days_between(day, p["valid_from"])
                why.append(f"it ended {gap} days before the notice of {long_date(day)}" if p["valid_to"] < day else
                           f"it started {gap} days after the notice of {long_date(day)}")
            if not place:
                why.append(f"it does not apply to {kind} on {n['street']}")
            if not same:
                why.append(f"it is held for {p['vehicle']}")
            sentence = f"{what}, does not cover the time of the notice: {'; '.join(why)}."
        return {"id": ident, "kind": p["kind"], "plate_as_held": p["vehicle"], "plate_same": same, "one_apart": near,
                "valid_on_the_day": valid, "covers_place_and_time": covers_place_time,
                "covers": same and covers_place_time, "sentence": sentence}
    if ident.startswith("PYS-"):
        s = f.get("sessions", {}).get(ident)
        if s is None:
            return None
        same, near, words = _plate_words(s["plate_as_typed"], n["vehicle"])
        here = flat(s["street"]) == flat(n["street"])
        to_issue = _minutes(s["ended_at"], issued)
        started = s["started_at"] <= issued
        within = started and to_issue <= GRACE_MINUTES
        if not started:
            when = f"The notice was issued at {clock}, before it started."
        elif to_issue <= 0:
            when = f"The notice was issued at {clock}, while it ran."
        else:
            when = (f"The notice was issued at {clock}, {to_issue} minute{'' if to_issue == 1 else 's'} after it ended, "
                    f"{'within' if within else 'past'} the grace period of {GRACE_MINUTES} minutes.")
        to_seen = _minutes(s["ended_at"], observed) if observed and observed[:10] == s["ended_at"][:10] else None
        seen = "" if to_seen is None else (f" The officer's notes give observation from {_clock(observed)}, "
                                           f"{_after(to_seen)} it ended.")
        sentence = (f"Session {ident} for {s['plate_as_typed']}{words}{',' if words else ''} on {s['street']} ran from {_clock(s['started_at'])} "
                    f"to {_clock(s['ended_at'])} on {long_date(s['started_at'])}. {when}{seen}")
        if not here:
            sentence += f" It was paid for {s['street']}, not {n['street']}."
        covers_place_time = here and s["started_at"][:10] == day and within
        return {"id": ident, "kind": "pay-by-phone session", "plate_as_typed": s["plate_as_typed"], "plate_same": same,
                "one_apart": near, "street_same": here, "ended": _clock(s["ended_at"]),
                "minutes_end_to_notice": to_issue, "minutes_end_to_observation": to_seen, "within_grace": within,
                "covers_place_and_time": covers_place_time, "covers": same and covers_place_time, "sentence": sentence}
    if ident.startswith("SGN-"):
        x = f.get("signs", {}).get(ident)
        if x is None:
            return None
        here = flat(x["street"]) == flat(n["street"])
        damaged = [e for e in x["events"] if e["what"] == "reported damaged" and e["on"] <= day]
        repaired = [e for e in x["events"] if e["what"] == "repaired" and damaged and damaged[-1]["on"] <= e["on"] <= day]
        changed = [e for e in x["events"] if e["what"] == "changed" and e["on"] == day]
        down = bool(damaged) and not repaired
        if down:
            k = days_between(damaged[-1]["on"], day)
            sentence = (f"{ident}, the {x['kind_of_record']} on {x['street']}, was reported damaged on "
                        f"{long_date(damaged[-1]['on'])}, {k} days before the notice, with no repair recorded before the "
                        "notice.")
        elif changed:
            k = 0
            sentence = f"{ident}, the {x['kind_of_record']} on {x['street']}, was changed on {long_date(day)}, the day of the notice."
        else:
            k = None
            sentence = (f"{ident}, the {x['kind_of_record']} on {x['street']}: no damage or change is recorded on or before "
                        "the day of the notice.")
        if not here:
            sentence += f" It is on {x['street']}, not {n['street']}."
        return {"id": ident, "kind": x["kind_of_record"], "street_same": here, "damaged_before": down and here,
                "days_damaged_before_notice": k if down else None, "changed_on_the_day": bool(changed) and here,
                "sentence": sentence}
    if ident.startswith("TRO-"):
        o = f.get("orders", {}).get(ident)
        if o is None:
            return None
        in_force = o["in_force_from"] <= day and o["street"] == n["street"]
        return {"id": ident, "kind": "traffic order", "in_force_on_the_day": in_force,
                "sentence": (f"{ident} on {o['street']}, in force from {long_date(o['in_force_from'])}: "
                             + ("in force on the day of the notice." if in_force else "not in force on that street on the "
                                                                                     "day of the notice."))}
    if ident.startswith("OFN-"):
        x = f.get("notes", {}).get(ident)
        if x is None:
            return None
        m = _minutes(x["observed_from"], issued)
        return {"id": ident, "kind": "officer's notes", "observed_from": _clock(x["observed_from"]),
                "minutes_to_notice": m,
                "sentence": f"{ident} gives observation from {_clock(x['observed_from'])}, {_after(-m)} the notice was "
                            f"issued at {clock}."}
    if ident.startswith("PHR-"):
        x = f.get("photos", {}).get(ident)
        if x is None:
            return None
        stamps = [{"photo": k, "stamp": _clock(p["taken_at"]), "minutes_to_notice": _minutes(p["taken_at"], issued)}
                  for k, p in enumerate(x["photos"], start=1)]
        return {"id": ident, "kind": "photographs' record", "stamps": stamps,
                "sentence": f"{ident}: " + "; ".join(f"photo {s['photo']} stamped {s['stamp']}, "
                                                     f"{_after(-s['minutes_to_notice'])} the notice was issued at {clock}"
                                                     for s in stamps) + "."}
    found = text_of(data, ident)
    if found is None:
        return None
    return {"id": ident, "kind": found["kind_of_record"], "sentence": f"{ident}, {found['kind_of_record']}."}
