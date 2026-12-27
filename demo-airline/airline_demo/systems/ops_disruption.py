"""Operations, the part of Flight Disruption Summary: one read of a disrupted flight with its events and its passengers,
grouped by where each is going next, each group measured; the drafts of the summary.

A group is the passengers who end their journey at the flight's destination, or the passengers who connect to one onward
flight. For a cancelled or diverted flight every group needs a new flight; for a delayed flight the terminating group
needs nothing, and a connecting group keeps its connection when the time from the flight's actual arrival to the onward
flight's departure is at least the home base's minimum connection time (exactly the minimum holds). For a flight that has
not departed, or that arrived as planned, no group needs anything. A group that needs a new flight is rebooked,
partly rebooked or not rebooked by the rebookings the passenger system holds; a rebooking onto a flight the operations
system does not hold cannot be told.
"""

from __future__ import annotations

from ..common import Ctx, not_found, reg
from fastapi import Path

from ..seed_common import clock, long_date, long_time, minutes_between
from ..seed_operations import HOME, flight_of, name_of, route_words, station_of
from ..seed_passenger import bookings_on
from .shared import as_received, join, plural, register_drafts, row, tally

OWN = {"disruption_drafts": "disruption_summaries"}
MARKS = ("rebooked", "partly rebooked", "not rebooked", "connection holds", "no action needed", "cannot tell")
PROPOSALS = ("for the duty manager, a rebooking record to check", "for the duty manager, passengers still to rebook",
             "for the duty manager, every passenger accounted for")


def flight_or_404(d: dict, flight_id: str) -> dict:
    f = flight_of(d, flight_id)
    if f is None:
        raise not_found("flight", flight_id.strip().upper(), "The operations system holds no flight with that id. Nothing "
                                                             "else was looked up and nothing was saved.")
    return f


def flight_words(d: dict, fid: str) -> str:
    f = flight_of(d, fid)
    if not f:
        return fid
    return f"{fid} {f['flight_number']} to {name_of(d, f['destination'])}, departing {long_time(f['scheduled_departure'])}"


def status_sentence(d: dict, f: dict) -> str:
    head = f"{f['id']} {route_words(d, f)}, scheduled to depart {long_time(f['scheduled_departure'])}"
    if f["status"] == "cancelled":
        return f"{head}: cancelled."
    if f["status"] == "scheduled":
        return f"{head}: scheduled. It has not departed."
    if f["status"] == "arrived":
        return (f"{head}: arrived on time. It departed {long_time(f['actual_departure'])} and arrived "
                f"{long_time(f['actual_arrival'])}.")
    if f["status"] == "diverted":
        return (f"{head}: diverted. It departed {long_time(f['actual_departure'])} and landed at "
                f"{name_of(d, f.get('diverted_to'))} {long_time(f['actual_arrival'])}.")
    late_dep = minutes_between(f["scheduled_departure"], f["actual_departure"])
    late_arr = minutes_between(f["scheduled_arrival"], f["actual_arrival"])
    return (f"{head}: delayed. It departed {long_time(f['actual_departure'])}, {late_dep} minutes late, and arrived "
            f"{long_time(f['actual_arrival'])}, {late_arr} minutes late.")


def groups_of(d: dict, f: dict) -> list[dict]:
    """The bookings on the flight, grouped by the flight each takes next: None for the passengers who end there."""
    out: dict = {}
    for b in bookings_on(d, f["id"]):
        seg = b["segments"]
        nxt = seg[seg.index(f["id"]) + 1] if seg.index(f["id"]) + 1 < len(seg) else None
        out.setdefault(nxt, []).append(b)
    return [{"onward": k, "bookings": v} for k, v in sorted(out.items(), key=lambda kv: (kv[0] is not None, kv[0] or ""))]


def measure(d: dict, f: dict, g: dict) -> dict:
    onward, books = g["onward"], g["bookings"]
    pax = sum(b["party_size"] for b in books)
    ids = [b["id"] for b in books]
    if onward is None:
        item = f"Terminating at {name_of(d, f['destination'])}"
    else:
        nxt = flight_of(d, onward)
        item = (f"Connecting to {onward} {nxt['flight_number']} to {name_of(d, nxt['destination'])}" if nxt
                else f"Connecting to {onward}")
    who = f"{plural(pax, 'passenger')} on {plural(len(books), 'booking')} ({join(ids)})"
    facts = {"passengers": pax, "bookings": ids}
    if f["status"] in ("scheduled", "arrived"):
        why = ("The flight has not departed and is not recorded as delayed or cancelled" if f["status"] == "scheduled" else
               "The flight arrived on time")
        return row(item, "no action needed", f"{who}. {why}, so no one needs a new flight because of it.", join(ids), **facts)
    if f["status"] == "delayed":
        if onward is None:
            return row(item, "no action needed", f"{who}, ending the journey at {name_of(d, f['destination'])}. A delayed "
                                                 "flight leaves them no onward flight to protect.", join(ids), **facts)
        nxt = flight_of(d, onward)
        mct = station_of(d, HOME)["minimum_connection_minutes"]
        slack = minutes_between(f["actual_arrival"], nxt["scheduled_departure"])
        if slack >= 0:
            timing = (f"The flight arrived {long_time(f['actual_arrival'])} and {onward} {nxt['flight_number']} departs at "
                      f"{clock(nxt['scheduled_departure'])}: {slack} minutes, against the minimum connection time of {mct} "
                      "minutes.")
        else:
            timing = (f"The flight arrived {long_time(f['actual_arrival'])} and {onward} {nxt['flight_number']} was due to "
                      f"depart at {clock(nxt['scheduled_departure'])}, {-slack} minutes before it.")
        if slack >= mct:
            exact = " It is exactly on the limit, so the connection holds." if slack == mct else " The connection holds."
            return row(item, "connection holds", f"{who}. {timing}{exact}", join(ids), connection_minutes=slack, **facts)
        timing += " The connection is missed."
    else:
        timing = "The flight did not reach its destination as planned, so every passenger needs a new flight."
    parts, done, unknown = [], 0, []
    for b in books:
        reb = [r for r in b.get("rebookings", []) if r["from_flight"] == f["id"]]
        if not reb:
            parts.append(f"{b['id']}, {plural(b['party_size'], 'passenger')}, holds no rebooking")
            continue
        r = reb[-1]
        missing = [x for x in r["onto"] if not flight_of(d, x)]
        if missing:
            unknown.append(b["id"])
            parts.append(f"{b['id']}, {plural(b['party_size'], 'passenger')}, is recorded as rebooked onto {join(missing)}, "
                         "which the operations system does not hold")
            continue
        done += min(r["seats_confirmed"], b["party_size"])
        parts.append(f"{b['id']}, {plural(b['party_size'], 'passenger')}, rebooked onto "
                     f"{join([flight_words(d, x) for x in r['onto']])}, {plural(r['seats_confirmed'], 'seat')} confirmed")
    sentence = f"{who}. {timing} " + "; ".join(parts) + "."
    if unknown:
        standing = "cannot tell"
    elif done >= pax:
        standing = "rebooked"
    elif done:
        standing = "partly rebooked"
    else:
        standing = "not rebooked"
    return row(item, standing, sentence + f" Rebooked: {done} of {pax}.", join(ids), rebooked=done, **facts)


def whole(d: dict, f: dict, today: str) -> dict:
    rows = [measure(d, f, g) for g in groups_of(d, f)]
    pax = sum(r["facts"]["passengers"] for r in rows)
    books = sum(len(r["facts"]["bookings"]) for r in rows)
    events = "; ".join(f"{clock(e['at'])} {e['kind']}: {e['text'].rstrip('.')}" for e in f.get("events", []))
    cause = f.get("cause_category") or "none recorded"
    return {**as_received(f, OWN), "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": f"{status_sentence(d, f)} Cause recorded by operations control: {cause}. {plural(pax, 'passenger')} on "
                    f"{plural(books, 'booking')}.",
        "detail": f"Events recorded: {events}." if events else "No event is recorded on the flight.",
        "passengers_booked": pax,
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows) if rows else "No passenger is booked on the flight.",
        "note": "The system rebooks no one and decides nothing: it gives the rebookings the passenger system holds."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/flights/{flight_id}/disruption", "get_flight_disruption",
         "Get a disrupted flight with its passengers grouped and measured",
         "Read one flight for its disruption summary, in one call. First the flight as operations control records it. "
         "Then, under added_by_the_system: a headline (the flight, its status, the minutes late or the station it diverted "
         "to, the cause category as recorded, and the passengers and bookings), the events recorded, the passengers booked, "
         "and rows: one for each group of passengers, those ending their journey at the destination first, then those "
         "connecting to each onward flight, each with a standing (rebooked, partly rebooked, not rebooked, connection "
         "holds, no action needed, cannot tell), a sentence, the bookings as its source and the facts. A connection with "
         "exactly the minimum connection time holds. For a flight that has not departed, or that arrived on time, the "
         "headline says so and each group needs no action. A rebooking onto a flight the system does not hold cannot be "
         "told. standing_by_item gives the standing of each group. The read rebooks no one. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_flight_disruption(flight_id: str = Path(..., description="The flight's id, for example LEG-4101.")):
        return whole(d(), flight_or_404(d(), flight_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/flights/{flight_id}/disruption-summaries", find=lambda i: flight_or_404(d(), i),
                    field="disruption_drafts", noun="disruption summary", list_op="list_disruption_summaries",
                    save_op="save_disruption_summary", id_name="flight", id_param="flight_id",
                    id_desc="The flight's id, for example LEG-4101.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The group of passengers, for example: Terminating at Marlow Reach Airport.",
                    who="the duty manager",
                    unchanged="The flight, its passengers and their bookings stay as they were, and no one is rebooked.")
