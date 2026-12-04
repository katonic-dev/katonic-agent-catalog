"""The records system, the part Student Data Return Check reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "DRT-7601": {
        "STU-24001": "passes",
        "STU-24002": "passes",
        "STU-24009": "passes"
    },
    "DRT-7602": {
        "STU-24004": "fails",
        "STU-24005": "fails",
        "STU-24019": "passes"
    },
    "DRT-7603": {
        "STU-24003": "fails",
        "STU-24011": "fails"
    },
    "DRT-7604": {
        "STU-24006": "warning",
        "STU-24016": "fails"
    },
    "DRT-7605": {
        "STU-24007": "fails",
        "STU-24008": "passes"
    }
}


def review(client, ident):
    return client.get("/records/data-returns/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/records/data-returns/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['DVR-1', 'DVR-2', 'DVR-3', 'DVR-4', 'DVR-5']


def test_a_return_check_not_held_is_a_404(client):
    r = client.get("/records/data-returns/%s/review" % "DRT-7699", headers=H)
    assert r.status_code == 404 and "No return check with id DRT-7699." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/records/data-returns/%s/review" % "DRT-7601", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'passes'}],
            "proposal": 'for the data returns officer, every record passes', "summary": "", "drafted_by": "test"}
    saved = client.post("/records/data-returns/%s/checks" % "DRT-7601", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/records/data-returns/%s/checks" % "DRT-7601", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/records/data-returns/%s/review" % "DRT-7601", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/records/data-returns/%s/checks" % "DRT-7601", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
