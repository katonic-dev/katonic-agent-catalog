"""The records system, the part Module Registration Prerequisite Check reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "MRQ-6601": {
        "MOD-302": "held",
        "MRR-2": "no clash",
        "MRR-3": "places left"
    },
    "MRQ-6602": {
        "MOD-302": "missing",
        "MRR-2": "clash",
        "MRR-3": "places left"
    },
    "MRQ-6603": {
        "MOD-301": "cannot tell",
        "MRR-2": "no clash",
        "MRR-3": "places left"
    },
    "MRQ-6604": {
        "MOD-301": "held",
        "MRR-2": "no clash",
        "MRR-3": "places left"
    },
    "MRQ-6605": {
        "MOD-304": "held",
        "MOD-312": "missing",
        "MRR-2": "no clash",
        "MRR-3": "full"
    }
}


def review(client, ident):
    return client.get("/records/registration/requests/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/records/registration/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['MRR-1', 'MRR-2', 'MRR-3']


def test_a_module_registration_request_not_held_is_a_404(client):
    r = client.get("/records/registration/requests/%s/review" % "MRQ-6699", headers=H)
    assert r.status_code == 404 and "No module registration request with id MRQ-6699." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/records/registration/requests/%s/review" % "MRQ-6601", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'held'}],
            "proposal": 'for the registry officer, every prerequisite held, no clash and a place left', "summary": "", "drafted_by": "test"}
    saved = client.post("/records/registration/requests/%s/checks" % "MRQ-6601", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/records/registration/requests/%s/checks" % "MRQ-6601", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/records/registration/requests/%s/review" % "MRQ-6601", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/records/registration/requests/%s/checks" % "MRQ-6601", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
