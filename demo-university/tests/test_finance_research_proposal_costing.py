"""The finance system, the part Research Proposal Costing Check reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "RPP-7701": {
        "RPP-7701 L1": "costed to the rules",
        "RPP-7701 L2": "costed to the rules",
        "RPP-7701 L3": "costed to the rules"
    },
    "RPP-7702": {
        "RPP-7702 L1": "not costed to the rules",
        "RPP-7702 L2": "costed to the rules",
        "RPP-7702 L3": "not costed to the rules"
    },
    "RPP-7703": {
        "RPP-7703 L1": "costed to the rules",
        "RPP-7703 L2": "not eligible",
        "RPP-7703 L3": "costed to the rules",
        "RPP-7703 L4": "costed to the rules"
    },
    "RPP-7704": {
        "RPP-7704 L1": "costed to the rules",
        "RPP-7704 L2": "cannot tell",
        "RPP-7704 L3": "cannot tell"
    },
    "RPP-7705": {
        "RPP-7705 L1": "costed to the rules",
        "RPP-7705 L2": "costed to the rules",
        "RPP-7705 L3": "costed to the rules"
    }
}


def review(client, ident):
    return client.get("/finance/proposals/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/finance/proposals/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['RPR-1', 'RPR-2', 'RPR-3', 'RPR-4']


def test_a_grant_proposal_not_held_is_a_404(client):
    r = client.get("/finance/proposals/%s/review" % "RPP-7799", headers=H)
    assert r.status_code == 404 and "No grant proposal with id RPP-7799." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/finance/proposals/%s/review" % "RPP-7701", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'costed to the rules'}],
            "proposal": 'for the research office, every line costed to the rules', "summary": "", "drafted_by": "test"}
    saved = client.post("/finance/proposals/%s/checks" % "RPP-7701", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/finance/proposals/%s/checks" % "RPP-7701", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/finance/proposals/%s/review" % "RPP-7701", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/finance/proposals/%s/checks" % "RPP-7701", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
