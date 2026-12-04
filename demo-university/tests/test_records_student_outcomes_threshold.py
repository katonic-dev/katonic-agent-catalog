"""The records system, the part Student Outcomes Threshold Report reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "OTR-7501": {
        "PRG-21": "at or above",
        "PRG-22": "at or above",
        "PRG-27": "too few to judge"
    },
    "OTR-7502": {
        "PRG-23": "below"
    },
    "OTR-7503": {
        "PRG-24": "cannot tell"
    },
    "OTR-7504": {
        "PRG-25": "at or above",
        "PRG-26": "below"
    },
    "OTR-7505": {
        "PRG-23": "at or above"
    }
}


def review(client, ident):
    return client.get("/records/outcomes/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/records/outcomes/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['OTH-1', 'OTH-2', 'OTH-3', 'OTH-4', 'OTH-5']


def test_a_outcome_report_not_held_is_a_404(client):
    r = client.get("/records/outcomes/%s/review" % "OTR-7599", headers=H)
    assert r.status_code == 404 and "No outcome report with id OTR-7599." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/records/outcomes/%s/review" % "OTR-7501", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'at or above'}],
            "proposal": 'for the quality committee, every programme at or above', "summary": "", "drafted_by": "test"}
    saved = client.post("/records/outcomes/%s/reports" % "OTR-7501", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/records/outcomes/%s/reports" % "OTR-7501", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/records/outcomes/%s/review" % "OTR-7501", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/records/outcomes/%s/reports" % "OTR-7501", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
