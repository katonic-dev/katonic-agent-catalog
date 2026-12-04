"""Engineering, the part of Ground Damage Event Review: one read of a month's ground damage events, each checked for the
steps that follow damage, and the drafts of the review.

Every event needs an inspection by a certifying engineer and a safety report filed by the third day after it; exactly the
third day is in time. A structural one also needs a repair reference. An aircraft released to service before it was
inspected is released before inspection, which comes first. An event lacking any other step has steps missing, each
named. An event whose damage class is not recorded cannot be told. Any other event is in order. The rows come in event
order.

Nothing here releases an aircraft, decides a repair or changes a record. Every save is a draft.
"""

from __future__ import annotations

import re
from datetime import date

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import clock, days_between, long_date, long_month, long_time, month_back
from ..seed_eng_damage import REPORT_WITHIN_DAYS
from ..seed_operations import name_of
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"damage_review_drafts": "ground_damage_reviews"}
MARKS = ("in order", "steps missing", "released before inspection", "cannot tell")
PROPOSALS = ("for the safety manager, releases before inspection to look into",
             "for the safety manager, events to classify",
             "for the safety manager, steps to complete",
             "for the safety manager, every event in order")
LAST = "last"


def month_or_404(d: dict, today: date, month: str) -> dict:
    asked = (month or "").strip().lower()
    period = month_back(today, 1) if asked == LAST else asked
    held = next((x for x in d.get("en_damage_months", []) if x["id"] == period), None)
    if held is None:
        named = long_month(period) if re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", period) else period
        raise not_found("month", period, f"The engineering system holds no ground damage events for {named}. Nothing "
                                         "else was looked up and nothing was saved.")
    return held


def measure(d: dict, x: dict) -> dict:
    item = f"{x['id']} {x['aircraft_id']}"
    head = (f"{x['aircraft_id']} at {name_of(d, x['station_id'])}, {long_time(x['occurred'])}: {x['cause']}. "
            f"{x['damage']}")
    facts = dict(damage_class=x["damage_class"], inspected=x["inspected"], released_to_service=x["released_to_service"],
                 report_days_after=None, missing=[], released_before_inspection=False)
    if x["safety_report_filed_on"]:
        facts["report_days_after"] = days_between(x["occurred"][:10], x["safety_report_filed_on"])
    if not x["damage_class"]:
        return row(item, "cannot tell", f"{head} The damage class is not recorded, so which steps the event needs cannot "
                                        "be told.", x["id"], **facts)
    said = f"{head} Damage {x['damage_class']}."
    if x["inspected"]:
        said += f" Inspected at {clock(x['inspected'])}."
    if x["released_to_service"]:
        said += f" Released to service at {clock(x['released_to_service'])}."
    missing = []
    if not x["inspected"]:
        missing.append("an inspection by a certifying engineer")
    if x["damage_class"] == "structural":
        if x["repair_reference"]:
            said += f" Repair {x['repair_reference']}."
        else:
            missing.append("a repair reference for the structural damage")
    late = facts["report_days_after"]
    if late is None:
        missing.append("a safety report")
    else:
        said += f" Safety report filed on {long_date(x['safety_report_filed_on'])}, day {late} after the event"
        if late > REPORT_WITHIN_DAYS:
            said += "."
            missing.append(f"a safety report by day {REPORT_WITHIN_DAYS} (it was filed on day {late})")
        else:
            said += ", exactly the last day, which is in time." if late == REPORT_WITHIN_DAYS else ", in time."
    facts["missing"] = missing
    early = bool(x["inspected"] and x["released_to_service"] and x["released_to_service"] < x["inspected"])
    facts["released_before_inspection"] = early
    tail = f" Missing: {'; '.join(missing)}." if missing else ""
    if early:
        return row(item, "released before inspection", f"{said} Released before it was inspected.{tail}", x["id"],
                   **facts)
    if missing:
        return row(item, "steps missing", f"{said}{tail}", x["id"], **facts)
    return row(item, "in order", f"{said} Every step the event needs is recorded.", x["id"], **facts)


def whole(d: dict, rec: dict, today: str) -> dict:
    events = sorted((x for x in d.get("en_ground_damage", {}).values() if x["month"] == rec["id"]),
                    key=lambda x: x["occurred"])
    rows = [measure(d, x) for x in events]
    return {**as_received(rec, OWN), "month": rec["id"], "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": f"Ground damage events of {long_month(rec['id'])}: {plural(len(rows), 'event')}.",
        "detail": (f"Every event needs an inspection by a certifying engineer before release and a safety report by day "
                   f"{REPORT_WITHIN_DAYS} after it; a structural one also needs a repair reference."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system releases no aircraft, decides no repair and changes no record: the safety manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/ground-damage-events", "list_ground_damage_events", "List the ground damage events",
         "List the ground damage events: id, month, when, aircraft, station, cause, damage, damage class, when inspected, "
         "when released to service, repair reference and the day the safety report was filed, each empty where not "
         "recorded. It reads only.")
    def list_ground_damage_events():
        items = list(d().get("en_ground_damage", {}).values())
        return listing(items, sentence=f"Found {plural(len(items), 'ground damage event')}.")

    @reg(app, "get", "/damage-months/{month}/ground-damage-review", "get_ground_damage_review",
         "Get a month's ground damage events checked for the steps that follow damage",
         "Read one month's ground damage events for the review, in one call. The month is YYYY-MM, or last for the month "
         "before the company's month; the read names the month it read. Under added_by_the_system: a headline, the steps "
         "each event needs (an inspection by a certifying engineer before release, a safety report by day 3, and a "
         "repair reference for structural damage), and rows: one for each event, in event order, each with a standing "
         "(in order, steps missing, released before inspection, cannot tell), a sentence with what happened and each "
         "step missing, the event as its source, and the facts. Released before inspection comes first. An event whose "
         "damage class is not recorded cannot be told. standing_by_item gives the standing of each. The read decides "
         "nothing. A month the system holds no events for answers 404 with the month written out.")
    def get_ground_damage_review(month: str = Path(..., description="The month as YYYY-MM, for example 2026-09, or last.")):
        return whole(d(), month_or_404(d(), st.settings.airline_today, month), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/damage-months/{month}/ground-damage-reviews",
                    find=lambda i: month_or_404(d(), st.settings.airline_today, i),
                    field="damage_review_drafts", noun="ground damage review",
                    list_op="list_ground_damage_reviews", save_op="save_ground_damage_review",
                    id_name="month", id_param="month", id_desc="The month as YYYY-MM, for example 2026-09, or last.",
                    marks=MARKS, proposals=PROPOSALS,
                    row_desc="The event, by id and aircraft, for example: GDM-4101 ACF-301.",
                    who="the safety manager",
                    unchanged="The ground damage events stay as they were, and no aircraft is released or held.")
