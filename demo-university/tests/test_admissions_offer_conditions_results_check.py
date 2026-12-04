"""The admissions system, the part Offer Conditions Results Check reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "OFC-6501": {
        "C1": "met",
        "C2": "met",
        "C3": "met"
    },
    "OFC-6502": {
        "C1": "not met",
        "C2": "met"
    },
    "OFC-6503": {
        "C1": "met",
        "C2": "still awaited",
        "C3": "still awaited"
    },
    "OFC-6504": {
        "C1": "met",
        "C2": "not met"
    },
    "OFC-6505": {
        "C1": "cannot tell",
        "C2": "not met"
    }
}


def review(client, ident):
    return client.get("/admissions/offers/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/admissions/offers/condition-rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['OCR-1', 'OCR-2', 'OCR-3', 'OCR-4']


def test_a_conditional_offer_not_held_is_a_404(client):
    r = client.get("/admissions/offers/%s/review" % "OFC-6599", headers=H)
    assert r.status_code == 404 and "No conditional offer with id OFC-6599." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/admissions/offers/%s/review" % "OFC-6501", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'met'}],
            "proposal": 'for the admissions officer, every condition is met', "summary": "", "drafted_by": "test"}
    saved = client.post("/admissions/offers/%s/checks" % "OFC-6501", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/admissions/offers/%s/checks" % "OFC-6501", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/admissions/offers/%s/review" % "OFC-6501", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/admissions/offers/%s/checks" % "OFC-6501", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
