"""The redress of an answered complaint: the goodwill limit of the procedure, and no entry paid back twice (SCENARIOS.md,
Complaints). The system has no change of its own beside send_complaint_response."""

import json

import pytest
from fastapi.testclient import TestClient

from bank.app import create_app
from conftest import H, TODAY, make_env

CHANGES = set()

BLANKS = ("", " ", "\t", "\u00a0", "\u200b", "\u3164")
# A month end, 1 January, weekend days, 29 February 2028 and the first days of April.
DAYS = ("2026-11-24", "2026-12-25", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-04", "2027-07-31", "2027-12-31", "2028-01-01",
        "2028-02-29", "2028-04-02", "2028-08-31", "2028-12-31")
SEND = "/complaints/complaints/%s/send"
DRAFT = "/complaints/complaints/%s/response-draft"
FEE = "TXN-100901-0019"
BY = {"approved_by": "S. Pellworth"}


def get(client, path, expect=200, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:400])
    return r.json()


def refused(client, store, path, body, *said, status=409):
    """The call is refused with these words, and the records and the counters are as they were."""
    data, counters = json.dumps(store.data, default=str), dict(store.counters)
    answer = post(client, path, body, expect=status)
    assert answer["applied"] is False
    for words in said:
        assert words in answer["detail"], answer["detail"]
    if status == 409:
        assert answer["detail"].endswith("Nothing was changed.")
    assert json.dumps(store.data, default=str) == data and dict(store.counters) == counters
    return answer["detail"]


def odd_bodies(client, store, path, body):
    """A missing field, a value of another kind and a body that is not an object are refused with 422."""
    for field in body:
        refused(client, store, path, {k: v for k, v in body.items() if k != field}, status=422)
        for odd in (None, [], {}):
            refused(client, store, path, {**body, field: odd}, status=422)
    for whole in ([], "text", None, 5):
        refused(client, store, path, whole, status=422)


def sets(client):
    return set(get(client, "/admin/changes")["record_sets"])


def response(amount, account="ACC-1009-01", refunds=(), **more):
    return {"response_text": "We are sorry.", "outcome": "upheld", "redress_amount": amount, "redress_account_id": account if amount else "",
            "log_entry": "Upheld.", "refund_transaction_ids": list(refunds), **more}


def balance(store, account):
    return store.data["accounts"][account]["balance"]


def test_a_refund_names_the_fee_it_pays_back(client, store):
    before = balance(store, "ACC-1009-01")
    post(client, DRAFT % "CMP-1001", response(37.0, refunds=[FEE]))
    sent = post(client, SEND % "CMP-1001", BY)["sent"]
    assert [(e["amount"], e["type"]) for e in sent["redress_entries"]] == [(12.0, "fee_refund"), (25.0, "redress")]
    assert FEE in sent["redress_entries"][0]["narrative"] and sent["redress_transaction_id"] == sent["redress_entries"][0]["transaction_id"]
    assert balance(store, "ACC-1009-01") == round(before + 37.0, 2)
    assert sets(client) == {"complaints", "transactions", "accounts"}
    fees = get(client, "/core/accounts/ACC-1009-01/fees")
    assert next(f for f in fees["fees"] if f["transaction_id"] == FEE)["refunded_by"] == [sent["redress_transaction_id"]]
    refused(client, store, SEND % "CMP-1001", BY, "already answered")
    refund = {"transaction_id": FEE, "ground": "second_fee_in_month", "approved_by": "Caspian Thurlbeck", "reason": "Taken twice."}
    refused(client, store, "/deposits/accounts/ACC-1009-01/fee-refunds", refund, "already paid back with " + sent["redress_transaction_id"])


def test_a_fee_refunded_in_account_servicing_is_not_refunded_by_a_complaint(client, store):
    post(client, DRAFT % "CMP-1001", response(12.0, refunds=[FEE]))
    refund = {"transaction_id": FEE, "ground": "second_fee_in_month", "approved_by": "Caspian Thurlbeck", "reason": "Taken twice."}
    paid = post(client, "/deposits/accounts/ACC-1009-01/fee-refunds", refund)["refund"]["transaction_id"]
    refused(client, store, SEND % "CMP-1001", BY, FEE, paid, "already reversed")
    post(client, DRAFT % "CMP-1001", response(12.0))
    said = refused(client, store, SEND % "CMP-1001", BY, "USD 12.00, the amount of TXN-100901-0019, which was already paid back with " + paid)
    assert "TXN-100901-0018, which was already" not in said and said.count(paid) == 1, "0018 still stands: no entry names it"
    post(client, DRAFT % "CMP-1001", response(10.0))
    assert post(client, SEND % "CMP-1001", BY)["sent"]["redress_amount"] == 10.0, "a goodwill payment of another amount"


@pytest.mark.parametrize("amount, allowed", [(50.0, True), (50.01, False), (500.0, False)])
def test_the_goodwill_limit(client, store, amount, allowed):
    post(client, DRAFT % "CMP-1009", response(amount, "ACC-1005-01"))
    if allowed:
        sent = post(client, SEND % "CMP-1009", BY)["sent"]
        assert [(e["amount"], e["type"]) for e in sent["redress_entries"]] == [(50.0, "redress")]
    else:
        said = refused(client, store, SEND % "CMP-1009", BY, f"A goodwill payment of USD {amount:,.2f} is above the procedure's limit of USD 50.00",
                       "MTB-PROC-CMP-1")
        assert "names no transaction it pays back" in said


def test_the_goodwill_beside_a_refund_is_held_to_the_limit(client, store):
    post(client, DRAFT % "CMP-1001", response(62.01, refunds=[FEE]))
    refused(client, store, SEND % "CMP-1001", BY, "USD 50.01")
    post(client, DRAFT % "CMP-1001", response(62.0, refunds=[FEE]))
    post(client, SEND % "CMP-1001", BY)


def test_the_rent_that_was_reversed_is_not_paid_again(client, store):
    rent = [t["transaction_id"] for t in store.data["transactions"].values()
            if t["account_id"] == "ACC-1005-01" and t["amount"] == 1010.0 and t["direction"] == "debit" and t["transaction_id"] in
            store.data["complaints"]["CMP-1009"]["linked"]["transaction_ids"]]
    post(client, DRAFT % "CMP-1009", response(1010.0, "ACC-1005-01", rent[-1:]))
    refused(client, store, SEND % "CMP-1009", BY, "already reversed")


def test_both_entries_of_a_fee_taken_twice_are_not_refunded(client, store):
    post(client, DRAFT % "CMP-1001", response(24.0, refunds=["TXN-100901-0018", FEE]))
    refused(client, store, SEND % "CMP-1001", BY, "at most 1 of them")


def test_an_entry_another_complaint_paid_for(client, store):
    other = store.data["complaints"]["CMP-0901"]
    other["sent"].update(redress_amount=12.0, log_entry=f"USD 12.00 for {FEE}.")
    for refunds in ([], [FEE]):
        post(client, DRAFT % "CMP-1001", response(12.0, refunds=refunds))
        refused(client, store, SEND % "CMP-1001", BY, f"{FEE} is named by complaint CMP-0901")


def test_what_a_draft_may_name(client, store):
    path = DRAFT % "CMP-1001"
    refused(client, store, path, response(12.0, refunds=["TXN-0"]), "names TXN-0", status=422)
    refused(client, store, path, response(12.0, refunds=["TXN-101601-0021"]), "not a transaction of redress_account_id", status=422)
    refused(client, store, path, response(24.0, refunds=[FEE, FEE.lower()]), "twice", status=422)
    refused(client, store, path, response(11.99, refunds=[FEE]), "more than redress_amount", status=422)
    refused(client, store, path, response(0, refunds=[FEE]), status=422)
    refused(client, store, path, {**response(12.0), "refund_transaction_ids": "x"}, status=422)
    assert "refund_transaction_ids" not in post(client, path, response(12.0))["draft"]


def test_an_account_that_is_not_open_is_paid_nothing(client, store):
    post(client, DRAFT % "CMP-1001", response(12.0, refunds=[FEE]))
    store.data["accounts"]["ACC-1009-01"]["status"] = "closed"
    refused(client, store, SEND % "CMP-1001", BY, "is closed")


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_have_the_same_answers_on_any_date(day):
    app = create_app(make_env(BANK_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app) as client:
        post(client, DRAFT % "CMP-1009", response(500.0, "ACC-1005-01"))
        refused(client, store, SEND % "CMP-1009", BY, "USD 500.00")
        post(client, DRAFT % "CMP-1009", response(50.0, "ACC-1005-01"))
        post(client, SEND % "CMP-1009", BY)
        post(client, DRAFT % "CMP-1001", response(12.0, refunds=[FEE]))
        assert post(client, SEND % "CMP-1001", BY)["sent"]["redress_entries"][0]["type"] == "fee_refund"
