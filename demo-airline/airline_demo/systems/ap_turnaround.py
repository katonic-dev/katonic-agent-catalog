"""Airport, the part of Turnaround Delay Review: one read of a day's departures from Marlow Reach Airport with each
turnaround's milestones measured against the standard times, and the drafts of the review.

A departure is late when off blocks was recorded after the scheduled departure; off blocks exactly at the scheduled time
is on time. For a late departure the read names the first milestone, in the order of the turnaround, recorded after its
standard time, and by how many minutes. On blocks is the inbound aircraft's arrival on the stand. Where a milestone
before the first late one is not recorded, or off blocks is not recorded, the first late milestone cannot be told.
Nothing here charges the handler or changes a record. Every save is a draft.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg
from ..seed_ap_turnaround import MILESTONES, STANDARD
from ..seed_common import clock, long_date, minutes_between, plus_minutes
from ..seed_operations import aircraft_of
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"delay_review_drafts": "turnaround_delay_reviews"}
MARKS = ("on time", "late", "cannot tell")
PROPOSALS = ("for the ground operations manager, late departures to review",
             "for the ground operations manager, turnaround records to complete",
             "for the ground operations manager, every departure on time")
LAST = "last"


def day_or_404(d: dict, today: date, day: str) -> dict:
    asked = (day or "").strip().lower()
    when = (today - timedelta(days=1)).isoformat() if asked == LAST else asked
    rec = d.get("ap_turnaround_days", {}).get(when)
    if rec is None:
        named = long_date(when) if re.fullmatch(r"20\d\d-\d\d-\d\d", when) else when
        raise not_found("day", when, f"The airport system holds no turnaround records for {named}. Nothing else was "
                                     "looked up and nothing was saved.")
    return rec


def _late(n: int) -> str:
    return plural(n, "minute") + " late"


def measure(d: dict, x: dict) -> dict:
    kind = aircraft_of(d, x["aircraft_id"])["kind"]
    sched = x["scheduled_departure"]
    item = f"{x['id']} {x['flight_number']}"
    off = x["milestones"].get("off blocks")
    head = f"{x['flight_number']}, {x['aircraft_id']}, scheduled off blocks at {clock(sched)}"
    if off is None:
        return row(item, "cannot tell", f"{head}; off blocks is not recorded, so whether the departure was late cannot "
                                        "be told.", x["id"], off_blocks_late=None, first_late=None)
    by = minutes_between(sched, off)
    first, missing = None, None
    for name, before in zip(MILESTONES, STANDARD[kind]):
        when = x["milestones"].get(name)
        if when is None:
            missing = missing or name
            continue
        n = minutes_between(plus_minutes(sched, -before), when)
        if n > 0:
            first = (name, when, plus_minutes(sched, -before), n)
            break
    if by <= 0:
        said = f"{head}; off blocks at {clock(off)}, " + ("exactly the scheduled time, which is on time." if by == 0
                                                          else f"{plural(-by, 'minute')} early, on time.")
        if first:
            said += (f" {first[0].capitalize()} was recorded at {clock(first[1])} against its standard time of "
                     f"{clock(first[2])}, {_late(first[3])}, and the time was made up before off blocks.")
        return row(item, "on time", said, x["id"], off_blocks_late=by, first_late=None)
    said = f"{head}; off blocks at {clock(off)}, {_late(by)}."
    if missing and (first is None or MILESTONES.index(missing) < MILESTONES.index(first[0])):
        return row(item, "cannot tell", said + f" {missing.capitalize()} is not recorded, so the first milestone that ran "
                                               "late cannot be told.", x["id"], off_blocks_late=by, first_late=None)
    name, when, standard, n = first
    inbound = " (the inbound aircraft's arrival on the stand)" if name == "on blocks" else ""
    return row(item, "late", said + f" The first milestone that ran late: {name}{inbound} at {clock(when)} against its "
                                    f"standard time of {clock(standard)}, {_late(n)}.", x["id"],
               off_blocks_late=by, first_late=name)


def whole(d: dict, rec: dict, today: str) -> dict:
    found = [d["ap_turnarounds"][i] for i in rec["turnarounds"]]
    rows = [measure(d, x) for x in sorted(found, key=lambda x: (x["scheduled_departure"], x["id"]))]
    standards = "; ".join(f"{kind}: " + ", ".join(f"{m} {n}" for m, n in zip(MILESTONES[:-1], mins[:-1]))
                          for kind, mins in STANDARD.items())
    return {**as_received(rec, OWN), "day": rec["id"], "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"Departures from Marlow Reach Airport on {long_date(rec['id'])}, as {rec['handler']} recorded "
                     f"them: {plural(len(rows), 'turnaround')}."),
        "detail": (f"Standard times, in minutes before the scheduled departure: {standards}; off blocks at the scheduled "
                   "departure. A milestone or off blocks exactly on its standard time is on time."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system charges no handler and changes no record: the ground operations manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/turnarounds", "list_turnarounds", "List the turnarounds of the departures from the home base",
         "List the turnarounds the ground handler recorded for departures from Marlow Reach Airport: id, day, flight "
         "number, aircraft, scheduled departure and the seven milestones (on blocks, doors open, cleaning done, fuelling "
         "done, catering done, boarding done, off blocks), each a time or empty when not recorded. A filter by day "
         "(YYYY-MM-DD) is optional. It reads only.")
    def list_turnarounds(day: str | None = Query(None, description="Only the turnarounds of this day, as YYYY-MM-DD, for example 2026-11-27.")):
        items = [x for x in d().get("ap_turnarounds", {}).values() if not day or x["day"] == day.strip()]
        return listing(items, sentence=f"Found {plural(len(items), 'turnaround')}.")

    @reg(app, "get", "/turnaround-days/{day}/delay-review", "get_turnaround_delay_review",
         "Get a day's departures with each turnaround measured against the standard times",
         "Read one day's departures from Marlow Reach Airport for the turnaround delay review, in one call. The day is "
         "YYYY-MM-DD, or last for the day before the company date; the read names the day it read. Under "
         "added_by_the_system: a headline, the standard times, and rows: one for each departure in order of its "
         "scheduled time, each with a standing (on time, late, cannot tell), a sentence with off blocks against the "
         "scheduled departure and, for a late departure, the first milestone recorded after its standard time and by how "
         "many minutes, the turnaround as its source, and the facts. Off blocks exactly at the scheduled time is on time. "
         "A milestone not recorded before the first late one leaves the first late milestone untold. standing_by_item "
         "gives the standing of each. A day the system holds no records for answers 404 with the day written out.")
    def get_turnaround_delay_review(day: str = Path(..., description="The day as YYYY-MM-DD, for example 2026-11-28, or last.")):
        return whole(d(), day_or_404(d(), st.settings.airline_today, day), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/turnaround-days/{day}/delay-reviews",
                    find=lambda i: day_or_404(d(), st.settings.airline_today, i),
                    field="delay_review_drafts", noun="turnaround delay review", list_op="list_turnaround_delay_reviews",
                    save_op="save_turnaround_delay_review", id_name="day", id_param="day",
                    id_desc="The day as YYYY-MM-DD, for example 2026-11-28, or last.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The departure, by its turnaround id and flight number, for example: TNA-6101 Wrenmoor 101.",
                    who="the ground operations manager",
                    unchanged="The turnaround records stay as they were and no handler is charged.")
