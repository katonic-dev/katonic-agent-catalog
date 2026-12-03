"""The passenger system: the bookings with their journeys and rebookings."""
from conftest import H


def test_a_booking_holds_its_journey_and_its_rebookings(client):
    b = client.get("/passenger/bookings/bkg-5103", headers=H).json()
    assert b["id"] == "BKG-5103" and b["party_size"] == 3 and b["segments"] == ["LEG-4101", "LEG-4111"]
    assert b["rebookings"][0]["onto"] == ["LEG-4113", "LEG-4112"] and b["rebookings"][0]["seats_confirmed"] == 3


def test_the_bookings_of_a_flight(client):
    found = client.get("/passenger/bookings?flight_id=LEG-4102", headers=H).json()
    assert [b["id"] for b in found["items"]] == ["BKG-5111", "BKG-5112", "BKG-5113", "BKG-5114", "BKG-5115"]


def test_a_booking_not_held_answers_404(client):
    r = client.get("/passenger/bookings/BKG-9999", headers=H)
    assert r.status_code == 404 and "BKG-9999" in r.json()["detail"]
