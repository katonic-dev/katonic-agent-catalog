"""list_fraud_case_card_payments: the payments of the card a fraud case concerns, read by the case's id.

A workflow of fixed steps has no branch, so it cannot read the card's payments in the cards system only for a case on a
card. This read gives them for every case: the card's payments, as list_card_transactions gives them, or an empty list
for a case on a payment of the customer's own.
"""
import json

from conftest import H


def get(client, path):
    answer = client.get(path, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def test_a_card_case_lists_the_cards_payments_as_the_cards_system_gives_them(client):
    for case_id, card_id in (("FRD-3001", "CRD-2008"), ("FRD-3004", "CRD-2006")):
        read = get(client, "/fraud/cases/%s/card-payments" % case_id)
        cards = get(client, "/cards/cards/%s/transactions" % card_id)
        assert read["case_id"] == case_id and read["card_id"] == card_id
        assert read["items"] == cards["items"] and read["count"] == cards["count"]
    ids = [t["card_transaction_id"] for t in get(client, "/fraud/cases/FRD-3001/card-payments")["items"]]
    assert ids[:3] == ["CTX-2008-F03", "CTX-2008-F02", "CTX-2008-F01"] and ids[-1] == "CTX-2008-032"


def test_a_payment_case_lists_nothing(client):
    for case_id in ("FRD-3002", "FRD-3003"):
        read = get(client, "/fraud/cases/%s/card-payments" % case_id)
        assert read["count"] == 0 and read["items"] == [] and read["case_id"] == case_id and read["card_id"] == ""


def test_a_case_the_system_does_not_hold_is_not_found(client):
    answer = client.get("/fraud/cases/FRD-3999/card-payments", headers=H)
    assert answer.status_code == 404 and "No fraud case with id FRD-3999" in answer.text


def test_the_read_changes_nothing(client):
    before = get(client, "/fraud/cases/FRD-3001")
    get(client, "/fraud/cases/FRD-3001/card-payments")
    assert get(client, "/fraud/cases/FRD-3001") == before


def decide(client, case_id, decision, status=200):
    r = client.post(f"/fraud/cases/{case_id}/decision", json={"decision": decision, "decided_by": "A. Reviewer"}, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def dispute(client, card_id, *payments, status=200):
    r = client.post(f"/cards/cards/{card_id}/disputes", json={"transaction_ids": list(payments), "reason": "not_recognised"}, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def chargeback(client, dispute_id, status=200):
    r = client.post("/processing/chargebacks", json={"dispute_id": dispute_id, "category": "fraud", "reason": "not made by the customer",
                                                     "raised_by": "A. Reviewer"}, headers=H)
    assert r.status_code == status, r.text
    return r.json()


def test_a_payment_cancelled_by_a_fraud_decision_was_never_sent_and_is_not_recalled(client, store):
    decide(client, "FRD-3002", "block")
    before = json.dumps(store.data["payments"]["PAY-6401"])
    r = client.post("/payments/payments/PAY-6401/recall", json={"reason": "fraud", "requested_by": "A. Reviewer"}, headers=H)
    assert r.status_code == 409 and "cancelled before it was sent" in r.json()["detail"] and "Nothing was changed" in r.json()["detail"]
    assert json.dumps(store.data["payments"]["PAY-6401"]) == before


def test_a_refunded_card_payment_is_neither_disputed_nor_charged_back(client, store):
    opened = dispute(client, "CRD-2008", "CTX-2008-F02")["dispute"]["dispute_id"]
    actions = decide(client, "FRD-3001", "refund")["decision"]["actions"]
    assert [a for a in actions if "Dispute" in a] == [f"Dispute {opened} is open for CTX-2008-F02 and was not changed."]
    assert "already refunded under fraud case FRD-3001" in dispute(client, "CRD-2008", "CTX-2008-F01", status=409)["detail"]
    assert "already refunded under fraud case FRD-3001" in chargeback(client, opened, status=409)["detail"]
    assert list(store.data["disputes"]) == ["DSP-6001", opened]
    assert not [c for c in store.data["cp_chargebacks"].values() if c["card_id"] == "CRD-2008"]


def test_a_payment_with_a_chargeback_is_not_refunded_as_well(client, store):
    made = chargeback(client, dispute(client, "CRD-2008", "CTX-2008-F01")["dispute"]["dispute_id"])["chargebacks"][0]["chargeback_id"]
    refused = decide(client, "FRD-3001", "refund", status=409)["detail"]
    assert "CTX-2008-F01" in refused and made in refused and "Nothing was changed" in refused
    assert store.data["cards"]["CRD-2008"]["status"] != "blocked" and store.data["fraud_cases"]["FRD-3001"]["status"] == "open"
    store.data["cp_chargebacks"][made]["stage"] = "closed_for_merchant"
    assert decide(client, "FRD-3001", "refund")["status"] == "decided"


def test_a_block_that_finds_nothing_to_stop_is_still_recorded_as_fraud(client):
    for case_id in ("FRD-3007", "FRD-3008"):
        assert decide(client, case_id, "block")["decision"]["actions"] == [
            "Case closed as fraud. There was nothing left to block or cancel. Nothing was changed on the card or the payments."]
    assert decide(client, "FRD-3003", "release")["decision"]["actions"] == [
        "Case closed as not fraud. Nothing was changed on the card or the payments."]
