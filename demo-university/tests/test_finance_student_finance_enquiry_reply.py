"""The finance system, the part Student Finance Enquiry Reply reads: held to SCENARIOS.md."""
from datetime import date

from conftest import H

from uni_demo.seed_common import MONTH_NAMES
from uni_demo.seed_finance import build_finance

EXPECTED = {
    "FEQ-6401": {
        "FET-1": "explained",
        "FET-2": "explained",
        "FET-3": "explained",
        "FET-4": "pending a decision"
    },
    "FEQ-6402": {
        "FET-1": "explained",
        "FET-2": "records disagree",
        "FET-3": "explained",
        "FET-4": "explained"
    },
    "FEQ-6403": {
        "FET-1": "explained",
        "FET-2": "explained",
        "FET-3": "records disagree",
        "FET-4": "cannot tell"
    },
    "FEQ-6404": {
        "FET-1": "explained",
        "FET-2": "explained",
        "FET-3": "explained",
        "FET-4": "pending a decision"
    },
    "FEQ-6405": {
        "FET-1": "explained",
        "FET-2": "explained",
        "FET-3": "records disagree",
        "FET-4": "cannot tell"
    },
    "FEQ-6406": {
        "FET-1": "explained",
        "FET-2": "explained",
        "FET-3": "explained",
        "FET-4": "cannot tell"
    }
}


def review(client, ident):
    return client.get("/finance/enquiries/%s/review" % ident, headers=H).json()["added_by_the_university"]


def test_every_case_gives_the_standings_of_the_scenarios_page(client):
    for ident, standings in EXPECTED.items():
        assert review(client, ident)["standing_by_item"] == standings, ident


def test_the_rules_are_listed(client):
    body = client.get("/finance/enquiries/topics", headers=H).json()
    assert [r["id"] for r in body["items"]] == ['FET-1', 'FET-2', 'FET-3', 'FET-4']


def test_a_finance_enquiry_not_held_is_a_404(client):
    r = client.get("/finance/enquiries/%s/review" % "FEQ-6499", headers=H)
    assert r.status_code == 404 and "No finance enquiry with id FEQ-6499." in r.json()["detail"]
    assert "nothing was saved" in r.json()["detail"]


def test_a_save_is_a_draft_and_changes_nothing_else(client):
    before = client.get("/finance/enquiries/%s/review" % "FEQ-6401", headers=H).json()
    body = {"rows": [{"item": "x", "what_the_records_show": "y", "source": "-", "mark": 'explained'}],
            "proposal": 'for the student finance officer, the draft reply is ready to check', "summary": "", "drafted_by": "test"}
    saved = client.post("/finance/enquiries/%s/replies" % "FEQ-6401", json=body, headers=H).json()
    assert saved["applied"] is True and saved["draft"]["version"] == 1
    assert client.post("/finance/enquiries/%s/replies" % "FEQ-6401", json={**body, "proposal": "approve it"}, headers=H).status_code == 422
    after = client.get("/finance/enquiries/%s/review" % "FEQ-6401", headers=H).json()
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    listed = client.get("/finance/enquiries/%s/replies" % "FEQ-6401", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["drafted_by"] == "test"


def test_the_day_and_month_in_the_students_words_are_those_of_the_bank_line():
    for today in (date(2026, 11, 30), date(2027, 2, 10), date(2028, 12, 31)):
        data = build_finance(today)

        def received(account, reference):
            lines = data["fn_fee_accounts"][account]["bank_lines"]
            return date.fromisoformat(next(b["received_on"] for b in lines if b["reference"] == reference))

        def words(enquiry):
            return data["fn_enquiries"][enquiry]["text"]
        sent, paid = received("FEE-5703", "BNK-90032"), received("FEE-5701", "BNK-90011")
        assert f"on {sent.day} {MONTH_NAMES[sent.month - 1]}." in words("FEQ-6403"), today
        assert f"I paid in {MONTH_NAMES[paid.month - 1]} " in words("FEQ-6401"), today
        assert f"before {MONTH_NAMES[(today.month + 1) % 12]}?" in words("FEQ-6404"), today
