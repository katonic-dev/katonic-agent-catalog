"""The admissions system, the part Applicant Enquiry Reply reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "AEQ-6801": {
        "AET-1": "pending a decision",
        "AET-2": "explained",
        "AET-3": "explained",
        "AET-4": "explained"
    },
    "AEQ-6802": {
        "AET-1": "pending a decision",
        "AET-2": "explained",
        "AET-3": "explained",
        "AET-4": "explained"
    },
    "AEQ-6803": {
        "AET-1": "cannot tell",
        "AET-2": "explained",
        "AET-3": "explained",
        "AET-4": "cannot tell"
    },
    "AEQ-6804": {
        "AET-1": "pending a decision",
        "AET-2": "explained",
        "AET-3": "explained",
        "AET-4": "explained"
    },
    "AEQ-6805": {
        "AET-1": "pending a decision",
        "AET-2": "explained",
        "AET-3": "explained",
        "AET-4": "explained"
    },
    "AEQ-6806": {
        "AET-1": "pending a decision",
        "AET-2": "explained",
        "AET-3": "explained",
        "AET-4": "explained"
    }
}


def review(client, ident):
    return client.get("/admissions/enquiries/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/admissions/enquiries/topics", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['AET-1', 'AET-2', 'AET-3', 'AET-4']


def test_a_applicant_enquiry_not_held_is_a_404(client):
    r = client.get("/admissions/enquiries/%s/review" % "AEQ-6899", headers=H)
    assert r.status_code == 404 and "No applicant enquiry with id AEQ-6899." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/admissions/enquiries/%s/review" % "AEQ-6801", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'explained'}],
            "proposal": 'for the admissions officer, the draft reply is ready to check', "summary": "", "drafted_by": "test"}
    saved = client.post("/admissions/enquiries/%s/replies" % "AEQ-6801", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/admissions/enquiries/%s/replies" % "AEQ-6801", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/admissions/enquiries/%s/review" % "AEQ-6801", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/admissions/enquiries/%s/replies" % "AEQ-6801", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
