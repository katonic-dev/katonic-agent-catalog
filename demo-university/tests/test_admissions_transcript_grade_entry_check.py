"""The admissions system, the part Transcript Grade Entry Check reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "TGE-6901": {
        "F1": "keyed",
        "F2": "keyed"
    },
    "TGE-6902": {
        "F1": "keyed",
        "F2": "keyed"
    },
    "TGE-6903": {
        "F1": "keyed",
        "F2": "keyed"
    },
    "TGE-6904": {
        "F1": "keyed"
    },
    "TGE-6905": {
        "F1": "keyed"
    }
}


def review(client, ident):
    return client.get("/admissions/transcripts/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/admissions/transcripts/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['TGR-1', 'TGR-2', 'TGR-3']


def test_a_transcript_upload_not_held_is_a_404(client):
    r = client.get("/admissions/transcripts/%s/review" % "TGE-6999", headers=H)
    assert r.status_code == 404 and "No transcript upload with id TGE-6999." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/admissions/transcripts/%s/review" % "TGE-6901", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'matches'}],
            "proposal": 'for the admissions officer, every keyed grade matches the transcript', "summary": "", "drafted_by": "test"}
    saved = client.post("/admissions/transcripts/%s/checks" % "TGE-6901", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/admissions/transcripts/%s/checks" % "TGE-6901", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/admissions/transcripts/%s/review" % "TGE-6901", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/admissions/transcripts/%s/checks" % "TGE-6901", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
