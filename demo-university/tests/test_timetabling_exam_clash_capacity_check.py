"""The timetabling system, the part Exam Clash and Capacity Check reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "EXS-7201": {
        "ECR-1": "clear",
        "ECR-2": "clear",
        "ECR-3": "clear",
        "ECR-4": "clear"
    },
    "EXS-7202": {
        "ECR-1": "clash",
        "ECR-2": "clear",
        "ECR-3": "clear",
        "ECR-4": "clear"
    },
    "EXS-7203": {
        "ECR-1": "clear",
        "ECR-2": "back to back",
        "ECR-3": "over capacity",
        "ECR-4": "clear"
    },
    "EXS-7204": {
        "ECR-1": "clear",
        "ECR-2": "clear",
        "ECR-3": "clear",
        "ECR-4": "cannot tell"
    },
    "EXS-7205": {
        "ECR-1": "clear",
        "ECR-2": "clear",
        "ECR-3": "over capacity",
        "ECR-4": "clear"
    }
}


def review(client, ident):
    return client.get("/timetabling/exams/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/timetabling/exams/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['ECR-1', 'ECR-2', 'ECR-3', 'ECR-4']


def test_a_exam_timetable_not_held_is_a_404(client):
    r = client.get("/timetabling/exams/%s/review" % "EXS-7299", headers=H)
    assert r.status_code == 404 and "No exam timetable with id EXS-7299." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/timetabling/exams/%s/review" % "EXS-7201", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'clear'}],
            "proposal": 'for the exams officer, no clash found', "summary": "", "drafted_by": "test"}
    saved = client.post("/timetabling/exams/%s/checks" % "EXS-7201", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/timetabling/exams/%s/checks" % "EXS-7201", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/timetabling/exams/%s/review" % "EXS-7201", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/timetabling/exams/%s/checks" % "EXS-7201", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"


def test_every_module_is_given_with_its_title(client):
    assert review(client, "EXS-7201")["modules"][0] == {"id": "MOD-301", "name": "Structural Analysis 1",
                                                        "students_registered": 30}
    for ident in EXPECTED:
        assert all(m["name"] for m in review(client, ident)["modules"]), ident
