"""The network model: every figure the network section of SCENARIOS.md gives, proved against the service."""
from pathlib import Path

import pytest

from conftest import H

FIGURES = {  # device: (customers behind it, life-support usage points behind it)
    "REC-1211": (412, ["UP-4105", "UP-4117"]),
    "CB-121": (500, ["UP-4105", "UP-4117"]),
    "SEC-1214": (88, []),
    "FUS-1121": (38, ["UP-4112"]),
    "FUS-1222": (61, []),
    "REC-1311": (112, []),
    "TS-701": (0, []),
}


@pytest.mark.parametrize("device", FIGURES)
def test_customers_and_life_support_behind_each_device(client, device):
    body = client.get(f"/network/devices/{device}", headers=H).json()
    added = body["added_by_the_utility"]
    customers, life = FIGURES[device]
    assert added["customers_behind_it"] == customers
    assert sorted(added["life_support_usage_points_behind_it"]) == life


def test_a_normally_open_switch_feeds_nothing(client):
    added = client.get("/network/devices/TS-701", headers=H).json()["added_by_the_utility"]
    assert added["sentence"] == "TS-701 is a normally open switch and feeds nothing while it is open."
    assert added["transformers_fed_through_it"] == []


def test_the_path_runs_up_to_the_breaker(client):
    added = client.get("/network/devices/tx-623", headers=H).json()["added_by_the_utility"]
    assert added["path_to_the_substation"] == ["TX-623", "FUS-1213", "REC-1211", "CB-121"]


def test_the_feeders_add_up_to_the_utilitys_customers(client):
    feeders = client.get("/network/feeders", headers=H).json()["items"]
    assert len(feeders) == 5 and sum(f["customers_behind_it"] for f in feeders) == 1177


def test_headroom_figures_group_3_relies_on(client):
    for tx, headroom in (("TX-651", 149), ("TX-612", 80), ("TX-653", 114)):
        body = client.get(f"/network/devices/{tx}", headers=H).json()
        assert body["rating_kva"] - body["peak_load_kva"] == headroom


def test_usage_points_water_and_gas(client):
    up = client.get("/network/usage-points/UP-4121", headers=H).json()
    assert up["service"] == "water" and up["life_support_registered"] is True and up["connected_to"] == "WZ-21"
    zones = client.get("/network/water-zones", headers=H).json()["items"]
    assert {z["id"]: z["properties"] for z in zones} == {"WZ-21": 1240, "WZ-22": 860}
    wm804 = next(m for z in zones for m in z["mains"] if m["id"] == "WM-804")
    assert (wm804["material"], wm804["diameter_mm"], wm804["year_laid"]) == ("cast iron", 100, 1958)
    areas = client.get("/network/gas-areas", headers=H).json()["items"]
    assert [g["id"] for g in areas[0]["governors"]] == ["GOV-901", "GOV-902"]


def test_ids_not_held_answer_404_with_the_id(client):
    for path, ident in (("/network/devices/TX-699", "TX-699"), ("/network/usage-points/UP-4199", "UP-4199")):
        r = client.get(path, headers=H)
        assert r.status_code == 404 and ident in r.json()["detail"]


def test_the_network_writes_two_drafts_and_one_change(client):
    doc = client.get("/network/openapi.json").json()
    posts = [op["operationId"] for item in doc["paths"].values() for m, op in item.items() if m != "get"]
    assert posts == ["save_connection_check", "decide_connection_application", "save_loss_review"]
    pages = Path(__file__).resolve().parent.parent / "scenarios"
    for text in (doc["info"]["description"], (pages / "network.md").read_text(encoding="utf-8"),
                 (pages / "network-connections-readme.md").read_text(encoding="utf-8")):
        assert all(p in text for p in posts)
    for page in pages.glob("network*.md"):
        text = page.read_text(encoding="utf-8")
        assert "only POST" not in text and "Every operation reads" not in text, page.name
