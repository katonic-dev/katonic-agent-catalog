"""The passenger system, the declaration of a bag as lost: on day 21 and not before, once, and with the tracing record a
claim for the bag needs. The right answers of scenarios/passenger.md proved against the service."""
import copy
from datetime import date, timedelta

import pytest

from change_checks import accepted, refused, set_day
from passenger_steps import DAYS, declare, read, save, status


def test_a_bag_on_day_21_is_declared_lost_and_leaves_the_list(client, store):
    save(client, "STN-11")
    others = copy.deepcopy({k: v for k, v in store.data["ps_bag_files"].items() if k != "DBF-8102"})
    a = accepted(client, *declare("DBF-8102"))
    assert a["file"]["status"] == "declared lost" and a["file"]["declaration"] == {
        "by": "Beatrix Holloway", "on": "2026-11-30", "draft_version": 1}
    assert a["tracing_record"] == {
        "tag": "400202", "flight_id": None, "flight_number": "Wrenmoor 316", "status": "declared lost", "delivered_on": None,
        "declared_lost_on": "2026-11-30", "events": [{"on": "2026-11-30", "text": "No bag found by day 21 from the report; declared lost."}]}
    items = read(client, "/stations/STN-11/bag-follow-up")["added_by_the_system"]["standing_by_item"]
    assert not any(k.startswith("DBF-8102") for k in items) and len(items) == 3
    assert {k: v for k, v in store.data["ps_bag_files"].items() if k != "DBF-8102"} == others
    listed = next(x for x in read(client, "/bag-files")["items"] if x["id"] == "DBF-8102")
    assert listed["declaration"] == a["file"]["declaration"]
    said = client.get("/passenger/openapi.json").json()["paths"]["/bag-files"]["get"]["description"]
    assert "declaration (who declared the bag lost, on which day and on which version of the saved follow-up list)" in said
    refused(client, store, *declare("DBF-8102"), "The bag of DBF-8102 was declared lost by Beatrix Holloway on 30 Nov 2026")


@pytest.mark.parametrize("fid, station, says", [
    ("DBF-8104", "STN-11", "from day 21 (TR-4)"), ("DBF-8101", "STN-11", "TR-3"), ("DBF-8111", "STN-12", "TR-3"),
    ("DBF-8105", "STN-11", "DBF-8105 is closed"), ("DBF-8121", "STN-14", "the day the bag was reported is not recorded")])
def test_a_bag_not_due_is_not_declared_lost(client, store, fid, station, says):
    save(client, station)
    refused(client, store, *declare(fid), says)


def test_a_declaration_needs_the_list_of_its_own_station(client, store):
    refused(client, store, *declare("DBF-8102"), "STN-11 has no saved bag follow-up list with version 1: none is saved")
    save(client, "STN-12")
    refused(client, store, *declare("DBF-8102"), "STN-11 has no saved bag follow-up list")
    save(client, "STN-11")
    refused(client, store, *declare("DBF-8102", 2), "the one version saved is 1")
    for odd in ("DBF-8199", "400202", "%20"):
        refused(client, store, *declare(odd), "No bag file with id", status=404)


def test_a_claim_for_the_bag_meets_the_rules_from_that_day(client, store):
    """The bag's 21 days under BG-3 count from the declaration: the last day is in time and the next is not."""
    save(client, "STN-11")
    def standings(reported):
        store.data["ps_bookings"]["BKG-5181"]["checked_bags"] = [{"tag": "400202", "flight_id": "LEG-4102"}]
        store.data["ps_baggage_claims"]["BGC-5298"] = {
            **copy.deepcopy(store.data["ps_baggage_claims"]["BGC-5204"]), "id": "BGC-5298", "booking_id": "BKG-5181",
            "flight_id": "LEG-4102", "tag": "400202", "reported_on": reported.isoformat()}
        rows = read(client, "/baggage-claims/BGC-5298/assessment")["added_by_the_system"]["rows"]
        return [r["standing"] for r in rows[:3]]
    day = date(2026, 11, 30)
    assert standings(day) == ["met", "cannot tell", "cannot tell"]
    accepted(client, *declare("DBF-8102"))
    assert standings(day) == ["met"] * 3 == standings(day + timedelta(days=21))
    assert standings(day + timedelta(days=22)) == ["met", "met", "not met"]


def test_the_declarations_stand_on_any_date(client, store):
    kept = store.settings.airline_today
    for day in DAYS:
        set_day(store, day)
        for station in ("STN-11", "STN-12", "STN-14"):
            save(client, station)
        for fid in ("DBF-8101", "DBF-8103", "DBF-8104", "DBF-8105", "DBF-8111", "DBF-8112", "DBF-8121"):
            assert status(client, declare(fid)) == 409, (day, fid)
        assert accepted(client, *declare("DBF-8102"))["tracing_record"]["declared_lost_on"] == day.isoformat()
        assert status(client, declare("DBF-8102")) == 409, day
    store.settings.airline_today = kept
