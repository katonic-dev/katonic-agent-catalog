"""Engineering, the part of Safety Report Triage: one read of a safety report with the triage criteria SRT-1 to SRT-3
measured, and the drafts of the triage.

The triage reads the report's fixed fields only: the event category, the injury and the damage. The narrative is the
reporter's own words; it is given as received and no criterion reads it. An accident (SRT-1) turns on the injury and the
damage; with no injury recorded and no damage that settles it, it cannot be told. A serious incident (SRT-2) turns on the
category. A mandatory occurrence (SRT-3) is an accident, a serious incident or a category the manual lists; it is
reported to the authority by the third day after it happened, and on that day it is due, not late.

A report filed with the authority (en_authority.py) carries its filing, and SRT-3 then says when it was filed. The read
and the drafts here file nothing, open no investigation and ground no aircraft.
"""

from __future__ import annotations

from datetime import date

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import d_ahead, days_between, long_date, long_time
from ..seed_eng_safety import (ACCIDENT_DAMAGE, CRITERIA, FILE_WITHIN_DAYS, MANDATORY, SERIOUS, SERIOUS_INJURY)
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"triage_drafts": "safety_triages"}
MARKS = ("applies", "does not apply", "cannot tell")
PROPOSALS = ("for the safety manager, an accident to notify", "for the safety manager, a serious incident to notify",
             "for the safety manager, a safety report to complete", "for the safety manager, a mandatory report to file",
             "for the safety manager, a voluntary report to review")


def report_or_404(d: dict, report_id: str) -> dict:
    r = d.get("en_safety_reports", {}).get((report_id or "").strip().upper())
    if r is None:
        raise not_found("safety report", report_id.strip().upper(), "The engineering system holds no safety report with "
                                                                    "that id. Nothing else was looked up and nothing was "
                                                                    "saved.")
    return r


def criterion(cid: str) -> str:
    return next(f"{i} {title}" for i, title, _ in CRITERIA if i == cid)


def accident(r: dict) -> dict:
    item = criterion("SRT-1")
    injury, damage = r["injury"], r["aircraft_damage"]
    facts = dict(injury=injury, aircraft_damage=damage)
    if injury in SERIOUS_INJURY or damage in ACCIDENT_DAMAGE:
        what = []
        if injury in SERIOUS_INJURY:
            what.append(f"a {injury} injury")
        if damage in ACCIDENT_DAMAGE:
            what.append(f"{damage} damage to the aircraft")
        return row(item, "applies", f"Recorded: {' and '.join(what)}. That is an accident under SRT-1.", r["id"], **facts)
    if injury is None:
        return row(item, "cannot tell", f"No injury is recorded, and the damage recorded is {damage}, so whether it is an "
                                        "accident cannot be told.", r["id"], **facts)
    return row(item, "does not apply", f"Recorded: injury {injury}, damage to the aircraft {damage}. Neither makes it an "
                                       "accident.", r["id"], **facts)


def serious(r: dict) -> dict:
    item = criterion("SRT-2")
    cat = r["event_category"]
    if cat in SERIOUS:
        return row(item, "applies", f"The event category is {cat}, which the manual lists as a serious incident.", r["id"],
                   event_category=cat)
    return row(item, "does not apply", f"The event category is {cat}, which the manual does not list as a serious "
                                       "incident.", r["id"], event_category=cat)


def mandatory(r: dict, first: dict, second: dict, today: str) -> dict:
    item = criterion("SRT-3")
    cat = r["event_category"]
    why = ("it is an accident" if first["standing"] == "applies" else "it is a serious incident"
           if second["standing"] == "applies" else f"the manual lists {cat} as a mandatory occurrence"
           if cat in MANDATORY else None)
    if why is None:
        if first["standing"] == "cannot tell":
            return row(item, "cannot tell", f"The manual does not list {cat} as a mandatory occurrence, and whether it is "
                                            "an accident cannot be told, so whether it must be reported cannot be told.",
                       r["id"], event_category=cat)
        return row(item, "does not apply", f"It is neither an accident nor a serious incident, and the manual does not list "
                                           f"{cat} as a mandatory occurrence.", r["id"], event_category=cat)
    done = r.get("authority_report")
    if done:
        when = (f"on time, by {long_date(done['last_day'])}" if done["standing"] == "on time"
                else f"late: the last day was {long_date(done['last_day'])}")
        return row(item, "applies", f"It is a mandatory occurrence because {why}. It happened on {long_date(r['occurred'])} "
                                    f"and was filed with the authority on {long_date(done['on'])} as {done['reference']}, "
                                    f"{when}.", r["id"], last_day=done["last_day"], days_left=done["days_to_spare"],
                   filed_as=done["reference"])
    last = d_ahead(date.fromisoformat(r["occurred"][:10]), FILE_WITHIN_DAYS)
    left = days_between(today, last)
    if left > 0:
        when = f"{long_date(last)}: {plural(left, 'day')} left."
    elif left == 0:
        when = f"{long_date(last)}, the day of the review: 0 days left. It is due today and not yet late."
    else:
        when = f"{long_date(last)}, {plural(-left, 'day')} ago. It is late."
    return row(item, "applies", f"It is a mandatory occurrence because {why}. It happened on {long_date(r['occurred'])} and "
                                f"is reported to the authority by {when}", r["id"], last_day=last, days_left=left)


def rows_of(r: dict, today: str) -> list[dict]:
    """The three criteria measured on a report, SRT-1 to SRT-3 in that order."""
    first, second = accident(r), serious(r)
    return [first, second, mandatory(r, first, second, today)]


def whole(d: dict, r: dict, today: str) -> dict:
    rows = rows_of(r, today)
    return {**as_received(r, OWN), "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{r['id']}: {r['event_category']} on {r['flight_number']}, {r['aircraft_id']}, "
                     f"{long_time(r['occurred'])}, reported by the {r['reporter_role']}."),
        "detail": ("Criteria: " + "; ".join(f"{i} {title}" for i, title, _ in CRITERIA)
                   + ". The triage reads the event category, the injury and the damage; the narrative is given as "
                     "received and no criterion reads it."),
        "criteria": [{"id": i, "title": title, "rule": rule} for i, title, rule in CRITERIA],
        "rows": rows,
        "standing_by_item": {x["item"]: x["standing"] for x in rows},
        "standings_sentence": tally(rows),
        "note": "This read files nothing with the authority and opens no investigation: the safety manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/safety-reports", "list_safety_reports", "List the safety reports",
         "List the safety reports: id, when it happened, the aircraft, the flight, the event category, the reporter's "
         "role and, for a report filed with the authority, the reference of the filing (empty otherwise). It reads only.")
    def list_safety_reports():
        keys = ("id", "occurred", "aircraft_id", "flight_number", "event_category", "reporter_role")
        items = [{**{k: x[k] for k in keys}, "authority_report": (x.get("authority_report") or {}).get("reference")}
                 for x in d().get("en_safety_reports", {}).values()]
        return listing(items, sentence=f"The engineering system holds {plural(len(items), 'safety report')}.")

    @reg(app, "get", "/safety-reports/{report_id}/triage", "get_safety_report_triage",
         "Get a safety report with the triage criteria measured",
         "Read one safety report for its triage, in one call. First the report as received, the narrative in the "
         "reporter's own words among it, and, once it is filed with the authority, authority_report (its reference, who "
         "filed it, on which day, the criteria it applies under, the last day to file and its standing, on time or late). "
         "Then, under added_by_the_system: a headline (the report, the category, the "
         "flight, the aircraft, when it happened and who reported it), the criteria SRT-1 to SRT-3, and three rows, one "
         "for each criterion in that order, each with a standing (applies, does not apply, cannot tell), a sentence, the "
         "report as its source and the facts. The criteria read the event category, the injury and the damage only; no "
         "criterion reads the narrative. A mandatory occurrence gives the last day to report it to the authority and the "
         "days left; on that day it is due, not late. One filed with the authority gives the filing in their place, and its "
         "days_left are the days to spare on the day it was filed. standing_by_item gives the standing of each. An "
         "id the system does not hold answers 404 with the id written out.")
    def get_safety_report_triage(report_id: str = Path(..., description="The safety report's id, for example ASR-8101.")):
        return whole(d(), report_or_404(d(), report_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/safety-reports/{report_id}/triages", find=lambda i: report_or_404(d(), i),
                    field="triage_drafts", noun="safety report triage", list_op="list_safety_report_triages",
                    save_op="save_safety_report_triage", id_name="safety report", id_param="report_id",
                    id_desc="The safety report's id, for example ASR-8101.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The criterion, by its id and title, for example: SRT-1 Accident.",
                    who="the safety manager",
                    unchanged="The report stays as it was, nothing is filed with the authority and no investigation is opened.")
