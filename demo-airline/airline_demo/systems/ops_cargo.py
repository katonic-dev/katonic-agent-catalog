"""Operations, the part of Cargo Booking Exception Review: one read of a cargo booking with its four checks measured, and
the drafts of the review.

The four checks, always in this order: the weight of the booking, the load on the flight, the dangerous goods and the
documents. The load on the flight is the weight of every booking on the flight against the aircraft's cargo capacity:
exactly the capacity is within it; a booking on the flight with no weight recorded leaves the load untold. A consignment
declared for cargo aircraft only is an exception on a flight that carries passengers, and every flight of the airline
does. The documents due are the air waybill, and the shipper's declaration where dangerous goods are declared.

Nothing here accepts, refuses, offloads or moves a booking. Every save is a draft. The move of a booking by a named member
of staff is in ops_cargo_move.
"""

from __future__ import annotations

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_time
from ..seed_operations import aircraft_of, flight_of, route_words
from ..seed_ops_cargo import AWB, DGD
from .shared import as_received, join, plural, register_drafts, row, tally

OWN = {"review_drafts": "cargo_exception_reviews"}
MARKS = ("clear", "exception", "cannot tell", "does not apply")
PROPOSALS = ("for the cargo duty manager, a booking exception to resolve",
             "for the cargo duty manager, a cargo record to complete",
             "for the cargo duty manager, no exception found")


def booking_or_404(d: dict, booking_id: str) -> dict:
    b = d.get("op_cargo_bookings", {}).get((booking_id or "").strip().upper())
    if b is None:
        raise not_found("cargo booking", booking_id.strip().upper(), "The operations system holds no cargo booking with "
                                                                     "that id. Nothing else was looked up and nothing "
                                                                     "was saved.")
    return b


def kg(n: int) -> str:
    return f"{n:,} kg"


def weight(b: dict) -> dict:
    item = "Weight of the booking"
    if b["weight_kg"] is None:
        return row(item, "cannot tell", f"No weight is recorded for the {plural(b['pieces'], 'piece')} of "
                                        f"{b['contents'].lower()}, so the booking's weight cannot be told.", b["id"])
    return row(item, "clear", f"{plural(b['pieces'], 'piece')} of {b['contents'].lower()}, {kg(b['weight_kg'])} as the "
                              "cargo desk recorded them.", b["id"], weight_kg=b["weight_kg"])


def load(d: dict, b: dict, f: dict) -> dict:
    item = "Load on the flight"
    a = aircraft_of(d, f["aircraft_id"])
    cap = a["cargo_capacity_kg"]
    on = [x for x in d.get("op_cargo_bookings", {}).values() if x["flight_id"] == f["id"] and x["status"] == "booked"]
    ids = join([x["id"] for x in on])
    untold = [x["id"] for x in on if x["weight_kg"] is None]
    head = f"{plural(len(on), 'booking')} on {f['id']} ({ids}), against the cargo capacity of {a['id']} {a['name']}, {kg(cap)}"
    if untold:
        return row(item, "cannot tell", f"{head}: {join(untold)} has no weight recorded, so the load on the flight cannot "
                                        "be told.", f"{f['id']}, {ids}", capacity_kg=cap, without_weight=untold)
    total = sum(x["weight_kg"] for x in on)
    facts = dict(capacity_kg=cap, booked_kg=total)
    if total > cap:
        return row(item, "exception", f"{head}: {kg(total)} booked, over the capacity by {kg(total - cap)}.",
                   f"{f['id']}, {ids}", **facts)
    if total == cap:
        return row(item, "clear", f"{head}: {kg(total)} booked, exactly the capacity, which is within it.",
                   f"{f['id']}, {ids}", **facts)
    return row(item, "clear", f"{head}: {kg(total)} booked, {kg(cap - total)} within the capacity.", f"{f['id']}, {ids}",
               **facts)


def dangerous(b: dict, f: dict) -> dict:
    item = "Dangerous goods"
    dg = b.get("dangerous_goods")
    if not dg:
        return row(item, "does not apply", "No dangerous goods are declared on the booking.", b["id"])
    said = f"Declared: class {dg['class']}, {dg['description']}"
    if dg.get("cargo_aircraft_only"):
        return row(item, "exception", f"{said}, for cargo aircraft only. {f['id']} carries passengers, so the booking as made "
                                      "is an exception.", b["id"], dg_class=dg["class"], cargo_aircraft_only=True)
    return row(item, "clear", f"{said}, allowed on a flight that carries passengers.", b["id"], dg_class=dg["class"],
               cargo_aircraft_only=False)


def documents(b: dict) -> dict:
    item = "Documents"
    due = [AWB] + ([DGD] if b.get("dangerous_goods") else [])
    missing = [x for x in due if x not in b["documents_on_file"]]
    if missing:
        return row(item, "exception", f"Due: {join(due)}. Not on file: {join(missing)}.", b["id"], missing=missing)
    return row(item, "clear", f"Due: {join(due)}. All on file.", b["id"], missing=[])


def whole(d: dict, b: dict, today: str) -> dict:
    f = flight_of(d, b["flight_id"])
    rows = [weight(b), load(d, b, f), dangerous(b, f), documents(b)]
    return {**as_received(b, OWN), "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"{b['id']}: {b['contents']} from {b['shipper']} to {b['consignee']}, booked on {f['id']} "
                     f"{route_words(d, f)}, departing {long_time(f['scheduled_departure'])}."),
        "detail": f"Documents on file: {join(b['documents_on_file']) if b['documents_on_file'] else 'none'}.",
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "This read accepts, refuses and offloads nothing: the cargo duty manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/cargo-bookings", "list_cargo_bookings", "List the cargo bookings",
         "List the cargo bookings: id, flight, shipper, consignee, contents, pieces, the weight as recorded, the "
         "status and, where the booking was moved to another flight, its moves. It reads only.")
    def list_cargo_bookings():
        items = [{k: v for k, v in b.items() if not k.endswith("_drafts")} for b in d().get("op_cargo_bookings", {}).values()]
        return listing(items, sentence=f"The operations system holds {plural(len(items), 'cargo booking')}.")

    @reg(app, "get", "/cargo-bookings/{booking_id}/exception-review", "get_cargo_exception_review",
         "Get a cargo booking with its checks measured",
         "Read one cargo booking for its exception review, in one call. First the booking as the cargo desk recorded it "
         "and, where it was moved to another flight, its moves (each with the flight it left and the flight it was moved to, "
         "who moved it and on which day). Then, under added_by_the_system: a headline (the booking, the shipper, the consignee and the flight), the "
         "documents on file, and four rows, always in this order: the weight of the booking, the load on the flight "
         "against the aircraft's cargo capacity, the dangerous goods and the documents. Each has a standing (clear, "
         "exception, cannot tell, does not apply), a sentence, its source and the facts. A load of exactly the capacity is "
         "within it; a booking on the flight with no weight leaves the load untold. standing_by_item gives the standing "
         "of each. An id the system does not hold answers 404 with the id written out.")
    def get_cargo_exception_review(booking_id: str = Path(..., description="The cargo booking's id, for example CGB-4201.")):
        return whole(d(), booking_or_404(d(), booking_id), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/cargo-bookings/{booking_id}/exception-reviews", find=lambda i: booking_or_404(d(), i),
                    field="review_drafts", noun="cargo exception review", list_op="list_cargo_exception_reviews",
                    save_op="save_cargo_exception_review", id_name="cargo booking", id_param="booking_id",
                    id_desc="The cargo booking's id, for example CGB-4201.", marks=MARKS, proposals=PROPOSALS,
                    row_desc="The check, for example: Load on the flight.",
                    who="the cargo duty manager",
                    unchanged="The booking and the flight's load stay as they were, and nothing is accepted, refused or offloaded.")
