"""Operations, the part of Slot and Schedule Change Review: one read of a schedule change request with its six constraints
measured, and the drafts of the review.

The six constraints, always in this order: the slot at the departure station, the slot at the arrival station, the curfew
at the departure station, the curfew at the arrival station, the connections at the home base, and the aircraft rotation.
A slot is kept when the coordinator confirmed one for the new time, broken when the slot confirmed is for another time or
none is confirmed, and does not apply at a station that coordinates no slots. A curfew is broken when the new time falls
inside it; a movement at the curfew's end is allowed. A connection holds with at least the home base's minimum
connection time (exactly the minimum holds). The rotation is kept when the turnaround before the aircraft's next
departure is at least the shortest planned for its kind; with no aircraft assigned it cannot be told.

Nothing here decides a request, moves a flight or files a slot. The decision of a named member of staff is in
ops_schedule_decide.
"""

from __future__ import annotations

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import hm, long_date
from ..seed_operations import HOME, aircraft_of, name_of, station_of
from ..seed_ops_schedule import TURNAROUND_MINUTES
from .shared import as_received, join, plural, register_drafts, row, tally

OWN = {"review_drafts": "schedule_change_reviews"}
MARKS = ("kept", "broken", "cannot tell", "does not apply")
PROPOSALS = ("for the network planning manager, a change that breaks a constraint",
             "for the network planning manager, a schedule record to complete",
             "for the network planning manager, every constraint kept")


def change_or_404(d: dict, change_id: str) -> dict:
    c = d.get("op_schedule_changes", {}).get((change_id or "").strip().upper())
    if c is None:
        raise not_found("schedule change", change_id.strip().upper(), "The operations system holds no schedule change "
                                                                      "request with that id. Nothing else was looked up "
                                                                      "and nothing was saved.")
    return c


def mins(t: str) -> int:
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def time_of_day(m: int) -> str:
    """A count of minutes from midnight as a time of day: 415 -> 06:55."""
    m %= 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def arrival(c: dict) -> str:
    return time_of_day(mins(c["new_departure"]) + c["block_minutes"])


def slot(d: dict, sid: str, when: str, end: str, c: dict) -> dict:
    s = station_of(d, sid)
    item = f"Slot at {s['name']} ({end})"
    if not s["slot_coordinated"]:
        return row(item, "does not apply", f"{s['name']} does not coordinate slots, so the new {end} at {when} needs no "
                                           "slot.", sid)
    held = c["slots_confirmed"].get(sid)
    if held == when:
        return row(item, "kept", f"The coordinator at {s['name']} confirmed a slot for {when}, the new {end} time.",
                   f"{c['id']}, {sid}", slot=held)
    if held:
        return row(item, "broken", f"The slot confirmed at {s['name']} is for {held}, not for the new {end} at {when}.",
                   f"{c['id']}, {sid}", slot=held)
    return row(item, "broken", f"No slot at {s['name']} is confirmed for the new {end} at {when}.", f"{c['id']}, {sid}",
               slot=None)


def curfew(d: dict, sid: str, when: str, end: str) -> dict:
    s = station_of(d, sid)
    item = f"Curfew at {s['name']} ({end})"
    cf = s.get("curfew")
    if not cf:
        return row(item, "does not apply", f"{s['name']} has no curfew.", sid)
    t, start, stop = mins(when), mins(cf["from"]), mins(cf["to"])
    inside = (t >= start or t < stop) if start > stop else (start <= t < stop)
    rule = f"its curfew runs from {cf['from']} to {cf['to']}"
    if inside:
        return row(item, "broken", f"The new {end} at {when} falls inside the curfew at {s['name']}: {rule}.", sid)
    if t == stop:
        return row(item, "kept", f"The new {end} at {when} is exactly at the end of the curfew at {s['name']} ({rule}), "
                                 "and a movement at that time is allowed.", sid)
    return row(item, "kept", f"The new {end} at {when} is outside the curfew at {s['name']}: {rule}.", sid)


def connections(d: dict, c: dict) -> dict:
    home = station_of(d, HOME)
    item = f"Connections at {home['name']}"
    if c["destination"] != HOME or not c["connections_at_home"]:
        return row(item, "does not apply", f"The flight feeds no connection at {home['name']}.", c["id"])
    mct, arr = home["minimum_connection_minutes"], mins(arrival(c))
    parts, broken, slacks = [], [], {}
    for x in c["connections_at_home"]:
        slack = mins(x["departs"]) - arr
        slacks[x["flight_number"]] = slack
        to = name_of(d, x["to"])
        if slack >= mct:
            tail = "exactly the minimum, so it holds" if slack == mct else "it holds"
        else:
            tail = "it is broken"
            broken.append(x["flight_number"])
        parts.append(f"{x['flight_number']} to {to} departs at {x['departs']}: {slack} minutes, {tail}")
    head = f"The new arrival is at {time_of_day(arr)} and the minimum connection time is {mct} minutes. "
    standing = "broken" if broken else "kept"
    return row(item, standing, head + "; ".join(parts) + ".", c["id"], minutes_by_flight=slacks, broken=broken)


def rotation(d: dict, c: dict) -> dict:
    item = "Aircraft rotation"
    a = aircraft_of(d, c.get("aircraft_id"))
    nxt = c.get("next_departure")
    if a is None or not nxt:
        return row(item, "cannot tell", "No aircraft is assigned to the change, so the turnaround before the aircraft's "
                                        "next departure cannot be told.", c["id"])
    least = TURNAROUND_MINUTES[a["kind"]]
    arr = mins(c["new_departure"]) + c["block_minutes"]
    gap = mins(nxt["departs"]) + (1440 if nxt.get("day_after") else 0) - arr
    when = f"{nxt['departs']} the day after" if nxt.get("day_after") else nxt["departs"]
    said = (f"{a['id']} {a['name']} lands at {arrival(c)} and its next departure, {nxt['flight_number']}, is at {when}: "
            f"{hm(gap)} on the ground, against the shortest turnaround of {hm(least)} for a {a['kind']}")
    if gap >= least:
        return row(item, "kept", said + ".", f"{c['id']}, {a['id']}", turnaround_minutes=gap, least_minutes=least)
    return row(item, "broken", said + ", so it is too short.", f"{c['id']}, {a['id']}", turnaround_minutes=gap,
               least_minutes=least)


def whole(d: dict, c: dict, today: str) -> dict:
    arr = arrival(c)
    rows = [slot(d, c["origin"], c["new_departure"], "departure", c), slot(d, c["destination"], arr, "arrival", c),
            curfew(d, c["origin"], c["new_departure"], "departure"), curfew(d, c["destination"], arr, "arrival"),
            connections(d, c), rotation(d, c)]
    return {**as_received(c, OWN), "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{c['id']}: {c['flight_number']} from {name_of(d, c['origin'])} to {name_of(d, c['destination'])}, "
                     f"departure moved from {c['current_departure']} to {c['new_departure']}, arriving at {arr}, from "
                     f"{long_date(c['from_day'])} to {long_date(c['to_day'])}."),
        "detail": f"Reason given by {c['raised_by']}: {c['reason']}",
        "new_arrival": arr,
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "This read moves no flight and files no slot: the network planning manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/schedule-changes", "list_schedule_changes", "List the schedule change requests",
         "List the schedule change requests network planning has raised: id, flight number, stations, the current and the "
         "new departure time of day, the days it runs, and the decision (approved, rejected, or empty while it is open). It "
         "reads only.")
    def list_schedule_changes():
        items = [{**{k: c[k] for k in ("id", "flight_number", "origin", "destination", "current_departure", "new_departure",
                                       "from_day", "to_day")},
                  "decision": (c.get("decision") or {}).get("decision")} for c in d().get("op_schedule_changes", {}).values()]
        return listing(items, sentence=f"The operations system holds {plural(len(items), 'schedule change request')}.")

    @reg(app, "get", "/schedule-changes/{change_id}/review", "get_schedule_change_review",
         "Get a schedule change request with its constraints measured",
         "Read one schedule change request for its review, in one call. First the request as network planning raised it, "
         "with the decision once one is recorded. Then, under added_by_the_system: a headline (the flight, "
         "the stations, the old and new departure, the new arrival and the days), the reason given, and six rows, always in this "
         "order: the slot at the departure station, the slot "
         "at the arrival station, the curfew at each, the connections at the home base and the aircraft rotation. Each has "
         "a standing (kept, broken, cannot tell, does not apply), a sentence, its source and the facts. A movement exactly "
         "at a curfew's end is allowed; a connection with exactly the minimum connection time holds. With no aircraft "
         "assigned the rotation cannot be told. standing_by_item gives the standing of each. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_schedule_change_review(change_id: str = Path(..., description="The change request's id, for example SCH-6101.")):
        return whole(d(), change_or_404(d(), change_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/schedule-changes/{change_id}/reviews", find=lambda i: change_or_404(d(), i),
                    field="review_drafts", noun="schedule change review", list_op="list_schedule_change_reviews",
                    save_op="save_schedule_change_review", id_name="schedule change", id_param="change_id",
                    id_desc="The change request's id, for example SCH-6101.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The constraint, for example: Slot at Marlow Reach Airport (departure).",
                    who="the network planning manager",
                    unchanged="The schedule, the slots and the flights stay as they were, and no slot is filed or given back.")
