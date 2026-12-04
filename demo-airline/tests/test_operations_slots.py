"""The operations system, the part of Slot Usage Report: each slot-coordinated station's slot series measured against
the usage threshold. The right answers of scenarios/operations.md proved against the service."""
from conftest import H


def read(client, station, status=200):
    r = client.get(f"/operations/stations/{station}/slot-usage", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def standings(client, station):
    return read(client, station)["added_by_the_system"]["standing_by_item"]


def test_each_station_gives_the_standings_of_its_scenario(client):
    assert set(standings(client, "STN-11").values()) == {"kept"}
    assert standings(client, "STN-12") == {"SLS-7111 Wrenmoor 101": "at risk", "SLS-7112 Wrenmoor 102": "kept"}
    assert standings(client, "STN-14") == {"SLS-7121 Wrenmoor 301": "cannot tell", "SLS-7122 Wrenmoor 302": "kept"}


def test_exactly_eighty_percent_keeps_the_series(client):
    rows = {r["source"]: r for r in read(client, "STN-11")["added_by_the_system"]["rows"]}
    assert "Exactly the 80%, which keeps it." in rows["SLS-7103"]["sentence"]
    rows = {r["source"]: r for r in read(client, "STN-14")["added_by_the_system"]["rows"]}
    assert rows["SLS-7122"]["facts"]["slots_used"] == 5


def test_at_risk_comes_first(client):
    rows = read(client, "STN-12")["added_by_the_system"]["rows"]
    assert [r["standing"] for r in rows] == ["at risk", "kept"]


def test_a_station_not_held_or_not_coordinated_answers_404(client):
    assert read(client, "STN-99", 404)["detail"].startswith("No station with id STN-99.")
    assert "is not slot coordinated" in read(client, "STN-13", 404)["detail"]


def test_the_series_are_listed(client):
    assert client.get("/operations/slot-series", headers=H).json()["count"] == 7


def test_a_draft_is_saved_and_changes_nothing(client):
    before = read(client, "STN-12")
    body = {"rows": [{"item": "SLS-7111 Wrenmoor 101", "what_the_records_show": "x", "mark": "at risk"}],
            "proposal": "for the network planner, slot series at risk", "summary": "s"}
    r = client.post("/operations/stations/STN-12/slot-usage-reports", json=body, headers=H)
    assert r.status_code == 200 and r.json()["draft"]["version"] == 1, r.text
    after = read(client, "STN-12")
    assert after["drafts_on_file"] == {"slot_usage_reports": 1}
    assert after["added_by_the_system"] == before["added_by_the_system"]
    bad = dict(body, proposal="hand back the slot")
    assert client.post("/operations/stations/STN-12/slot-usage-reports", json=bad, headers=H).status_code == 422
