"""The records system, the part Exam Board Marks Readiness Check reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "EXB-6701": {
        "MOD-302": "ready",
        "MOD-303": "ready",
        "MOD-309": "ready"
    },
    "EXB-6702": {
        "MOD-304": "marks missing",
        "MOD-305": "ready",
        "MOD-312": "not moderated"
    },
    "EXB-6703": {
        "MOD-301": "changed after moderation",
        "MOD-311": "ready"
    },
    "EXB-6704": {
        "MOD-306": "cannot tell"
    },
    "EXB-6705": {
        "MOD-307": "cannot tell",
        "MOD-308": "ready"
    }
}


def review(client, ident):
    return client.get("/records/exam-boards/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/records/exam-boards/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['EBR-1', 'EBR-2', 'EBR-3', 'EBR-4']


def test_a_exam_board_not_held_is_a_404(client):
    r = client.get("/records/exam-boards/%s/review" % "EXB-6799", headers=H)
    assert r.status_code == 404 and "No exam board with id EXB-6799." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/records/exam-boards/%s/review" % "EXB-6701", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'ready'}],
            "proposal": 'for the exam board secretary, every module ready for the board', "summary": "", "drafted_by": "test"}
    saved = client.post("/records/exam-boards/%s/checks" % "EXB-6701", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/records/exam-boards/%s/checks" % "EXB-6701", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/records/exam-boards/%s/review" % "EXB-6701", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/records/exam-boards/%s/checks" % "EXB-6701", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
