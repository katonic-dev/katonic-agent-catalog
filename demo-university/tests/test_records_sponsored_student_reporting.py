"""The records system, the part Sponsored Student Reporting Duty List reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "SPS-7001": {
        "SPE-7011": "report due",
        "SPE-7012": "overdue",
        "SPE-7013": "not reportable"
    },
    "SPS-7002": {
        "SPE-7021": "reported",
        "SPE-7022": "cannot tell"
    },
    "SPS-7003": {
        "SPE-7031": "report due"
    },
    "SPS-7004": {
        "SPE-7041": "reported late"
    },
    "SPS-7005": {
        "SPE-7051": "not reportable"
    }
}


def review(client, ident):
    return client.get("/records/sponsorship/reviews/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/records/sponsorship/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['SPD-1', 'SPD-2', 'SPD-3', 'SPD-4']


def test_a_reporting_review_not_held_is_a_404(client):
    r = client.get("/records/sponsorship/reviews/%s/review" % "SPS-7099", headers=H)
    assert r.status_code == 404 and "No reporting review with id SPS-7099." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/records/sponsorship/reviews/%s/review" % "SPS-7001", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'report due'}],
            "proposal": 'for the sponsor compliance officer, nothing to report', "summary": "", "drafted_by": "test"}
    saved = client.post("/records/sponsorship/reviews/%s/lists" % "SPS-7001", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/records/sponsorship/reviews/%s/lists" % "SPS-7001", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/records/sponsorship/reviews/%s/review" % "SPS-7001", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/records/sponsorship/reviews/%s/lists" % "SPS-7001", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
