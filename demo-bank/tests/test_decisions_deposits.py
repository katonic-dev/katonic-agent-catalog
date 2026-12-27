"""The changes of account servicing that pay a customer back: a monthly fee, a standing order paid in error and a claimed
direct debit collection, each approved under MTB-AUTH-01 (SCENARIOS.md, Account servicing)."""

import json

import pytest
from fastapi.testclient import TestClient

from bank.app import create_app
from bank.systems.deposits import paid_back_by
from conftest import H, TODAY, make_env

CHANGES = {"refund_account_fee", "refund_standing_order_payment", "decide_direct_debit_refund_claim"}

OFFICER, LEAD, HEAD = "Caspian Thurlbeck", "Rowena Maddock-Pyle", "Auberon Leitch-Varley"
BLANKS = ("", " ", "\t", "\u00a0", "\u200b", "\u3164")
# A month end, 1 January, weekend days, 29 February 2028, the first days of April, and days on which two or three fees share a month.
DAYS = ("2026-11-24", "2026-12-25", "2027-01-01", "2027-02-08", "2027-02-28", "2027-03-10", "2027-04-01", "2027-04-04", "2027-07-31",
        "2027-12-31", "2028-01-01", "2028-02-29", "2028-04-02", "2028-09-07", "2028-12-31")


def get(client, path, expect=200, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
    return r.json()


def post(client, path, body, expect=200):
    r = client.post("/deposits" + path, headers=H, json=body)
    assert r.status_code == expect, (path, r.status_code, r.text[:300])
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


def fee(tid, ground="second_fee_in_month", by=OFFICER, **more):
    return {"transaction_id": tid, "ground": ground, "approved_by": by, "reason": "The records show it was not due.", **more}


def pay(tid="TXN-101401-0013", by=LEAD):
    return {"transaction_id": tid, "approved_by": by, "reason": "Paid after the customer cancelled the order."}


def decide(decision="pay", by=LEAD, version=1):
    return {"draft_version": version, "decision": decision, "decided_by": by, "reason": "The records were read against the claim."}


def claim(client, mandate, collections, reason, amount, by="agent", expect=200):
    return post(client, f"/mandates/{mandate}/refund-claims", {
        "collection_ids": collections, "reason": reason, "amount_claimed": amount, "explanation": "The dates and the amounts.", "drafted_by": by}, expect)


def sets(client):
    return set(get(client, "/admin/changes")["record_sets"])


def balance(store, account):
    return store.data["accounts"][account]["balance"]


FEES, ISOLDE = "/accounts/ACC-1009-01/fee-refunds", "/accounts/ACC-1016-01/fee-refunds"
ORDER, OVER, AFTER = "/standing-orders/SO-3014/refunds", "/mandates/DDM-4001/refund-claims/decision", "/mandates/DDM-4002/refund-claims/decision"


# ---------------------------------------------------------------- a fee

def test_a_second_fee_in_a_month_is_paid_back_once(client, store):
    before = balance(store, "ACC-1009-01")
    r = post(client, FEES, fee("txn-100901-0019 "))
    entry = r["refund"]
    assert r["kind"] == "change" and (entry["amount"], entry["type"], entry["direction"], entry["date"]) == (12.0, "fee_refund", "credit", TODAY)
    assert entry["narrative"] == "Refund of TXN-100901-0019, a second monthly account fee in 2026-11"
    assert (entry["refund"]["approved_by"], entry["refund"]["role"], entry["refund"]["authority"]) == (OFFICER, "Servicing officer", "MTB-AUTH-01")
    assert r["balance_after"] == balance(store, "ACC-1009-01") == round(before + 12, 2)
    assert sets(client) == {"transactions", "accounts"}
    sums = get(client, "/core/accounts/ACC-1009-01/fees")
    assert sums["totals"]["fees_net"] == 36.0
    assert next(f for f in sums["fees"] if f["transaction_id"] == "TXN-100901-0019")["refunded_by"] == [entry["transaction_id"]]
    statement = get(client, "/deposits/accounts/ACC-1009-01/statement", period="2026-11")
    assert statement["closing_balance"] == r["balance_after"] and statement["entries"][-1]["transaction_id"] == entry["transaction_id"]
    refused(client, store, FEES, fee("TXN-100901-0019"), "already paid back with " + entry["transaction_id"])
    refused(client, store, FEES, fee("TXN-100901-0018"), "2 monthly account fees were charged in 2026-11 and 1 has not been refunded", "clause 2.3")
    client.post("/admin/reset/deposits", headers=H)
    assert sets(client) == set() and balance(store, "ACC-1009-01") == before


def test_a_fee_waived_by_the_month_before_is_paid_back(client, store):
    r = post(client, ISOLDE, fee("TXN-101601-0021", "fee_waived"))
    assert "at least USD 3,000.00 was paid in during 2026-09" in r["refund"]["refund"]["worked_out"]
    assert "the records show USD 5,240.00" in r["refund"]["refund"]["worked_out"]
    assert get(client, "/core/accounts/ACC-1016-01/fees")["totals"]["fees_net"] == 12.0


def test_a_ground_that_does_not_hold_pays_nothing(client, store):
    refused(client, store, FEES, fee("TXN-100901-0017", "fee_waived"), "clause 2.2", "USD 2,930.00", "2026-09", "The fee was due.")
    refused(client, store, FEES, fee("TXN-100901-0017"), "1 monthly account fee was charged in 2026-10", "clause 2.3")
    refused(client, store, ISOLDE, fee("TXN-101601-0020", "fee_waived"), "not known", "The records begin on 2026-08-27")
    refused(client, store, ISOLDE, fee("TXN-101601-0022", "fee_waived"), "already paid back with TXN-101601-0023")
    copy_fee = refused(client, store, "/accounts/ACC-1011-01/fee-refunds", fee("TXN-101101-0019", "fee_waived"), "Copy statement fee", "on an account of the product Everyday Current Account",
                       "reads the tariff")
    assert "monthly account fee" in copy_fee
    refused(client, store, "/accounts/ACC-1008-01/fee-refunds", fee("TXN-100801-0020"), "Unarranged overdraft fee")
    refused(client, store, ISOLDE, fee("TXN-101601-0023"), "is not a fee charged")
    refused(client, store, FEES, fee("TXN-101601-0021"), "an entry of ACC-1016-01")


def test_the_waiver_starts_at_exactly_the_amount_of_the_terms(client, store):
    product = store.data["dep_products"]["DEP-CUR-01"]
    assert product["fee_waived_from"] == 3000.0 and "at least USD 3,000.00" in json.dumps(store.data["policy_library"]["MTB-PRD-051"])
    salary, = [t for t in store.data["transactions"].values() if t["account_id"] == "ACC-1009-01" and t["direction"] == "credit" and t["date"][:7] == "2026-09"]
    salary["amount"] = 2999.99
    refused(client, store, FEES, fee("TXN-100901-0017", "fee_waived"), "USD 2,999.99")
    salary["amount"] = 3000.0
    post(client, FEES, fee("TXN-100901-0017", "fee_waived"))


def test_money_from_the_customer_s_own_accounts_does_not_waive_a_fee(client, store):
    for t in store.data["transactions"].values():
        if t["account_id"] == "ACC-1016-01" and t["direction"] == "credit" and t["date"][:7] == "2026-09":
            t["counterparty_id"] = "CUS-1016"
    refused(client, store, ISOLDE, fee("TXN-101601-0021", "fee_waived"), "the records show USD 0.00", "The fee was due.")


def test_an_account_whose_terms_the_bank_does_not_hold(client, store):
    store.data["transactions"]["TXN-X-1"] = {**store.data["transactions"]["TXN-100901-0019"], "transaction_id": "TXN-X-1", "account_id": "ACC-1019-02"}
    refused(client, store, "/accounts/ACC-1019-02/fee-refunds", fee("TXN-X-1"), "Business Reserve Account", "reads the tariff")


def test_a_fee_an_answered_complaint_paid_for_is_not_paid_twice(client, store):
    draft = {"response_text": "We are sorry. The second fee is refunded.", "outcome": "upheld", "redress_amount": 12.0,
             "redress_account_id": "ACC-1009-01", "log_entry": "Fees and charges. Upheld."}
    saved = client.post("/complaints/complaints/CMP-1001/response-draft", headers=H, json=draft)
    assert saved.status_code == 200, saved.text
    sent = client.post("/complaints/complaints/CMP-1001/send", headers=H, json={"approved_by": "S. Pellworth"})
    assert sent.status_code == 200, sent.text
    refused(client, store, FEES, fee("TXN-100901-0019"))


def test_an_answered_complaint_whose_redress_names_no_entry_stops_the_refund(client, store):
    c = store.data["complaints"]["CMP-1001"]
    c.update(status="responded", sent={"sent_on": TODAY, "redress_amount": 12.0, "redress_currency": "USD", "response_text": "", "log_entry": ""})
    refused(client, store, FEES, fee("TXN-100901-0019"), "Complaint CMP-1001", TODAY, "USD 12.00")
    c["sent"]["redress_amount"] = 0.0
    post(client, FEES, fee("TXN-100901-0019"))


def test_a_credit_of_any_system_that_names_the_fee_counts_as_its_refund(client, store):
    t = store.data["transactions"]
    t["TXN-X-2"] = {**t["TXN-101601-0023"], "transaction_id": "TXN-X-2", "account_id": "ACC-1009-01", "type": "redress",
                    "narrative": "Complaint redress CMP-1001, TXN-100901-00190"}
    assert paid_back_by(store.data, "ACC-1009-01", "TXN-100901-0019") == "", "a longer id is another entry"
    t["TXN-X-2"]["narrative"] = "Complaint redress CMP-1001, refund of TXN-100901-0019"
    refused(client, store, FEES, fee("TXN-100901-0019"), "already paid back with TXN-X-2")


# ---------------------------------------------------------------- a standing order paid in error

def test_a_payment_after_the_cancellation_needs_the_team_lead(client, store):
    refused(client, store, ORDER, pay(by=OFFICER), "A refund of USD 1,070.00 needs the Servicing team lead", "MTB-AUTH-01")
    before = balance(store, "ACC-1014-01")
    r = post(client, ORDER, pay())
    back = r["refund"]["transaction_id"]
    assert r["refund"]["amount"] == 1070.0 and r["balance_after"] == balance(store, "ACC-1014-01") == round(before + 1070, 2)
    assert "TXN-101401-0013" in r["refund"]["narrative"]
    assert sets(client) == {"transactions", "accounts", "dep_standing_orders"}
    run = next(x for x in get(client, "/deposits/standing-orders/SO-3014")["executions"] if x["transaction_id"] == "TXN-101401-0013")
    assert run["reversed_by"] == back and run["refund"]["approved_by"] == LEAD
    found, = [f for f in get(client, "/deposits/servicing-check")["items"] if f["record_ids"][0] == "SO-3014"]
    assert found["corrected"] is True and found["record_ids"] == ["SO-3014", "TXN-101401-0013", back] and f"paid it back with {back}" in found["sentence"]
    refused(client, store, ORDER, pay(by=HEAD), "already paid back with " + back)
    client.post("/admin/reset/deposits", headers=H)
    assert sets(client) == set() and balance(store, "ACC-1014-01") == before


def test_a_payment_the_customer_owed_is_not_paid_back(client, store):
    refused(client, store, ORDER, pay("TXN-101401-0014"), "paid on 2026-10-11", "cancelled on 2026-11-04")
    refused(client, store, "/standing-orders/SO-3005/refunds", pay("TXN-100501-0018"), "already paid back with TXN-100501-0019")
    refused(client, store, "/standing-orders/SO-3005/refunds", pay("TXN-101401-0013"), "not a payment of standing order SO-3005")
    active = store.data["dep_standing_orders"]["SO-3003"]["executions"][0]["transaction_id"]
    refused(client, store, "/standing-orders/SO-3003/refunds", pay(active), "SO-3003 is active")


def test_a_payment_on_the_day_of_the_cancellation_is_not_after_it(client, store):
    store.data["dep_standing_orders"]["SO-3014"]["cancelled_on"] = "2026-11-08"
    refused(client, store, ORDER, pay(), "was not made in error")


def test_a_second_payment_nobody_reversed_is_paid_back(client, store):
    run = next(x for x in store.data["dep_standing_orders"]["SO-3005"]["executions"] if x.get("note"))
    run["reversed_by"] = None
    refused(client, store, "/standing-orders/SO-3005/refunds", pay("TXN-100501-0018"), "already paid back with TXN-100501-0019")
    del store.data["transactions"]["TXN-100501-0019"]
    r = post(client, "/standing-orders/SO-3005/refunds", pay("TXN-100501-0018"))
    assert r["refund"]["amount"] == 1010.0 and "paid twice" in r["refund"]["narrative"]


@pytest.mark.parametrize("amount, enough, too_low", [(50.00, OFFICER, None), (50.01, LEAD, OFFICER), (2000.00, LEAD, OFFICER), (2000.01, HEAD, LEAD)])
def test_a_limit_met_exactly_and_passed_by_a_cent(client, store, amount, enough, too_low):
    next(x for x in store.data["dep_standing_orders"]["SO-3014"]["executions"] if x["transaction_id"] == "TXN-101401-0013")["amount"] = amount
    if too_low:
        refused(client, store, ORDER, pay(by=too_low), f"USD {amount:,.2f}", "MTB-AUTH-01")
    assert post(client, ORDER, pay(by=enough))["refund"]["amount"] == amount


# ---------------------------------------------------------------- a direct debit claim

def test_the_part_above_the_limit_is_paid_by_the_team_lead(client, store):
    claim(client, "DDM-4001", ["DDC-5001"], "amount_above_mandate_limit", 446.42)
    refused(client, store, OVER, decide(by=OFFICER), "USD 446.42", "MTB-AUTH-01")
    collected, before = get(client, "/deposits/mandates/DDM-4001")["total_collected"], balance(store, "ACC-1019-02")
    r = post(client, OVER, decide())
    back = r["refund"]["transaction_id"]
    assert r["claim"]["decision"]["transaction_id"] == back and r["claim"]["decision"]["amount_paid"] == 446.42
    assert r["balance_after"] == balance(store, "ACC-1019-02") == round(before + 446.42, 2)
    m = get(client, "/deposits/mandates/DDM-4001")
    row = next(c for c in m["collections"] if c["collection_id"] == "DDC-5001")
    assert (row["status"], row["refunded_amount"], row["refund_transaction_id"]) == ("collected", 446.42, back)
    assert m["total_collected"] == round(collected - 446.42, 2)
    found, = [f for f in get(client, "/deposits/servicing-check")["items"] if f["record_ids"][0] == "DDM-4001"]
    assert found["corrected"] is True and found["record_ids"][-1] == back
    assert get(client, "/deposits/mandates/DDM-4001/refund-claims")["items"][0]["decision"]["decided_by"] == LEAD
    assert sets(client) == {"accounts", "transactions", "dep_collections", "dep_refund_claims"}
    refused(client, store, OVER, decide(by=HEAD), "already decided on " + TODAY, "pay")
    again = claim(client, "DDM-4001", ["DDC-5001"], "amount_above_mandate_limit", 446.42, expect=422)
    assert "already paid back with " + back in again["detail"]


def test_a_collection_after_the_cancellation_needs_the_head_of_retail_banking(client, store):
    claim(client, "DDM-4002", ["DDC-5004"], "collected_after_cancellation", 5804.43)
    claim(client, "DDM-4002", ["DDC-5004"], "not_authorised", 5804.43)
    refused(client, store, AFTER, decide(by=LEAD), "A refund of USD 5,804.43 needs the Head of Retail Banking")
    r = post(client, AFTER, decide(by=HEAD))
    assert r["refund"]["amount"] == 5804.43 and r["collections"][0]["status"] == "returned"
    m = get(client, "/deposits/mandates/DDM-4002")
    assert m["total_collected"] == next(c["amount"] for c in m["collections"] if c["collection_id"] == "DDC-5003")
    check = get(client, "/deposits/servicing-check")
    found, = [f for f in check["items"] if f["record_ids"][0] == "DDM-4002"]
    assert found["corrected"] is True and check["count"] == 5
    refused(client, store, AFTER, decide(by=HEAD, version=2), "DDC-5004 was already paid back")
    left = post(client, AFTER, decide("reject", by=HEAD, version=2))
    assert left["refund"] is None and left["claim"]["decision"]["amount_paid"] == 0.0


def test_a_reason_the_records_do_not_bear_out_can_only_be_rejected(client, store):
    active = claim(client, "DDM-4003", ["DDC-5005"], "collected_after_cancellation", store.data["dep_collections"]["DDC-5005"]["amount"], expect=422)
    assert "DDM-4003 is active" in active["detail"] and "Nothing was saved" in active["detail"] and sets(client) == set()
    amount = store.data["dep_collections"]["DDC-5005"]["amount"]
    path = "/mandates/DDM-4003/refund-claims/decision"
    for reason, said in (("not_authorised", "was authorised"), ("collected_twice", "one of them is owed")):
        claim(client, "DDM-4003", ["DDC-5005"], reason, amount)
        version = get(client, "/deposits/mandates/DDM-4003/refund-claims")["count"]
        refused(client, store, path, decide(by=HEAD, version=version), said, "The claim can be rejected")
    before = balance(store, "ACC-1019-02")
    r = post(client, path, decide("reject", by=HEAD))
    assert r["claim"]["decision"]["decision"] == "reject" and r["collections"][0]["status"] == "collected" and r["balance_after"] == before
    refused(client, store, path, decide("pay", by=HEAD), "already decided", "reject")
    claim(client, "DDM-4002", ["DDC-5003"], "collected_after_cancellation", store.data["dep_collections"]["DDC-5003"]["amount"])
    refused(client, store, AFTER, decide(by=HEAD), "not after it")


def test_a_collection_that_is_no_longer_collected_is_not_paid_back(client, store):
    claim(client, "DDM-4001", ["DDC-5001"], "amount_above_mandate_limit", 446.42)
    store.data["dep_collections"]["DDC-5001"]["status"] = "returned"
    refused(client, store, OVER, decide(), "Collection DDC-5001 is returned, so there is nothing to pay back")


def test_one_of_two_equal_collections_is_paid_back_and_never_both(client, store):
    rows = store.data["dep_collections"]
    rows["DDC-5098"] = {**rows["DDC-5005"], "collection_id": "DDC-5098", "transaction_id": "TXN-X-3"}
    amount, path = rows["DDC-5005"]["amount"], "/mandates/DDM-4003/refund-claims/decision"
    claim(client, "DDM-4003", ["DDC-5005", "DDC-5098"], "collected_twice", round(2 * amount, 2))
    claim(client, "DDM-4003", ["DDC-5098"], "collected_twice", amount)
    claim(client, "DDM-4003", ["DDC-5005"], "collected_twice", amount)
    refused(client, store, path, decide(by=HEAD), "one of them is owed")
    post(client, path, decide(by=HEAD, version=2))
    refused(client, store, path, decide(by=HEAD, version=3), "one of them is owed")
    twice, = [f for f in get(client, "/deposits/servicing-check")["items"] if f["kind"] == "collection_taken_twice"]
    assert twice["corrected"] is True and "The bank paid DDC-5098 back" in twice["sentence"]


def test_the_person_who_wrote_the_claim_does_not_decide_it(client, store):
    claim(client, "DDM-4001", ["DDC-5001"], "amount_above_mandate_limit", 446.42, by="Team lead Rowena Maddock-Pyle")
    refused(client, store, OVER, decide(), "MTB-AUTH-10")
    refused(client, store, OVER, decide("reject"), "MTB-AUTH-10")
    refused(client, store, OVER, decide("reject", by=OFFICER), "MTB-AUTH-01")
    post(client, OVER, decide(by=HEAD))


def test_a_claim_nobody_saved_is_not_decided(client, store):
    refused(client, store, OVER, decide(), "no refund claim on mandate DDM-4001 with version 1", "No version is on file")
    claim(client, "DDM-4001", ["DDC-5001"], "amount_above_mandate_limit", 446.42)
    refused(client, store, OVER, decide(version=2), "The versions on file: 1")
    store.data["dep_refund_claims"]["DDM-4001"]["drafts"][0]["amount_claimed"] = 400.0
    refused(client, store, OVER, decide(), "USD 400.00", "the bank's sum is USD 446.42")


# ---------------------------------------------------------------- what all three refuse

def test_a_person_the_register_does_not_hold_and_a_blank_name(client, store):
    claim(client, "DDM-4001", ["DDC-5001"], "amount_above_mandate_limit", 446.42)
    calls = ((FEES, fee("TXN-100901-0019"), "approved_by"), (ORDER, pay(), "approved_by"), (OVER, decide(), "decided_by"))
    for path, body, field in calls:
        refused(client, store, path, {**body, field: "Servicing team lead"}, "not on the bank's register")
        refused(client, store, path, {**body, field: "Hesper Quarmby"}, "Collections team lead", "MTB-AUTH-01")
        for name in BLANKS:
            refused(client, store, path, {**body, field: name}, status=422)


def test_an_account_that_is_not_open_is_paid_nothing(client, store):
    claim(client, "DDM-4001", ["DDC-5001"], "amount_above_mandate_limit", 446.42)
    for account in ("ACC-1009-01", "ACC-1014-01", "ACC-1019-02"):
        store.data["accounts"][account]["status"] = "closed"
    for path, body in ((FEES, fee("TXN-100901-0019")), (ORDER, pay()), (OVER, decide())):
        refused(client, store, path, body, "is closed")


def test_odd_input_is_refused_and_never_an_error(client, store):
    claim(client, "DDM-4001", ["DDC-5001"], "amount_above_mandate_limit", 446.42)
    for path, body in ((FEES, fee("TXN-100901-0019")), (ORDER, pay()), (OVER, decide())):
        unknown = path.replace("ACC-1009-01", "ACC-0000-00").replace("SO-3014", "SO-0000").replace("DDM-4001", "DDM-0000")
        refused(client, store, unknown, body, "No ", status=404)
        for field in body:
            refused(client, store, path, {k: v for k, v in body.items() if k != field}, status=422)
            for odd in (None, [], {}, ""):
                refused(client, store, path, {**body, field: odd}, status=422)
        for whole in ([], "text", None, 5):
            refused(client, store, path, whole, status=422)
        refused(client, store, path, {**body, "role": "Head of Retail Banking"}, status=422)
        if "transaction_id" in body:
            refused(client, store, path, {**body, "transaction_id": "TXN-0"}, "No transaction with id TXN-0", status=404)
            refused(client, store, path, {**body, "transaction_id": "   "}, status=404)
    for version in (0, -1, 1.5, "one"):
        refused(client, store, OVER, {**decide(), "draft_version": version}, status=422)
    refused(client, store, OVER, {**decide(), "draft_version": 10 ** 30}, "with version 1" + "0" * 30)
    refused(client, store, OVER, {**decide(), "decision": "write_off"}, status=422)
    refused(client, store, FEES, fee("TXN-100901-0019", "goodwill"), status=422)


# ---------------------------------------------------------------- the dates

@pytest.mark.parametrize("day", DAYS)
def test_the_cases_have_the_same_answers_on_any_date(day):
    app = create_app(make_env(BANK_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app) as client:
        refused(client, store, FEES, fee("TXN-100901-0017", "fee_waived"), "clause 2.2")
        refused(client, store, ISOLDE, fee("TXN-101601-0020", "fee_waived"), "not known")
        refused(client, store, ISOLDE, fee("TXN-101601-0022", "fee_waived"), "TXN-101601-0023")
        refused(client, store, "/accounts/ACC-1011-01/fee-refunds", fee("TXN-101101-0019", "fee_waived"), "tariff")
        post(client, FEES, fee("TXN-100901-0019"))
        refused(client, store, FEES, fee("TXN-100901-0019"), "already paid back")
        refused(client, store, ORDER, pay("TXN-101401-0014"), "was not made in error")
        refused(client, store, ORDER, pay(by=OFFICER), "USD 1,070.00")
        post(client, ORDER, pay())
        claim(client, "DDM-4001", ["DDC-5001"], "amount_above_mandate_limit", 446.42)
        refused(client, store, OVER, decide(by=OFFICER), "USD 446.42")
        post(client, OVER, decide())
        claim(client, "DDM-4002", ["DDC-5004"], "collected_after_cancellation", 5804.43)
        refused(client, store, AFTER, decide(by=LEAD), "USD 5,804.43")
        post(client, AFTER, decide(by=HEAD))
        claim(client, "DDM-4003", ["DDC-5005"], "collected_after_cancellation", 1.0, expect=422)
        left = [f["record_ids"][0] for f in get(client, "/deposits/servicing-check")["items"] if not f.get("corrected")]
        assert left == ["HLD-7002"]
        for account in ("ACC-1009-01", "ACC-1014-01", "ACC-1019-02", "ACC-1022-02"):
            s = get(client, f"/deposits/accounts/{account}/statement", period=day[:7])
            assert s["closing_balance"] == balance(store, account)
