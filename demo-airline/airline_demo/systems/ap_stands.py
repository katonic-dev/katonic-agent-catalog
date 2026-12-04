"""Airport, the part of Stand Allocation Plan Check: one read of a day's stand plan at Marlow Reach Airport, each
allocation checked against the stand's size, any closure and the buffer to the turns either side, and the drafts of the
check.

An allocation does not fit when the aircraft's wingspan is larger than the stand takes or the stand is closed that day.
It is too close when another turn on the same stand ends or begins less than 15 minutes from it, an overlap included;
exactly 15 minutes is enough. Any other allocation fits. An allocation with no aircraft or no stand cannot be told. Where
an allocation does not fit and is too close as well, does not fit comes first. The rows come in on-blocks order.

Nothing here moves an allocation or changes a record. Every save is a draft.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_ap_stands import BUFFER_MINUTES, WINGSPAN
from ..seed_common import clock, long_date, minutes_between
from ..seed_operations import aircraft_of
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"stand_check_drafts": "stand_plan_checks"}
MARKS = ("fits", "does not fit", "too close", "cannot tell")
PROPOSALS = ("for the stand planner, allocations to move",
             "for the stand planner, allocations to complete",
             "for the stand planner, turns to space out",
             "for the stand planner, every allocation fits")
NEXT = "next"


def day_or_404(d: dict, today: date, day: str) -> dict:
    asked = (day or "").strip().lower()
    when = (today + timedelta(days=1)).isoformat() if asked == NEXT else asked
    held = next((x for x in d.get("ap_stand_plan_days", []) if x["id"] == when), None)
    if held is None:
        named = long_date(when) if re.fullmatch(r"20\d\d-\d\d-\d\d", when) else when
        raise not_found("day", when, f"The airport system holds no stand plan for {named}. Nothing else was looked up "
                                     "and nothing was saved.")
    return held


def _gap(x: dict, y: dict) -> int:
    """Minutes between two turns on one stand: from the first one's off blocks to the second one's on blocks; below
    zero they overlap."""
    first, second = sorted((x, y), key=lambda z: z["on_blocks"])
    return minutes_between(first["off_blocks"], second["on_blocks"])


def measure(d: dict, x: dict, same_day: list[dict]) -> dict:
    item = f"{x['id']} {x['flight_number']}"
    times = f"on blocks {clock(x['on_blocks'])}, off blocks {clock(x['off_blocks'])}"
    a = aircraft_of(d, x["aircraft_id"])
    s = d.get("ap_stands", {}).get(x["stand_id"] or "")
    facts = dict(aircraft_id=x["aircraft_id"], stand_id=x["stand_id"], wingspan_m=None, max_wingspan_m=None,
                 stand_closed=None, smallest_gap_minutes=None, too_close_to=[])
    if a is None or s is None:
        what = "no aircraft" if a is None else "no stand"
        return row(item, "cannot tell", f"{x['flight_number']}, {times}: {what} allocated, so the allocation cannot be "
                                        "checked.", x["id"], **facts)
    span = WINGSPAN[a["kind"]]
    closed = x["day"] in s["closed_on"]
    neighbours = [(y, _gap(x, y)) for y in same_day if y["id"] != x["id"] and y["stand_id"] == x["stand_id"]]
    near = [(y, g) for y, g in neighbours if g < BUFFER_MINUTES]
    smallest = min((g for _, g in neighbours), default=None)
    facts.update(wingspan_m=span, max_wingspan_m=s["max_wingspan_m"], stand_closed=closed, smallest_gap_minutes=smallest,
                 too_close_to=[y["id"] for y, _ in near])
    head = (f"{x['flight_number']}, {a['id']} {a['name']} ({a['kind']}, {span} m wingspan) on {s['name']} (takes up to "
            f"{s['max_wingspan_m']} m), {times}.")
    faults = []
    if span > s["max_wingspan_m"]:
        faults.append(f"the wingspan of {span} m is larger than the {s['max_wingspan_m']} m the stand takes")
    if closed:
        faults.append(f"{s['name']} is closed on {long_date(x['day'])} for {s.get('closure_reason', 'works')}")
    gaps = []
    for y, g in near:
        gaps.append(f"{'overlaps' if g < 0 else f'is {g} minutes from'} {y['id']} {y['flight_number']} on the same stand"
                    + (f", {-g} minutes of overlap" if g < 0 else ""))
    gap_words = f" It {'; it '.join(gaps)}, under the {BUFFER_MINUTES} minutes needed." if gaps else ""
    if faults:
        return row(item, "does not fit", f"{head} Does not fit: {'; '.join(faults)}.{gap_words}", x["id"], **facts)
    if near:
        return row(item, "too close", f"{head}{gap_words}", x["id"], **facts)
    edge = (f" The nearest turn on the stand is exactly {BUFFER_MINUTES} minutes away, which is enough."
            if smallest == BUFFER_MINUTES else "")
    return row(item, "fits", f"{head}{edge} Fits.", x["id"], **facts)


def whole(d: dict, rec: dict, today: str) -> dict:
    alls = sorted((x for x in d.get("ap_stand_allocations", {}).values() if x["day"] == rec["id"]),
                  key=lambda x: (x["on_blocks"], x["id"]))
    rows = [measure(d, x, alls) for x in alls]
    return {**as_received(rec, OWN), "day": rec["id"], "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"Stand plan of Marlow Reach Airport for {long_date(rec['id'])}: "
                     f"{plural(len(rows), 'allocation')} on {plural(len({x['stand_id'] for x in alls if x['stand_id']}), 'stand')}."),
        "detail": (f"An aircraft must be no larger than the stand takes, the stand open that day, and the turns either side "
                   f"on the same stand at least {BUFFER_MINUTES} minutes away; exactly {BUFFER_MINUTES} minutes is enough."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system moves no allocation and changes no record: the stand planner decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/stands", "list_stands", "List the stands",
         "List the stands of Marlow Reach Airport: id, name, the largest wingspan each takes in metres and the days it is "
         "closed. It reads only.")
    def list_stands():
        items = list(d().get("ap_stands", {}).values())
        return listing(items, sentence=f"Found {plural(len(items), 'stand')}.")

    @reg(app, "get", "/stand-allocations", "list_stand_allocations", "List the stand allocations",
         "List the stand allocations: id, day, flight number, aircraft, stand, on blocks and off blocks, the aircraft or "
         "stand empty where not allocated. It reads only.")
    def list_stand_allocations():
        items = list(d().get("ap_stand_allocations", {}).values())
        return listing(items, sentence=f"Found {plural(len(items), 'stand allocation')}.")

    @reg(app, "get", "/stand-plan-days/{day}/plan-check", "get_stand_plan_check",
         "Get a day's stand plan checked against stand size, closures and the buffer",
         "Read one day's stand plan for the check, in one call. The day is YYYY-MM-DD, or next for the day after the "
         "company date; the read names the day it read. Under added_by_the_system: a headline, the rules (the aircraft "
         "no larger than the stand takes, the stand open, 15 minutes from the turns either side, exactly 15 enough), and "
         "rows: one for each allocation, in on-blocks order, each with a standing (fits, does not fit, too close, cannot "
         "tell), a sentence with the aircraft, the stand, the times and each fault, the allocation as its source, and the "
         "facts. Where an allocation does not fit and is too close as well, does not fit comes first. An allocation with "
         "no aircraft or no stand cannot be told. standing_by_item gives the standing of each. The read decides nothing. "
         "A day the system holds no plan for answers 404 with the day written out.")
    def get_stand_plan_check(day: str = Path(..., description="The day as YYYY-MM-DD, for example 2026-12-02, or next.")):
        return whole(d(), day_or_404(d(), st.settings.airline_today, day), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/stand-plan-days/{day}/plan-checks",
                    find=lambda i: day_or_404(d(), st.settings.airline_today, i),
                    field="stand_check_drafts", noun="stand plan check",
                    list_op="list_stand_plan_checks", save_op="save_stand_plan_check",
                    id_name="day", id_param="day", id_desc="The day as YYYY-MM-DD, for example 2026-12-02, or next.",
                    marks=MARKS, proposals=PROPOSALS,
                    row_desc="The allocation, by id and flight number, for example: SAL-6101 Wrenmoor 101.",
                    who="the stand planner",
                    unchanged="The stand plan stays as it was, and no allocation is moved.")
