"""The timetabling system, the part Exam Adjustment Arrangement List reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "EAD-7301": {
        "EAJ-7311": "provided",
        "EAJ-7312": "provided"
    },
    "EAD-7302": {
        "EAJ-7321": "not provided",
        "EAJ-7322": "not provided"
    },
    "EAD-7303": {
        "EAJ-7331": "cannot tell",
        "EAJ-7332": "provided"
    },
    "EAD-7304": {
        "EAJ-7341": "not yet approved",
        "EAJ-7342": "not provided"
    },
    "EAD-7305": {
        "EAJ-7351": "provided"
    }
}


def review(client, ident):
    return client.get("/timetabling/adjustments/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/timetabling/adjustments/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['EAR-1', 'EAR-2', 'EAR-3', 'EAR-4']


def test_a_adjustment_list_not_held_is_a_404(client):
    r = client.get("/timetabling/adjustments/%s/review" % "EAD-7399", headers=H)
    assert r.status_code == 404 and "No adjustment list with id EAD-7399." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/timetabling/adjustments/%s/review" % "EAD-7301", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'provided'}],
            "proposal": 'for the exams officer, every arrangement provided', "summary": "", "drafted_by": "test"}
    saved = client.post("/timetabling/adjustments/%s/lists" % "EAD-7301", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/timetabling/adjustments/%s/lists" % "EAD-7301", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/timetabling/adjustments/%s/review" % "EAD-7301", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/timetabling/adjustments/%s/lists" % "EAD-7301", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
