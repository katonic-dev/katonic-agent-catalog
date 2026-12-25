"""The operations system: stations, the fleet and the flights. The right answers of scenarios/operations.md proved
against the service. The parts of each agent are proved in test_operations_<part>.py."""
from conftest import H

BASE_OPS = {"list_stations", "get_station", "list_aircraft", "get_aircraft", "list_flights", "get_flight"}


def get(client, path, status=200):
    r = client.get(f"/operations{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_the_base_operations_are_there(client):
    doc = client.get("/operations/openapi.json").json()
    ops = {op["operationId"] for item in doc["paths"].values() for op in item.values()}
    assert BASE_OPS <= ops


def test_the_stations_with_slots_curfews_and_distances(client):
    b = get(client, "/stations")
    stations = {s["id"]: s for s in b["items"]}
    assert list(stations) == [f"STN-{n}" for n in range(11, 17)]
    home = stations["STN-11"]
    assert home["kind"] == "home base" and home["minimum_connection_minutes"] == 45
    assert home["curfew"]["from"] == "23:30" and home["curfew"]["to"] == "06:00"
    assert stations["STN-13"]["slot_coordinated"] is False and stations["STN-16"]["distance_km_from_home"] == 3900


def test_the_fleet(client):
    fleet = {a["id"]: a for a in get(client, "/aircraft")["items"]}
    assert len(fleet) == 6 and fleet["ACF-301"]["name"] == "Kittiwake" and fleet["ACF-305"]["cargo_capacity_kg"] == 900


def test_a_flight_is_read_with_its_times_written_out(client):
    f = get(client, "/flights/leg-4001")
    assert f["id"] == "LEG-4001" and f["flight_number"] == "Wrenmoor 101"
    worked = f["added_by_the_system"]
    assert worked["origin_name"] == "Marlow Reach Airport" and worked["destination_name"] == "Port Ilvane City Airport"
    assert worked["scheduled_departure_written_out"] == "27 Nov 2026 at 07:10"


def test_a_search_matches_any_word_and_an_empty_one_says_what_was_looked_for(client):
    found = get(client, "/flights?aircraft_id=ACF-302")
    assert {f["id"] for f in found["items"]} >= {"LEG-4003", "LEG-4004"}
    none = get(client, "/flights?q=zebra")
    assert none["count"] == 0 and none["sentence"] == ("Looked for: any of the words zebra. The operations system holds no "
                                                       "flight that matches.")


def test_an_id_not_held_is_a_404_that_writes_out_the_id(client):
    b = get(client, "/flights/LEG-4999", 404)
    assert b["detail"] == ("No flight with id LEG-4999. The operations system holds no flight with that id. Nothing else "
                           "was looked up and nothing was saved.")
    assert get(client, "/stations/STN-99", 404)["applied"] is False
    assert get(client, "/aircraft/ACF-399", 404)["detail"].startswith("No aircraft with id ACF-399.")


def test_an_aircraft_flies_one_flight_at_a_time(client):
    flown: dict = {}
    for f in get(client, "/flights")["items"]:
        if f["status"] != "cancelled":
            flown.setdefault(f["aircraft_id"], []).append(
                (f["actual_departure"] or f["scheduled_departure"], f["actual_arrival"] or f["scheduled_arrival"], f["id"]))
    for aircraft, legs in flown.items():
        legs.sort()
        for before, after in zip(legs, legs[1:]):
            assert before[1] <= after[0], (aircraft, before, after)
