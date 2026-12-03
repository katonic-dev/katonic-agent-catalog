"""Receivables, Customer Refund Review: every right answer of scenarios/receivables-refunds.md proved against the service,
the refund exactly at the credit controller's limit, and the draft."""
from conftest import H


def review(client, ident, status=200):
    r = client.get(f"/receivables/refund-requests/{ident}/review", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def marks(client, ident):
    a = review(client, ident)["added_by_the_company"]
    return a, {m["item"]: m["standing"] for m in a["rule_measures"]}, a["rule_measures"]


def test_rfr_6701_matched_exactly_at_the_limit(client):
    a, m, r = marks(client, "RFR-6701")
    assert m == {"Credit note": "matched", "Receipt": "matched", "Bank account": "matched", "Approval": "matched"}
    assert "exactly at the limit, which is within it" in r[3]["sentence"]
    assert a["proposal_the_rules_give"] == "for the credit controller, matched and approved"


def test_rfr_6702_two_mismatches(client):
    a, m, r = marks(client, "RFR-6702")
    assert m["Credit note"] == "mismatch" and m["Bank account"] == "mismatch" and m["Receipt"] == "matched"
    assert "USD 200.00 more than the credit note" in r[0]["sentence"] and "ending 2257" in r[2]["sentence"]
    assert a["proposal_the_rules_give"] == "for the credit controller, a mismatch first"


def test_rfr_6703_and_6704_missing_approval(client):
    for ident in ("RFR-6703", "RFR-6704"):
        a, m, _ = marks(client, ident)
        assert m["Approval"] == "missing approval" and list(m.values()).count("matched") == 3
        assert a["proposal_the_rules_give"] == "for the credit controller, an approval within the limit first"


def test_rfr_6706_no_credit_note(client):
    a, m, _ = marks(client, "RFR-6706")
    assert m["Credit note"] == "cannot tell" and a["credit_note"] is None
    assert a["proposal_the_rules_give"] == "for the credit controller, the missing record first"


def test_an_id_not_held_answers_404(client):
    assert "RFR-6799" in review(client, "RFR-6799", 404)["detail"]


def test_the_review_is_saved_as_a_draft_and_changes_nothing(client):
    before = review(client, "RFR-6703")
    body = {"rows": [{"check": "Approval", "what_the_records_show": "x", "rule": "RV-4", "mark": "Missing approval"}],
            "proposal": "Proposal: for the credit controller, an approval within the limit first.", "drafted_by": "t"}
    saved = client.post("/receivables/refund-requests/RFR-6703/reviews", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "missing approval"
    assert client.get("/receivables/refund-requests/RFR-6703/reviews", headers=H).json()["count"] == 1
    after = review(client, "RFR-6703")
    assert after["drafts_on_file"] == {"refund_reviews": 1} and after["approved_by"] == before["approved_by"] is None
    assert client.post("/receivables/refund-requests/RFR-6703/reviews", headers=H, json=dict(body, proposal="pay")).status_code == 422


def test_the_finance_policy_restates_the_refund_rules(client):
    text = client.get("/ledger/policy/FP-27", headers=H).json()["text"]
    assert "DN-8:" in text and "RV-1: A refund is paid only against a credit note" in text
