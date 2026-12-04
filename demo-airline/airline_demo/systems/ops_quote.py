"""Operations, the part of Air Cargo Quote Draft: one read of a forwarder's cargo enquiry with its text in sentences and
what a quote is worked out from (the stations, the cargo tariff, the surcharges, the dangerous goods list and the
flights of the coming days with the cargo space free on each), and the drafts of the quote.

The read judges nothing. What the forwarder asks for (the pieces, the weight, the size, the route, the day, any dangerous
goods) is in the words, which the operations system does not parse: the workflow's model step reads them, and its code
works out the quote. The space free on a flight is its aircraft's cargo capacity less the weight of the bookings on it,
never below nothing; a booking with no weight recorded leaves the space free untold.

Nothing here sends a quote, holds space or changes a record. Every save is a draft.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date
from ..seed_operations import aircraft_of
from ..seed_ops_quote import CURRENCY, DAYS_AHEAD, VOLUME_DIVISOR
from .shared import as_received, plural, register_drafts

OWN = {"quote_drafts": "cargo_quote_drafts"}
MARKS = ("space", "no space", "cannot tell", "not carried")
PROPOSALS = ("for the cargo sales agent, a consignment the airline cannot carry to decline",
             "for the cargo sales agent, space counts to complete before quoting",
             "for the cargo sales agent, a quote to check and send",
             "for the cargo sales agent, no flight with space to offer")


def enquiry_or_404(d: dict, enquiry_id: str) -> dict:
    eid = (enquiry_id or "").strip().upper()
    held = next((x for x in d.get("op_cargo_enquiries", []) if x["id"] == eid), None)
    if held is None:
        raise not_found("cargo enquiry", eid, "The operations system holds no cargo enquiry with that id. Nothing else "
                                              "was looked up and nothing was saved.")
    return held


def sentences(text: str) -> list[str]:
    """The enquiry's text cut after each full stop, question mark or exclamation mark that ends a sentence."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text or "") if s.strip()]


def space(d: dict, f: dict) -> dict:
    a = aircraft_of(d, f["aircraft_id"])
    on = [x for x in d.get("op_cargo_bookings", {}).values() if x["flight_id"] == f["id"] and x["status"] == "booked"]
    untold = any(x["weight_kg"] is None for x in on)
    booked = None if untold else sum(x["weight_kg"] for x in on)
    return {"id": f["id"], "flight_number": f["flight_number"], "origin": f["origin"], "destination": f["destination"],
            "departs": f["scheduled_departure"], "aircraft_id": a["id"], "aircraft_kind": a["kind"],
            "carries_passengers": a["seats"] > 0, "cargo_capacity_kg": a["cargo_capacity_kg"],
            "booked_kg": booked, "kg_free": None if booked is None else max(a["cargo_capacity_kg"] - booked, 0)}


def whole(d: dict, rec: dict, today: str) -> dict:
    last = (date.fromisoformat(today) + timedelta(days=DAYS_AHEAD)).isoformat()
    flights = [space(d, f) for f in sorted(d.get("op_flights", {}).values(), key=lambda f: f["scheduled_departure"])
               if f["status"] != "cancelled" and today <= f["scheduled_departure"][:10] <= last]
    stations = [{"id": s["id"], "name": s["name"], "place": s["place"]} for s in d.get("op_stations", {}).values()]
    return {**as_received(rec, OWN), "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": f"{rec['id']}, a cargo enquiry from {rec['forwarder']}, received {long_date(rec['received_on'])}.",
        "sentences": sentences(rec["text"]),
        "stations": stations,
        "currency": CURRENCY,
        "volume_divisor": VOLUME_DIVISOR,
        "tariff": d.get("op_cargo_tariff", []),
        "surcharges": d.get("op_cargo_surcharges", {}),
        "dangerous_goods": d.get("op_dangerous_goods", []),
        "flights": flights,
        "note": "The system reads nothing from the enquiry's words, sends no quote and holds no space: the cargo sales "
                "agent decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/cargo-enquiries", "list_cargo_enquiries", "List the cargo enquiries",
         "List the cargo enquiries forwarders sent: id, forwarder, the day received and the text as written. It reads "
         "only.")
    def list_cargo_enquiries():
        items = [as_received(x, OWN) for x in d().get("op_cargo_enquiries", [])]
        return listing(items, sentence=f"Found {plural(len(items), 'cargo enquiry', 'cargo enquiries')}.")

    @reg(app, "get", "/cargo-tariff", "list_cargo_tariff", "List the cargo tariff",
         "List the cargo tariff of each route: the stations, the minimum charge and the rate per kilogram from each "
         "weight break, in US dollars. It reads only.")
    def list_cargo_tariff():
        items = d().get("op_cargo_tariff", [])
        return listing(items, sentence=f"Found {plural(len(items), 'route')}.")

    @reg(app, "get", "/cargo-enquiries/{enquiry_id}/quote-inputs", "get_cargo_quote_inputs",
         "Get a cargo enquiry's text in sentences with what a quote is worked out from",
         "Read one cargo enquiry for its quote draft, in one call. First the enquiry as received, with its text. Then, "
         "under added_by_the_system: a headline, the text cut into sentences in order, the stations, the currency, the "
         "divisor of the volume weight, the tariff of each route with its weight breaks and minimum charge, the "
         "surcharges, the dangerous goods list with what each allows on a passenger aircraft, and the flights of the "
         "coming seven days, each with its route, departure, aircraft, cargo capacity, the weight booked and the space "
         "free, empty where a booking on it has no weight recorded. The read judges nothing and holds nothing. An "
         "enquiry the system does not hold answers 404 with the reason written out.")
    def get_cargo_quote_inputs(enquiry_id: str = Path(..., description="The enquiry's id, for example CQE-5301.")):
        return whole(d(), enquiry_or_404(d(), enquiry_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/cargo-enquiries/{enquiry_id}/quote-drafts", find=lambda i: enquiry_or_404(d(), i),
                    field="quote_drafts", noun="cargo quote draft",
                    list_op="list_cargo_quote_drafts", save_op="save_cargo_quote_draft",
                    id_name="enquiry", id_param="enquiry_id", id_desc="The enquiry's id, for example CQE-5301.",
                    marks=MARKS, proposals=PROPOSALS,
                    row_desc="The flight offered, for example: LEG-4162 Wrenmoor 311, 1 Dec 2026 at 15:00.",
                    who="the cargo sales agent",
                    unchanged="The enquiry and the flights stay as they were, no quote is sent and no space is held.")
