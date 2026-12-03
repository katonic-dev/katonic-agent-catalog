"""The integrity system: the records as held. Each check has its cases in check_cases.py and its agent's step test."""
from conftest import H


def test_an_asset_is_read_with_its_programme_records_and_deferrals(client):
    a = client.get("/integrity/assets/AST-2207", headers=H).json()
    assert [t["task"] for t in a["programme"]] == ["IT-21", "IT-03"] and a["deferrals"][0]["deferral"] == "DEF-5161"
    assert not any(k.endswith("_drafts") for k in a)


def test_every_asset_is_listed(client):
    assert [a["id"] for a in client.get("/integrity/assets", headers=H).json()["items"]][:2] == ["AST-2201", "AST-2202"]


def test_the_rules_are_read_whole(client):
    assert [r["id"] for r in client.get("/integrity/programme-rules", headers=H).json()["items"]] == ["IP-1", "IP-2", "IP-3", "IP-4"]
    assert [r["id"] for r in client.get("/integrity/scope-rules", headers=H).json()["items"]] == ["SS-1", "SS-2", "SS-3", "SS-4"]


def test_a_shutdown_is_read_as_held(client):
    s = client.get("/integrity/shutdowns/TAR-7103", headers=H).json()
    assert s["scope_changes"][0]["scope_change"] == "SCR-7131" and len(s["items"]) == 3


def test_an_id_the_system_does_not_hold_is_named(client):
    for path, ident in (("/integrity/assets/AST-2299", "AST-2299"), ("/integrity/shutdowns/TAR-7199", "TAR-7199")):
        r = client.get(path, headers=H)
        assert r.status_code == 404 and ident in r.json()["detail"]
