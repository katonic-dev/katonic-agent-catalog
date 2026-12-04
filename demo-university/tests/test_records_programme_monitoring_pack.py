"""The records system, the part Annual Programme Monitoring Pack reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "APM-7401": {
        "PMR-1": "counts given",
        "PMR-2": "counts given",
        "PMR-3": "counts given",
        "PMR-4": "counts given",
        "PMR-5": "actions done"
    },
    "APM-7402": {
        "PMR-1": "counts given",
        "PMR-2": "small numbers",
        "PMR-3": "counts given",
        "PMR-4": "counts given",
        "PMR-5": "actions open"
    },
    "APM-7403": {
        "PMR-1": "counts given",
        "PMR-2": "counts given",
        "PMR-3": "small numbers",
        "PMR-4": "no data",
        "PMR-5": "actions done"
    },
    "APM-7404": {
        "PMR-1": "counts given",
        "PMR-2": "counts given",
        "PMR-3": "no data",
        "PMR-4": "counts given",
        "PMR-5": "actions open"
    },
    "APM-7405": {
        "PMR-1": "counts given",
        "PMR-2": "counts given",
        "PMR-3": "counts given",
        "PMR-4": "counts given",
        "PMR-5": "actions done"
    }
}


def review(client, ident):
    return client.get("/records/monitoring/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/records/monitoring/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['PMR-1', 'PMR-2', 'PMR-3', 'PMR-4', 'PMR-5', 'PMR-6']


def test_a_monitoring_review_not_held_is_a_404(client):
    r = client.get("/records/monitoring/%s/review" % "APM-7499", headers=H)
    assert r.status_code == 404 and "No monitoring review with id APM-7499." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/records/monitoring/%s/review" % "APM-7401", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'counts given'}],
            "proposal": 'for the programme leader, the pack ready for commentary', "summary": "", "drafted_by": "test"}
    saved = client.post("/records/monitoring/%s/packs" % "APM-7401", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/records/monitoring/%s/packs" % "APM-7401", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/records/monitoring/%s/review" % "APM-7401", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/records/monitoring/%s/packs" % "APM-7401", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
