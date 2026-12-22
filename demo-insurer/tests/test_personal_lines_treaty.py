"""The claims of the claims system under the personal lines quota share treaty."""

from conftest import H


def get(client, path, status=200):
    r = client.get("/reinsurance/personal-lines-treaty" + path, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def post(client, path, body):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == 200, r.text
    return r.json()


def test_the_treaty_and_the_lists_that_existed(client):
    treaty = get(client, "")
    assert treaty["treaty_id"] == "TRY-8660" and treaty["figures"]["cession_percent"] == 25.0 and len(treaty["terms"]) == 5
    assert (treaty["period_start"], treaty["period_end"]) == ("2026-01-01", "2026-12-31")
    listed = client.get("/reinsurance/contracts", headers=H).json()
    assert "TRY-8660" not in str(listed)  # the binders and treaties the reinsurance agents read are as they were


def test_the_share_of_one_claim(client):
    c = get(client, "/claims/CLM-4009")
    assert (c["net_paid"], c["reinsurers_share_of_paid"], c["reinsurers_share_of_outstanding"], c["collection"]) == (
        3350.0, 837.5, 1412.5, "in_the_quarterly_account")
    voided = get(client, "/claims/CLM-4014")
    assert voided["paid"] == 0 and voided["collection"] == "nothing_to_collect" and voided["reinsurers_share_of_outstanding"] == 1245.0
    assert get(client, "/claims/CLM-4010")["reinsurers_share_of_outstanding"] == 0
    assert "CLM" in get(client, "/claims/RCL-8804", 404)["detail"]


def test_the_account_adds_up(client):
    a = get(client, "/account")
    assert a["count"] == 38 and a["claims_with_nothing_ceded"] == 1
    assert a["totals"]["reinsurers_share_of_paid"] == 1287.5 == a["totals"]["of_which_in_the_quarterly_account"]
    assert a["totals"]["of_which_cash_losses_that_may_be_called"] == 0
    assert a["totals"]["reinsurers_share_of_outstanding"] == round(sum(r["reinsurers_share_of_outstanding"] for r in a["items"]), 2)


def test_from_a_payment_to_a_cash_loss_and_a_recovery(client):
    money = "/claims/claims/CLM-4011/money"
    pay = {"cost_type": "indemnity", "amount": 8000, "payment_type": "partial", "payee_type": "insured", "payee": "Isolde Farrowmere",
           "method": "bank_transfer", "approved_by": "Ottilie Marsh", "role": "senior adjuster"}
    post(client, f"{money}/payments", pay)
    c = get(client, "/claims/CLM-4011")
    assert (c["reinsurers_share_of_paid"], c["collection"], c["reinsurers_share_of_outstanding"]) == (2000.0, "cash_loss_may_be_called", 1100.0)
    post(client, f"{money}/recoveries", {"category": "salvage", "against": "Tallowby Salvage Yard", "expected_amount": 400,
                                         "reason": "Sale of the damaged range cooker.", "opened_by": "Piers Lathom"})
    post(client, f"{money}/recoveries/RC-4011-1/receipts", {"amount": 400, "received_by": "Piers Lathom"})
    c = get(client, "/claims/CLM-4011")
    assert (c["net_paid"], c["reinsurers_share_of_paid"], c["collection"]) == (7600.0, 1900.0, "in_the_quarterly_account")
    totals = get(client, "/account")["totals"]
    assert totals["reinsurers_share_of_paid"] == 3187.5 and totals["of_which_cash_losses_that_may_be_called"] == 0
