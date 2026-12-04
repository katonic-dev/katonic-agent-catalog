"""The passenger system, the part of Passenger Rebooking Options Draft: each cancelled flight's waiting bookings placed on
the earliest later flight of the route with the seats for the whole party. The right answers of scenarios/passenger.md
proved against the service."""
from conftest import H


def read(client, flight, status=200):
    r = client.get(f"/passenger/flights/{flight}/rebooking-options", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, flight):
    return read(client, flight)["added_by_the_system"]["standing_by_item"]


def test_each_flight_gives_the_standings_of_its_scenario(client):
    assert standings(client, "LEG-4151") == {"BKG-5151, party of 4": "seat found", "BKG-5152, party of 2": "seat found",
                                             "BKG-5153, party of 3": "seat found",
                                             "BKG-5154, party of 2": "no seat in 24 hours"}
    assert set(standings(client, "LEG-4152").values()) == {"cannot tell"}
    assert set(standings(client, "LEG-4153").values()) == {"seat found"}


def test_seats_are_used_in_booking_order_and_exactly_24_hours_is_within(client):
    rows = {r["source"]: r for r in read(client, "LEG-4151")["added_by_the_system"]["rows"]}
    assert rows["BKG-5151"]["facts"]["onto"] == rows["BKG-5152"]["facts"]["onto"] == "LEG-4161"
    assert rows["BKG-5153"]["facts"]["onto"] == "LEG-4162"
    assert "exactly 24 hours after, which is within" in rows["BKG-5153"]["sentence"]


def test_a_flight_after_24_hours_is_not_an_option(client):
    options = read(client, "LEG-4151")["added_by_the_system"]["options"]
    assert "LEG-4164" not in [o["flight_id"] for o in options]


def test_a_flight_not_held_or_with_no_queue_answers_404(client):
    assert read(client, "LEG-4199", 404)["detail"].startswith("No flight with id LEG-4199.")
    assert "no bookings waiting for a new seat" in read(client, "LEG-4101", 404)["detail"]


def test_the_seats_free_are_listed(client):
    assert client.get("/passenger/seats-free", headers=H).json()["count"] == 7


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "LEG-4151")
    body = {"rows": [{"item": "BKG-5154, party of 2", "what_the_records_show": "x", "mark": "no seat in 24 hours"}],
            "proposal": "for the rebooking supervisor, bookings with no seat to resolve", "summary": "s"}
    r = client.post("/passenger/flights/LEG-4151/rebooking-options-drafts", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "LEG-4151")
    assert after["drafts_on_file"] == {"rebooking_options_drafts": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="rebook the passengers")
    assert client.post("/passenger/flights/LEG-4151/rebooking-options-drafts", json=bad, headers=H).status_code == 422
