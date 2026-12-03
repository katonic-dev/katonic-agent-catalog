"""list_fraud_case_card_payments: the payments of the card a fraud case concerns, read by the case's id.

A workflow of fixed steps has no branch, so it cannot read the card's payments in the cards system only for a case on a
card. This read gives them for every case: the card's payments, as list_card_transactions gives them, or an empty list
for a case on a payment of the customer's own.
"""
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
