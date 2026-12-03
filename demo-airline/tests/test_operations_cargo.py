"""The operations system, the part of Cargo Booking Exception Review: the cargo bookings and their four checks. The right
answers of scenarios/operations.md proved against the service."""
from conftest import H


def read(client, bid, status=200):
    r = client.get(f"/operations/cargo-bookings/{bid}/exception-review", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, bid):
    return list(read(client, bid)["added_by_the_system"]["standing_by_item"].values())


NA = "does not apply"


def test_each_booking_gives_the_standings_of_its_scenario(client):
    assert standings(client, "CGB-4201") == ["clear", "clear", NA, "clear"]
    assert standings(client, "CGB-4202") == ["clear", "exception", NA, "clear"]
    assert standings(client, "CGB-4203") == ["clear", "clear", "exception", "clear"]
    assert standings(client, "CGB-4204") == ["clear", "clear", NA, "exception"]
    assert standings(client, "CGB-4205") == ["cannot tell", "cannot tell", NA, "clear"]


def test_a_load_of_exactly_the_capacity_is_within_it(client):
    row = read(client, "CGB-4201")["added_by_the_system"]["rows"][1]
    assert row["facts"] == {"capacity_kg": 3400, "booked_kg": 3400}
    assert "exactly the capacity, which is within it" in row["sentence"]


def test_a_load_over_the_capacity_counts_every_booking_on_the_flight(client):
    row = read(client, "CGB-4202")["added_by_the_system"]["rows"][1]
    assert row["facts"]["booked_kg"] == 3700 and row["source"] == "LEG-4142, CGB-4202, CGB-4213 and CGB-4214"


def test_a_missing_weight_leaves_the_load_untold(client):
    row = read(client, "CGB-4205")["added_by_the_system"]["rows"][1]
    assert row["facts"]["without_weight"] == ["CGB-4205"] and "booked_kg" not in row["facts"]


def test_a_booking_not_held_answers_404(client):
    assert read(client, "CGB-4299", 404)["detail"] == (
        "No cargo booking with id CGB-4299. The operations system holds no cargo booking with that id. Nothing else was "
        "looked up and nothing was saved.")


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "CGB-4202")
    body = {"rows": [{"item": "Load on the flight", "what_the_records_show": "x", "mark": "exception"}],
            "proposal": "for the cargo duty manager, a booking exception to resolve", "summary": "s"}
    r = client.post("/operations/cargo-bookings/CGB-4202/exception-reviews", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "CGB-4202")
    assert after["drafts_on_file"] == {"cargo_exception_reviews": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    assert after["status"] == "booked" and after["flight_id"] == "LEG-4142"
