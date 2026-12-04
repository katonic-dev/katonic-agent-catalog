"""The finance system, the part Withdrawal Fee Liability Check reads: held to SCENARIOS.md."""
from conftest import H

EXPECTED = {
    "WDL-7801": {
        "WFR-1": "no liability",
        "WFR-2": "refund due",
        "WFR-3": "no award to return"
    },
    "WDL-7802": {
        "WFR-1": "liable",
        "WFR-2": "fee owed",
        "WFR-3": "no award to return"
    },
    "WDL-7803": {
        "WFR-1": "liable",
        "WFR-2": "settled",
        "WFR-3": "award to return"
    },
    "WDL-7804": {
        "WFR-1": "cannot tell",
        "WFR-2": "cannot tell",
        "WFR-3": "no award to return"
    },
    "WDL-7805": {
        "WFR-1": "liable",
        "WFR-2": "refund due",
        "WFR-3": "no award to return"
    }
}


def review(client, ident):
    return client.get("/finance/withdrawals/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/finance/withdrawals/rules", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['WFR-1', 'WFR-2', 'WFR-3']


def test_a_withdrawal_not_held_is_a_404(client):
    r = client.get("/finance/withdrawals/%s/review" % "WDL-7899", headers=H)
    assert r.status_code == 404 and "No withdrawal with id WDL-7899." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/finance/withdrawals/%s/review" % "WDL-7801", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'liable'}],
            "proposal": 'for the student finance officer, the account settled', "summary": "", "drafted_by": "test"}
    saved = client.post("/finance/withdrawals/%s/checks" % "WDL-7801", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/finance/withdrawals/%s/checks" % "WDL-7801", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/finance/withdrawals/%s/review" % "WDL-7801", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/finance/withdrawals/%s/checks" % "WDL-7801", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"
