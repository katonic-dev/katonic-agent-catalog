"""The operations system, the move of a cargo booking to another flight: the rules CGR-1 to CGR-4 and the right answers of
scenarios/operations.md proved against the service."""
import json
from datetime import date

import pytest

from change_checks import accepted, refused, set_day
from conftest import H

REVIEW = {"rows": [{"item": "Load on the flight", "what_the_records_show": "x", "mark": "exception"}],
          "proposal": "for the cargo duty manager, a booking exception to resolve", "summary": "s"}

# A month end and its first days, 1 January, a weekend, the leap day, the first days of April, the last day covered.
DAYS = [date(2026, 12, 25), date(2026, 12, 31), date(2027, 1, 1), date(2027, 1, 30), date(2027, 1, 31), date(2027, 2, 28),
        date(2027, 4, 1), date(2027, 4, 3), date(2027, 10, 31), date(2028, 1, 1), date(2028, 2, 29), date(2028, 3, 1),
        date(2028, 4, 2), date(2028, 12, 31)]


def path(bid):
    return f"/operations/cargo-bookings/{bid}/move"


def body(to, version=1, by="Ines Corrow"):
    return {"to_flight": to, "draft_version": version, "moved_by": by}


def review(client, bid):
    r = client.post(f"/operations/cargo-bookings/{bid}/exception-reviews", json=REVIEW, headers=H)
    assert r.status_code == 200, r.text
    return r.json()["draft"]["version"]


def get(client, address):
    r = client.get(f"/operations/{address}", headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def load(client, bid):
    return get(client, f"cargo-bookings/{bid}/exception-review")["added_by_the_system"]["rows"][1]


def test_a_move_takes_the_weight_off_one_flight_and_puts_it_on_the_other(client, store):
    review(client, "CGB-4214")
    others = {k: dict(v) for k, v in store.data["op_cargo_bookings"].items() if k != "CGB-4214"}
    answer = accepted(client, path("CGB-4214"), body("LEG-4164"))
    assert answer["flight_left"]["before"]["kg_over"] == 300 and answer["flight_left"]["after"]["kg_free"] == 600
    assert answer["flight_moved_to"]["before"]["kg_free"] == 3400 and answer["flight_moved_to"]["after"]["kg_free"] == 2500
    assert answer["booking"]["flight_id"] == "LEG-4164" and answer["standing_by_item"]["Load on the flight"] == "clear"
    assert answer["move"]["by"] == "Ines Corrow" and answer["move"]["on"] == "2026-11-30"
    assert load(client, "CGB-4202")["standing"] == "clear" and load(client, "CGB-4202")["facts"]["booked_kg"] == 2800
    assert "LEG-4164" in get(client, "cargo-bookings/CGB-4214/exception-review")["added_by_the_system"]["headline"]
    assert {k: v for k, v in store.data["op_cargo_bookings"].items() if k != "CGB-4214"} == others


def test_every_read_of_the_cargo_booked_gives_the_same_figure_after_a_move(client, store):
    review(client, "CGB-4214")
    accepted(client, path("CGB-4214"), body("LEG-4164"))
    flights = {f["id"]: f for f in get(client, "cargo-enquiries/CQE-5301/quote-inputs")["added_by_the_system"]["flights"]}
    assert flights["LEG-4142"]["booked_kg"] == 2800 and flights["LEG-4164"]["booked_kg"] == 900
    cases = {c["id"]: c for c in get(client, "recovery-cases")["items"]}
    assert cases["LEG-4142"]["booked_cargo_kg"] == 2800
    assert {k: v["booked_cargo_kg"] for k, v in cases.items() if k != "LEG-4142"} == {
        "LEG-4141": 3400, "LEG-4143": 420, "LEG-4145": None}
    assert "2,800 kg of cargo booked" in get(client, "flights/LEG-4142/recovery-options")["added_by_the_system"]["headline"]


@pytest.mark.parametrize("bid, to, says", [
    ("CGB-4214", "LEG-4162", ("CGR-2", "900 kg", "840 kg free", "60 kg short")),
    ("CGB-4214", "LEG-4142", ("on LEG-4142 already",)),
    ("CGB-4214", "LEG-4141", ("CGR-1", "not later than LEG-4142")),
    ("CGB-4203", "LEG-4164", ("CGR-3", "cargo aircraft only")),
    ("CGB-4203", "LEG-4115", ("CGR-3", "cargo aircraft only")),
    ("CGB-4205", "LEG-4144", ("CGR-1", "not later than LEG-4145")),
    ("CGB-4212", "LEG-4143", ("CGR-1", "Tallowby Airport", "Ostravale Airport")),
    ("CGB-4204", "LEG-4145", ("CGR-2", "CGB-4205 has no weight recorded")),
])
def test_a_move_a_rule_forbids_is_refused(client, store, bid, to, says):
    review(client, bid)
    refused(client, store, path(bid), body(to), *says, "Nothing was moved.")


def test_a_flight_that_leaves_at_the_same_minute_is_not_later(client, store):
    review(client, "CGB-4214")
    flights = store.data["op_flights"]
    flights["LEG-4164"]["scheduled_departure"] = flights["LEG-4142"]["scheduled_departure"]
    refused(client, store, path("CGB-4214"), body("LEG-4164"), "CGR-1", "which is not later than LEG-4142")


def test_a_booking_with_no_weight_is_refused_on_a_flight_that_would_take_it(client, store):
    review(client, "CGB-4202")
    store.data["op_cargo_bookings"]["CGB-4202"]["weight_kg"] = None
    refused(client, store, path("CGB-4202"), body("LEG-4164"), "CGR-2", "no weight is recorded on the booking")


def test_exactly_the_capacity_is_allowed_and_one_kilogram_over_is_refused(client, store):
    for bid in ("CGB-4213", "CGB-4214", "CGB-4201", "CGB-4212"):
        review(client, bid)
    accepted(client, path("CGB-4213"), body("LEG-4164"))
    accepted(client, path("CGB-4214"), body("LEG-4164"))
    answer = accepted(client, path("CGB-4201"), body("LEG-4164"))
    assert answer["flight_moved_to"]["after"]["booked_kg"] == 3400 and "exactly the capacity" in answer["message"]
    refused(client, store, path("CGB-4212"), body("LEG-4164"), "0 kg free", "800 kg short")
    record = store.data["op_cargo_bookings"]["CGB-4212"]
    record["weight_kg"] = 841
    refused(client, store, path("CGB-4212"), body("LEG-4162"), "840 kg free", "1 kg short")
    record["weight_kg"] = 840
    assert accepted(client, path("CGB-4212"), body("LEG-4162"))["flight_moved_to"]["after"]["kg_free"] == 0


def test_a_second_move_needs_a_review_saved_after_the_first(client, store):
    assert [review(client, "CGB-4212"), review(client, "CGB-4212")] == [1, 2]
    accepted(client, path("CGB-4212"), body("LEG-4162"))
    refused(client, store, path("CGB-4212"), body("LEG-4162"), "on LEG-4162 already")
    for version in (1, 2):
        refused(client, store, path("CGB-4212"), body("LEG-4164", version), "CGR-4", "from LEG-4141 to LEG-4162")
    refused(client, store, path("CGB-4212"), body("LEG-4164", 3), "no saved cargo exception review with version 3")
    assert review(client, "CGB-4212") == 3
    answer = accepted(client, path("CGB-4212"), body("LEG-4164", 3))
    assert [(m["from_flight"], m["to_flight"]) for m in answer["booking"]["moves"]] == [
        ("LEG-4141", "LEG-4162"), ("LEG-4162", "LEG-4164")]


def test_the_review_read_gives_the_moves_and_says_so(client):
    review(client, "CGB-4214")
    answer = accepted(client, path("CGB-4214"), body("LEG-4164"))
    assert get(client, "cargo-bookings/CGB-4214/exception-review")["moves"] == [answer["move"]]
    said = client.get("/operations/openapi.json").json()["paths"]["/cargo-bookings/{booking_id}/exception-review"]["get"]["description"]
    assert "its moves (each with the flight it left and the flight it was moved to, who moved it and on which day)" in said


def test_a_flight_or_a_booking_that_is_closed_is_refused(client, store):
    review(client, "CGB-4214")
    flights = store.data["op_flights"]
    for status in ("cancelled", "delayed", "departed"):
        flights["LEG-4164"]["status"] = status
        refused(client, store, path("CGB-4214"), body("LEG-4164"), "CGR-1", f"is {status}, not scheduled")
    flights["LEG-4164"]["status"] = "scheduled"
    for status in ("departed", "arrived", "diverted"):
        flights["LEG-4142"]["status"] = status
        refused(client, store, path("CGB-4214"), body("LEG-4164"), "LEG-4142, which has left", "CGR-1")
    flights["LEG-4142"]["status"] = "scheduled"
    store.data["op_cargo_bookings"]["CGB-4214"]["status"] = "cancelled"
    refused(client, store, path("CGB-4214"), body("LEG-4164"), "CGB-4214 is cancelled")


def test_a_move_without_a_saved_review_or_on_an_odd_input_is_refused(client, store):
    refused(client, store, path("CGB-4214"), body("LEG-4164"), "none is saved")
    review(client, "CGB-4214")
    for version in (2, 10 ** 30):
        refused(client, store, path("CGB-4214"), body("LEG-4164", version), "the one version saved is 1")
    for to in ("LEG-4999", "x" * 500, "2026-02-30T25:00Z"):
        refused(client, store, path("CGB-4214"), body(to), "No flight with id", status=404)
    r = client.post(path("CGB-4214"), headers={**H, "Content-Type": "application/json"},  # half a character
                    content=json.dumps(body("\ud800-LEG")))
    assert r.status_code == 404 and r.json()["applied"] is False
    for bid in ("CGB-4299", "%20", "CGB-4214;"):
        refused(client, store, path(bid), body("LEG-4164"), "No cargo booking with id", status=404)
    for wrong in ({"to_flight": " \u00a0"}, {"to_flight": None}, {"to_flight": 4164}, {"weight_kg": 1}):
        refused(client, store, path("CGB-4214"), {**body("LEG-4164"), **wrong}, status=422)
    accepted(client, path("cgb-4214"), body(" leg-4164 "))


def test_the_rules_are_listed(client):
    got = get(client, "cargo-move-rules")
    assert [r["id"] for r in got["items"]] == ["CGR-1", "CGR-2", "CGR-3", "CGR-4"]


def test_the_cases_hold_on_every_date(client, store):
    for day in DAYS:
        set_day(store, day)
        for bid in ("CGB-4214", "CGB-4203", "CGB-4212", "CGB-4204"):
            review(client, bid)
        refused(client, store, path("CGB-4214"), body("LEG-4162"), "60 kg short")
        refused(client, store, path("CGB-4203"), body("LEG-4164"), "CGR-3")
        refused(client, store, path("CGB-4212"), body("LEG-4143"), "CGR-1")
        refused(client, store, path("CGB-4204"), body("LEG-4145"), "CGR-2")
        answer = accepted(client, path("CGB-4214"), body("LEG-4164"))
        assert answer["flight_left"]["after"]["kg_free"] == 600 and answer["move"]["on"] == day.isoformat(), day


def test_the_arrival_gives_enquiries_at_a_weight_break_and_over_a_dangerous_goods_limit(client):
    made = [client.post("/admin/simulate/cargo-enquiry", headers=H).json()["item_id"] for _ in range(3)]
    assert made == ["CQE-5370", "CQE-5371", "CQE-5372"]
    first, second = (get(client, f"cargo-enquiries/{x}/quote-inputs") for x in made[:2])
    assert first["received_on"] == date(2026, 11, 30).isoformat()
    assert "We have 5 pieces of gear wheels, 500 kg in total, each piece 100 x 80 x 60 cm." in first["added_by_the_system"]["sentences"]
    assert 500 in [b["from_kg"] for b in first["added_by_the_system"]["tariff"][0]["breaks"]]
    limit = {g["un_number"]: g["passenger_aircraft_limit_kg"] for g in second["added_by_the_system"]["dangerous_goods"]}
    assert limit["UN1263"] == 60 and "61 kg in total" in second["text"]
