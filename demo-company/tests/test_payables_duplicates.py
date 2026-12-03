"""Payables, Duplicate Payment Check: every right answer of scenarios/payables-duplicates.md proved against the service,
the same amount too many days apart that must not be marked, and the draft."""
from company_demo.systems.payables_duplicates import normalised
from conftest import H


def check(client, ident, status=200):
    r = client.get(f"/payables/payment-items/{ident}/duplicate-check", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def rows(client, ident):
    a = check(client, ident)["added_by_the_company"]
    return a, [(m["item"], m["standing"], m["rule"]) for m in a["rule_measures"]], a["rule_measures"]


def test_a_number_written_another_way_is_read_the_same():
    assert normalised("VEW/00731") == normalised("VEW-731") == "VEW731"
    assert normalised("CF-88410") != normalised("CF-88401")


def test_pyi_6301_nothing_found_and_35_days_apart_not_reached(client):
    a, r, m = rows(client, "PYI-6301")
    assert r == [("Duplicates", "nothing found", "DP-2; DP-3; DP-4; DP-5")]
    assert "PYI-6302 holds the same amount, dated 20 Oct 2026, 35 calendar days apart" in m[0]["sentence"]
    assert a["proposal_the_rules_give"] == "for the accounts payable officer, no duplicate found"


def test_pyi_6311_a_duplicate_paid(client):
    a, r, m = rows(client, "PYI-6311")
    assert r == [("Duplicate PYI-6312", "duplicate", "DP-2")] and "paid on 24 Nov 2026" in m[0]["sentence"]
    assert a["proposal_the_rules_give"] == "for the accounts payable officer, a duplicate first"


def test_pyi_6321_the_same_number_written_another_way(client):
    a, r, _ = rows(client, "PYI-6321")
    assert r == [("Likely duplicate PYI-6322", "likely duplicate", "DP-3")]


def test_pyi_6331_same_date_and_six_days_apart(client):
    a, r, m = rows(client, "PYI-6331")
    assert r == [("Likely duplicate PYI-6332", "likely duplicate", "DP-4"), ("Likely duplicate PYI-6333", "likely duplicate", "DP-5")]
    assert m[1]["facts"]["days_apart"] == 6 and "PYI-6334" not in " ".join(x["sentence"] for x in m)
    assert a["proposal_the_rules_give"] == "for the accounts payable officer, likely duplicates first"


def test_pyi_6341_no_number(client):
    a, r, _ = rows(client, "PYI-6341")
    assert r == [("Vendor invoice number", "cannot tell", "DP-6"), ("Duplicates", "nothing found", "DP-4; DP-5")]
    assert a["proposal_the_rules_give"] == "for the accounts payable officer, the invoice number is missing"


def test_an_id_not_held_answers_404(client):
    assert "PYI-6399" in check(client, "PYI-6399", 404)["detail"]


def test_the_check_is_saved_as_a_draft_and_changes_nothing(client):
    before = check(client, "PYI-6311")
    body = {"rows": [{"check": "Duplicate PYI-6312", "what_the_records_show": "x", "rule": "DP-2", "mark": "Duplicate"}],
            "proposal": "Proposal: for the accounts payable officer, a duplicate first.", "drafted_by": "t"}
    saved = client.post("/payables/payment-items/PYI-6311/duplicate-checks", headers=H, json=body).json()
    assert saved["applied"] is True and saved["draft"]["rows"][0]["mark"] == "duplicate"
    listed = client.get("/payables/payment-items/PYI-6311/duplicate-checks", headers=H).json()
    assert listed["count"] == 1
    after = check(client, "PYI-6311")
    assert after["drafts_on_file"] == {"duplicate_payment_checks": 1} and after["state"] == before["state"] == "proposed"
    bad = dict(body, proposal="hold it")
    assert client.post("/payables/payment-items/PYI-6311/duplicate-checks", headers=H, json=bad).status_code == 422


def test_the_finance_policy_restates_the_duplicate_rules(client):
    text = client.get("/ledger/policy/FP-5", headers=H).json()["text"]
    assert "RN-4:" in text and "DP-2: The same vendor invoice number and the same amount: a duplicate." in text
