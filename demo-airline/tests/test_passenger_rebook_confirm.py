"""The passenger system, the confirmation of a rebooking: only the flight the options give, once for a booking, with the
party's seats taken. The right answers of scenarios/passenger.md proved against the service."""
import copy

import pytest

from change_checks import accepted, refused, set_day
from conftest import H
from passenger_steps import DAYS, read, rebook, save, status


def seats(store) -> dict:
    return {x["id"]: x["seats_free"] for x in store.data["ps_seats_free"]}


def options(client, flight: str) -> dict:
    return read(client, f"/flights/{flight}/rebooking-options")["added_by_the_system"]


def test_the_waiting_bookings_are_confirmed_and_leave_the_queue(client, store):
    save(client, "LEG-4151")
    other = copy.deepcopy(store.data["ps_bookings"]["BKG-5195"])
    a = accepted(client, *rebook("BKG-5181", "LEG-4151", "LEG-4161"))
    assert a["seats_left"] == 2 and a["booking"]["rebookings"] == [
        {"from_flight": "LEG-4151", "onto": ["LEG-4161"], "seats_confirmed": 4, "recorded_at": "2026-11-30",
         "confirmed_by": "Cosmo Leyland", "draft_version": 1}]
    w = options(client, "LEG-4151")
    assert w["standing_by_item"] == {"BKG-5182, party of 2": "seat found", "BKG-5183, party of 3": "seat found",
                                     "BKG-5184, party of 2": "no seat in 24 hours"}
    assert [x["booking_id"] for x in w["rebooked"]] == ["BKG-5181"]
    assert "3 bookings waiting for a new seat, 1 booking rebooked." in w["headline"]
    assert accepted(client, *rebook("BKG-5182", "LEG-4151", "LEG-4161"))["seats_left"] == 0
    a = accepted(client, *rebook("BKG-5183", "LEG-4151", "LEG-4162"))
    assert a["seats_left"] == 0
    assert (seats(store)["LEG-4161"], seats(store)["LEG-4162"], seats(store)["LEG-4164"]) == (0, 0, 30)
    assert store.data["ps_bookings"]["BKG-5195"] == other


def test_the_booking_reads_say_what_a_confirmed_rebooking_carries(client):
    paths = client.get("/passenger/openapi.json").json()["paths"]
    for path in ("/bookings", "/bookings/{booking_id}"):
        said = paths[path]["get"]["description"]
        for words in ("confirmed_by", "draft_version", "the company date with no time"):
            assert words in said, (path, words)


def test_the_order_of_the_confirmations_does_not_move_a_seat(client, store):
    """The third party confirmed first still leaves the evening flight to the two before it."""
    save(client, "LEG-4151")
    refused(client, store, *rebook("BKG-5183", "LEG-4151", "LEG-4161"), "place BKG-5183 on LEG-4162", "and not on LEG-4161")
    for bid, onto in (("BKG-5183", "LEG-4162"), ("BKG-5182", "LEG-4161"), ("BKG-5181", "LEG-4161")):
        accepted(client, *rebook(bid, "LEG-4151", onto))


def test_a_flight_after_24_hours_is_refused_with_the_figure(client, store):
    save(client, "LEG-4151")
    refused(client, store, *rebook("BKG-5184", "LEG-4151", "LEG-4164"), "BKG-5184 has no seat to confirm",
            "LEG-4164 departs 25.5 hours after LEG-4151 was due to, and the limit is 24 hours.")
    refused(client, store, *rebook("BKG-5181", "LEG-4151", "LEG-4164"), "place BKG-5181 on LEG-4161", "25.5 hours")


@pytest.mark.parametrize("onto, why", [("LEG-4115", "does not fly the route"), ("LEG-4151", "LEG-4151 is cancelled"),
                                       ("LEG-4163", "does not fly the route"), ("LEG-4162", "the earliest flight with the seats")])
def test_another_flight_than_the_one_given_is_refused(client, store, onto, why):
    save(client, "LEG-4151")
    refused(client, store, *rebook("BKG-5181", "LEG-4151", onto), "LEG-4161", why)


def test_seats_not_counted_are_not_confirmed(client, store):
    save(client, "LEG-4152")
    refused(client, store, *rebook("BKG-5191", "LEG-4152", "LEG-4163"), "The seats free on LEG-4163 Wrenmoor 111 are not counted")


def test_a_booking_is_rebooked_once_and_only_from_a_flight_it_waits_on(client, store):
    save(client, "LEG-4153")
    accepted(client, *rebook("BKG-5195", "LEG-4153", "LEG-4115"))
    refused(client, store, *rebook("BKG-5195", "LEG-4153", "LEG-4115"),
            "BKG-5195 was rebooked from LEG-4153 onto LEG-4115 by Cosmo Leyland on 30 Nov 2026")
    refused(client, store, *rebook("BKG-5101", "LEG-4101", "LEG-4113"), "BKG-5101 was rebooked from LEG-4101 onto LEG-4113 on 29 Nov 2026")
    refused(client, store, *rebook("BKG-5181", "LEG-4153", "LEG-4115"), "not waiting for a new seat from LEG-4153")
    refused(client, store, *rebook("BKG-5114", "LEG-4102", "LEG-4161"), "no booking is waiting on LEG-4102")
    accepted(client, *rebook("BKG-5196", "LEG-4153", "LEG-4115"))
    w = options(client, "LEG-4153")
    assert w["rows"] == [] and w["standings_sentence"] == "No booking is waiting for a new seat."
    assert [x["booking_id"] for x in w["rebooked"]] == ["BKG-5195", "BKG-5196"]
    assert client.get("/passenger/flights/LEG-4101/rebooking-options", headers=H).status_code == 404
    said = client.get("/passenger/openapi.json").json()["paths"]["/flights/{flight_id}/rebooking-options"]["get"]["description"]
    assert "A flight whose waiting bookings are all rebooked answers 200 with no rows and with the bookings under rebooked." in said
    assert "one that never had bookings waiting, answers 404" in said


def test_an_id_not_held_a_draft_not_saved_and_a_field_missing(client, store):
    refused(client, store, *rebook("BKG-5181", "LEG-4151", "LEG-4161"), "no saved rebooking options draft with version 1: none is saved")
    save(client, "LEG-4151")
    refused(client, store, *rebook("BKG-5181", "LEG-4151", "LEG-4161", 2), "the one version saved is 1")
    refused(client, store, *rebook("BKG-5999", "LEG-4151", "LEG-4161"), "No booking with id BKG-5999.", status=404)
    refused(client, store, *rebook("BKG-5181", "LEG-4199", "LEG-4161"), "No flight with id LEG-4199.", status=404)
    refused(client, store, *rebook("BKG-5181", "LEG-4151", "LEG-4199"), "No flight with id LEG-4199.", status=404)
    path, body = rebook("BKG-5181", "LEG-4151", "LEG-4161")
    for field in body:
        refused(client, store, path, {k: v for k, v in body.items() if k != field}, field, status=422)


def test_the_disruption_read_shows_the_rebookings(client):
    def standing():
        r = client.get("/operations/flights/LEG-4151/disruption", headers=H).json()["added_by_the_system"]["rows"]
        return [x["standing"] for x in r]
    save(client, "LEG-4151")
    assert standing() == ["not rebooked"]
    accepted(client, *rebook("BKG-5181", "LEG-4151", "LEG-4161"))
    assert standing() == ["partly rebooked"]


def test_the_rebookings_stand_on_any_date(client, store):
    kept = store.settings.airline_today
    for day in DAYS:
        set_day(store, day)
        for flight in ("LEG-4151", "LEG-4152", "LEG-4153"):
            save(client, flight)
        for step in (("BKG-5184", "LEG-4151", "LEG-4164"), ("BKG-5191", "LEG-4152", "LEG-4163")):
            assert status(client, rebook(*step)) == 409, (day, step)
        for step in (("BKG-5181", "LEG-4151", "LEG-4161"), ("BKG-5182", "LEG-4151", "LEG-4161"), ("BKG-5183", "LEG-4151", "LEG-4162"),
                     ("BKG-5195", "LEG-4153", "LEG-4115"), ("BKG-5196", "LEG-4153", "LEG-4115")):
            accepted(client, *rebook(*step))
            assert status(client, rebook(*step)) == 409, (day, step)
        assert (seats(store)["LEG-4161"], seats(store)["LEG-4162"], seats(store)["LEG-4115"]) == (0, 0, 17), day
    store.settings.airline_today = kept
