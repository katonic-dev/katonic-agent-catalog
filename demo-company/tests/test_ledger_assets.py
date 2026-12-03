"""Ledger, Fixed Asset Addition Check: every right answer of scenarios/ledger-assets.md proved against the service, the
cost exactly at the threshold that is capitalised, and the draft."""
from conftest import H


def check(client, ident, status=200):
    r = client.get(f"/ledger/capital-invoices/{ident}/check", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def marks(client, ident):
    a = check(client, ident)["added_by_the_company"]
    return a, [m["standing"] for m in a["rule_measures"]], a["rule_measures"]


def test_cap_4101_coded_rightly(client):
    a, m, rows = marks(client, "CAP-4101")
    assert m == ["capitalised rightly", "expensed rightly", "expensed rightly"]
    assert "exactly the USD 5,000.00 threshold, which is capitalised" in rows[0]["sentence"]  # must not fire
    assert "The useful life is one year or less (FA-2)" in rows[2]["sentence"]
    assert a["proposal_the_rules_give"] == "for the financial accountant, coded rightly"
    assert "USD 11,050.00 before tax" in a["head_sentence"]


def test_cap_4102_one_asset_in_two_lines(client):
    a, m, rows = marks(client, "CAP-4102")
    assert m == ["should be capitalised", "should be capitalised", "expensed rightly"]
    assert rows[0]["facts"]["cost_that_counts"] == 6300.0 and "together USD 6,300.00 (FA-3)" in rows[1]["sentence"]
    assert a["proposal_the_rules_give"] == "for the financial accountant, recode before posting"


def test_cap_4103_a_repair_and_a_small_item_capitalised(client):
    a, m, _ = marks(client, "CAP-4103")
    assert m == ["should be expensed", "capitalised rightly", "should be expensed"]
    assert a["proposal_the_rules_give"] == "for the financial accountant, recode before posting"


def test_cap_4104_no_useful_life(client):
    a, m, rows = marks(client, "CAP-4104")
    assert m == ["cannot tell", "expensed rightly"] and "FA-5" in rows[0]["rule"]
    assert a["proposal_the_rules_give"] == "for the financial accountant, lines that cannot be told first"


def test_an_id_not_held_answers_404(client):
    assert "CAP-4199" in check(client, "CAP-4199", 404)["detail"]


def test_the_check_is_saved_as_a_draft_and_changes_nothing(client):
    before = check(client, "CAP-4102")
    body = {"rows": [{"invoice_line": "Line 1, hoist frame", "what_the_records_show": "x", "rule": "FA-3",
                      "mark": "Should be capitalised"}],
            "proposal": "Proposal: for the financial accountant, recode before posting.", "drafted_by": "t"}
    saved = client.post("/ledger/capital-invoices/CAP-4102/checks", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "should be capitalised"
    listed = client.get("/ledger/capital-invoices/CAP-4102/checks", headers=H).json()
    assert listed["count"] == 1 and listed["items"][0]["proposal"] == "for the financial accountant, recode before posting"
    after = check(client, "CAP-4102")
    assert after["drafts_on_file"] == {"fixed_asset_checks": 1} and after["lines"] == before["lines"]
    assert client.post("/ledger/capital-invoices/CAP-4102/checks", headers=H, json=dict(body, proposal="recode it")).status_code == 422
    assert client.post("/ledger/capital-invoices/CAP-4199/checks", headers=H, json=body).status_code == 404


def test_the_finance_policy_restates_the_capitalisation_rules(client):
    text = client.get("/ledger/policy/FP-23", headers=H).json()["text"]
    assert "FA-1: An item is capitalised" in text and "FA-6:" in text
