"""Changes of one system that another system reads: an entry is paid back once whichever system pays it, and what the bank
gives back is not money paid in (SCENARIOS.md, Account servicing and Complaints)."""

from conftest import H

LEAD = "Rowena Maddock-Pyle"
FEE = "TXN-100901-0019"
REFUND = {"transaction_id": FEE, "ground": "second_fee_in_month", "approved_by": LEAD, "reason": "Two fees on one day."}


def post(client, path, body, expect=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def response(**more):
    return {"response_text": "We looked into it.", "outcome": "upheld", "log_entry": "Fees, upheld.", "redress_amount": 12.0,
            "redress_account_id": "ACC-1009-01", **more}


def answer(client, complaint, **more):
    post(client, f"/complaints/complaints/{complaint}/response-draft", response(**more))
    return post(client, f"/complaints/complaints/{complaint}/send", {"approved_by": "S. Pellworth"})


def fees(client, account):
    return client.get(f"/core/accounts/{account}/fees", headers=H).json()


def of_the_customer(store, customer):
    """An open complaint of the customer that is not linked to the fee, made for the test."""
    c = store.data["complaints"]["CMP-1001"]
    assert c["customer_id"] == customer
    c["linked"]["transaction_ids"] = []
    return "CMP-1001"


def test_a_fee_named_only_in_what_a_redress_is_for_is_not_paid_back_a_second_time(client, store):
    complaint = of_the_customer(store, "CUS-1009")
    answer(client, complaint, redress_description=f"The second fee, {FEE}, paid back.")
    said = post(client, "/deposits/accounts/ACC-1009-01/fee-refunds", REFUND, expect=409)["detail"]
    assert complaint in said and FEE in said and said.endswith("Nothing was changed.")


def test_a_fee_another_complaint_paid_back_in_its_description_is_not_paid_by_a_second_complaint(client, store):
    complaint = of_the_customer(store, "CUS-1009")
    store.data["complaints"]["CMP-T1"] = {**store.data["complaints"][complaint], "complaint_id": "CMP-T1", "response_drafts": [], "sent": None,
                                          "linked": {k: list(v) for k, v in store.data["complaints"][complaint]["linked"].items()}}
    answer(client, complaint, redress_description=f"The second fee, {FEE}, paid back.")
    post(client, "/complaints/complaints/CMP-T1/response-draft", response(refund_transaction_ids=[FEE]))
    said = post(client, "/complaints/complaints/CMP-T1/send", {"approved_by": "S. Pellworth"}, expect=409)["detail"]
    assert complaint in said and said.endswith("Nothing was changed.")


def test_what_the_bank_gives_back_is_not_counted_as_paid_in(client, store):
    accounts = ("ACC-1014-01", "ACC-1011-01", "ACC-1009-01")
    before = {a: fees(client, a) for a in accounts}
    post(client, "/deposits/standing-orders/SO-3014/refunds", {"transaction_id": "TXN-101401-0013", "approved_by": LEAD, "reason": "Paid after the cancellation."})
    post(client, "/processing/chargebacks/CBK-5006/cardholder-credit", {"approved_by": "Verity Stallbrook"})
    answer(client, "CMP-1001", redress_amount=50.0)
    for a in accounts:
        after = fees(client, a)
        for key in ("paid_in_counted", "paid_in_own_accounts", "paid_in_total"):
            assert after["totals"][key] == before[a]["totals"][key], (a, key)
        assert [m["paid_in_counted"] for m in after["by_month"]] == [m["paid_in_counted"] for m in before[a]["by_month"]], a
    booked = {t["type"] for t in store.data["transactions"].values() if t["account_id"] in accounts and "-R" in t["transaction_id"]}
    assert booked == {"payment_refund", "chargeback_credit", "redress"}
