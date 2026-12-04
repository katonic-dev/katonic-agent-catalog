"""The records system, the part Graduation Requirements Audit reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "GRA-6301": {
        "GRQ-1": "met",
        "GRQ-2": "met",
        "GRQ-3": "met",
        "GRQ-4": "met"
    },
    "GRA-6302": {
        "GRQ-1": "unmet",
        "GRQ-2": "unmet",
        "GRQ-3": "met",
        "GRQ-4": "unmet"
    },
    "GRA-6303": {
        "GRQ-1": "in progress",
        "GRQ-2": "met",
        "GRQ-3": "in progress",
        "GRQ-4": "met"
    },
    "GRA-6304": {
        "GRQ-1": "cannot tell",
        "GRQ-2": "met",
        "GRQ-3": "cannot tell",
        "GRQ-4": "met"
    },
    "GRA-6305": {
        "GRQ-1": "met",
        "GRQ-2": "rules silent",
        "GRQ-3": "met",
        "GRQ-4": "met"
    }
}


def review(client, ident):
    return client.get("/records/graduation/applications/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/records/graduation/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['GRQ-1', 'GRQ-2', 'GRQ-3', 'GRQ-4']


def test_a_graduation_application_not_held_is_a_404(client):
    r = client.get("/records/graduation/applications/%s/review" % "GRA-6399", headers=H)
    assert r.status_code == 404 and "No graduation application with id GRA-6399." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/records/graduation/applications/%s/review" % "GRA-6301", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'met'}],
            "proposal": 'for the awards officer, every requirement is met', "summary": "", "drafted_by": "test"}
    saved = client.post("/records/graduation/applications/%s/audits" % "GRA-6301", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/records/graduation/applications/%s/audits" % "GRA-6301", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/records/graduation/applications/%s/review" % "GRA-6301", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/records/graduation/applications/%s/audits" % "GRA-6301", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
