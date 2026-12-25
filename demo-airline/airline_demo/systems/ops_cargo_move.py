"""Operations, the move of a cargo booking to another flight: a change made in the name of a member of the cargo desk, on a
saved exception review, and the read of its rules CGR-1 to CGR-4.

Every rule is measured on the live bookings, never on the words of the review. The move changes the booking's flight and
keeps what was moved, by whom and on which day under moves. The weight of the cargo booked on a flight is also held on its
recovery case, where it has one, so the move writes that figure again for both flights.
"""

from __future__ import annotations

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import long_time
from ..seed_operations import aircraft_of, flight_of, name_of
from .decisions import DraftVersion, StaffName, WrittenText, applied, refuse, register_rules, saved_draft, stamp
from .ops_cargo import booking_or_404, kg, whole
from .shared import join

NOTHING = "Nothing was moved."
LEFT = ("departed", "arrived", "diverted")


class CargoMove(ForgivingModel):
    to_flight: WrittenText = Field(..., description="The id of the flight the booking is moved to, for example LEG-4164.")
    draft_version: DraftVersion = Field(..., description=(
        "The version of the cargo exception review the move stands on, as list_cargo_exception_reviews gives it."))
    moved_by: StaffName = Field(..., description="The name of the member of staff who moves the booking.")


def load_of(d: dict, f: dict) -> dict:
    """The load on a flight: its capacity, the weight booked, and the weight free or over; empty where one is not told."""
    cap = aircraft_of(d, f["aircraft_id"])["cargo_capacity_kg"]
    on = [b for b in d.get("op_cargo_bookings", {}).values() if b["flight_id"] == f["id"] and b["status"] == "booked"]
    untold = [b["id"] for b in on if b["weight_kg"] is None]
    booked = None if untold else sum(b["weight_kg"] for b in on)
    return {"flight_id": f["id"], "bookings": [b["id"] for b in on], "without_weight": untold, "capacity_kg": cap,
            "booked_kg": booked, "kg_free": None if booked is None else max(cap - booked, 0),
            "kg_over": None if booked is None else max(booked - cap, 0)}


def load_words(x: dict) -> str:
    if x["booked_kg"] is None:
        return f"the load on {x['flight_id']} cannot be told, because {join(x['without_weight'])} has no weight recorded"
    said = f"{x['flight_id']} carries {kg(x['booked_kg'])} of its {kg(x['capacity_kg'])}"
    if x["kg_over"]:
        return f"{said}, {kg(x['kg_over'])} over"
    return f"{said}, {kg(x['kg_free'])} free" if x["kg_free"] else f"{said}, exactly the capacity, which is within it"


def check_move(d: dict, b: dict, old: dict, new: dict, version: int) -> None:
    """Every check of a move, on the live records. It raises the refusal of the first rule that is not met."""
    def no(rule: str, why: str):
        return refuse(f"{b['id']} is not moved to {new['id']} under {rule}: {why}", NOTHING)

    if b["status"] != "booked":
        raise refuse(f"{b['id']} is {b['status']}, and only a booking that is booked is moved", NOTHING)
    if old["status"] in LEFT:
        raise refuse(f"{b['id']} is on {old['id']}, which has left, so it stays there under CGR-1", NOTHING)
    if new["id"] == old["id"]:
        raise refuse(f"{b['id']} is on {new['id']} already", NOTHING)
    saved_draft(b, "review_drafts", version, "cargo exception review", NOTHING)
    last = b["moves"][-1] if b.get("moves") else None
    if last and version <= last["reviews_on_file"]:
        raise no("CGR-4", f"review version {version} was saved before the booking was moved from {last['from_flight']} to "
                          f"{last['to_flight']}, so the booking needs a review on {old['id']}")
    dg = b.get("dangerous_goods") or {}
    if dg.get("cargo_aircraft_only") and aircraft_of(d, new["aircraft_id"])["seats"] > 0:
        raise no("CGR-3", f"it holds {dg['description']}, for cargo aircraft only, and {new['id']} carries passengers")
    if (new["origin"], new["destination"]) != (old["origin"], old["destination"]):
        raise no("CGR-1", f"{new['id']} flies from {name_of(d, new['origin'])} to {name_of(d, new['destination'])}, and the "
                          f"booking is from {name_of(d, old['origin'])} to {name_of(d, old['destination'])}")
    if new["scheduled_departure"] <= old["scheduled_departure"]:
        raise no("CGR-1", f"{new['id']} leaves {long_time(new['scheduled_departure'])}, which is not later than {old['id']}, "
                          f"{long_time(old['scheduled_departure'])}")
    if new["status"] != "scheduled":
        raise no("CGR-1", f"{new['id']} is {new['status']}, not scheduled")
    if b["weight_kg"] is None:
        raise no("CGR-2", "no weight is recorded on the booking, so the load with it cannot be told")
    load = load_of(d, new)
    if load["booked_kg"] is None:
        raise no("CGR-2", load_words(load))
    short = load["booked_kg"] + b["weight_kg"] - load["capacity_kg"]
    if short > 0:
        raise no("CGR-2", f"it weighs {kg(b['weight_kg'])} and {new['id']} has {kg(load['kg_free'])} free of its "
                          f"{kg(load['capacity_kg'])}, {kg(short)} short")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "post", "/cargo-bookings/{booking_id}/move", "move_cargo_booking",
         "Move a cargo booking to another flight (change)",
         "Move one cargo booking to a later flight of the same route, on a saved exception review and in the name of the "
         "member of staff who moves it. The rules CGR-1 to CGR-4 (list_cargo_move_rules) are measured on the bookings as "
         "they stand, not on the words of the review. The answer gives the booking, the four checks as they stand on the "
         "flight it is moved to, and the load on both flights before and after. It accepts no goods and settles no "
         "document: an exception for a missing document stays. Answers 404 when the booking or the flight is not held. "
         "Refused with 409, and nothing moved, when: the booking is on that flight already, is not booked, or its flight "
         "has left; the review version is not saved, or was saved before the booking's last move; the goods are for cargo "
         "aircraft only and the flight carries passengers; the flight has another route, leaves no later than the flight "
         "the booking is on, or is not scheduled; no weight is recorded on the booking or on a booking of that flight; or "
         "the load would be over the aircraft's cargo capacity, with the kilograms short. A load of exactly the capacity is "
         "within it. Refused with 422 when a field is missing or blank.")
    def move_cargo_booking(body: CargoMove,
                           booking_id: str = Path(..., description="The cargo booking's id, for example CGB-4214.")):
        with st.lock:
            d = st.data
            b = booking_or_404(d, booking_id)
            old, new = flight_of(d, b["flight_id"]), flight_of(d, body.to_flight)
            if new is None:
                raise not_found("flight", body.to_flight.upper(), f"The operations system holds no flight with that id. {NOTHING}")
            check_move(d, b, old, new, body.draft_version)
            before = [load_of(d, old), load_of(d, new)]
            step = stamp(ctx, body.moved_by, from_flight=old["id"], to_flight=new["id"], draft_version=body.draft_version,
                         reviews_on_file=len(b["review_drafts"]))
            b["flight_id"] = new["id"]
            b.setdefault("moves", []).append(step)
            after = [load_of(d, old), load_of(d, new)]
            for case in d.get("op_recovery_cases", []):
                for x in after:
                    if case["id"] == x["flight_id"]:
                        case["booked_cargo_kg"] = x["booked_kg"]
            st.save()
            seen = whole(d, b, ctx.settings.airline_today.isoformat())
            return applied(b["id"], f"{b['id']}, {kg(b['weight_kg'])}, is moved from {old['id']} to {new['id']}. After it, "
                                    f"{load_words(after[0])}, and {load_words(after[1])}.",
                           booking={k: v for k, v in b.items() if not k.endswith("_drafts")}, move=step,
                           standing_by_item=seen["added_by_the_system"]["standing_by_item"],
                           flight_left={"before": before[0], "after": after[0]},
                           flight_moved_to={"before": before[1], "after": after[1]})

    register_rules(app, ctx, path="/cargo-move-rules", op="list_cargo_move_rules", record_set="op_cargo_move_rules",
                   title="cargo move rules", about="what the cargo desk must meet to move a booking to another flight.")
