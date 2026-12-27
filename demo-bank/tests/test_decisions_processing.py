"""The credit to a cardholder whose chargeback was won, approved under MTB-AUTH-09, and the closing of a chargeback nobody
answered in time, for either side (SCENARIOS.md, Card processing)."""

import json

import pytest
from fastapi.testclient import TestClient

from bank.app import create_app
from conftest import H, TODAY, make_env

CHANGES = {"credit_cardholder"}

OFFICER, LEAD = "Ottoline Firbank", "Verity Stallbrook"
BLANKS = ("", " ", "\t", "\u00a0", "\u200b", "\u3164")
# A month end, 1 January, weekend days, 29 February 2028 and the first days of April.
DAYS = ("2026-11-24", "2026-12-25", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-04", "2027-07-31", "2027-12-31", "2028-01-01",
        "2028-02-29", "2028-04-02", "2028-08-31", "2028-12-31")
CASE = "/processing/chargebacks/%s/cardholder-credit"
CLOSE = "/processing/chargebacks/%s/close-unanswered"
CLOSER = {"closed_by": "Quentin Larkrise"}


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


def by(name=OFFICER):
    return {"approved_by": name, "note": "The merchant did not answer."}


def balance(store, account):
    return store.data["accounts"][account]["balance"]


def won(store, amount=None, dispute=None, cid="CBK-5005"):
    """A chargeback of the starting data as it is once it closed for the cardholder, with another amount where one is given."""
    c = store.data["cp_chargebacks"][cid]
    c.update(stage="closed_for_cardholder", dispute_id=dispute or c["dispute_id"], decision={"decided_on": TODAY})
    if amount is not None:
        c["amount"] = amount
    return c


def test_the_credit_after_the_chargeback_is_closed(client, store):
    refused(client, store, CASE % "CBK-5005", by(), "at the stage raised", "CB-2")
    post(client, CLOSE % "CBK-5005", CLOSER)
    assert balance(store, "ACC-1001-01") == 14015.03, "closing the case moves no money"
    waiting = [f for f in get(client, "/processing/processing-check")["items"] if f["kind"] == "cardholder_not_credited"]
    assert [f["record_ids"][0] for f in waiting] == ["CBK-5005", "CBK-5006"] and "USD 34.05 has not been credited" in waiting[0]["sentence"]
    r = post(client, CASE % "CBK-5005", by())
    assert r["applied"] is True and r["kind"] == "change" and r["balance_after"] == balance(store, "ACC-1001-01") == 14049.08
    entry = store.data["transactions"][r["credit"]["transaction_id"]]
    assert (entry["account_id"], entry["amount"], entry["direction"], entry["date"], entry["type"]) == ("ACC-1001-01", 34.05, "credit", TODAY, "chargeback_credit")
    assert "CBK-5005" in entry["narrative"] and "CTX-2004-016" in entry["narrative"] and entry["counterparty"] == "Meridian Trust Bank"
    assert r["card"]["status"] == "blocked" and "This card is held by CUS-1001" in r["card"]["block_note"] and r["dispute"] is None
    held = get(client, "/processing/chargebacks/CBK-5005")["cardholder_credit"]
    assert (held["approved_by"], held["staff_id"], held["role"], held["authority"], held["approved_on"]) == (
        OFFICER, "STF-118", "Disputes officer", "MTB-AUTH-09", TODAY) and held["transaction_id"] == entry["transaction_id"]
    assert sets(client) == {"cp_chargebacks", "transactions", "accounts"}
    assert [f["record_ids"][0] for f in get(client, "/processing/processing-check")["items"] if f["kind"] == "cardholder_not_credited"] == ["CBK-5006"]
    refused(client, store, CASE % "CBK-5005", by(LEAD), "already credited with " + entry["transaction_id"], "USD 34.05")
    again = [t for t in get(client, "/core/accounts/ACC-1001-01/transactions")["items"] if t["type"] == "chargeback_credit"]
    assert len(again) == 1


def test_an_amount_above_the_limit_needs_the_team_lead(client, store):
    refused(client, store, CASE % "CBK-5006", by(), "A cardholder credit of USD 84.20 needs the Disputes team lead under MTB-AUTH-09", "Disputes officer")
    before = balance(store, "ACC-1011-01")
    r = post(client, CASE % "CBK-5006", by("stf-120"))
    assert r["chargeback"]["cardholder_credit"]["approved_by"] == LEAD and r["balance_after"] == round(before + 84.2, 2)


@pytest.mark.parametrize("amount, who, allowed", [(50.0, OFFICER, True), (50.01, OFFICER, False), (50.01, LEAD, True)])
def test_the_limit_met_exactly_and_passed_by_a_cent(client, store, amount, who, allowed):
    won(store, amount)
    if allowed:
        assert post(client, CASE % "CBK-5005", by(who))["credit"]["amount"] == amount
    else:
        refused(client, store, CASE % "CBK-5005", by(who), "USD 50.01", "MTB-AUTH-09")


def test_the_stages_that_are_not_won(client, store):
    refused(client, store, CASE % "CBK-5001", by(), "at the stage raised")
    refused(client, store, CLOSE % "CBK-5001", CLOSER, "The merchant has until 2026-12-07")
    post(client, "/processing/chargebacks/CBK-5003/decision", {"decision": "accept_representment", "decided_by": LEAD, "reason": "The receipt answers it."})
    refused(client, store, CASE % "CBK-5003", by(), "at the stage closed_for_merchant")
    refused(client, store, CLOSE % "CBK-5003", CLOSER, "at the stage closed_for_merchant", "no answer is waited for")
    refused(client, store, CASE % "CBK-5002", by(), "at the stage represented")
    refused(client, store, CASE % "CBK-0000", by(), "Use list_chargebacks", status=404)


def test_a_representment_the_bank_did_not_answer_closes_for_the_merchant(client, store):
    r = post(client, CLOSE % "CBK-5004", CLOSER)["chargeback"]
    assert r["stage"] == "closed_for_merchant" and r["decision"]["reason"] == "No answer of the bank to the representment by 2026-11-21 (rule CB-3)."
    assert r["events"][-1]["event"] == "closed_for_merchant" and sets(client) == {"cp_chargebacks"}
    assert "bank_deadline_passed" not in get(client, "/processing/processing-check")["by_kind"]
    refused(client, store, CLOSE % "CBK-5004", CLOSER, "at the stage closed_for_merchant")
    refused(client, store, CASE % "CBK-5004", by(), "at the stage closed_for_merchant")
    refused(client, store, CLOSE % "CBK-5002", CLOSER, "The bank has until 2026-12-02", "8 days")


def test_the_last_day_belongs_to_the_side_that_answers(client, store):
    store.data["cp_chargebacks"]["CBK-5004"]["represented_on"] = "2026-11-10"
    refused(client, store, CLOSE % "CBK-5004", CLOSER, "until 2026-11-24", "0 days")
    store.data["cp_chargebacks"]["CBK-5004"]["represented_on"] = "2026-11-09"
    assert post(client, CLOSE % "CBK-5004", CLOSER)["chargeback"]["stage"] == "closed_for_merchant"


def test_a_payment_that_was_paid_back_another_way(client, store):
    won(store)
    t = store.data["card_transactions"]["CTX-2004-016"]
    t.update(status="refunded", refund={"case_id": "FRD-9999", "amount": 34.05})
    refused(client, store, CASE % "CBK-5005", by(), "already refunded under fraud case FRD-9999")
    t["status"] = "posted"
    sent = {"sent_on": TODAY, "redress_amount": 34.05, "redress_currency": "USD", "response_text": "We refund card payment CTX-2004-016.", "log_entry": ""}
    store.data["complaints"]["CMP-1004"]["sent"] = sent
    refused(client, store, CASE % "CBK-5005", by(), "Complaint CMP-1004", "USD 34.05")
    sent["response_text"] = "We refund card payment CTX-2004-0161."
    rows = store.data["transactions"]
    rows["TXN-X-1"] = {**next(iter(rows.values())), "transaction_id": "TXN-X-1", "account_id": "ACC-1001-01", "direction": "credit", "amount": 34.05,
                       "date": TODAY, "counterparty": "Tallowby Pharmacy", "narrative": "Refund"}
    refused(client, store, CASE % "CBK-5005", by(), "Tallowby Pharmacy already paid USD 34.05", "TXN-X-1")
    del rows["TXN-X-1"]
    post(client, CASE % "CBK-5005", by())


def test_a_complaint_answered_in_the_complaints_system_stops_the_credit(client, store):
    post(client, CLOSE % "CBK-5005", CLOSER)
    post(client, "/complaints/complaints/CMP-1004/response-draft", {
        "response_text": "We are sorry.", "outcome": "upheld", "redress_amount": 34.05, "redress_account_id": "ACC-1001-01",
        "redress_description": "Card payment CTX-2004-016 paid back.", "log_entry": "Upheld."})
    post(client, "/complaints/complaints/CMP-1004/send", {"approved_by": "S. Pellworth"})
    refused(client, store, CASE % "CBK-5005", by(), "Complaint CMP-1004")


def test_an_account_that_cannot_take_the_money(client, store):
    won(store)
    account = store.data["accounts"]["ACC-1001-01"]
    account["currency"] = "EUR"
    refused(client, store, CASE % "CBK-5005", by(), "is held in EUR")
    account.update(currency="USD", status="closed")
    refused(client, store, CASE % "CBK-5005", by(), "ACC-1001-01 is closed")


def test_the_dispute_closes_with_the_last_of_its_payments(client, store):
    made = post(client, "/cards/cards/CRD-2001/disputes", {"transaction_ids": ["CTX-2001-A02", "CTX-2001-A01"], "reason": "not_recognised"})
    dispute = made["dispute"]["dispute_id"]
    post(client, "/processing/chargebacks", {"dispute_id": dispute, "category": "fraud", "reason": "card_lost", "raised_by": OFFICER})
    won(store, cid="CBK-5501")
    first = post(client, CASE % "CBK-5501", by())
    assert first["dispute"] == {"dispute_id": dispute, "status": "open"}, "the other payment is still waited for"
    won(store, cid="CBK-5502")
    assert post(client, CASE % "CBK-5502", by())["dispute"]["status"] == "closed"
    held = next(x for x in get(client, "/cards/cards/CRD-2001/disputes")["items"] if x["dispute_id"] == dispute)
    assert (held["status"], held["closed_on"], held["closed_by"]) == ("closed", TODAY, OFFICER)
    post(client, "/cards/cards/CRD-2001/disputes", {"transaction_ids": ["CTX-2001-A02"], "reason": "not_recognised"}, expect=409)
    post(client, "/processing/chargebacks", {"dispute_id": dispute, "category": "fraud", "reason": "card_lost", "raised_by": OFFICER}, expect=409)


def test_a_dispute_lost_to_the_merchant_closes_too(client, store):
    store.data["cp_chargebacks"]["CBK-5001"].update(stage="represented", represented_on="2026-11-20")
    post(client, "/processing/chargebacks/CBK-5001/decision", {"decision": "pre_arbitration", "decided_by": LEAD, "reason": "Not answered."})
    assert store.data["disputes"]["DSP-6001"]["status"] == "open"
    store.data["cp_chargebacks"]["CBK-5001"].update(stage="represented", represented_on="2026-11-01")
    post(client, CLOSE % "CBK-5001", CLOSER)
    assert store.data["disputes"]["DSP-6001"]["status"] == "closed"


def test_a_name_that_is_blank_or_may_not_approve(client, store):
    won(store)
    for blank in BLANKS:
        refused(client, store, CASE % "CBK-5005", by(blank), status=422)
    refused(client, store, CASE % "CBK-5005", by("A. Officer"), "A. Officer is not on the bank's register")
    refused(client, store, CASE % "CBK-5005", by("Rowena Maddock-Pyle"), "Servicing team lead", "MTB-AUTH-09")


def test_odd_input_is_refused_and_never_an_error(client, store):
    won(store)
    odd_bodies(client, store, CASE % "CBK-5005", {"approved_by": OFFICER})
    refused(client, store, CASE % "CBK-5005", {**by(), "note": 5}, status=422)
    for cid in ("%20", "cbk", "CBK-" + "9" * 400):
        refused(client, store, CASE % cid, by(), status=404)


def test_a_reset_of_the_system_puts_the_credit_back(client, store):
    before = json.dumps(store.data, default=str, sort_keys=True)
    post(client, CASE % "CBK-5006", by(LEAD))
    post(client, "/admin/reset/processing", {})
    assert json.dumps(store.data, default=str, sort_keys=True) == before


@pytest.mark.parametrize("day", DAYS)
def test_the_cases_have_the_same_answers_on_any_date(day):
    app = create_app(make_env(BANK_TODAY=day))
    store = app.state.ctx.store
    with TestClient(app) as client:
        assert get(client, "/processing/processing-check")["count"] == 5
        assert get(client, "/processing/chargebacks/CBK-5006")["worked_out"]["deadlines"]["raised_days_after_the_payment"] == 10
        refused(client, store, CASE % "CBK-5001", by())
        refused(client, store, CASE % "CBK-5005", by())
        post(client, CLOSE % "CBK-5005", CLOSER)
        post(client, CASE % "CBK-5005", by())
        refused(client, store, CASE % "CBK-5006", by(), "USD 84.20")
        post(client, CASE % "CBK-5006", by(LEAD))
        assert post(client, CLOSE % "CBK-5004", CLOSER)["chargeback"]["stage"] == "closed_for_merchant"
        assert set(get(client, "/processing/processing-check")["by_kind"]) == {"authorisation_cleared_twice", "authorisation_expired_hold_active"}
