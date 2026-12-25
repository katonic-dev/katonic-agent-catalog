"""Passenger, the part of Passenger Rebooking Options Draft: one read of a cancelled flight's bookings waiting for a new
seat, each placed on the earliest later flight of the same route with the seats for the whole party, and the drafts of
the options.

A later flight is an option when it flies the same route and departs no more than 24 hours after the cancelled flight was
due to; exactly 24 hours is within. The bookings are placed in booking order, a party kept together, each on the earliest
option with seats left for all of it; the seats a booking takes are not there for the next. A booking with no option
that has the seats has no seat in 24 hours. A booking that would come to an option whose seats free are not counted
cannot be told, and neither can any booking after it. The rows come in booking order. A booking already rebooked from the
flight does not wait: it has no row and is listed under rebooked.

Nothing in this module rebooks a passenger, holds a seat or changes a record: every save is a draft, and
ps_rebook_confirm.py confirms a rebooking in the name of a member of staff.
"""

from __future__ import annotations

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_operations import flight_of, route_words
from ..seed_passenger import bookings_on
from ..seed_ps_rebook import WITHIN_HOURS
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"rebooking_drafts": "rebooking_options_drafts"}
MARKS = ("seat found", "no seat in 24 hours", "cannot tell")
PROPOSALS = ("for the rebooking supervisor, bookings with no seat to resolve",
             "for the rebooking supervisor, seat counts to complete",
             "for the rebooking supervisor, a seat for every booking to confirm")


def queue_or_404(d: dict, flight_id: str) -> dict:
    fid = (flight_id or "").strip().upper()
    held = next((x for x in d.get("ps_rebooking_queues", []) if x["id"] == fid), None)
    if held is None:
        if flight_of(d, fid) is None:
            raise not_found("flight", fid, "The operations system holds no flight with that id. Nothing else was looked "
                                           "up and nothing was saved.")
        raise not_found("rebooking queue", fid, f"The passenger system holds no bookings waiting for a new seat from "
                                                f"{fid}. Nothing else was looked up and nothing was saved.")
    return held


def options_for(d: dict, f: dict) -> list[dict]:
    counted = {x["id"]: x["seats_free"] for x in d.get("ps_seats_free", [])}
    out = []
    for g in d.get("op_flights", {}).values():
        if g["id"] == f["id"] or g["origin"] != f["origin"] or g["destination"] != f["destination"]:
            continue
        if g["status"] in ("cancelled",) or g["scheduled_departure"] <= f["scheduled_departure"]:
            continue
        if minutes_between(f["scheduled_departure"], g["scheduled_departure"]) > WITHIN_HOURS * 60:
            continue
        out.append({"flight": g, "seats_free": counted.get(g["id"])})
    return sorted(out, key=lambda o: o["flight"]["scheduled_departure"])


def rebooking_from(b: dict, flight_id: str) -> dict | None:
    """The rebooking the booking holds from this flight, the last one when it holds more."""
    return next((r for r in reversed(b.get("rebookings", [])) if r["from_flight"] == flight_id), None)


def whole(d: dict, rec: dict, today: str) -> dict:
    f = flight_of(d, rec["id"])
    opts = options_for(d, f)
    left = {o["flight"]["id"]: o["seats_free"] for o in opts}
    uncounted = [o["flight"]["id"] for o in opts if o["seats_free"] is None]
    rows, rebooked, blocked = [], [], False
    for b in bookings_on(d, f["id"]):
        made = rebooking_from(b, f["id"])
        if made:
            rebooked.append({"booking_id": b["id"], "party": b["party_size"], **{k: v for k, v in made.items() if k != "from_flight"}})
            continue
        item = f"{b['id']}, party of {b['party_size']}"
        facts = dict(party=b["party_size"], onto=None, departs=None, not_counted=[])
        if blocked:
            rows.append(row(item, "cannot tell", "An earlier booking waits on a flight whose seats free are not counted, so "
                                                 "what is left for this one cannot be told.", b["id"], **facts))
            continue
        placed = None
        for o in opts:
            gid = o["flight"]["id"]
            if left[gid] is None:
                blocked = True
                facts["not_counted"] = [gid]
                break
            if left[gid] >= b["party_size"]:
                placed = o["flight"]
                break
        if blocked and placed is None:
            rows.append(row(item, "cannot tell", f"The seats free on {placed_words(d, opts, facts['not_counted'][0])} are "
                                                 "not counted, so a seat cannot be found.", b["id"], **facts))
            continue
        if placed is None:
            rows.append(row(item, "no seat in 24 hours", f"No flight of the route within {WITHIN_HOURS} hours has "
                                                         f"{plural(b['party_size'], 'seat')} left for the party.",
                            b["id"], **facts))
            continue
        left[placed["id"]] -= b["party_size"]
        gap = minutes_between(f["scheduled_departure"], placed["scheduled_departure"])
        edge = f", exactly {WITHIN_HOURS} hours after, which is within" if gap == WITHIN_HOURS * 60 else ""
        facts.update(onto=placed["id"], departs=placed["scheduled_departure"])
        rows.append(row(item, "seat found", f"{placed['id']} {placed['flight_number']}, {long_time(placed['scheduled_departure'])}"
                                            f"{edge}: {plural(b['party_size'], 'seat')} for the party, "
                                            f"{plural(left[placed['id']], 'seat')} left after.", b["id"], **facts))
    words = "; ".join(f"{o['flight']['id']} {o['flight']['flight_number']} at {long_time(o['flight']['scheduled_departure'])}, "
                      f"{'seats not counted' if o['seats_free'] is None else plural(o['seats_free'], 'seat') + ' free'}"
                      for o in opts) or "none"
    flight = {k: v for k, v in f.items() if not k.endswith("_drafts")}
    return {**as_received(rec, OWN), "flight": flight, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{route_words(d, f)}, {long_time(f['scheduled_departure'])}, cancelled: "
                     f"{plural(len(rows), 'booking')} waiting for a new seat"
                     + (f", {plural(len(rebooked), 'booking')} rebooked." if rebooked else ".")),
        "detail": f"The later flights of the route within {WITHIN_HOURS} hours: {words}.",
        "options": [{"flight_id": o["flight"]["id"], "departs": o["flight"]["scheduled_departure"],
                     "seats_free": o["seats_free"]} for o in opts],
        "not_counted": uncounted,
        "rows": rows,
        "rebooked": rebooked,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows) if rows else "No booking is waiting for a new seat.",
        "note": "This read rebooks no passenger and holds no seat: the rebooking supervisor decides."}}


def placed_words(d: dict, opts: list[dict], fid: str) -> str:
    g = next(o["flight"] for o in opts if o["flight"]["id"] == fid)
    return f"{g['id']} {g['flight_number']}"


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/seats-free", "list_seats_free", "List the seats free the rebooking desk counted",
         "List the seats free the rebooking desk counted on later flights: the flight's id and the seats free, empty where "
         "not yet counted. It reads only.")
    def list_seats_free():
        items = d().get("ps_seats_free", [])
        return listing(items, sentence=f"Found {plural(len(items), 'flight')}.")

    @reg(app, "get", "/flights/{flight_id}/rebooking-options", "get_rebooking_options",
         "Get a cancelled flight's waiting bookings, each placed on the earliest later flight with seats",
         "Read one cancelled flight for its rebooking options draft, in one call. First the flight. Then, under "
         "added_by_the_system: a headline, the later flights of the route within 24 hours with their seats free, and "
         "rows: one for each booking waiting for a new seat, in booking order, each with a standing (seat found, no seat "
         "in 24 hours, cannot tell), a sentence with the flight it is placed on and the seats left after, the booking as "
         "its source, and the facts. A party is kept together; the seats one booking takes are not there for the next; "
         "exactly 24 hours is within. standing_by_item gives the standing of each. rebooked lists the bookings already rebooked "
         "from the flight, which do not wait and whose seats are off the seats free. The read rebooks nothing. A flight whose "
         "waiting bookings are all rebooked answers 200 with no rows and with the bookings under rebooked. A flight the "
         "system does not hold, or one that never had bookings waiting, answers 404 with the reason written out.")
    def get_rebooking_options(flight_id: str = Path(..., description="The cancelled flight's id, for example LEG-4151.")):
        return whole(d(), queue_or_404(d(), flight_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/flights/{flight_id}/rebooking-options-drafts", find=lambda i: queue_or_404(d(), i),
                    field="rebooking_drafts", noun="rebooking options draft",
                    list_op="list_rebooking_options_drafts", save_op="save_rebooking_options_draft",
                    id_name="flight", id_param="flight_id", id_desc="The cancelled flight's id, for example LEG-4151.",
                    marks=MARKS, proposals=PROPOSALS,
                    row_desc="The booking and its party, for example: BKG-5181, party of 4.",
                    who="the rebooking supervisor",
                    unchanged="The bookings stay as they were, and no passenger is rebooked and no seat is held.")
