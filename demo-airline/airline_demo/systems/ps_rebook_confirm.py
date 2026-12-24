"""Passenger, the confirmation of a rebooking: a booking that waits on a cancelled flight is given the later flight the
rebooking options place it on, on a saved options draft and in the name of a member of staff.

The options are worked out again on the records as they stand. Only the flight they place the booking on can be
confirmed, so the queue order, the party kept together and the 24 hours hold whichever booking is confirmed first. The
party's seats leave the flight's seats free, and the rebooking is written on the booking in the form the desk's other
rebookings have.
"""

from __future__ import annotations

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_operations import flight_of
from ..seed_passenger import booking_of
from ..seed_ps_rebook import WITHIN_HOURS
from .decisions import DraftVersion, StaffName, WrittenText, applied, refuse, saved_draft
from .ps_rebook import rebooking_from, whole
from .shared import join, plural


class RebookingConfirmation(ForgivingModel):
    from_flight: WrittenText = Field(..., description="The cancelled flight the booking waits on, for example LEG-4151.")
    onto_flight: WrittenText = Field(..., description="The later flight the rebooking options place the booking on, for example LEG-4161.")
    draft_version: DraftVersion = Field(..., description="The version of the cancelled flight's saved rebooking options draft.")
    confirmed_by: StaffName = Field(..., description="The name of the member of staff who confirms the rebooking.")


def why_not(d: dict, f: dict, g: dict) -> str:
    """What stands against the flight asked for, when a figure or its route says it."""
    if (g["origin"], g["destination"]) != (f["origin"], f["destination"]):
        return f"{g['id']} does not fly the route of {f['id']}."
    if g["status"] == "cancelled":
        return f"{g['id']} is cancelled."
    gap = minutes_between(f["scheduled_departure"], g["scheduled_departure"])
    if gap <= 0:
        return f"{g['id']} does not depart after {f['id']} was due to."
    if gap > WITHIN_HOURS * 60:
        return f"{g['id']} departs {gap / 60:g} hours after {f['id']} was due to, and the limit is {WITHIN_HOURS} hours."
    return ""


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "post", "/bookings/{booking_id}/rebooking", "confirm_rebooking",
         "Confirm a booking's new flight after a cancellation (change)",
         "Confirm the new flight of one booking that waits on a cancelled flight, in the name of a member of staff and on a "
         "saved rebooking options draft of that flight. The options are worked out again on the records as they stand: the "
         "earliest later flight of the route with the seats left, within 24 hours (exactly 24 is within), in booking order "
         "and with the party kept together. The party's seats come off the flight's seats free and the rebooking is written "
         "on the booking. No passenger is told. A booking or a flight the system does not hold answers 404. Refused with "
         "409, and nothing changed: a booking rebooked from the flight before; a booking not waiting on the flight; no "
         "saved options draft with that version; seats that are not counted; no seat within 24 hours; a flight other than "
         "the one the options give, which is named. A blank name answers 422.")
    def confirm_rebooking(body: RebookingConfirmation,
                          booking_id: str = Path(..., description="The booking's id, for example BKG-5181.")):
        with st.lock:
            d = st.data
            b = booking_of(d, booking_id)
            if b is None:
                raise not_found("booking", booking_id.strip().upper(), "The passenger system holds no booking with that id. "
                                                                       "Nothing was changed.")
            flights = []
            for fid in (body.from_flight.upper(), body.onto_flight.upper()):
                f = flight_of(d, fid)
                if f is None:
                    raise not_found("flight", fid, "The operations system holds no flight with that id. Nothing was changed.")
                flights.append(f)
            f, g = flights
            made = rebooking_from(b, f["id"])
            if made:
                by = f" by {made['confirmed_by']}" if made.get("confirmed_by") else ""
                raise refuse(f"{b['id']} was rebooked from {f['id']} onto {join(made['onto'])}{by} on {long_date(made['recorded_at'])}")
            queue = next((x for x in d.get("ps_rebooking_queues", []) if x["id"] == f["id"]), None)
            if queue is None or f["id"] not in b["segments"]:
                raise refuse(f"{b['id']} is not waiting for a new seat from {f['id']}: its journey holds {join(b['segments'])}"
                             + ("" if queue else f", and no booking is waiting on {f['id']}"))
            saved_draft(queue, "rebooking_drafts", body.draft_version, "rebooking options draft")
            read = whole(d, queue, st.settings.airline_today.isoformat())["added_by_the_system"]
            row = next(r for r in read["rows"] if r["source"] == b["id"])
            if row["standing"] != "seat found":
                raise refuse(f"{b['id']} has no seat to confirm: {row['sentence']} {why_not(d, f, g)}")
            onto = row["facts"]["onto"]
            if onto != g["id"]:
                raise refuse(f"The rebooking options place {b['id']} on {onto}, the earliest flight with the seats, and not on "
                             f"{g['id']}. {why_not(d, f, g)}")
            seats = next(x for x in d["ps_seats_free"] if x["id"] == onto)
            seats["seats_free"] -= b["party_size"]
            b["rebookings"].append({"from_flight": f["id"], "onto": [onto], "seats_confirmed": b["party_size"],
                                    "recorded_at": st.settings.airline_today.isoformat(), "confirmed_by": body.confirmed_by,
                                    "draft_version": body.draft_version})
            st.save()
            return applied(b["id"], f"{b['id']} is rebooked from {f['id']} onto {onto} {g['flight_number']}, "
                                    f"{long_time(g['scheduled_departure'])}: {plural(b['party_size'], 'seat')} confirmed, "
                                    f"{plural(seats['seats_free'], 'seat')} left on it. No passenger was told.",
                           booking=b, seats_left=seats["seats_free"])
