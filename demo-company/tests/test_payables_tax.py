"""Payables, Tax Invoice Check: every right answer of scenarios/payables-tax.md proved against the service, the zero-rated
line with no tax that must not be marked, and the draft."""
from conftest import H


def check(client, ident, status=200):
    r = client.get(f"/payables/tax-invoices/{ident}/check", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def marks(client, ident):
    a = check(client, ident)["added_by_the_company"]
    return a, [m["standing"] for m in a["rule_measures"]], a["rule_measures"]


def test_txi_6601_right_with_a_zero_rated_line(client):
    a, m, r = marks(client, "TXI-6601")
    assert m == ["correct", "correct", "worked out"] and r[1]["rule"] == "TX-2"
    assert a["proposal_the_rules_give"] == "for the accounts payable officer, the tax is right"


def test_txi_6602_missing_tax(client):
    a, m, r = marks(client, "TXI-6602")
    assert m == ["missing tax", "correct", "worked out"] and r[0]["facts"]["tax_due"] == 222.0
    assert "a difference of USD 222.00" in r[2]["sentence"]
    assert a["proposal_the_rules_give"] == "back to the vendor for a corrected tax invoice"


def test_txi_6603_tax_from_a_vendor_not_registered(client):
    a, m, r = marks(client, "TXI-6603")
    assert m == ["wrong tax", "worked out"] and "wrong by USD 72.00" in r[0]["sentence"]


def test_txi_6605_no_registration_on_file(client):
    a, m, _ = marks(client, "TXI-6605")
    assert m == ["cannot tell", "cannot tell"] and a["registration"] is None
    assert a["proposal_the_rules_give"] == "for the accounts payable officer, the vendor's registration first"


def test_an_id_not_held_answers_404(client):
    assert "TXI-6699" in check(client, "TXI-6699", 404)["detail"]


def test_the_check_is_saved_as_a_draft_and_changes_nothing(client):
    before = check(client, "TXI-6602")
    body = {"rows": [{"line": "Line 1, hydraulic oil drums", "what_the_records_show": "x", "rule": "TX-1", "mark": "Missing tax"}],
            "proposal": "Proposal: back to the vendor for a corrected tax invoice.", "drafted_by": "t"}
    saved = client.post("/payables/tax-invoices/TXI-6602/checks", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "missing tax"
    assert client.get("/payables/tax-invoices/TXI-6602/checks", headers=H).json()["count"] == 1
    after = check(client, "TXI-6602")
    assert after["drafts_on_file"] == {"tax_invoice_checks": 1} and after["lines"] == before["lines"]
    assert client.post("/payables/tax-invoices/TXI-6602/checks", headers=H, json=dict(body, proposal="pay")).status_code == 422


def test_the_finance_policy_restates_the_tax_rules(client):
    text = client.get("/ledger/policy/FP-33", headers=H).json()["text"]
    assert "TX-1: A vendor registered for sales tax in Meridia charges tax at 12%" in text and "TX-6:" in text
