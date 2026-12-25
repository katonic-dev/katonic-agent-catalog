"""Passenger: the airline's passenger services system. The bookings with their passengers, flights and rebookings, and
the parts of the passenger desk's agents (the modules named in PARTS), which register their operations on the same app.

A save by an agent is a draft. A decision on a claim, a payment and its voiding, the confirmation of a rebooking and the
declaration of a lost bag are changes, each made in the name of a member of staff.
"""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_passenger import booking_of
from . import (ps_bag_declare, ps_baggage, ps_bags, ps_compensation, ps_decisions, ps_payments, ps_policy, ps_rebook,
               ps_rebook_confirm)
from .shared import looked_for, words

KEY = "passenger"
TITLE = "Passenger"
LINE = "Passenger services: bookings with their flights and rebookings, and the passenger desk's claims, payments and policies."
PARTS: list = [ps_compensation, ps_baggage, ps_policy, ps_bags, ps_rebook,  # each registers an agent's operations on this app
               ps_decisions, ps_payments, ps_rebook_confirm, ps_bag_declare]  # and these the changes made by named staff


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The passenger services system of the simulated airline Wrenmoor Airways. It holds the bookings (each with its lead "
        "passenger, how many passengers it holds, the flights of the journey in order and any rebooking recorded after a "
        "disruption), and the claims and policies the passenger desk works with. What the system works out sits under "
        "added_by_the_system. A draft is a proposal for a named officer. A change is made in the name of a member of staff "
        "and is refused when a rule forbids it: a claim is decided and paid, a payment voided, a rebooking confirmed or a "
        "bag declared lost. No passenger is told of any of them."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/bookings", "list_bookings", "List or search the bookings",
         "List the bookings: id, lead_passenger, party_size (how many passengers the booking holds), segments (the "
         "flight ids of the journey in order), status and rebookings (each with the flight rebooked from, the flights "
         "rebooked onto, the seats confirmed and when it was recorded) and compensation_paid (each payment that "
         "stands). A rebooking a named person confirmed through this service also has confirmed_by and draft_version, "
         "and its recorded_at is the company date with no time; the others have a date and a time. Filters, both "
         "optional: a flight the journey holds, and words over the id and the lead passenger's name, matching any "
         "word. A list that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_bookings(flight_id: str | None = Query(None, description="Only bookings whose journey holds this flight, for example LEG-4102."),
                      q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = [b for b in d().get("ps_bookings", {}).values()
                 if (not flight_id or flight_id.strip().upper() in b.get("segments", []))
                 and (not want or want & set(words(f"{b['id']} {b.get('lead_passenger', '')}")))]
        what = looked_for(want, flight=flight_id)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The passenger system holds no booking that matches."))

    @reg(app, "get", "/bookings/{booking_id}", "get_booking", "Get one booking",
         "Read one booking: id, lead_passenger, party_size, segments, status, rebookings and compensation_paid. A "
         "rebooking a named person confirmed through this service has confirmed_by and draft_version, and its "
         "recorded_at is the company date with no time; the others have a date and a time. An id the system does not "
         "hold answers 404 with the id written out. It reads only.")
    def get_booking(booking_id: str = Path(..., description="The booking's id, for example BKG-5101.")):
        b = booking_of(d(), booking_id)
        if b is None:
            raise not_found("booking", booking_id.strip().upper(), "The passenger system holds no booking with that id.")
        return b

    for part in PARTS:
        part.register(app, ctx)
    return app
