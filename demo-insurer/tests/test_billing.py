"""The billing system, and the transactions on a policy: the right answers of SCENARIOS.md, each change and each refusal,
and the flow from an unpaid invoice to a cancellation for non-payment and a reinstatement."""

from datetime import date

import pytest

from conftest import H, TODAY
from insurer.seed_billing import BILLED_DAYS_BEFORE_DUE, DAYS_BETWEEN, INSTALMENTS


def get(client, path):
    r = client.get(path, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


# ------------------------------------------------------------ the rules and the accounts

def test_the_billing_rules_are_ten_numbered_rules(client):
    rules = get(client, "/billing/rules")["rules"]
    assert [r["rule_id"] for r in rules] == [f"BR-{n}" for n in range(1, 11)]


def test_every_account_bills_a_policy_of_the_policy_system_at_its_premium(client, store):
    from insurer.seed_policy import annual_premium, endorsement_premiums
    assert len(store.data["bl_accounts"]) == 80
    for a in store.data["bl_accounts"].values():
        policy = store.data["policies"][a["policy_id"]]
        # the premium on the account is the one the transactions on the policy give for the insurer date
        last = max((x for x in store.data["policy_transactions"].values()
                    if x["policy_id"] == a["policy_id"] and x["status"] == "issued" and x["effective_date"] <= TODAY),
                   key=lambda x: (x["created_on"], x["transaction_id"]))
        assert a["holder"] == policy["holder"] and a["annual_premium"] == last["annual_premium_after"], a["account_id"]
        premium = sum(item["amount"] for i in store.data["bl_invoices"].values() if i["account_id"] == a["account_id"]
                      for item in i["items"] if item["charge_category"] == "premium")
        for_the_period = annual_premium(policy) + sum(m["premium_change"] for m in endorsement_premiums(policy))
        assert round(premium, 2) == round(for_the_period, 2), a["account_id"]


def test_an_account_is_found_by_name_or_policy_and_the_list_is_paged(client):
    assert [r["account_id"] for r in get(client, "/billing/accounts?text=Quillby")["items"]] == ["BA-9105"]
    assert [r["account_id"] for r in get(client, "/billing/accounts?text=POL-2013")["items"]] == ["BA-9112"]
    first = get(client, "/billing/accounts?limit=5")
    assert (first["count"], first["total"], first["next_offset"]) == (5, 80, 5)
    last = get(client, "/billing/accounts?limit=5&offset=75")
    assert (last["count"], last["next_offset"]) == (5, None)
    seen = [r["account_id"] for off in range(0, 80, 5) for r in get(client, f"/billing/accounts?limit=5&offset={off}")["items"]]
    assert len(seen) == len(set(seen)) == 80
    assert len(get(client, "/billing/accounts?past_due_only=true")["items"]) == 10
    assert client.get("/billing/accounts?limit=500", headers=H).status_code == 422
    assert client.get("/billing/accounts/BA-0000", headers=H).status_code == 404


def test_an_account_up_to_date_and_its_invoice_statuses(client):
    a = get(client, "/billing/accounts/BA-9101")
    assert a["position"]["past_due_amount"] == 0 and a["position"]["sentence"] == "Nothing is past due."
    assert a["position"]["next_due_date"] == "2026-12-01" and a["open_delinquency_id"] is None
    rows = get(client, "/billing/accounts/BA-9101/invoices")["items"]
    assert [r["status"] for r in rows] == ["paid"] * 7 + ["billed"] + ["planned"] * 4
    assert rows[0]["total"] == 70.5  # 810.00 a year in twelve instalments of 67.50, each with the fee of 3.00


# ------------------------------------------------------------ the delinquencies, measured

NEXT_STEPS = {
    "DLQ-9301": ("BA-9102", 12, 65.5, "send_notice_of_cancellation", "BR-6"),
    "DLQ-9302": ("BA-9103", 4, 55.5, "wait", "BR-5"),
    "DLQ-9303": ("BA-9104", 5, 150.0, "send_reminder", "BR-5"),
    "DLQ-9304": ("BA-9105", 31, 123.0, "cancel_for_non_payment", "BR-7"),
    "DLQ-9305": ("BA-9106", 25, 66.67, "cancel_for_non_payment", "BR-7"),
    "DLQ-9306": ("BA-9107", 24, 63.5, "wait_for_the_notice_period", "BR-7"),
    "DLQ-9307": ("BA-9108", 9, 258.0, "send_reminder", "BR-5"),
    "DLQ-9308": ("BA-9111", 8, 215.5, "apply_the_unapplied_payment", "BR-3"),
    "DLQ-9309": ("BA-9112", 80, 85.66, "none", None),
    "DLQ-9310": ("BA-9113", 20, 147.5, "refer_to_the_broker_accounts_team", "BR-10"),
}


@pytest.mark.parametrize("dlq", sorted(NEXT_STEPS))
def test_each_delinquency_gives_the_step_the_rules_give(client, dlq):
    account, days, owed, step, rule = NEXT_STEPS[dlq]
    q = get(client, f"/billing/delinquencies/{dlq}")
    m = q["measured"]
    assert q["account_id"] == account
    assert (m["days_past_due"], m["past_due_amount"], m["next_step"], m["rule"]) == (days, owed, step, rule)


def test_the_dates_of_the_notices(client):
    assert get(client, "/billing/delinquencies/DLQ-9304")["cancellation_date"] == "2026-11-20"
    assert get(client, "/billing/delinquencies/DLQ-9305")["cancellation_date"] == "2026-11-26"  # the insurer date itself
    assert get(client, "/billing/delinquencies/DLQ-9306")["cancellation_date"] == "2026-11-27"  # the day after
    m = get(client, "/billing/delinquencies/DLQ-9301")["measured"]
    assert m["reminder_sent_on"] == "2026-11-19" and m["cancellation_date_if_the_notice_is_sent_on_the_insurer_date"] == "2026-12-11"
    listed = get(client, "/billing/delinquencies?status=open")
    assert listed["total"] == 9 and all(r["status"] == "open" for r in listed["items"])


def test_a_returned_payment_pays_nothing(client):
    p = get(client, "/billing/payments/PAY-9108-04")
    assert (p["status"], p["return_reason"], p["returned_on"], p["applied_to"]) == ("returned", "insufficient_funds", "2026-11-20", [])
    inv = get(client, "/billing/invoices/INV-9108-04")
    assert (inv["status"], inv["amount_due"], inv["days_past_due"], inv["payments_applied"]) == ("past_due", 258.0, 9, [])
    assert [i["charge_category"] for i in inv["items"]] == ["premium", "fee"] and inv["items"][1]["amount"] == 25.0
    a = get(client, "/billing/accounts/BA-9108")
    assert (a["payments_posted"], a["payments_returned"]) == (3, 1)
    assert len(get(client, "/billing/accounts/BA-9108/payments?status=returned")["items"]) == 1


def test_the_policy_cancelled_for_non_payment_does_not_meet_the_reinstatement_rule(client):
    r = get(client, "/billing/accounts/BA-9112/reinstatement")
    assert r["applies"] is True and r["meets_the_rule"] is False
    assert (r["amount_that_was_past_due"], r["amount_held_unapplied"], r["days_since_the_cancellation_date"]) == (85.66, 85.66, 40)
    assert [c["met"] for c in r["conditions"]] == [True, False, False]
    assert [x["record"] for x in r["losses_reported"]] == ["LR-3003"]
    assert get(client, "/billing/accounts/BA-9101/reinstatement")["applies"] is False
    voided = get(client, "/billing/accounts/BA-9112/invoices?status=void")
    assert voided["total"] == 7


# ------------------------------------------------------------ drafts

def test_a_review_is_a_draft_and_changes_nothing_else(client, store):
    before = store.data["bl_delinquencies"]["DLQ-9301"]["steps"][:]
    body = {"finding": "INV-9102-03 is 12 days past due and a reminder went on 19 Nov 2026.", "rule_id": "BR-6",
            "proposal": "send notice of cancellation", "amount": 65.5,
            "quotes": [{"source": "DLQ-9301", "words": "12"}]}
    saved = post(client, "/billing/accounts/BA-9102/reviews", body)
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1 and saved["draft"]["proposal"] == "send_notice_of_cancellation"
    assert post(client, "/billing/accounts/BA-9102/reviews", body)["draft"]["version"] == 2
    assert store.data["bl_delinquencies"]["DLQ-9301"]["steps"] == before
    assert get(client, "/billing/accounts/BA-9102")["drafts_on_file"]["review_drafts"] == 2
    assert len(get(client, "/billing/accounts/BA-9102/drafts")["review_drafts"]) == 2
    post(client, "/billing/accounts/BA-9102/reviews", {"finding": "x", "proposal": "send_reminder"}, 422)
    post(client, "/billing/accounts/BA-9102/reviews", {"finding": "x", "proposal": "no_action", "rule": "BR-1"}, 422)


def test_a_refund_needs_money_held_nothing_past_due_and_the_right_role(client, store):
    post(client, "/billing/accounts/BA-9109/refund-requests", {"amount": 931, "reason": "Paid twice.", "pay_to": "Isaura Venn"}, 409)
    post(client, "/billing/accounts/BA-9111/refund-requests", {"amount": 100, "reason": "x", "pay_to": "Ansel Whitlocke"}, 409)
    saved = post(client, "/billing/accounts/BA-9109/refund-requests",
                 {"amount": 930, "reason": "The premium was paid twice: PAY-9109-01 and PAY-9109-02.", "pay_to": "Isaura Venn"})
    assert saved["kind"] == "draft" and store.data["bl_accounts"]["BA-9109"]["unapplied_amount"] == 930.0
    approve = {"draft_version": 1, "approved_by": "Nell Arkwright", "role": "billing clerk"}
    refused = post(client, "/billing/accounts/BA-9109/refunds", approve, 409)
    assert "billing supervisor" in refused["detail"] and refused["applied"] is False
    post(client, "/billing/accounts/BA-9109/refunds", {**approve, "draft_version": 2}, 409)
    done = post(client, "/billing/accounts/BA-9109/refunds", {**approve, "role": "billing supervisor"})
    assert done["refund"]["refund_id"] == "RFD-9601" and done["position"]["unapplied_amount"] == 0
    assert get(client, "/billing/refunds")["items"][0]["amount"] == 930.0
    assert store.data["bl_payments"]["PAY-9109-02"]["unapplied_amount"] == 0


# ------------------------------------------------------------ changes

def test_a_notice_is_sent_only_when_the_rules_give_it(client):
    early = post(client, "/billing/delinquencies/DLQ-9302/notices", {"notice": "reminder", "sent_by": "Nell Arkwright"}, 409)
    assert "4 days past due" in early["detail"] and "Nothing was sent" in early["detail"]
    post(client, "/billing/delinquencies/DLQ-9303/notices", {"notice": "notice_of_cancellation", "sent_by": "Nell Arkwright"}, 409)
    post(client, "/billing/delinquencies/DLQ-9310/notices", {"notice": "reminder", "sent_by": "Nell Arkwright"}, 409)  # agency bill
    post(client, "/billing/delinquencies/DLQ-9308/notices", {"notice": "notice_of_cancellation", "sent_by": "Nell Arkwright"}, 409)
    assert post(client, "/billing/delinquencies/DLQ-9303/notices", {"notice": "reminder", "sent_by": "Nell Arkwright"})["applied"] is True
    assert get(client, "/billing/delinquencies/DLQ-9303")["measured"]["next_step"] == "wait"  # 5 days: the notice goes at 10
    sent = post(client, "/billing/delinquencies/DLQ-9301/notices", {"notice": "notice_of_cancellation", "sent_by": "Nell Arkwright"})
    assert sent["cancellation_date_in_the_notice"] == "2026-12-11"
    assert get(client, "/billing/delinquencies/DLQ-9301")["measured"]["next_step"] == "wait_for_the_notice_period"


def test_unapplied_money_is_applied_and_the_delinquency_is_settled(client, store):
    done = post(client, "/billing/accounts/BA-9111/apply-unapplied", {"applied_by": "Nell Arkwright"})
    assert done["applied_to"] == [{"invoice_id": "INV-9111-02", "amount": 215.5}] and done["delinquency_settled"] == "DLQ-9308"
    assert done["position"]["past_due_amount"] == 0 and done["position"]["unapplied_amount"] == 0
    assert store.data["bl_delinquencies"]["DLQ-9308"]["status"] == "settled"
    post(client, "/billing/accounts/BA-9111/apply-unapplied", {"applied_by": "Nell Arkwright"}, 409)
    post(client, "/billing/accounts/BA-9112/apply-unapplied", {"applied_by": "Nell Arkwright"}, 409)  # the policy is cancelled


def test_a_payment_goes_to_the_oldest_invoice_first_and_the_rest_is_held(client):
    done = post(client, "/billing/accounts/BA-9105/payments", {"amount": 100, "method": "card", "recorded_by": "Nell Arkwright"})
    assert done["payment"]["applied_to"] == [{"invoice_id": "INV-9105-03", "amount": 61.5}, {"invoice_id": "INV-9105-04", "amount": 38.5}]
    assert done["delinquency_settled"] is None and done["position"]["past_due_amount"] == 23.0
    done = post(client, "/billing/accounts/BA-9105/payments", {"amount": 200, "method": "card", "recorded_by": "Nell Arkwright"})
    assert done["delinquency_settled"] == "DLQ-9304"  # paid before the policy was cancelled: it stays in force (BR-7)
    assert done["payment"]["unapplied_amount"] == 177.0 and done["position"]["unapplied_amount"] == 177.0  # the next invoice is not billed yet
    assert get(client, "/policy/policies/POL-2006")["status"] == "in_force"
    post(client, "/billing/delinquencies/DLQ-9304/cancel-policy", {"requested_by": "Ines Calloway"}, 409)


def test_recording_a_returned_payment_reopens_the_invoice_with_the_fee(client):
    done = post(client, "/billing/payments/PAY-9110-01/return", {"reason": "account closed", "recorded_by": "Nell Arkwright"})
    assert done["fee_added_to"] == "INV-9110-01" and done["delinquency_opened"] == "DLQ-9401"
    assert done["position"]["past_due_amount"] == 792.0  # 767.00 and the fee of 25.00
    post(client, "/billing/payments/PAY-9110-01/return", {"reason": "account_closed", "recorded_by": "Nell Arkwright"}, 409)


def test_a_write_off_is_held_to_the_role(client):
    body = {"amount": 55.5, "reason": "Agreed by the supervisor.", "approved_by": "Nell Arkwright", "role": "billing clerk"}
    post(client, "/billing/invoices/INV-9103-09/write-off", body, 409)
    post(client, "/billing/invoices/INV-9103-09/write-off", {**body, "amount": 60, "role": "billing supervisor"}, 409)
    assert post(client, "/billing/invoices/INV-9103-09/write-off", {**body, "amount": 10})["invoice"]["amount_due"] == 45.5
    done = post(client, "/billing/invoices/INV-9103-09/write-off", {**body, "amount": 45.5, "role": "billing supervisor"})
    assert done["invoice"]["status"] == "written_off" and done["delinquency_settled"] == "DLQ-9302"


# ------------------------------------------------------------ the transactions on a policy

def test_a_policy_built_as_cancelled_stops_on_a_day_inside_its_period():
    """A row of build_policies that is built as cancelled says how many days before the insurer date its cover stopped.
    A day outside the period stops the build with the policy named: no return premium can be worked out for it."""
    import pytest
    from datetime import date
    from insurer.seed_policy import _dated, _home, _motor, build_policies
    today = date.fromisoformat(TODAY)

    def row(**fields):       # a policy that started 20 days before the insurer date
        return _motor("POL-9999", "Test Holder", "1 Test Street, Tallowby, Meridia", "Halden Crest 1.6 saloon, 2022", "TB-0000-X",
                      12000, 300, 20, **fields)

    assert _dated(row(), today)["cancelled_on"] is None
    assert _dated(row(status="cancelled", cancelled_ago=10), today)["cancelled_on"] == "2026-11-16"
    assert _dated(row(status="cancelled", cancelled_ago=20), today)["cancelled_on"] == "2026-11-06"   # the first day: no day covered
    with pytest.raises(ValueError, match="POL-9999 is built as cancelled with effect from 2026-10-17, which is outside its period"):
        _dated(row(status="cancelled"), today)                                                        # 40 days back, before it started
    with pytest.raises(ValueError, match="outside its period"):
        _dated(row(status="cancelled", cancelled_ago=-400), today)                                    # after the period ended
    with pytest.raises(ValueError, match="outside its period"):
        _dated(row(status="cancelled", cancelled_ago=21), today)                                      # the day before it started
    # the build writes a cancellation for non-payment, which takes effect only on a date that has come
    assert _dated(row(status="cancelled", cancelled_ago=0), today)["cancelled_on"] == TODAY
    with pytest.raises(ValueError, match="POL-9999 is built as cancelled with effect from 2026-11-27, after the insurer date. "
                                         "The build writes the cancellation as one for non-payment"):
        _dated(row(status="cancelled", cancelled_ago=-1), today)
    # a period that has ended: its last day builds, the day after stops
    def ended(ago):          # started 400 days back, 365 days long, so its last day is 36 days back
        return _motor("POL-9997", "Test Holder", "1 Test Street, Tallowby, Meridia", "Halden Crest 1.6 saloon, 2022", "TB-0000-Y",
                      12000, 300, 400, term=365, status="cancelled", cancelled_ago=ago)
    assert _dated(ended(36), today)["cancelled_on"] == "2026-10-21"
    with pytest.raises(ValueError, match="POL-9997 is built as cancelled with effect from 2026-10-22, which is outside its period"):
        _dated(ended(35), today)
    # a home row is held to the same days
    home = _home("POL-9998", "Test Holder", "2 Test Street, Tallowby, Meridia", 200000, 30000, 250, 20, status="cancelled", cancelled_ago=5)
    assert _dated(home, today)["cancelled_on"] == "2026-11-21"
    with pytest.raises(ValueError, match="POL-9998 is built as cancelled with effect from 2026-10-17, which is outside its period"):
        _dated(_home("POL-9998", "Test Holder", "2 Test Street, Tallowby, Meridia", 200000, 30000, 250, 20, status="cancelled"), today)
    # a period has at least one day: the sums divide by the days of the period
    assert (_dated(row(term=1), today)["period_start"], _dated(row(term=1), today)["period_end"]) == ("2026-11-06", "2026-11-06")
    for term in (0, -5):
        with pytest.raises(ValueError, match=f"POL-9999 is built with a period of {term} days"):
            _dated(row(term=term), today)
    assert _dated(row(status="cancelled", cancelled_ago=20, term=1), today)["cancelled_on"] == "2026-11-06"
    policies = build_policies(today)
    stopped = [p for p in policies.values() if p["status"] == "cancelled"]
    assert [(p["policy_id"], p["cancelled_on"]) for p in stopped] == [("POL-2013", "2026-10-17")]
    assert not [key for p in policies.values() for key in p if key.startswith("_")]


def test_every_policy_has_its_transactions(client, store):
    assert len(store.data["policy_transactions"]) == 83
    rows = get(client, "/policy/policies/POL-2013/transactions")["items"]
    assert [(r["type"], r["status"], r["effective_date"], r["reason"]) for r in rows] == [
        ("new_business", "issued", "2026-05-20", None), ("cancellation", "issued", "2026-10-17", "non_payment")]
    lapsed = get(client, "/policy/policies/POL-2003/transactions")["items"]
    assert [(r["type"], r["status"]) for r in lapsed] == [("new_business", "issued"), ("renewal", "not_taken")]
    tx = get(client, f"/policy/transactions/{rows[1]['transaction_id']}")
    assert (tx["source"], tx["refund_method"], tx["premium_change"]) == ("insurer", "pro_rata", -281.56)
    assert client.get("/policy/transactions/PTX-0000", headers=H).status_code == 404


def test_the_cancellation_figures_by_each_method(client):
    base = "/policy/policies/POL-2006/cancellation-figures?effective_date="
    pro = get(client, base + "2026-11-20")
    assert (pro["annual_premium"], pro["days_on_risk"], pro["earned_premium"], pro["return_premium"]) == (702.0, 114, 219.25, 482.75)
    assert get(client, base + "2026-11-20&refund_method=short_rate")["return_premium"] == 434.48
    assert get(client, base + "2026-07-29&refund_method=flat")["return_premium"] == 702.0
    assert client.get(base + "2026-11-20&refund_method=flat", headers=H).status_code == 409
    assert client.get(base + "2025-01-01", headers=H).status_code == 409
    assert client.get(base + "20 Nov", headers=H).status_code == 422


def test_a_policy_is_cancelled_at_the_holders_request_and_reinstated_by_an_underwriter(client, store):
    body = {"reason": "insured_request", "source": "insured", "effective_date": "2026-11-26", "refund_method": "short_rate",
            "cancelled_by": "Maren Oakhill"}
    done = post(client, "/policy/policies/POL-2001/cancel", body)
    assert done["transaction"]["transaction_id"] == "PTX-5101" and done["figures"]["refund_method"] == "short_rate"
    assert done["invoices_voided"] == [f"INV-9101-{n:02d}" for n in range(8, 13)]
    assert get(client, "/policy/policies/POL-2001/cover?on=2026-11-26")["in_force"] is False
    assert get(client, "/policy/policies/POL-2001/cover?on=2026-11-25")["in_force"] is True
    post(client, "/policy/policies/POL-2001/cancel", body, 409)
    back = post(client, "/policy/policies/POL-2001/reinstate", {"reason": "underwriter decision", "reinstated_by": "Maren Oakhill"})
    assert back["transaction"]["effective_date"] == "2026-11-26" and len(back["invoices_restored"]) == 5
    assert get(client, "/policy/policies/POL-2001")["status"] == "in_force"
    assert [t["type"] for t in get(client, "/policy/policies/POL-2001/transactions")["items"]] == ["new_business", "cancellation", "reinstatement"]
    post(client, "/policy/policies/POL-2001/reinstate", {"reason": "cancelled_in_error", "reinstated_by": "Maren Oakhill"}, 409)


def test_non_payment_is_refused_by_the_policy_system_until_billing_gives_it(client):
    body = {"reason": "non_payment", "source": "insurer", "effective_date": "2026-11-26", "refund_method": "pro_rata",
            "cancelled_by": "Maren Oakhill"}
    assert "wait_for_the_notice_period" in post(client, "/policy/policies/POL-2016/cancel", body, 409)["detail"]
    assert "no open delinquency" in post(client, "/policy/policies/POL-2001/cancel", body, 409)["detail"]
    assert "2026-11-20" in post(client, "/policy/policies/POL-2006/cancel", body, 409)["detail"]  # the date in the notice
    assert post(client, "/policy/policies/POL-2006/cancel", {**body, "effective_date": "2026-11-20"})["status"] == "cancelled"


def test_the_policy_already_cancelled_is_not_reinstated_on_payment(client):
    refused = post(client, "/policy/policies/POL-2013/reinstate", {"reason": "payment_received", "reinstated_by": "Maren Oakhill"}, 409)
    assert "40 days" in refused["detail"] and "LR-3003" in refused["detail"]
    assert get(client, "/policy/policies/POL-2013")["status"] == "cancelled"


# ------------------------------------------------------------ the whole flow, across the two systems

def test_from_the_end_of_the_notice_to_cancellation_payment_and_reinstatement(client, store):
    client.post("/admin/mark", headers=H)
    done = post(client, "/billing/delinquencies/DLQ-9304/cancel-policy", {"requested_by": "Ines Calloway"})
    assert done["cancelled_with_effect_from"] == "2026-11-20" and done["invoices_voided"][0] == "INV-9105-04"
    assert done["interested_parties_to_notify"] == [] and done["message"] == (
        "POL-2006 is cancelled for non-payment with effect from 20 Nov 2026.")
    policy = get(client, "/policy/policies/POL-2006")
    assert (policy["status"], policy["cancelled_on"], policy["status_note"]) == ("cancelled", "2026-11-20", "Cancelled for non-payment of the premium.")
    assert get(client, "/policy/policies/POL-2006/cover?on=2026-11-21")["in_force"] is False
    assert get(client, f"/policy/transactions/{done['policy_transaction_id']}")["reason"] == "non_payment"
    assert get(client, "/billing/delinquencies/DLQ-9304")["status"] == "policy_cancelled"

    # Not yet: nothing is held on the account.
    check = get(client, "/billing/accounts/BA-9105/reinstatement")
    assert check["amount_that_was_past_due"] == 61.5 and [c["met"] for c in check["conditions"]] == [False, True, True]
    post(client, "/policy/policies/POL-2006/reinstate", {"reason": "payment_received", "reinstated_by": "Maren Oakhill"}, 409)

    # The money arrives. On a cancelled policy it is held, not applied.
    paid = post(client, "/billing/accounts/BA-9105/payments", {"amount": 123, "method": "bank_transfer", "recorded_by": "Nell Arkwright"})
    assert paid["payment"]["applied_to"] == [] and paid["position"]["unapplied_amount"] == 123.0
    assert get(client, "/billing/accounts/BA-9105/reinstatement")["meets_the_rule"] is True

    back = post(client, "/policy/policies/POL-2006/reinstate", {"reason": "payment_received", "reinstated_by": "Maren Oakhill"})
    assert back["transaction"]["effective_date"] == "2026-11-20"
    assert back["held_money_applied"] == [{"invoice_id": "INV-9105-03", "amount": 61.5}, {"invoice_id": "INV-9105-04", "amount": 61.5}]
    assert get(client, "/policy/policies/POL-2006/cover?on=2026-11-21")["in_force"] is True
    account = get(client, "/billing/accounts/BA-9105")
    assert account["position"]["past_due_amount"] == 0 and account["position"]["unapplied_amount"] == 0
    assert get(client, "/billing/delinquencies/DLQ-9304")["status"] == "settled"

    changed = client.get("/admin/changes?since=mark", headers=H).json()
    # The policy and the account are as they were at the mark, so they are not among the changes.
    assert set(changed["record_sets"]) == {"bl_delinquencies", "bl_invoices", "bl_payments", "policy_transactions"}
    assert changed["record_sets"]["policy_transactions"]["added"] == ["PTX-5101", "PTX-5102"]
    calls = client.get("/admin/calls?since=mark", headers=H).json()
    assert calls["by_effect"]["change"] == 4 and calls["by_outcome"]["refused"] == 1


def test_a_returned_payment_arrives_and_goes_back_with_the_billing_system(client, store):
    from insurer.seed import build_all
    from datetime import date
    made = post(client, "/admin/simulate/returned-payment", {})
    assert (made["item_id"], made["system"]) == ("PAY-9101-07", "billing")
    assert get(client, "/billing/payments/PAY-9101-07")["status"] == "returned"
    assert get(client, "/billing/accounts/BA-9101")["position"]["past_due_amount"] == 95.5  # 70.50 and the fee of 25.00
    assert post(client, "/admin/simulate/returned-payment", {})["item_id"] == "PAY-9110-01"
    assert client.get("/admin/state", headers=H).json()["changed_by"]["billing"]
    post(client, "/admin/reset/billing", {})
    assert store.data == build_all(date(2026, 11, 26))


def test_no_invoice_is_billed_before_the_policy_was_written(client, store):
    """BR-2: an invoice is billed 20 days before its due date, and no earlier than the first day of the policy period,
    which is the day the policy system wrote the policy."""
    from datetime import date, timedelta
    written = {t["policy_id"]: t["created_on"] for t in store.data["policy_transactions"].values() if t["type"] == "new_business"}
    on_the_first_day = 0
    for inv in store.data["bl_invoices"].values():
        if inv["for_endorsement"]:
            continue
        start = store.data["policies"][inv["policy_id"]]["period_start"]
        ahead = (date.fromisoformat(inv["due_date"]) - timedelta(days=20)).isoformat()
        assert inv["bill_date"] == max(ahead, start) and inv["bill_date"] >= written[inv["policy_id"]], inv["invoice_id"]
        on_the_first_day += inv["bill_date"] == start and ahead < start
    assert on_the_first_day == 73
    # POL-2728: the car was bought and insured on 9 Nov 2026 (CLM-6209), and that is the day of its first invoice
    first = get(client, "/billing/invoices/INV-9167-01")
    assert (first["policy_id"], first["bill_date"], first["due_date"], first["status"]) == ("POL-2728", "2026-11-09", "2026-11-09", "paid")
    assert "no earlier than the first day of the policy period" in next(
        r["text"] for r in store.data["bl_rules"]["TMI-BIL-BR-1"]["rules"] if r["rule_id"] == "BR-2")


def test_every_policy_has_one_billing_account_and_only_the_first_thirteen_are_cases(client, store):
    """One book: billing bills every policy of the policy system, once. The accounts after BA-9113 are up to date."""
    accounts = store.data["bl_accounts"]
    assert sorted(a["policy_id"] for a in accounts.values()) == sorted(store.data["policies"])
    plain = [a for a in accounts.values() if a["account_id"] > "BA-9113"]
    assert len(plain) == 67 and sorted(a["account_id"] for a in plain)[-1] == "BA-9180"
    plans = [a["payment_plan"] for a in plain]
    assert (plans.count("annual"), plans.count("quarterly"), plans.count("monthly")) == (35, 16, 16)
    # an account keeps its number when a policy is added at the end of the list
    assert [accounts[f"BA-{n}"]["policy_id"] for n in (9141, 9149, 9150, 9151, 9180)] == [
        "POL-2801", "POL-2822", "POL-2823", "POL-2701", "POL-2734"]
    for a in plain:
        mine = lambda rows: [r for r in rows.values() if r["account_id"] == a["account_id"]]
        assert a["unapplied_amount"] == 0 and a["billing_method"] == "direct_bill"
        assert all(p["status"] == "posted" and p["unapplied_amount"] == 0 for p in mine(store.data["bl_payments"]))
        for inv in mine(store.data["bl_invoices"]):   # every instalment that has fallen due is paid in full, and no other
            assert (inv["amount_paid"] == inv["total"]) == (inv["due_date"] <= TODAY), inv["invoice_id"]
        assert not [q for q in store.data["bl_delinquencies"].values() if q["account_id"] == a["account_id"]]
        # the instalments start with the policy and run at the gap of the plan
        policy = store.data["policies"][a["policy_id"]]
        own = sorted((i for i in mine(store.data["bl_invoices"]) if not i["for_endorsement"]), key=lambda i: i["due_date"])
        days = lambda earlier, later: (date.fromisoformat(later) - date.fromisoformat(earlier)).days
        assert own[0]["due_date"] == policy["period_start"] and own[-1]["due_date"] <= policy["period_end"], a["account_id"]
        assert {days(x["due_date"], y["due_date"]) for x, y in zip(own, own[1:])} <= {DAYS_BETWEEN[a["payment_plan"]]}, a["account_id"]
        # billed 20 days before the due date, and no earlier than the day the policy was written (BR-2)
        assert BILLED_DAYS_BEFORE_DUE == 20 and len(own) == INSTALMENTS[a["payment_plan"]], a["account_id"]
        assert [days(i["bill_date"], i["due_date"]) for i in own] == [0] + [20] * (len(own) - 1), a["account_id"]
        due = {i["invoice_id"]: i["due_date"] for i in mine(store.data["bl_invoices"])}
        for pay in mine(store.data["bl_payments"]):      # each payment came in on the due date, and none is in the future
            assert pay["received_date"] <= TODAY and all(due[x["invoice_id"]] == pay["received_date"] for x in pay["applied_to"])
    position = get(client, "/billing/accounts/BA-9119")["position"]
    assert (position["past_due_amount"], position["paid_amount"], position["sentence"]) == (0, 530.0, "Nothing is past due.")
    assert len(get(client, "/billing/accounts?past_due_only=true")["items"]) == 10      # the cases, as before
    # the receipt in suspense names a holder only, and its amount matches no invoice of any account
    suspense = [e for e in store.data["gl_entries"].values() if e["source"] is None]
    assert len(suspense) == 1 and "SANDERCOCK" in suspense[0]["text"] and "POL" not in suspense[0]["text"]
    assert not [i for i in store.data["bl_invoices"].values() if i["total"] == 412.0]
    assert not [p for p in store.data["bl_payments"].values() if p["amount"] == 412.0]


def test_an_endorsement_that_changes_a_sum_insured_moves_the_premium_everywhere_once(client, store):
    """END-2822-1 raised the contents sum insured of POL-2822. The policy system, billing, servicing, the commission
    statement, the ledger and the premium return all hold the same additional premium."""
    from insurer.seed_policy import annual_premium, endorsement_premiums
    from insurer.seed_servicing import premium_pro_rata
    policy = store.data["policies"]["POL-2822"]
    moved = endorsement_premiums(policy)
    assert [(m["endorsement_id"], m["effective"], m["annual_premium_before"], m["annual_premium_after"], m["days_remaining"],
             m["days_in_the_period"], m["premium_change"]) for m in moved] == [("END-2822-1", "2026-10-27", 610.0, 730.0, 275, 365, 90.41)]
    assert premium_pro_rata(policy, 610.0, 730.0, "2026-10-27")["amount"] == 90.41        # the rule servicing uses for a change
    assert (annual_premium(policy), annual_premium(policy, "2026-10-26"), annual_premium(policy, TODAY)) == (610.0, 610.0, 730.0)
    # the policy system: one endorsement transaction, and no other policy has one
    endorsed = [t for t in store.data["policy_transactions"].values() if t["type"] == "endorsement"]
    assert [(t["transaction_id"], t["policy_id"], t["status"], t["effective_date"], t["premium_change"], t["annual_premium_after"])
            for t in endorsed] == [("PTX-5083", "POL-2822", "issued", "2026-10-27", 90.41, 730.0)]
    assert [p["policy_id"] for p in store.data["policies"].values() if endorsement_premiums(p)] == ["POL-2822"]
    # billing: an invoice of its own, paid, and the account shows the annual premium as it stands
    account = get(client, "/billing/accounts/BA-9149")
    assert (account["policy_id"], account["annual_premium"], account["position"]["sentence"]) == ("POL-2822", 730.0, "Nothing is past due.")
    invoice = store.data["bl_invoices"]["INV-9149-13"]
    assert (invoice["for_endorsement"], invoice["bill_date"], invoice["due_date"], invoice["total"], invoice["amount_paid"]) == (
        "END-2822-1", "2026-10-27", "2026-11-16", 90.41, 90.41)
    # servicing: the annual premium on a date
    stands = lambda on: get(client, f"/servicing/policies/POL-2822/as-it-stands?on={on}")["annual_premium"]
    assert (stands("2026-10-26"), stands("2026-10-27"), stands(TODAY)) == (610.0, 730.0, 730.0)
    # commission, the ledger and the premium return
    line = [l for l in store.data["pd_statements"]["CST-7206"]["lines"] if l["transaction_id"] == "PTX-5083"]
    assert [(l["commissionable_premium"], l["rate"], l["amount"]) for l in line] == [(90.41, 0.15, 13.56)]
    assert store.data["pd_statements"]["CST-7206"]["total"] == 211.56
    assert [e["lines"][0]["debit"] for e in store.data["gl_entries"].values() if e["source"] == "PAY-9149-06"] == [90.41]
    p3 = {l["line"]: l for l in get(client, "/returns/returns/RET-8801/check")["lines"]}["P3"]
    assert (p3["prepared"], p3["by_the_records"], p3["difference"]) == (90.41, 90.41, 0.0)


def test_a_cancellation_of_an_endorsed_policy_earns_each_day_at_the_premium_in_force_and_returns_the_rest(client, store):
    def figures(day, method="pro_rata"):
        f = get(client, f"/policy/policies/POL-2822/cancellation-figures?effective_date={day}&refund_method={method}")
        return f["annual_premium"], f["days_on_risk"], f["earned_premium"], f["return_premium"]

    # 700.41 was charged for the period: 610.00 at issue and 90.41 for END-2822-1 from 27 Oct 2026
    after = get(client, "/policy/policies/POL-2822/cancellation-figures?effective_date=2026-11-26&refund_method=pro_rata")
    assert figures("2026-11-26") == (730.0, 120, round((610.0 * 90 + 730.0 * 30) / 365, 2), 490.0)   # 90 days at 610, 30 at 730
    assert after["working"] == ["Days on risk: 120 of 365", "Premium charged for the period, with END-2822-1: 700.41",
                                "Unearned of the premium at issue: 610.00 x 245 / 365 = 409.45",
                                "Unearned of END-2822-1: 120.00 x 245 / 365 = 80.55",
                                "Unearned premium: 409.45 + 80.55 = 490.00", "Earned premium: 700.41 - 490.00 = 210.41",
                                "Pro rata: the whole unearned premium is returned: USD 490.00"]
    assert (after["premium_charged"], after["unearned_premium"], after["earned_premium"]) == (700.41, 490.0, 210.41)
    assert figures("2026-11-26", "short_rate") == (730.0, 120, 210.41, 441.0)
    # cancelled from the day the endorsement would have started, or before it: its premium comes back whole
    assert figures("2026-10-27") == (610.0, 90, 150.41, 550.0) and figures("2026-10-28") == (730.0, 91, 152.41, 548.0)
    assert figures("2026-10-01") == (610.0, 64, 106.96, 593.45)
    # a short rate keeps 10 percent of the unearned premium, but none of a premium for cover that never started
    assert figures("2026-10-27", "short_rate") == (610.0, 90, 150.41, round(459.59 * 0.9 + 90.41, 2)) == (610.0, 90, 150.41, 504.04)
    assert figures("2026-10-28", "short_rate") == (730.0, 91, 152.41, 493.2)
    not_started = get(client, "/policy/policies/POL-2822/cancellation-figures?effective_date=2026-10-27&refund_method=short_rate")
    assert not_started["working"][2:5] == ["Unearned of the premium at issue: 610.00 x 275 / 365 = 459.59",
                                           "Unearned of END-2822-1, which had not started: the whole 90.41",
                                           "Unearned premium: 459.59 + 90.41 = 550.00"]
    assert "left out of the 10 percent that is kept: 459.59 x 0.90 + 90.41 = 504.04" in not_started["working"][-1]
    # an amount that ends on a half cent is rounded up: 566.55 x 0.90 + 90.41 = 600.305, and 792.25 x 0.90 = 713.025
    assert figures("2026-08-24", "short_rate")[3] == 600.31
    assert get(client, "/policy/policies/POL-2001/cancellation-figures?effective_date=2026-05-08&refund_method=short_rate")["return_premium"] == 713.03
    # a flat cancellation is from the first day and returns everything charged; any other day refuses it
    assert figures("2026-07-29", "flat") == (610.0, 0, 0.0, 700.41)
    flat_later = client.get("/policy/policies/POL-2822/cancellation-figures?effective_date=2026-11-26&refund_method=flat", headers=H)
    assert flat_later.status_code == 409
    # a short rate keeps something only of a premium that was earned in part: the first day is flat, and the insurer returns pro rata
    first_day = client.get("/policy/policies/POL-2822/cancellation-figures?effective_date=2026-07-29&refund_method=short_rate", headers=H)
    assert first_day.status_code == 409 and "use flat" in first_day.json()["detail"]
    by_the_insurer = post(client, "/policy/policies/POL-2822/cancel", {"reason": "underwriting_reasons", "source": "insurer",
                                                                     "effective_date": "2026-11-26", "refund_method": "short_rate",
                                                                     "cancelled_by": "Maren Oakhill"}, 409)
    assert "only when the policyholder cancels" in by_the_insurer["detail"] and store.data["policies"]["POL-2822"]["status"] == "in_force"
    # servicing counts a cancellation "on" a day, the day before the policy system's date: the same days, the same sum
    for on, day in (("2026-11-25", "2026-11-26"), ("2026-10-26", "2026-10-27"), ("2026-09-30", "2026-10-01")):
        adj = get(client, f"/servicing/policies/POL-2822/premium-adjustment?effective_on={on}&cancellation=true")
        assert adj["policy_system_cancellation_date"] == day and adj["amount"] == figures(day)[3], on
    said = get(client, "/servicing/policies/POL-2822/premium-adjustment?effective_on=2026-11-25&cancellation=true")["working"]
    assert said == ("Cover ends at the end of 25 Nov 2026. 245 of 365 days are left after that date, up to 28 Jul 2027. Premium charged "
                    "for the period, with END-2822-1: 700.41. Unearned of the premium at issue: 610.00 x 245 / 365 = 409.45. Unearned of "
                    "END-2822-1: 120.00 x 245 / 365 = 80.55. Unearned premium: 409.45 + 80.55 = 490.00.")
    # the last day of the period is the expiry, not a cancellation, and a policy cancelled already has no second return premium
    last = get(client, "/servicing/policies/POL-2822/premium-adjustment?effective_on=2027-07-28&cancellation=true")
    assert (last["worked_out"], last["kind"], last["amount"], last["days_remaining"], last["policy_system_cancellation_date"]) == (
        True, "no_change", 0.0, 0, None) and "the expiry of the policy and not a cancellation" in last["note"]
    again = get(client, "/servicing/policies/POL-2013/premium-adjustment?effective_on=2026-11-30&cancellation=true")
    assert (again["worked_out"], again["amount"]) == (False, None) and "is cancelled already, with effect from 17 Oct 2026" in again["note"]
    # a policy with no such endorsement is worked out as it always was
    plain = get(client, "/policy/policies/POL-2821/cancellation-figures?effective_date=2026-11-26&refund_method=pro_rata")
    assert len(plain["working"]) == 4 and "charged" not in " ".join(plain["working"])
    # the cancellation and the reinstatement write the annual premium as it stands, not the premium at issue
    done = post(client, "/policy/policies/POL-2822/cancel", {"reason": "insured_request", "source": "insured", "effective_date": "2026-11-26",
                                                           "refund_method": "pro_rata", "cancelled_by": "Maren Oakhill"})
    assert (done["transaction"]["premium_change"], done["transaction"]["annual_premium_after"]) == (-490.0, 730.0)
    assert done["figures"]["annual_premium"] == 730.0
    back = post(client, "/policy/policies/POL-2822/reinstate", {"reason": "cancelled_in_error", "reinstated_by": "Maren Oakhill"})
    assert (back["transaction"]["premium_change"], back["transaction"]["annual_premium_after"]) == (490.0, 730.0)
    assert [t["type"] for t in get(client, "/policy/policies/POL-2822/transactions")["items"]] == ["new_business", "endorsement", "cancellation",
                                                                                               "reinstatement"]
    assert sorted(t["annual_premium_after"] for t in store.data["policy_transactions"].values() if t["policy_id"] == "POL-2822") == [
        610.0, 730.0, 730.0, 730.0]


def test_the_sum_for_a_cancellation_is_one_sum_in_the_policy_system_and_in_servicing(store):
    """For every policy and every day of its period, servicing's return premium for a cancellation "on" a day is the policy
    system's for the next day."""
    from datetime import date, timedelta
    from insurer.seed_policy import _cents, annual_premium, endorsement_premiums, premium_charged, return_premium
    from insurer.seed_servicing import money, return_premium_on_cancellation
    checked = 0
    for policy in store.data["policies"].values():
        start, end = date.fromisoformat(policy["period_start"]), date.fromisoformat(policy["period_end"])
        if policy["status"] != "in_force":    # cancelled or lapsed: there is no cancellation to work out
            assert not return_premium_on_cancellation(policy, annual_premium(policy), policy["period_start"], [], parties=[])["worked_out"]
            continue
        last = (end - start).days - 1         # the day before the last day of the period: the last a cancellation can take
        for k in sorted({*range(0, last, 7), last}):
            on = (start + timedelta(days=k)).isoformat()
            ours = return_premium_on_cancellation(policy, annual_premium(policy, on), on, [], parties=[])
            theirs = return_premium(policy, ours["policy_system_cancellation_date"], "pro_rata")
            assert ours["amount"] == theirs["return_premium"] >= 0, (policy["policy_id"], on)
            # counted alone, amount by amount: of each amount charged the part for the days left, a half cent up. The
            # six-month policy below pins the half cent: no period of 365 days ends an amount on one.
            left, days, stops = ours["days_remaining"], ours["days_in_the_period"], ours["policy_system_cancellation_date"]
            parts = [_cents(annual_premium(policy) * left / days)] + [
                m["premium_change"] if m["effective"] >= stops else _cents((m["annual_premium_after"] - m["annual_premium_before"]) * left / days)
                for m in endorsement_premiums(policy)]
            # no limit binds on a premium of the starting company: the return is the plain sum of the parts. The limits are
            # held by test_no_return_premium_is_below_zero_or_above_the_unearned_premium.
            assert ours["amount"] == round(sum(parts), 2), (policy["policy_id"], on)
            if not endorsement_premiums(policy):
                assert ours["amount"] == money(annual_premium(policy) * left / days)
            assert round(theirs["earned_premium"] + theirs["return_premium"], 2) == round(
                annual_premium(policy) + sum(t["premium_change"] for t in store.data["policy_transactions"].values()
                                             if t["policy_id"] == policy["policy_id"] and t["type"] == "endorsement"), 2)
            # counted another way: each day on risk at the annual premium in force on that day
            day_by_day = sum(annual_premium(policy, (start + timedelta(days=i)).isoformat()) for i in range(k + 1)) / (last + 2)
            assert abs(theirs["earned_premium"] - day_by_day) < 0.011, (policy["policy_id"], on)
            checked += 1
        expiry = return_premium_on_cancellation(policy, annual_premium(policy, end.isoformat()), end.isoformat(), [], parties=[])
        assert (expiry["amount"], expiry["policy_system_cancellation_date"]) == (0.0, None)
    assert checked > 2000


def _change(policy, *endorsements, **fields):
    """Change one policy: its endorsements that change a sum insured are replaced by these, numbered after the others."""
    kept = [e for e in policy["endorsements"] if not e.get("changes")]
    policy["endorsements"] = list(kept)
    for n, (effective, changes) in enumerate(endorsements, len(kept) + 1):
        policy["endorsements"].append({"endorsement_id": f"END-{policy['policy_id'][-4:]}-{n}", "title": "Change of sum insured",
                                       "effective": effective, "text": "The sum insured is changed.", "changes": changes})
    policy.update(fields)


def _with(store, policy_id, *endorsements, **fields):
    """The policies of the store with one policy changed (see _change), and that policy."""
    import copy
    policies = copy.deepcopy(store.data["policies"])
    _change(policies[policy_id], *endorsements, **fields)
    return policies, policies[policy_id]


def _company_with(monkeypatch, policy_id, *endorsements, **fields):
    """A client and the store of a company built with one policy changed (see _change)."""
    from fastapi.testclient import TestClient
    from conftest import make_env
    from insurer import seed
    from insurer.app import create_app
    built = seed.build_policies

    def changed(today):
        policies = built(today)
        _change(policies[policy_id], *endorsements, **fields)
        return policies

    monkeypatch.setattr(seed, "build_policies", changed)
    app = create_app(make_env())
    return TestClient(app), app.state.ctx.store


def _every_day(policy):
    from datetime import date, timedelta
    start, end = date.fromisoformat(policy["period_start"]), date.fromisoformat(policy["period_end"])
    return [(start + timedelta(days=k)).isoformat() for k in range((end - start).days + 1)]


def test_an_endorsement_dated_outside_the_period_moves_no_premium(store):
    from insurer.seed_policy import annual_premium, endorsement_premiums, premium_charged, return_premium
    from insurer.seed_servicing import policy_as_it_stands, wording_on_date
    # dated before the period starts: the schedule is the schedule on the first day, so nothing is charged and nothing changes
    early_policies, early = _with(store, "POL-2822", ("2026-07-01", {"contents_sum_insured": 50000.0}))
    assert endorsement_premiums(early) == [] and premium_charged(early) == 610.0
    stands = stands_early = policy_as_it_stands({**store.data, "policies": early_policies}, "POL-2822", TODAY, TODAY)
    assert (stands["annual_premium"], stands["schedule_on_the_date"]["contents_sum_insured"], stands["changed_by_endorsement"]) == (
        610.0, 35000.0, [])
    assert stands["not_yet_applied"] == ["END-2822-1 is dated 1 Jul 2026, outside the policy period, 29 Jul 2026 to 28 Jul 2027: it "
                                         "changes nothing in this period."]
    assert (annual_premium(early), annual_premium(early, "2026-07-29"), annual_premium(early, TODAY)) == (610.0, 610.0, 610.0)
    assert return_premium(early, "2026-07-30", "pro_rata")["return_premium"] == round(610.0 * 364 / 365, 2) == 608.33
    assert min(return_premium(early, day, "pro_rata")["return_premium"] for day in _every_day(early)) == round(610.0 / 365, 2)
    # dated after the period ends
    late_policies, late = _with(store, "POL-2822", ("2027-08-15", {"contents_sum_insured": 50000.0}))
    assert endorsement_premiums(late) == [] and annual_premium(late, "2027-08-20") == 610.0
    assert return_premium(late, TODAY, "pro_rata")["return_premium"] == round(610.0 - round(610.0 * 120 / 365, 2), 2)
    # servicing says the same of it on every date, and holds it on neither side of the date
    for on, fields in ((TODAY, {}), ("2027-07-28", {}), ("2027-09-01", {}), (TODAY, {"status": "cancelled", "cancelled_on": "2026-12-01"})):
        late.update(fields)
        stands = policy_as_it_stands({**store.data, "policies": late_policies}, "POL-2822", on, TODAY)
        assert stands["not_yet_applied"] == ["END-2822-1 is dated 15 Aug 2027, outside the policy period, 29 Jul 2026 to 28 Jul 2027: "
                                             "it changes nothing in this period."], (on, fields)
        assert [[e["endorsement_id"] for e in stands[k]] for k in (
            "endorsements_in_effect", "endorsements_not_yet_in_effect", "endorsements_that_never_took_effect",
            "endorsements_outside_the_period")] == [[], [], [], ["END-2822-1"]]
        assert stands["annual_premium"] == 610.0
        # the wording on the date reads the endorsements the same way
        wording = wording_on_date({**store.data, "policies": late_policies}, "POL-2822", on, TODAY)
        assert [e["in_effect_on_the_date"] for e in wording["endorsements"] if e["endorsement_id"] == "END-2822-1"] == [False], (on, fields)
    # an endorsement with no change dated after the period ends is outside the period too: a waiver it adds is not held
    text_policies, text_late = _with(store, "POL-2822")
    text_late["endorsements"].append({"endorsement_id": "END-2822-9", "title": "Waiver of subrogation", "effective": "2027-08-15",
                                      "text": "Rights of recovery are waived.", "waiver_in_favour_of": "Otterbank Home Loans Ltd"})
    for on in (TODAY, "2027-08-20"):
        stands = policy_as_it_stands({**store.data, "policies": text_policies}, "POL-2822", on, TODAY)
        assert [e["endorsement_id"] for e in stands["endorsements_outside_the_period"]] == ["END-2822-9"], on
        assert "END-2822-9" not in [e["endorsement_id"] for k in ("endorsements_in_effect", "endorsements_not_yet_in_effect",
                                                                    "endorsements_that_never_took_effect") for e in stands[k]], on
        assert stands["waiver_of_rights_of_recovery"]["held"] is False, on
        wording = wording_on_date({**store.data, "policies": text_policies}, "POL-2822", on, TODAY)
        assert [e["in_effect_on_the_date"] for e in wording["endorsements"] if e["endorsement_id"] == "END-2822-9"] == [False], on
    # one dated before the period is in the list for its side of the date as well, and says the same on either side
    for on, side in ((TODAY, "endorsements_in_effect"), ("2026-06-15", "endorsements_not_yet_in_effect")):
        early_lists = policy_as_it_stands({**store.data, "policies": early_policies}, "POL-2822", on, TODAY)
        assert [[e["endorsement_id"] for e in early_lists[k]] for k in (side, "endorsements_outside_the_period")] == [
            ["END-2822-1"], ["END-2822-1"]], on
        assert early_lists["not_yet_applied"] == stands_early["not_yet_applied"] and early_lists["annual_premium"] == 610.0
    assert store.data["policies"]["POL-2822"]["endorsements"] and not policy_as_it_stands(
        store.data, "POL-2822", TODAY, TODAY)["endorsements_outside_the_period"]


def test_no_return_premium_is_below_zero_or_above_the_unearned_premium(store):
    from insurer.seed_policy import annual_premium, endorsement_premiums, premium_charged, return_premium
    # a large reduction: 610.00 down to 8.00 a year from 27 Oct 2026, so 453.56 is returned by the endorsement itself
    _, lowered = _with(store, "POL-2822", ("2026-10-27", {"buildings_sum_insured": 5000.0, "contents_sum_insured": 0.0}))
    assert [m["premium_change"] for m in endorsement_premiums(lowered)] == [-453.56] and premium_charged(lowered) == 156.44
    # cancelled before it started: 459.59 of the premium at issue is unearned, less the 453.56 the endorsement returned.
    # A short rate keeps 10 percent of the 459.59, which is more than the 6.03 that is left, so nothing is returned.
    short = return_premium(lowered, "2026-10-27", "short_rate")
    assert (short["unearned_premium"], short["return_premium"]) == (6.03, 0.0)
    assert return_premium(lowered, "2026-10-27", "pro_rata")["return_premium"] == 6.03
    assert short["working"][-1].endswith("459.59 x 0.90 - 453.56 = -39.93. No return premium is below zero: 0.00")
    assert return_premium(lowered, "2026-10-20", "short_rate")["return_premium"] == 0.0
    # each part is rounded on its own, so the parts can add up to a cent below zero: nothing below zero is unearned
    _, zero = _with(store, "POL-2822", ("2026-08-21", {"contents_sum_insured": 0.0}), ("2026-11-16", {"buildings_sum_insured": 0.0}))
    nothing = return_premium(zero, "2027-07-25", "pro_rata")
    assert (nothing["unearned_premium"], nothing["return_premium"], nothing["earned_premium"]) == (0.0, 0.0, 117.09)
    assert nothing["working"][-3] == "Unearned premium: 6.68 - 3.07 - 3.62 = -0.01. No premium below zero is unearned: 0.00"
    # and a cent above what was charged: no more than the premium charged is unearned, so nothing earned is below zero.
    # Contents of 250.00 alone (2.00 a year) for 269 days, changed three times on the first day, cancelled on the third day.
    _, tiny = _with(store, "POL-2822", *[("2026-08-28", {"contents_sum_insured": sum_insured}) for sum_insured in (1000.0, 63.0, 0.0)],
                    period_start="2026-08-28", period_end="2027-05-23")
    tiny["schedule"].update(buildings_sum_insured=0.0, contents_sum_insured=250.0)
    over = return_premium(tiny, "2026-08-30", "pro_rata")
    assert (over["premium_charged"], over["unearned_premium"], over["earned_premium"], over["return_premium"]) == (0.0, 0.0, 0.0, 0.0)
    assert over["working"][-3] == ("Unearned premium: 1.99 + 5.96 - 6.95 - 0.99 = 0.01. No more than the premium charged is "
                                   "unearned: 0.00")
    for day in _every_day(tiny):
        for method in ("pro_rata", "short_rate"):
            f = return_premium(tiny, day, method)
            assert 0 <= f["return_premium"] <= f["unearned_premium"] <= f["premium_charged"] and f["earned_premium"] >= 0, (day, method)
    # the limit on what is unearned is a limit on the cover that ran, and the short rate keeps 10 percent of it.
    # Contents of 500.00 (4.00 a year), to 1,000.00 and then to 63.00 on the first day, cancelled on the second day.
    _, capped = _with(store, "POL-2822", *[("2026-08-28", {"contents_sum_insured": sum_insured}) for sum_insured in (1000.0, 63.0)],
                      period_start="2026-08-28", period_end="2027-05-23")
    capped["schedule"].update(buildings_sum_insured=0.0, contents_sum_insured=500.0)
    kept = return_premium(capped, "2026-08-29", "short_rate")
    assert (kept["premium_charged"], kept["unearned_premium"], kept["return_premium"]) == (1.0, 1.0, 0.9)
    assert kept["working"][-3:] == ["Unearned premium: 3.99 + 3.99 - 6.97 = 1.01. No more than the premium charged is unearned: 1.00",
                                    "Earned premium: 1.00 - 1.00 = 0.00",
                                    "Short rate: 90 percent of the unearned premium is returned: 1.00 x 0.90 = 0.90"]
    # an endorsement that had not started is added after the limits, so it leaves what is kept as it was. Contents of 0.00
    # changed three times on the first day of a 30-day period, cancelled on the third day: the cover that ran sums to a cent
    # below zero. Contents of 35,000.00 from the sixth day had not started.
    three = [("2026-08-28", {"contents_sum_insured": sum_insured}) for sum_insured in (63.0, 250.0, 0.0)]
    for later in ([], [("2026-09-02", {"contents_sum_insured": 35000.0})]):
        _, short_one = _with(store, "POL-2822", *three, *later, period_start="2026-08-28", period_end="2026-09-26")
        short_one["schedule"].update(buildings_sum_insured=0.0, contents_sum_insured=0.0)
        for method in ("pro_rata", "short_rate"):
            f = return_premium(short_one, "2026-08-30", method)
            assert (f["earned_premium"], f["unearned_premium"]) == (0.0, f["premium_charged"]) and f["return_premium"] == f["premium_charged"]
    assert f["working"][-3] == ("Unearned premium: 0.00 + 0.93 + 0.93 - 1.87 + 233.33 = 233.32. No premium below zero is unearned "
                                "for the cover that ran, and the premium of END-2822-4, which had not started, is added to it: 233.33")
    assert f["working"][-1].endswith("0.00 x 0.90 + 233.33 = 233.33")
    # each endorsement premium is rounded on its own, so on a premium of a few cents the premium charged can be a cent below
    # zero: nothing is unearned and the working says why. Contents of 0.00, three changes on the last day of a leap year.
    _, below = _with(store, "POL-2822", *[("2028-02-29", {"contents_sum_insured": sum_insured}) for sum_insured in (125.0, 250.0, 0.0)],
                     period_start="2027-03-01", period_end="2028-02-29")
    below["schedule"].update(buildings_sum_insured=0.0, contents_sum_insured=0.0)
    f = return_premium(below, "2027-09-01", "pro_rata")
    assert (premium_charged(below), f["unearned_premium"], f["return_premium"]) == (-0.01, 0.0, 0.0)
    assert f["working"][-3] == ("Unearned premium: 0.00 - 0.01 = -0.01. The premium charged is below zero by the cents each "
                                "endorsement premium was rounded to, so nothing is unearned: 0.00")
    flat = return_premium(below, "2027-03-01", "flat")           # a flat cancellation returns nothing below zero either
    assert (flat["unearned_premium"], flat["return_premium"], flat["earned_premium"]) == (0.0, 0.0, -0.01)
    assert flat["working"][-2:] == ["The premium charged is below zero by the cents each endorsement premium was rounded to, so "
                                    "nothing is returned: 0.00", "Return premium: USD 0.00"]
    assert flat["working"][0] == "Flat cancellation: the policy is cancelled from its first day, so no day is on risk."
    from insurer.seed_policy import _cents
    assert (_cents(-1.005), _cents(1.005), _cents(-0.004), str(_cents(-0.004))) == (-1.01, 1.01, 0.0, "0.0")
    for policy in (lowered, zero, store.data["policies"]["POL-2822"],
                   _with(store, "POL-2822", ("2026-09-01", {"contents_sum_insured": 5000.0}), ("2027-01-01", {"contents_sum_insured": 90000.0}))[1]):
        days = _every_day(policy)
        in_force = [annual_premium(policy, day) for day in days]     # the annual premium on each day of the period
        amounts = 1 + len(endorsement_premiums(policy))
        for day in days:
            for method in ("pro_rata", "short_rate") if day != policy["period_start"] else ("pro_rata", "flat"):
                f = return_premium(policy, day, method)
                assert 0 <= f["return_premium"] <= f["unearned_premium"] <= f["premium_charged"], (day, method)
                # counted another way: each day on risk at the premium in force on that day, to half a cent for each rounding
                by_day = sum(in_force[:f["days_on_risk"]]) / len(days)
                assert abs(f["earned_premium"] - by_day) < 0.005 * (2 * amounts - 1) + 0.001, (day, method)


def test_two_endorsements_in_one_period_are_each_charged_once(store):
    from insurer.seed_policy import endorsement_premiums, premium_charged, return_premium
    # 35,000.00 to 45,000.00 contents from 15 Sep 2026 (610.00 to 690.00), then 220,000.00 to 250,000.00 buildings from 1 Feb 2027
    _, twice = _with(store, "POL-2822", ("2026-09-15", {"contents_sum_insured": 45000.0}), ("2027-02-01", {"buildings_sum_insured": 250000.0}))
    assert [(m["annual_premium_before"], m["annual_premium_after"], m["days_remaining"], m["premium_change"])
            for m in endorsement_premiums(twice)] == [(610.0, 690.0, 317, 69.48), (690.0, 735.0, 178, 21.95)]
    assert premium_charged(twice) == round(610.0 + 69.48 + 21.95, 2) == 701.43
    last_day = return_premium(twice, "2027-07-28", "pro_rata")      # one day left, at 735.00 a year
    assert (last_day["annual_premium"], last_day["return_premium"]) == (
        735.0, round(round(610.0 / 365, 2) + round(80.0 / 365, 2) + round(45.0 / 365, 2), 2)) == (735.0, 2.01)
    assert (last_day["earned_premium"], last_day["unearned_premium"]) == (699.42, 2.01)       # to the cent: 701.43 in all
    assert last_day["working"][2:6] == ["Unearned of the premium at issue: 610.00 x 1 / 365 = 1.67", "Unearned of END-2822-1: 80.00 x 1 / 365 = 0.22",
                                        "Unearned of END-2822-2: 45.00 x 1 / 365 = 0.12", "Unearned premium: 1.67 + 0.22 + 0.12 = 2.01"]
    # two on one day: the second is measured against the schedule the first left, not against the schedule at issue
    _, same_day = _with(store, "POL-2822", ("2026-10-27", {"contents_sum_insured": 50000.0}), ("2026-10-27", {"buildings_sum_insured": 250000.0}))
    assert [(m["annual_premium_before"], m["annual_premium_after"], m["premium_change"]) for m in endorsement_premiums(same_day)] == [
        (610.0, 730.0, 90.41), (730.0, 775.0, 33.9)]
    assert premium_charged(same_day) == round(610.0 + 90.41 + 33.9, 2)
    assert return_premium(same_day, "2027-07-28", "pro_rata")["return_premium"] == round(1.67 + 0.33 + 0.12, 2) == 2.12


def test_an_endorsement_on_the_first_day_that_moves_the_premium_has_its_own_transaction(store):
    from datetime import date
    from insurer.seed_policy import build_policy_transactions, return_premium
    policies, at_start = _with(store, "POL-2822", ("2026-07-29", {"contents_sum_insured": 50000.0}))
    mine = [t for t in build_policy_transactions(date.fromisoformat(TODAY), policies).values() if t["policy_id"] == "POL-2822"]
    assert [(t["type"], t["premium_change"], t["annual_premium_after"]) for t in mine] == [("new_business", 610.0, 610.0),
                                                                                         ("endorsement", 120.0, 730.0)]
    assert mine[0]["note"] == "Issued with no endorsement."
    flat = return_premium(at_start, "2026-07-29", "flat")
    assert (flat["annual_premium"], flat["return_premium"]) == (610.0, 730.0)   # no day was covered: the premium at issue
    # an endorsement dated ahead of the insurer date is written today, with its own effective date
    ahead_policies, _ = _with(store, "POL-2822", ("2027-01-15", {"contents_sum_insured": 50000.0}))
    ahead = [t for t in build_policy_transactions(date.fromisoformat(TODAY), ahead_policies).values()
             if t["policy_id"] == "POL-2822" and t["type"] == "endorsement"]
    assert [(t["created_on"], t["effective_date"]) for t in ahead] == [(TODAY, "2027-01-15")]


def test_a_lower_premium_is_a_credit_on_the_invoices_not_yet_paid_and_no_money_that_never_came_in(store):
    from datetime import date
    from insurer.seed_billing import build_billing
    from insurer.seed_policy import annual_premium, build_policy_transactions, endorsement_premiums, premium_charged, return_premium
    today = date.fromisoformat(TODAY)

    def account_of(policies, policy_id, waiting=0.0):
        billing = build_billing(today, policies)
        account = next(a for a in billing["bl_accounts"].values() if a["policy_id"] == policy_id)
        invoices = sorted((i for i in billing["bl_invoices"].values() if i["account_id"] == account["account_id"]),
                          key=lambda i: (i["due_date"], i["invoice_id"]))
        payments = [p for p in billing["bl_payments"].values() if p["account_id"] == account["account_id"]]
        # what always holds: an invoice is the sum of its items, a payment is what it paid and what is held, the money held
        # on the account is the money held on its payments, and the premium on the invoices is the premium charged, but
        # for a return premium that waits for its effective date because no invoice is left to take it
        assert all(round(sum(x["amount"] for x in i["items"]), 2) == i["total"] >= 0 for i in invoices)
        assert all(round(sum(a["amount"] for a in p["applied_to"]) + p["unapplied_amount"], 2) == p["amount"] > 0 for p in payments)
        assert all(i["amount_paid"] == round(sum(a["amount"] for p in payments for a in p["applied_to"]
                                                 if a["invoice_id"] == i["invoice_id"]), 2) for i in invoices)
        assert account["unapplied_amount"] == round(sum(p["unapplied_amount"] for p in payments), 2)
        assert round(sum(x["amount"] for i in invoices for x in i["items"] if x["charge_category"] == "premium"), 2) == round(
            premium_charged(policies[policy_id]) + waiting, 2)
        return account, invoices, payments

    def credits(invoices):
        return [(i["invoice_id"], x["amount"]) for i in invoices for x in i["items"] if x["amount"] < 0]

    # a monthly payer with seven instalments still to pay: 35,000.00 contents down to 20,000.00, 610.00 to 490.00 a year
    policies, lowered = _with(store, "POL-2822", ("2026-10-27", {"contents_sum_insured": 20000.0}))
    assert [m["premium_change"] for m in endorsement_premiums(lowered)] == [-90.41]
    account, invoices, payments = account_of(policies, "POL-2822")
    assert (account["annual_premium"], account["unapplied_amount"]) == (490.0, 0.0) and not [i for i in invoices if i["for_endorsement"]]
    assert credits(invoices) == [("INV-9149-06", -12.92), ("INV-9149-07", -12.91), ("INV-9149-08", -12.92), ("INV-9149-09", -12.91),
                                 ("INV-9149-10", -12.92), ("INV-9149-11", -12.91), ("INV-9149-12", -12.92)]
    assert [i["total"] for i in invoices[:5]] == [53.83] * 5 and invoices[5]["total"] == 40.91      # 50.83 - 12.92, and the fee of 3.00
    note = next(t["note"] for t in build_policy_transactions(today, policies).values()
                if t["policy_id"] == "POL-2822" and t["type"] == "endorsement")
    assert "90.41 returned for the rest of the period" in note
    assert return_premium(lowered, TODAY, "pro_rata")["return_premium"] == round(490.0 * 245 / 365, 2) == 328.9
    # dated ahead of the insurer date: only the invoices that fall due on or after its date are credited
    policies, _ = _with(store, "POL-2822", ("2027-01-15", {"contents_sum_insured": 20000.0}))
    account, invoices, payments = account_of(policies, "POL-2822")
    assert account["annual_premium"] == 610.0 and [c[0] for c in credits(invoices)] == [f"INV-9149-{n:02d}" for n in range(7, 13)]
    assert round(sum(c[1] for c in credits(invoices)), 2) == -64.11 and invoices[5]["total"] == 53.83
    # an annual payer has paid for the whole period: what the lower premium returns was paid too much, and is held on the payment
    policies, paid_up = _with(store, "POL-2012", ("2026-10-01", {"contents_sum_insured": 10000.0}))
    change = endorsement_premiums(paid_up)[0]["premium_change"]
    account, invoices, payments = account_of(policies, "POL-2012")
    assert change < 0 and account["unapplied_amount"] == -change and credits(invoices) == [("INV-9110-01", change)]
    assert [(p["payment_id"], p["unapplied_amount"], p["applied_to"][0]["amount"]) for p in payments] == [
        ("PAY-9110-01", -change, invoices[0]["total"])] and invoices[0]["amount_paid"] == invoices[0]["total"]
    # the same before the endorsement takes effect: nothing is returned before that day, so nothing is held yet
    policies, ahead = _with(store, "POL-2012", ("2027-03-01", {"contents_sum_insured": 10000.0}))
    account, invoices, payments = account_of(policies, "POL-2012", waiting=-endorsement_premiums(ahead)[0]["premium_change"])
    assert account["unapplied_amount"] == 0.0 and credits(invoices) == [] and account["annual_premium"] == annual_premium(ahead)
    # every account bills what its endorsements moved, the cases of the billing desk too
    policies, _ = _with(store, "POL-2001", ("2026-10-01", {"sum_insured": 20000.0}))
    account, invoices, payments = account_of(policies, "POL-2001")
    assert account["account_id"] == "BA-9101" and [i["for_endorsement"] for i in invoices if i["for_endorsement"]] == ["END-2001-1"]


def test_a_policy_issued_from_a_quote_keeps_its_rating_factors_when_an_endorsement_moves_the_premium(store):
    from insurer.seed_policy import annual_premium, endorsement_premiums
    # rated at 655.00 where the plain rate gives 610.00: the same factors on the new sums insured, 655.00 x 730 / 610
    _, rated = _with(store, "POL-2822", ("2026-10-27", {"contents_sum_insured": 50000.0}), rated_premium=655.0)
    assert (annual_premium(rated), annual_premium(rated, "2026-10-26"), annual_premium(rated, "2026-10-27")) == (655.0, 655.0, 784.0)
    assert [(m["annual_premium_before"], m["annual_premium_after"]) for m in endorsement_premiums(rated)] == [(655.0, 784.0)]


def test_a_cancellation_that_overtakes_an_endorsement_leaves_one_premium_in_every_system(client, store):
    """POL-2822 cancelled from 27 Oct 2026, the day END-2822-1 would have started: the endorsement never took effect."""
    done = post(client, "/policy/policies/POL-2822/cancel", {"reason": "insured_request", "source": "insured", "effective_date": "2026-10-27",
                                                           "refund_method": "pro_rata", "cancelled_by": "Maren Oakhill"})
    assert (done["transaction"]["premium_change"], done["transaction"]["annual_premium_after"]) == (-550.0, 610.0)
    assert get(client, "/billing/accounts/BA-9149")["annual_premium"] == 610.0
    stands = get(client, f"/servicing/policies/POL-2822/as-it-stands?on={TODAY}")
    assert (stands["annual_premium"], stands["schedule_on_the_date"]["contents_sum_insured"], stands["endorsements_in_effect"]) == (
        610.0, 35000.0, [])
    assert [e["endorsement_id"] for e in stands["endorsements_that_never_took_effect"]] == ["END-2822-1"]
    assert stands["not_yet_applied"] == ["END-2822-1 was to take effect on 27 Oct 2026. The policy was cancelled with effect from "
                                         "27 Oct 2026, so it never took effect: it is not applied."]
    wording = get(client, f"/servicing/policies/POL-2822/wording-on-date?on={TODAY}")
    assert [(e["endorsement_id"], e["in_effect_on_the_date"]) for e in wording["endorsements"]] == [("END-2822-1", False)]
    # reinstated, the endorsement is in effect again and every system shows 730.00
    back = post(client, "/policy/policies/POL-2822/reinstate", {"reason": "cancelled_in_error", "reinstated_by": "Maren Oakhill"})
    assert (back["transaction"]["premium_change"], back["transaction"]["annual_premium_after"]) == (550.0, 730.0)
    assert get(client, "/billing/accounts/BA-9149")["annual_premium"] == 730.0
    assert get(client, f"/servicing/policies/POL-2822/as-it-stands?on={TODAY}")["annual_premium"] == 730.0


def test_a_flat_cancellation_of_an_endorsed_policy_returns_everything_charged(client, store):
    done = post(client, "/policy/policies/POL-2822/cancel", {"reason": "insured_request", "source": "insured", "effective_date": "2026-07-29",
                                                           "refund_method": "flat", "cancelled_by": "Maren Oakhill"})
    assert (done["transaction"]["premium_change"], done["transaction"]["annual_premium_after"]) == (-700.41, 610.0)
    assert (done["figures"]["earned_premium"], done["figures"]["days_on_risk"]) == (0.0, 0)
    assert get(client, "/billing/accounts/BA-9149")["annual_premium"] == 610.0


def test_a_short_rate_keeps_the_same_whether_an_endorsement_that_had_not_started_added_or_returned_premium(store):
    from insurer.seed_policy import return_premium
    kept = {}
    for name, endorsements in (("none", ()), ("more", (("2027-01-15", {"contents_sum_insured": 50000.0}),)),
                               ("less", (("2027-01-15", {"contents_sum_insured": 20000.0}),))):
        _, policy = _with(store, "POL-2822", *endorsements)
        f = return_premium(policy, "2026-12-01", "short_rate")
        kept[name] = (f["premium_charged"], f["return_premium"], round(f["premium_charged"] - f["return_premium"], 2))
    assert kept == {"none": (610.0, 360.99, 249.01), "more": (674.11, 425.1, 249.01), "less": (545.89, 296.88, 249.01)}
    # two that had not started, one each way: 289.32 added and 445.81 returned
    _, both = _with(store, "POL-2822", ("2026-12-01", {"contents_sum_insured": 90000.0}), ("2026-12-15", {"contents_sum_insured": 0.0}))
    short = return_premium(both, TODAY, "short_rate")
    assert (short["unearned_premium"], short["return_premium"], short["earned_premium"]) == (252.96, 212.02, 200.55)
    assert "The premium of END-2822-1 and END-2822-2, which had not started, is left out" in short["working"][-1]
    assert short["working"][-1].endswith("409.45 x 0.90 - 156.49 = 212.02")


def test_an_endorsement_a_cancellation_overtook_when_the_company_is_built(store):
    """A policy built as cancelled from 20 Oct 2026 with an endorsement dated 27 Oct 2026, a week after it stopped."""
    from datetime import date
    from insurer.seed_billing import build_billing
    from insurer.seed_policy import build_policy_transactions
    today = date.fromisoformat(TODAY)
    policies, _ = _with(store, "POL-2822", ("2026-10-27", {"contents_sum_insured": 50000.0}), status="cancelled",
                        cancelled_on="2026-10-20", status_note="Cancelled at the policyholder's request.")
    mine = [x for x in build_policy_transactions(today, policies).values() if x["policy_id"] == "POL-2822"]
    # the endorsement was written before the cancellation and charged; the cancellation returns it whole and comes last
    assert [(x["type"], x["effective_date"], x["created_on"], x["premium_change"], x["annual_premium_after"]) for x in mine] == [
        ("new_business", "2026-07-29", "2026-07-29", 610.0, 610.0), ("endorsement", "2026-10-27", "2026-10-20", 90.41, 730.0),
        ("cancellation", "2026-10-20", "2026-10-20", -561.7, 610.0)]
    assert round(round(610.0 * 282 / 365, 2) + 90.41, 2) == 561.7
    billing = build_billing(today, policies)
    invoice = billing["bl_invoices"]["INV-9149-13"]
    assert (billing["bl_accounts"]["BA-9149"]["annual_premium"], invoice["voided"], invoice["amount_paid"]) == (610.0, True, 0.0)
    # a lower premium that a cancellation overtook is no credit: POL-2013 stopped on 17 Oct 2026
    policies, _ = _with(store, "POL-2013", ("2026-10-20", {"sum_insured": 1000.0}))
    billing = build_billing(today, policies)
    assert billing["bl_accounts"]["BA-9112"]["unapplied_amount"] == store.data["bl_accounts"]["BA-9112"]["unapplied_amount"] == 85.66
    assert not [x for i in billing["bl_invoices"].values() if i["account_id"] == "BA-9112" for x in i["items"] if x["amount"] < 0]
    theirs = [x for x in build_policy_transactions(today, policies).values() if x["policy_id"] == "POL-2013"]
    assert [(x["type"], x["premium_change"], x["annual_premium_after"]) for x in theirs] == [
        ("new_business", 478.0, 478.0), ("endorsement", -167.28, 190.0), ("cancellation", -114.28, 478.0)]


def test_a_policy_built_as_cancelled_after_its_endorsement_started(store):
    from datetime import date
    from insurer.seed_billing import build_billing
    from insurer.seed_policy import build_policy_transactions
    today = date.fromisoformat(TODAY)
    # the invoice of END-2822-1 falls due on 16 Nov 2026: void when the policy stopped on or before that day, paid when after
    for on, expected in (("2026-11-10", (True, 0.0)), ("2026-11-16", (True, 0.0)), ("2026-11-17", (False, 90.41))):
        policies, _ = _with(store, "POL-2822", ("2026-10-27", {"contents_sum_insured": 50000.0}), status="cancelled", cancelled_on=on,
                            status_note="Cancelled at the policyholder's request.")
        invoice = build_billing(today, policies)["bl_invoices"]["INV-9149-13"]
        assert (invoice["due_date"], invoice["voided"], invoice["amount_paid"]) == ("2026-11-16", *expected), on
    policies, _ = _with(store, "POL-2822", ("2026-10-27", {"contents_sum_insured": 50000.0}), status="cancelled", cancelled_on="2026-11-20")
    mine = [x for x in build_policy_transactions(today, policies).values() if x["policy_id"] == "POL-2822"]
    assert [(x["type"], x["created_on"], x["premium_change"], x["annual_premium_after"]) for x in mine] == [
        ("new_business", "2026-07-29", 610.0, 610.0), ("endorsement", "2026-10-27", 90.41, 730.0),
        ("cancellation", "2026-11-20", -502.0, 730.0)]
    # a cancellation dated ahead of the insurer date is written on the insurer date
    policies, _ = _with(store, "POL-2821", status="cancelled", cancelled_on="2026-12-21")
    [ahead] = [x for x in build_policy_transactions(today, policies).values() if x["policy_id"] == "POL-2821" and x["type"] == "cancellation"]
    assert (ahead["effective_date"], ahead["created_on"]) == ("2026-12-21", TODAY)


def test_an_endorsement_on_an_account_in_arrears(store):
    from datetime import date
    from insurer.seed_billing import build_billing
    today = date.fromisoformat(TODAY)
    # an additional premium on an account with an older invoice unpaid is unpaid too: a payment goes to the oldest first (BR-3)
    policies, _ = _with(store, "POL-2006", ("2026-10-20", {"buildings_sum_insured": 400000.0}))
    billing = build_billing(today, policies)
    raised = billing["bl_invoices"]["INV-9105-13"]
    assert (raised["total"], raised["due_date"], raised["amount_paid"]) == (156.07, "2026-11-09", 0.0)
    assert billing["bl_invoices"]["INV-9105-03"]["amount_paid"] == 0.0 and billing["bl_delinquencies"]["DLQ-9304"]["status"] == "open"
    # a lower premium in effect before INV-9104-04 fell due on 21 Nov 2026 took it to 0.00: nothing was ever past due, so
    # no delinquency is held
    nothing = {"buildings_sum_insured": 0.0, "contents_sum_insured": 0.0}
    policies, _ = _with(store, "POL-2007", ("2026-06-01", nothing))
    billing = build_billing(today, policies)
    assert "DLQ-9303" not in billing["bl_delinquencies"] and billing["bl_invoices"]["INV-9104-04"]["total"] == 0.0
    # one in effect after the delinquency opened on 22 Nov 2026 that leaves some of the invoice unpaid: still open
    policies, _ = _with(store, "POL-2007", ("2026-11-24", nothing))
    billing = build_billing(today, policies)
    assert billing["bl_delinquencies"]["DLQ-9303"]["status"] == "open" and 0 < billing["bl_invoices"]["INV-9104-04"]["total"] < 150.0
    # one that takes away all of it ends the delinquency on the day it took effect, not on the insurer date. With the
    # instalments as planted, that takes a period with more days left: here one that runs to 30 Apr 2027.
    policies, _ = _with(store, "POL-2007", ("2026-11-24", nothing), period_start="2026-05-01", period_end="2027-04-30")
    billing = build_billing(today, policies)
    ended = billing["bl_delinquencies"]["DLQ-9303"]
    assert (ended["status"], ended["opened_on"], ended["settled_on"]) == ("settled", "2026-11-22", "2026-11-24")
    assert billing["bl_invoices"]["INV-9104-04"]["total"] == 0.0
    seeded = store.data["bl_delinquencies"]["DLQ-9303"]
    assert (seeded["status"], seeded["settled_on"]) == ("open", None)
    # "an older invoice unpaid" is read on the day the additional premium fell due. INV-9108-05 fell due on 19 Nov 2026.
    # INV-9108-04 had been paid on 17 Nov 2026 and the bank returned that payment on 20 Nov 2026, so on the 19th nothing
    # older was unpaid and the bank debit of that day paid it. The delinquency holds the returned instalment alone.
    policies, _ = _with(store, "POL-2010", ("2026-10-30", {"buildings_sum_insured": 600000.0}))
    billing = build_billing(today, policies)
    raised, older = billing["bl_invoices"]["INV-9108-05"], billing["bl_invoices"]["INV-9108-04"]
    assert (raised["for_endorsement"], raised["due_date"], raised["total"], raised["amount_paid"]) == ("END-2010-1", "2026-11-19", 102.84, 102.84)
    assert (older["total"], older["amount_paid"]) == (258.0, 0.0)
    paid = billing["bl_payments"]["PAY-9108-05"]
    assert (paid["received_date"], paid["status"], paid["applied_to"]) == ("2026-11-19", "posted", [{"invoice_id": "INV-9108-05", "amount": 102.84}])
    assert (billing["bl_payments"]["PAY-9108-04"]["received_date"], billing["bl_payments"]["PAY-9108-04"]["returned_on"]) == (
        "2026-11-17", "2026-11-20")
    assert all(set(p) == set(store.data["bl_payments"]["PAY-9108-04"]) for p in billing["bl_payments"].values())
    # a delinquency on which a step (a reminder or a notice of cancellation) has gone is kept, because the document of the
    # step names it, and it ends no earlier than that step. POL-2014 at 4,150.00 a year, down to 150.00 from 1 Sep 2026:
    # INV-9111-02 fell due on 18 Nov 2026 at 0.00, and the reminder of 23 Nov 2026 is on DLQ-9308.
    policies, big = _with(store, "POL-2014", ("2026-09-01", {"sum_insured": 0.0}))
    big["schedule"]["sum_insured"] = 100000.0
    billing = build_billing(today, policies)
    kept = billing["bl_delinquencies"]["DLQ-9308"]
    assert billing["bl_invoices"]["INV-9111-02"]["total"] == 0.0 and [s["step"] for s in kept["steps"]] == ["reminder"]
    assert (kept["status"], kept["opened_on"], kept["settled_on"]) == ("settled", "2026-11-19", "2026-11-23")
    assert kept["steps"][-1]["done_on"] == "2026-11-23"
    from insurer.lifecycle import measure_delinquency
    said = measure_delinquency({**store.data, **billing}, kept, today)
    assert "The delinquency was settled on 23 Nov 2026: nothing past due was left unpaid then." in str(said)
    # only a credit on an amount not yet paid ends a delinquency, not the part of a later credit that came off an invoice
    # paid long ago. POL-2007 at ten times its sums insured: a reduction from 30 Jan 2026 takes INV-9104-04 to 0.00 before
    # it falls due, and one from 24 Nov 2026 comes off INV-9104-01, paid in February. Nothing was ever past due.
    ten = {"buildings_sum_insured": 720000.0, "contents_sum_insured": 90000.0}
    policies, big = _with(store, "POL-2007", ("2026-01-30", {"buildings_sum_insured": 72000.0, "contents_sum_insured": 9000.0}),
                          ("2026-11-24", {"buildings_sum_insured": 48000.0, "contents_sum_insured": 6000.0}))
    big["schedule"].update(ten)
    assert "DLQ-9303" not in build_billing(today, policies)["bl_delinquencies"]
    # a period from 1 May 2026: a reduction from 23 Nov 2026 takes INV-9104-04 to 0.00, and one from 25 Nov 2026 comes off
    # INV-9104-03, paid in August. The delinquency ends on 23 Nov 2026.
    policies, big = _with(store, "POL-2007", ("2026-11-23", {"buildings_sum_insured": 30000.0, "contents_sum_insured": 3000.0}),
                          ("2026-11-25", {"buildings_sum_insured": 0.0, "contents_sum_insured": 0.0}),
                          period_start="2026-05-01", period_end="2027-04-30")
    big["schedule"].update(ten)
    ended = build_billing(today, policies)["bl_delinquencies"]["DLQ-9303"]
    assert (ended["status"], ended["opened_on"], ended["settled_on"]) == ("settled", "2026-11-22", "2026-11-23")
    # the two edges of the returned payment of BA-9108: due on 17 Nov 2026, the day PAY-9108-04 was received, the
    # additional premium is paid; due on 20 Nov 2026, the day the bank returned it, it is not
    for effective, due, paid in (("2026-10-28", "2026-11-17", 104.85), ("2026-10-31", "2026-11-20", 0.0)):
        policies, _ = _with(store, "POL-2010", (effective, {"buildings_sum_insured": 600000.0}))
        raised = build_billing(today, policies)["bl_invoices"]["INV-9108-05"]
        assert (raised["due_date"], raised["amount_paid"]) == (due, paid), effective


def test_a_flat_cancellation_with_an_endorsement_on_the_first_day_leaves_one_premium_in_every_system(monkeypatch):
    client, _ = _company_with(monkeypatch, "POL-2822", ("2026-07-29", {"contents_sum_insured": 50000.0}))
    assert get(client, "/billing/accounts/BA-9149")["annual_premium"] == 730.0
    done = post(client, "/policy/policies/POL-2822/cancel", {"reason": "insured_request", "source": "insured", "effective_date": "2026-07-29",
                                                           "refund_method": "flat", "cancelled_by": "Maren Oakhill"})
    # everything charged comes back, and no day was covered: the premium after it is the premium at issue
    assert (done["transaction"]["premium_change"], done["transaction"]["annual_premium_after"]) == (-730.0, 610.0)
    assert get(client, "/billing/accounts/BA-9149")["annual_premium"] == 610.0
    assert get(client, "/servicing/policies/POL-2822/as-it-stands?on=2026-07-29")["annual_premium"] == 610.0
    assert [x["type"] for x in get(client, "/policy/policies/POL-2822/transactions")["items"]] == ["new_business", "endorsement", "cancellation"]


def test_a_cancellation_dated_ahead_writes_the_premium_on_the_last_day_of_cover(monkeypatch):
    """Contents to 50,000.00 from 27 Oct 2026 (730.00 a year) and to 60,000.00 from 20 Dec 2026 (810.00), cancelled from 15 Jan 2027."""
    client, _ = _company_with(monkeypatch, "POL-2822", ("2026-10-27", {"contents_sum_insured": 50000.0}),
                              ("2026-12-20", {"contents_sum_insured": 60000.0}))
    done = post(client, "/policy/policies/POL-2822/cancel", {"reason": "insured_request", "source": "insured", "effective_date": "2027-01-15",
                                                           "refund_method": "pro_rata", "cancelled_by": "Maren Oakhill"})
    assert done["transaction"]["annual_premium_after"] == 810.0
    assert get(client, "/servicing/policies/POL-2822/as-it-stands?on=2027-01-15")["annual_premium"] == 810.0
    # the account and servicing with no date give the premium on the insurer date
    assert get(client, "/billing/accounts/BA-9149")["annual_premium"] == 730.0
    assert get(client, f"/servicing/policies/POL-2822/as-it-stands?on={TODAY}")["annual_premium"] == 730.0
    # the policy is cancelled now: no second set of figures
    again = client.get("/policy/policies/POL-2822/cancellation-figures?effective_date=2027-02-01", headers=H)
    assert again.status_code == 409 and "is cancelled already, with effect from 15 Jan 2027" in again.json()["detail"]


def test_the_transactions_of_a_policy_are_listed_in_the_order_they_were_written(monkeypatch):
    """POL-2003 lapsed. With an endorsement from 1 May 2026 its transactions are numbered new business, renewal, endorsement."""
    client, _ = _company_with(monkeypatch, "POL-2003", ("2026-05-01", {"sum_insured": 15500.0}))
    rows = get(client, "/policy/policies/POL-2003/transactions")["items"]
    assert [(x["type"], x["created_on"]) for x in rows] == [("new_business", "2025-11-06"), ("endorsement", "2026-05-01"),
                                                            ("renewal", "2026-10-06")]
    assert rows[1]["transaction_id"] > rows[2]["transaction_id"]      # numbered last, listed where it was written
    renewal = get(client, f"/policy/transactions/{rows[2]['transaction_id']}")   # the renewal offered was at the premium then in force
    assert (renewal["effective_date"], renewal["status"], renewal["annual_premium_after"]) == ("2026-11-06", "not_taken", 770.0)


def test_a_renewal_offer_carries_the_premium_on_the_day_it_was_offered(store):
    """POL-2003 was offered its renewal on 6 Oct 2026. An endorsement from 20 Oct 2026 came after the offer."""
    from datetime import date
    from insurer.seed_policy import build_policy_transactions
    policies, _ = _with(store, "POL-2003", ("2026-10-20", {"sum_insured": 15500.0}))
    mine = [x for x in build_policy_transactions(date.fromisoformat(TODAY), policies).values() if x["policy_id"] == "POL-2003"]
    assert [(x["type"], x["created_on"], x["annual_premium_after"]) for x in mine] == [
        ("new_business", "2025-11-06", 570.0), ("renewal", "2026-10-06", 570.0), ("endorsement", "2026-10-20", 770.0)]
    # a period shorter than 30 days: the offer is made on its first day, with an endorsement of that day in effect
    policies, _ = _with(store, "POL-2003", ("2026-09-01", {"sum_insured": 15500.0}), period_start="2026-09-01", period_end="2026-09-20")
    mine = [x for x in build_policy_transactions(date.fromisoformat(TODAY), policies).values() if x["policy_id"] == "POL-2003"]
    offer = next(x for x in mine if x["type"] == "renewal")
    assert (offer["created_on"], offer["annual_premium_after"]) == ("2026-09-01", 770.0)
    assert offer["note"].startswith("A renewal was offered on the first day of the period.")


def test_a_reinstatement_credits_a_lower_premium_the_cancellation_had_overtaken(monkeypatch):
    """POL-2013 stopped on 17 Oct 2026. An endorsement from 25 Oct 2026 takes its premium from 478.00 to 310.00 a year, which
    returns 95.28. While the policy is cancelled that is no credit. Reinstated, the endorsement is in effect."""
    client, store = _company_with(monkeypatch, "POL-2013", ("2026-10-25", {"sum_insured": 4000.0}))

    def premium_billed():
        return round(sum(x["amount"] for i in store.data["bl_invoices"].values() if i["account_id"] == "BA-9112"
                         for x in i["items"] if x["charge_category"] == "premium"), 2)

    def charged():
        return round(sum(t["premium_change"] for t in store.data["policy_transactions"].values() if t["policy_id"] == "POL-2013"), 2)

    assert (premium_billed(), get(client, "/billing/accounts/BA-9112")["annual_premium"]) == (478.0, 478.0)
    back = post(client, "/policy/policies/POL-2013/reinstate", {"reason": "underwriter decision", "reinstated_by": "Maren Oakhill"})
    assert (back["transaction"]["premium_change"], back["transaction"]["annual_premium_after"]) == (186.28, 310.0)
    assert get(client, "/billing/accounts/BA-9112")["annual_premium"] == 310.0
    assert premium_billed() == charged() == 382.72 == round(478.0 - 95.28, 2)
    credits = [x["amount"] for i in store.data["bl_invoices"].values() if i["account_id"] == "BA-9112" for x in i["items"] if x["amount"] < 0]
    assert round(sum(credits), 2) == -95.28 and len(credits) == 9      # spread over the nine invoices not yet paid
    assert store.data["bl_accounts"]["BA-9112"]["unapplied_amount"] == 0.0    # the 85.66 held went to the oldest invoices
    # cancelled again and reinstated again, the invoices carry the credit already: it is not given twice
    post(client, "/policy/policies/POL-2013/cancel", {"reason": "insured_request", "source": "insured", "effective_date": "2026-10-20",
                                                      "refund_method": "pro_rata", "cancelled_by": "Maren Oakhill"})
    post(client, "/policy/policies/POL-2013/reinstate", {"reason": "cancelled_in_error", "reinstated_by": "Maren Oakhill"})
    assert premium_billed() == charged() == 382.72


@pytest.mark.parametrize("endorsements, charged", [
    ((("2026-10-17", {"sum_insured": 4000.0}),), 379.04),                                       # on the cancellation date
    ((("2026-10-25", {"sum_insured": 6000.0}), ("2026-11-05", {"sum_insured": 4000.0})), 385.13),   # two reductions
])
def test_a_reinstatement_credits_each_reduction_the_cancellation_had_overtaken(monkeypatch, endorsements, charged):
    """POL-2013 stopped on 17 Oct 2026. Reinstated, the premium on its invoices is the premium charged."""
    from insurer.seed_policy import premium_charged
    client, store = _company_with(monkeypatch, "POL-2013", *endorsements)
    post(client, "/policy/policies/POL-2013/reinstate", {"reason": "underwriter decision", "reinstated_by": "Maren Oakhill"})
    billed = round(sum(x["amount"] for i in store.data["bl_invoices"].values() if i["account_id"] == "BA-9112"
                       for x in i["items"] if x["charge_category"] == "premium"), 2)
    written = round(sum(t["premium_change"] for t in store.data["policy_transactions"].values() if t["policy_id"] == "POL-2013"), 2)
    assert billed == written == premium_charged(store.data["policies"]["POL-2013"]) == charged
    assert all(i["amount_paid"] <= i["total"] and i["total"] >= 0 for i in store.data["bl_invoices"].values() if i["account_id"] == "BA-9112")


def test_a_reinstatement_credits_a_lower_premium_dated_ahead_only_on_the_invoices_due_from_its_date(monkeypatch):
    """POL-2013 stopped on 17 Oct 2026. An endorsement from 10 Jan 2027, after the insurer date, takes its premium to 310.00
    a year, which returns 59.84. Reinstated, it is credited on the invoices that fall due on or after 10 Jan 2027."""
    client, store = _company_with(monkeypatch, "POL-2013", ("2027-01-10", {"sum_insured": 4000.0}))
    post(client, "/policy/policies/POL-2013/reinstate", {"reason": "underwriter decision", "reinstated_by": "Maren Oakhill"})
    invoices = [i for i in store.data["bl_invoices"].values() if i["account_id"] == "BA-9112"]
    billed = round(sum(x["amount"] for i in invoices for x in i["items"] if x["charge_category"] == "premium"), 2)
    charged = round(sum(t["premium_change"] for t in store.data["policy_transactions"].values() if t["policy_id"] == "POL-2013"), 2)
    assert billed == charged == 418.16 == round(478.0 - 59.84, 2)
    credits = [(i["invoice_id"], x["amount"]) for i in sorted(invoices, key=lambda i: i["invoice_id"]) for x in i["items"] if x["amount"] < 0]
    assert credits == [(f"INV-9112-{n:02d}", -14.96) for n in range(9, 13)]
    assert all(i["due_date"] >= "2027-01-10" for i in invoices if any(x["amount"] < 0 for x in i["items"]))
    assert store.data["bl_accounts"]["BA-9112"]["unapplied_amount"] == 0.0     # nothing became money held
    assert get(client, "/billing/accounts/BA-9112")["annual_premium"] == 478.0  # the lower premium is not in effect yet


def test_no_premium_change_is_a_negative_zero(monkeypatch):
    """A short rate that returns nothing: POL-2822 down to 8.00 a year from 27 Oct 2026, cancelled from that day."""
    client, _ = _company_with(monkeypatch, "POL-2822", ("2026-10-27", {"buildings_sum_insured": 5000.0, "contents_sum_insured": 0.0}))
    done = post(client, "/policy/policies/POL-2822/cancel", {"reason": "insured_request", "source": "insured", "effective_date": "2026-10-27",
                                                           "refund_method": "short_rate", "cancelled_by": "Maren Oakhill"})
    assert done["figures"]["return_premium"] == 0.0 and str(done["transaction"]["premium_change"]) == "0.0"
    back = post(client, "/policy/policies/POL-2822/reinstate", {"reason": "cancelled_in_error", "reinstated_by": "Maren Oakhill"})
    assert str(back["transaction"]["premium_change"]) == "0.0"
    assert "-0.0" not in client.get("/policy/policies/POL-2822/transactions", headers=H).text


def test_no_figure_of_a_cancellation_is_a_negative_zero(store):
    from datetime import date
    import json
    import re
    from insurer.seed_policy import build_policy_transactions, return_premium
    # a policy built as cancelled whose pro rata return is 0.00: POL-2002 cancelled from 1 Nov 2026, the day an endorsement
    # takes both its sums insured to 0.00, so the endorsement returned all that was left
    policies, cancelled = _with(store, "POL-2002", ("2026-11-01", {"buildings_sum_insured": 0.0, "contents_sum_insured": 0.0}),
                                status="cancelled", cancelled_on="2026-11-01")
    rows = build_policy_transactions(date.fromisoformat(TODAY), {"POL-2002": cancelled})
    assert [(x["type"], str(x["premium_change"])) for x in rows.values()][-1] == ("cancellation", "0.0")
    # endorsement premiums of a few cents that sum to a float just below zero: the premium charged and the earned premium
    # are 0.00, not a negative zero
    _, tiny = _with(store, "POL-2822", ("2027-02-25", {"contents_sum_insured": 375.0}), ("2027-02-26", {"contents_sum_insured": 125.0}),
                    ("2027-02-27", {"contents_sum_insured": 0.0}), period_start="2026-03-01", period_end="2027-02-28")
    tiny["schedule"].update(buildings_sum_insured=0.0, contents_sum_insured=0.0)
    f = return_premium(tiny, "2026-12-01", "pro_rata")
    assert (str(f["premium_charged"]), str(f["earned_premium"])) == ("0.0", "0.0")
    assert not re.search(r"-0\.0\b", json.dumps({k: v for k, v in f.items() if k != "working"}))
    assert not any(re.search(r"-0\.00\b", line) for line in f["working"])


def test_a_reinstatement_writes_the_premium_on_the_day_it_was_written(client):
    """POL-2822 cancelled from 20 Oct 2026, a week before END-2822-1 would have started, and reinstated on the insurer date.
    The figure written is the one SCENARIOS.md gives for a reinstatement: the premium on the day it was written."""
    done = post(client, "/policy/policies/POL-2822/cancel", {"reason": "insured_request", "source": "insured", "effective_date": "2026-10-20",
                                                           "refund_method": "pro_rata", "cancelled_by": "Maren Oakhill"})
    assert (done["transaction"]["premium_change"], done["transaction"]["annual_premium_after"]) == (-561.7, 610.0)
    back = post(client, "/policy/policies/POL-2822/reinstate", {"reason": "cancelled_in_error", "reinstated_by": "Maren Oakhill"})
    # the endorsement is in effect again by the insurer date: 730.00, where the premium on 20 Oct 2026 was 610.00
    assert (back["transaction"]["effective_date"], back["transaction"]["premium_change"], back["transaction"]["annual_premium_after"]) == (
        "2026-10-20", 561.7, 730.0)
    assert get(client, "/servicing/policies/POL-2822/as-it-stands?on=2026-10-20")["annual_premium"] == 610.0
    assert get(client, f"/servicing/policies/POL-2822/as-it-stands?on={TODAY}")["annual_premium"] == 730.0
    assert get(client, "/billing/accounts/BA-9149")["annual_premium"] == 730.0


def test_a_short_rate_and_the_figures_are_refused_where_the_rules_give_none(client, store):
    # the insurer's own reasons take no short rate, whoever is given as the source
    for reason in ("underwriting_reasons", "misrepresentation", "non_payment"):
        refused = post(client, "/policy/policies/POL-2822/cancel", {"reason": reason, "source": "insured", "effective_date": TODAY,
                                                                  "refund_method": "short_rate", "cancelled_by": "Maren Oakhill"}, 409)
        assert "only when the policyholder cancels" in refused["detail"], reason
    assert store.data["policies"]["POL-2822"]["status"] == "in_force"
    # a policy that is cancelled already has no second set of figures
    again = client.get("/policy/policies/POL-2013/cancellation-figures?effective_date=2026-11-30", headers=H)
    assert again.status_code == 409 and "is cancelled already, with effect from 17 Oct 2026" in again.json()["detail"]
    # and no change of premium from a date on or after the day it stopped
    after = get(client, "/servicing/policies/POL-2013/premium-adjustment?effective_on=2026-11-01&new_annual_premium=800")
    assert (after["worked_out"], after["amount"]) == (False, None)
    assert "not in force on 1 Nov 2026" in after["note"] and "SR-8" in after["note"]
    on_the_day = get(client, "/servicing/policies/POL-2013/premium-adjustment?effective_on=2026-10-17&new_annual_premium=800")
    assert on_the_day["worked_out"] is False and "cancelled with effect from 17 Oct 2026" in on_the_day["note"]
    # a change dated before that day is counted to the last day of cover, 16 Oct 2026, and not to the end of the period
    before = get(client, "/servicing/policies/POL-2013/premium-adjustment?effective_on=2026-10-01&new_annual_premium=800")
    assert (before["worked_out"], before["kind"]) == (True, "additional_premium")
    assert (before["days_remaining"], before["counted_to"], before["amount"]) == (16, "2026-10-16", round(322.0 * 16 / 365, 2))
    assert before["working"] == ("800.00 - 478.00 = 322.00 a year. 16 of 365 days remain, from 1 Oct 2026 to 16 Oct 2026, the last day "
                                 "of cover before the cancellation from 17 Oct 2026, both included. 322.00 x 16 / 365 = 14.12.")
    assert before["note"] == "An additional premium of USD 14.12 for the days up to the last day of cover."
    last = get(client, "/servicing/policies/POL-2013/premium-adjustment?effective_on=2026-10-16&new_annual_premium=800")
    assert (last["days_remaining"], last["amount"]) == (1, 0.88)
    whole = get(client, "/servicing/policies/POL-2013/premium-adjustment?effective_on=2026-07-29&new_annual_premium=900")
    assert (whole["days_remaining"], whole["counted_to"], whole["amount"]) == (80, "2026-10-16", 92.49)
    # a policy in force is counted to the end of its period
    in_force = get(client, "/servicing/policies/POL-2001/premium-adjustment?effective_on=2026-11-26&new_annual_premium=800")
    assert in_force["counted_to"] == store.data["policies"]["POL-2001"]["period_end"] and in_force["note"].endswith("for the rest of the period.")
    # a lapsed policy ran to the end of its period: no cancellation figures in either system
    lapsed = client.get("/policy/policies/POL-2003/cancellation-figures?effective_date=2026-05-01", headers=H)
    assert lapsed.status_code == 409 and "POL-2003 is lapsed, not in force" in lapsed.json()["detail"]
    post(client, "/policy/policies/POL-2003/cancel", {"reason": "insured_request", "source": "insured", "effective_date": "2026-05-01",
                                                      "refund_method": "pro_rata", "cancelled_by": "Maren Oakhill"}, 409)
    none = get(client, "/servicing/policies/POL-2003/premium-adjustment?effective_on=2026-04-30&cancellation=true")
    assert (none["worked_out"], none["amount"]) == (False, None) and "POL-2003 is lapsed, not in force" in none["note"]
    # no rule measures the lapse: both systems say a person decides it, and the servicing rules still apply to the request
    said = ("Whether a lapsed policy can be cancelled back into its period is for a person to decide: no rule measures the "
            "lapse. The servicing rules still apply to the request (SR-1 for its date, SR-4 for an open claim).")
    assert said in lapsed.json()["detail"] and said in none["note"]
    # a change request on a policy cancelled from a later day is counted to its last day of cover: CHG-7308 on POL-2011,
    # 156.00 x 11 / 365, and once the policy is reinstated a change is counted to the end of the period again
    post(client, "/policy/policies/POL-2011/cancel", {"reason": "insured_request", "source": "insured", "effective_date": "2026-12-10",
                                                      "refund_method": "pro_rata", "cancelled_by": "Maren Oakhill"})
    measured = get(client, "/servicing/change-requests/CHG-7308")["premium_adjustment"]
    assert (measured["amount"], measured["counted_to"]) == (4.7, "2026-12-09")
    post(client, "/policy/policies/POL-2011/reinstate", {"reason": "cancelled_in_error", "reinstated_by": "Maren Oakhill"})
    again = get(client, "/servicing/policies/POL-2011/premium-adjustment?effective_on=2026-11-01&new_annual_premium=1086")
    assert (again["amount"], again["counted_to"]) == (141.04, "2027-09-26")
    # an address change in the same rating area on a policy cancelled before its date keeps the reason nothing was worked out
    post(client, "/policy/policies/POL-2001/cancel", {"reason": "insured_request", "source": "insured", "effective_date": "2026-11-20",
                                                      "refund_method": "pro_rata", "cancelled_by": "Maren Oakhill"})
    moved = get(client, "/servicing/change-requests/CHG-7301")["premium_adjustment"]
    assert moved["worked_out"] is False and moved["note"].startswith("POL-2001 is cancelled with effect from 20 Nov 2026")


def test_a_six_month_policy_has_one_return_premium_in_the_policy_system_and_in_servicing(store):
    """611.00 a year for 184 days. Cancelled from 8 Sep 2026, 611.00 x 115 / 184 = 381.875 is unearned: a half cent, rounded up."""
    from insurer.seed_policy import annual_premium, return_premium
    from insurer.seed_servicing import money, return_premium_on_cancellation
    _, half_year = _with(store, "POL-2001", period_start="2026-07-01", period_end="2026-12-31")
    half_year["schedule"]["sum_insured"] = 11525.0
    assert annual_premium(half_year) == 611.0
    f = return_premium(half_year, "2026-09-08", "pro_rata")
    assert (f["days_in_the_period"], f["days_on_risk"], f["unearned_premium"], f["earned_premium"]) == (184, 69, 381.88, 229.12)
    assert f["working"] == ["Days on risk: 69 of 184", "Unearned premium: 611.00 x 115 / 184 = 381.88",
                            "Earned premium: 611.00 - 381.88 = 229.12", "Pro rata: the whole unearned premium is returned: USD 381.88"]
    for day in _every_day(half_year)[:-1]:
        ours = return_premium_on_cancellation(half_year, 611.0, day, [], parties=[])
        theirs = return_premium(half_year, ours["policy_system_cancellation_date"], "pro_rata")
        assert ours["amount"] == theirs["return_premium"] == money(611.0 * ours["days_remaining"] / 184), day
        assert round(theirs["earned_premium"] + theirs["return_premium"], 2) == 611.0


def test_every_invoice_row_says_whether_it_bills_an_endorsement(client, store):
    rows = get(client, "/billing/accounts/BA-9149/invoices?limit=50")["items"]
    assert [r["for_endorsement"] for r in rows] == [None] * 4 + ["END-2822-1"] + [None] * 8      # oldest due date first
    assert all("for_endorsement" in i and "instalment" in i for i in store.data["bl_invoices"].values())
    assert [(r["invoice_id"], r["instalment"], r["for_endorsement"]) for r in rows if r["for_endorsement"]] == [("INV-9149-13", None, "END-2822-1")]
    assert get(client, "/billing/invoices/INV-9149-13")["for_endorsement"] == "END-2822-1"
    assert get(client, "/billing/invoices/INV-9149-01")["for_endorsement"] is None
    new_business = get(client, "/policy/transactions/PTX-5051")
    assert (new_business["type"], new_business["policy_id"], new_business["note"]) == ("new_business", "POL-2822", "Issued with no endorsement.")


def test_one_schedule_on_a_date_for_the_policy_system_servicing_a_renewal_and_a_settlement(client, store):
    """An endorsement with a changes part changes the schedule from its effective date. Every reader takes the schedule on
    its own date from the one function, so no two of them disagree."""
    from insurer.seed_policy import schedule_on
    from insurer.seed_underwriting import renewal_pack
    policy = store.data["policies"]["POL-2822"]
    read = get(client, "/policy/policies/POL-2822")
    assert read["schedule"]["contents_sum_insured"] == 35000.0                       # at the start of the period
    assert read["schedule_as_it_stands"]["contents_sum_insured"] == 50000.0 and read["read_on"] == TODAY
    assert read["schedule_as_it_stands"] == schedule_on(policy, TODAY) and policy["schedule"]["contents_sum_insured"] == 35000.0
    for on, contents in (("2026-10-26", 35000.0), ("2026-10-27", 50000.0), (TODAY, 50000.0)):
        stands = get(client, f"/servicing/policies/POL-2822/as-it-stands?on={on}")["schedule_on_the_date"]
        assert stands["contents_sum_insured"] == schedule_on(policy, on)["contents_sum_insured"] == contents, on
    for pid, p in store.data["policies"].items():      # no other policy has such an endorsement: both readings are one
        if pid != "POL-2822":
            assert schedule_on(p, TODAY) == p["schedule"], pid
            assert get(client, f"/policy/policies/{pid}")["schedule_as_it_stands"] == p["schedule"], pid
    # a renewal of the endorsed policy reads the premium and the sums insured as they stand, the ones billing holds
    terms = renewal_pack({**store.data["uw_renewals"]["RNW-6704"], "policy_id": "POL-2822"}, store.data, TODAY)["expiring_terms"]
    billed = next(a["annual_premium"] for a in store.data["bl_accounts"].values() if a["policy_id"] == "POL-2822")
    assert terms["annual_premium"] == billed == 730.0 and terms["total_sum_insured"] == 270000.0
    assert "contents USD 50,000.00" in terms["insured_item"]
    # a limit worked out from a sum insured follows it
    raised = {**policy, "endorsements": policy["endorsements"] + [{"endorsement_id": "END-T", "effective": "2026-11-01",
                                                                 "changes": {"buildings_sum_insured": 300000.0}}]}
    assert schedule_on(raised, "2026-10-31")["alternative_accommodation_limit"] == 22000.0
    assert schedule_on(raised, "2026-11-01")["alternative_accommodation_limit"] == 30000.0
    assert policy["schedule"]["buildings_sum_insured"] == 220000.0    # reading a schedule on a date changes no record
    # a settlement takes the deductible and the limits of the schedule on the date of the loss
    claim, motor = store.data["claims"]["CLM-4001"], store.data["policies"]["POL-2001"]
    assert (claim["policy_id"], claim["loss_date"]) == ("POL-2001", "2026-11-17")
    worked = lambda: post(client, "/claims/claims/CLM-4001/settlement/calculate", {"excluded_lines": []})
    assert (worked()["deductible"], worked()["amount_payable"]) == (250.0, 1980.0)
    motor["endorsements"].append({"endorsement_id": "END-T", "title": "Deductible", "effective": "2026-11-18", "text": "",
                                  "changes": {"deductible": 400.0}})
    assert worked()["deductible"] == 250.0             # the change took effect the day after the loss
    motor["endorsements"][-1]["effective"] = "2026-11-17"
    assert (worked()["deductible"], worked()["amount_payable"]) == (400.0, 1830.0)


def test_the_accommodation_limit_follows_the_latest_endorsement_and_every_reader_gives_the_same_limit(client, store):
    """Clause 3.3: the alternative accommodation limit is 10 percent of the buildings sum insured unless the latest endorsement
    that changes either names it. Servicing, the policy system and a settlement give the same limit; servicing and a
    settlement say where it came from."""
    from insurer.seed_policy import accommodation_limit_set_by, schedule_on
    policy = store.data["policies"]["POL-2822"]          # buildings 220,000.00, limit 22,000.00
    names = {"endorsement_id": "END-A", "title": "Accommodation", "text": "", "changes": {"alternative_accommodation_limit": 40000.0}}
    raises = {"endorsement_id": "END-B", "title": "Buildings", "text": "", "changes": {"buildings_sum_insured": 300000.0}}
    first_names = {**policy, "endorsements": [{**names, "effective": "2026-11-01"}, {**raises, "effective": "2026-11-10"}]}
    assert (schedule_on(first_names, "2026-11-05")["alternative_accommodation_limit"], accommodation_limit_set_by(first_names, "2026-11-05")) == (40000.0, "END-A")
    assert (schedule_on(first_names, "2026-11-10")["alternative_accommodation_limit"], accommodation_limit_set_by(first_names, "2026-11-10")) == (30000.0, None)
    first_raises = {**policy, "endorsements": [{**raises, "effective": "2026-11-01"}, {**names, "effective": "2026-11-10"}]}
    assert schedule_on(first_raises, "2026-11-05")["alternative_accommodation_limit"] == 30000.0
    assert (schedule_on(first_raises, "2026-11-10")["alternative_accommodation_limit"], accommodation_limit_set_by(first_raises, "2026-11-10")) == (40000.0, "END-A")
    # through the operations: a buildings change moves the limit, servicing says so in a row, the policy system agrees
    policy["endorsements"].append({**raises, "effective": "2026-11-01"})
    policy["endorsements"].append({"endorsement_id": "END-C", "title": "Lender", "text": "", "effective": "2026-11-05",
                                   "changes": {"interested_parties": ["Harrowgate Lending Ltd"]}})
    policy["endorsements"].append({"endorsement_id": "END-D", "title": "Contents", "text": "", "effective": "2026-12-10",
                                   "changes": {"contents_sum_insured": 60000.0}})
    stands = get(client, f"/servicing/policies/POL-2822/as-it-stands?on={TODAY}")
    assert stands["schedule_on_the_date"]["alternative_accommodation_limit"] == 30000.0
    assert stands["schedule_on_the_date"]["contents_sum_insured"] == 50000.0                # END-D is not yet in effect
    assert stands["interested_parties"] == ["Harrowgate Lending Ltd"]
    rows = {(r["endorsement_id"], r["field"]): r for r in stands["changed_by_endorsement"]}
    limit = rows[("END-B", "alternative_accommodation_limit")]
    assert (limit["from"], limit["to"]) == (22000.0, 30000.0) and limit["sentence"] == (
        "With it, the alternative accommodation limit, 10 percent of the buildings sum insured by clause 3.3, went from "
        "USD 22,000.00 to USD 30,000.00.")
    # a field that is not money is written with every digit, a listed item as its text, an empty text or record as none,
    # a record by its name, a flag as yes or no
    policy["endorsements"].append({"endorsement_id": "END-G", "title": "Items", "text": "", "effective": "2026-11-06",
                                   "changes": {"listed_items": ["Ring, valued at 2,500.00"], "year_built": 1998,
                                               "legal_expenses_limit": 1234567.0, "share": 0.5, "rate": 1234567.89,
                                               "tiny": 1e-07, "long": 1234567.1234567,
                                               "insured_home": "", "empty_record": {}, "main_driver": {"name": "Ada Fenn"},
                                               "alarm_fitted": True, "garaged": False,
                                               "second_driver": {"description": "A named driver"}, "trailer": {"length": 4}}})
    rows = {(r["endorsement_id"], r["field"]): r for r in get(client, f"/servicing/policies/POL-2822/as-it-stands?on={TODAY}")["changed_by_endorsement"]}
    assert rows[("END-G", "listed_items")]["sentence"] == (
        "END-G, effective 6 Nov 2026, changed the listed items from none to Ring, valued at 2,500.00.")
    assert rows[("END-G", "legal_expenses_limit")]["sentence"].endswith("from none to 1234567.")
    assert rows[("END-G", "share")]["sentence"].endswith("from none to 0.5.")
    assert rows[("END-G", "rate")]["sentence"].endswith("from none to 1234567.89.")
    assert rows[("END-G", "tiny")]["sentence"].endswith("from none to 0.0000001.")
    assert rows[("END-G", "long")]["sentence"].endswith("from none to 1234567.1234567.")
    assert rows[("END-G", "insured_home")]["sentence"].endswith("changed the insured home from "
                                                              f"{policy['schedule']['insured_home']} to none.")
    assert rows[("END-G", "empty_record")]["sentence"].endswith("changed the empty record from none to none.")
    assert rows[("END-G", "main_driver")]["sentence"].endswith("changed the main driver from none to Ada Fenn.")
    assert rows[("END-G", "alarm_fitted")]["sentence"].endswith("changed the alarm fitted from none to yes.")
    assert rows[("END-G", "garaged")]["sentence"].endswith("changed the garaged from none to no.")
    assert rows[("END-G", "second_driver")]["sentence"].endswith("changed the second driver from none to A named driver.")
    assert rows[("END-G", "trailer")]["sentence"].endswith("changed the trailer from none to length 4.")
    assert rows[("END-G", "year_built")]["sentence"] == "END-G, effective 6 Nov 2026, changed the year built from none to 1998."
    assert rows[("END-C", "interested_parties")]["sentence"] == (
        "END-C, effective 5 Nov 2026, changed the interested parties from none to Harrowgate Lending Ltd.")
    read = get(client, "/policy/policies/POL-2822")["schedule_as_it_stands"]
    assert (read["alternative_accommodation_limit"], read["contents_sum_insured"]) == (30000.0, 50000.0)
    assert read["interested_parties"] == ["Harrowgate Lending Ltd"]
    cancelled = store.data["policies"]["POL-2013"]                 # motor, cancelled with effect from 17 Oct 2026
    assert cancelled["cancelled_on"] == "2026-10-17"
    cancelled["endorsements"] += [
        {"endorsement_id": "END-H", "title": "Registration", "text": "", "effective": "2026-10-01", "changes": {"registration": "PI-0001-A"}},
        {"endorsement_id": "END-I", "title": "Registration", "text": "", "effective": "2026-10-20", "changes": {"registration": "PI-0002-B"}}]
    assert get(client, "/policy/policies/POL-2013")["schedule_as_it_stands"]["registration"] == "PI-0001-A"   # END-I never took effect
    told = get(client, f"/servicing/policies/POL-2013/as-it-stands?on={TODAY}")
    assert told["schedule_on_the_date"]["registration"] == "PI-0001-A"
    assert [r["sentence"] for r in told["changed_by_endorsement"]] == [
        "END-H, effective 1 Oct 2026, changed the registration from PI-5570-M to PI-0001-A."]
    # a settlement note names where the limit came from: clause 3.3's share, or the endorsement that sets it
    claim = store.data["claims"]["CLM-4011"]                 # POL-2015, buildings 330,000.00, loss on 14 Nov 2026
    assert claim["loss_date"] == "2026-11-14"
    # no claim of the company holds a line for alternative accommodation, so the test adds one
    next(iter(claim["documents"].values())).setdefault("lines", []).append(
        {"line_id": "LX", "description": "Hotel while the kitchen is repaired", "category": "alternative_accommodation", "amount": 40000.0})
    row = lambda: next(r for r in post(client, "/claims/claims/CLM-4011/settlement/calculate", {"excluded_lines": []})["lines"]
                       if r["line_id"] == "LX")
    assert (row()["allowed"], row()["note"]) == (33000.0, "Limited to USD 33,000.00, 10 percent of the buildings sum insured, by clause 3.3.")
    store.data["policies"]["POL-2015"]["endorsements"].append(
        {"endorsement_id": "END-E", "title": "Accommodation", "text": "", "effective": "2026-11-01",
         "changes": {"alternative_accommodation_limit": 20000.0}})
    assert (row()["allowed"], row()["note"]) == (
        20000.0, "Limited to USD 20,000.00, the alternative accommodation limit that endorsement END-E sets, by clause 3.3.")
    # an endorsement's limit applies only when it was in effect on the date of the loss
    store.data["policies"]["POL-2015"]["endorsements"][0]["effective"] = "2026-11-20"
    late = client.post("/claims/claims/CLM-4011/settlement/calculate", headers=H, json={
        "excluded_lines": [], "endorsement_limits": [{"line_id": "DOC-4011-3-L3", "endorsement_id": "END-2015-1"}]})
    assert late.status_code == 409 and late.json()["detail"] == (
        "END-2015-1 takes effect on 20 Nov 2026, after 14 Nov 2026. It was not in effect on 14 Nov 2026, the date of the loss of "
        "CLM-4011, so its limit does not apply. Nothing was worked out.")
    home = store.data["policies"]["POL-2015"]
    second = {**home["endorsements"][0], "endorsement_id": "END-2015-9", "effective": "2026-11-21"}
    home["endorsements"].append(second)
    both = client.post("/claims/claims/CLM-4011/settlement/calculate", headers=H, json={"excluded_lines": [], "endorsement_limits": [
        {"line_id": "DOC-4011-3-L3", "endorsement_id": "END-2015-1"}, {"line_id": "LX", "endorsement_id": "END-2015-9"}]})
    assert both.status_code == 409 and both.json()["detail"] == (
        "END-2015-1 takes effect on 20 Nov 2026, after 14 Nov 2026; END-2015-9 takes effect on 21 Nov 2026, after 14 Nov 2026. "
        "They were not in effect on 14 Nov 2026, the date of the loss of CLM-4011, so their limits do not apply. Nothing was worked out.")
    home["endorsements"].remove(second)
    home["endorsements"][0]["effective"] = "2026-11-10"
    home.update(status="cancelled", cancelled_on="2026-11-08")
    gone = client.post("/claims/claims/CLM-4011/settlement/calculate", headers=H, json={
        "excluded_lines": [], "endorsement_limits": [{"line_id": "DOC-4011-3-L3", "endorsement_id": "END-2015-1"}]})
    assert gone.status_code == 409 and gone.json()["detail"] == (
        "END-2015-1 was to take effect on 10 Nov 2026 and never took effect: the policy was cancelled with effect from "
        "8 Nov 2026. It was not in effect on 14 Nov 2026, the date of the loss of CLM-4011, so its limit does not apply. "
        "Nothing was worked out.")
    home.update(status="in_force", cancelled_on=None)
    # get_claim gives the insured item as the schedule on the date of the loss gives it
    motor = store.data["policies"]["POL-2001"]
    motor["endorsements"].append({"endorsement_id": "END-F", "title": "Registration", "text": "", "effective": "2026-11-18",
                                  "changes": {"registration": "MR-0001-Z"}})
    assert "MR-0001-Z" not in get(client, "/claims/claims/CLM-4001")["insured_item"]      # loss on 17 Nov 2026
    motor["endorsements"][-1]["effective"] = "2026-11-17"
    assert get(client, "/claims/claims/CLM-4001")["insured_item"].endswith("registration MR-0001-Z")


def test_a_cancellation_names_the_lender_on_the_schedule(client, store):
    """POL-2821 names a lender. A cancellation says who must be told. A policy with no such party names nobody."""
    lender = ["Otterbank Home Loans Ltd"]
    assert [pid for pid, p in store.data["policies"].items() if p["schedule"].get("interested_parties")] == ["POL-2821"]
    figures = "/policy/policies/{}/cancellation-figures?effective_date=2026-11-26"
    assert get(client, figures.format("POL-2821"))["interested_parties_to_notify"] == lender
    assert get(client, figures.format("POL-2001"))["interested_parties_to_notify"] == []
    body = {"reason": "insured_request", "source": "insured", "effective_date": "2026-11-26", "refund_method": "pro_rata",
            "cancelled_by": "Maren Oakhill"}
    done = post(client, "/policy/policies/POL-2821/cancel", body)
    assert done["interested_parties_to_notify"] == lender and done["message"] == (
        "POL-2821 is cancelled with effect from 26 Nov 2026. Otterbank Home Loans Ltd is named on the policy as an "
        "interested party and must be told of the cancellation.")
    assert store.data["policy_transactions"][done["transaction"]["transaction_id"]]["interested_parties_to_notify"] == lender
    assert done["figures"]["return_premium"] == 447.53
    plain = post(client, "/policy/policies/POL-2001/cancel", body)
    assert plain["interested_parties_to_notify"] == [] and plain["message"] == "POL-2001 is cancelled with effect from 26 Nov 2026."
    assert "interested_parties_to_notify" not in store.data["policy_transactions"][plain["transaction"]["transaction_id"]]


def test_a_lender_is_named_by_billing_and_servicing_as_by_the_policy_system(client, store):
    """A cancellation for non-payment and servicing's cancellation sum name the party the schedule names, like cancel_policy."""
    lender = ["Otterbank Home Loans Ltd"]
    sums = get(client, "/servicing/policies/POL-2821/premium-adjustment?effective_on=2026-11-25&cancellation=true")
    assert sums["interested_parties_to_notify"] == lender and sums["note"].endswith(
        "Otterbank Home Loans Ltd is named on the policy as an interested party and must be told of the cancellation.")
    outside = get(client, "/servicing/policies/POL-2821/premium-adjustment?effective_on=2030-01-01&cancellation=true")
    assert (outside["kind"], outside["interested_parties_to_notify"]) == ("not_worked_out", lender)
    undated = get(client, "/servicing/change-requests/CHG-7309/measure?change_type=cancellation")["premium_adjustment"]
    assert (undated["kind"], undated["interested_parties_to_notify"]) == ("not_worked_out", lender)    # CHG-7309 is on POL-2821
    lent = store.data["policies"]["POL-2821"]
    lent["endorsements"].append({"endorsement_id": "END-J", "title": "Lender", "text": "", "effective": "2026-11-20",
                                 "changes": {"interested_parties": []}})
    figures = get(client, "/policy/policies/POL-2821/cancellation-figures?effective_date=2026-11-26")
    assert figures["interested_parties_to_notify"] == []
    assert get(client, "/servicing/policies/POL-2821/premium-adjustment?effective_on=2026-11-25&cancellation=true")[
        "interested_parties_to_notify"] == []
    lent["endorsements"].pop()
    plain = get(client, "/servicing/policies/POL-2012/premium-adjustment?effective_on=2026-11-25&cancellation=true")
    assert plain["interested_parties_to_notify"] == [] and plain["note"] == "A return premium of USD 346.73 for the days after the cancellation date."
    # a lender on the schedule of POL-2006, whose delinquency DLQ-9304 has reached cancellation
    store.data["policies"]["POL-2006"]["schedule"]["interested_parties"] = ["Saltcombe Building Society"]
    done = post(client, "/billing/delinquencies/DLQ-9304/cancel-policy", {"requested_by": "Ines Calloway"})
    assert done["interested_parties_to_notify"] == ["Saltcombe Building Society"] and done["message"] == (
        "POL-2006 is cancelled for non-payment with effect from 20 Nov 2026. Saltcombe Building Society is named on the "
        "policy as an interested party and must be told of the cancellation.")
    tx = store.data["policy_transactions"][done["policy_transaction_id"]]
    assert tx["interested_parties_to_notify"] == ["Saltcombe Building Society"]


def test_a_cancellation_reads_the_parties_on_the_last_day_of_cover_and_on_the_day_it_is_made(client, store):
    """A cancellation made on 26 Nov 2026 with effect from that day reads two schedules: 25 Nov, the last day of cover, and
    26 Nov, the day it is made. An endorsement dated 26 Nov removes nobody, because the last day of cover named the party,
    and a party it adds is told, because it is on the schedule when the cancellation is made. The policy system, servicing
    and the cancellation itself give one list. The cancellation then overtakes that endorsement, so the schedule read
    afterwards can show fewer parties than the list. Two or more parties are named in one sentence."""
    from insurer.seed_policy import told_to
    lender, second = "Otterbank Home Loans Ltd", "Second Charge Finance Ltd"
    policy = store.data["policies"]["POL-2821"]
    figures = lambda: get(client, "/policy/policies/POL-2821/cancellation-figures?effective_date=2026-11-26")["interested_parties_to_notify"]
    sums = lambda: get(client, "/servicing/policies/POL-2821/premium-adjustment?effective_on=2026-11-25&cancellation=true")
    change = {"endorsement_id": "END-J", "title": "Lender", "text": "", "effective": "2026-11-26", "changes": {"interested_parties": []}}
    policy["endorsements"].append(change)
    assert figures() == sums()["interested_parties_to_notify"] == [lender]       # named on the last day of cover, so still told
    change["effective"] = "2026-11-25"
    assert figures() == sums()["interested_parties_to_notify"] == []             # off the schedule on both days
    change.update(effective="2026-11-26", changes={"interested_parties": [lender, second]})
    both = ("Otterbank Home Loans Ltd and Second Charge Finance Ltd are named on the policy as interested parties and must "
            "be told of the cancellation.")
    # a party added on the day the cancellation is made is told
    assert figures() == sums()["interested_parties_to_notify"] == [lender, second] and sums()["note"].endswith(" " + both)
    change["effective"] = "2026-11-25"
    assert figures() == sums()["interested_parties_to_notify"] == [lender, second] and sums()["note"].endswith(" " + both)
    assert told_to(["A Ltd", "B Ltd", "C Ltd"]) == (" A Ltd, B Ltd and C Ltd are named on the policy as interested parties and "
                                                    "must be told of the cancellation.")
    # a cancellation from the first day of the period reads the schedule as issued, with an endorsement of that day
    first_day = policy["period_start"]
    change.update(effective=first_day, changes={"interested_parties": []})
    flat = get(client, f"/policy/policies/POL-2821/cancellation-figures?effective_date={first_day}&refund_method=flat")
    assert flat["interested_parties_to_notify"] == []
    # a date far outside the period is answered like any other date outside it
    far = get(client, "/servicing/policies/POL-2821/premium-adjustment?effective_on=9999-12-31&cancellation=true")
    assert far["kind"] == "not_worked_out" and "is outside the policy period" in far["note"]
    # the cancellation itself, with an endorsement of its own date that adds a second party: both are told. The
    # cancellation overtakes that endorsement, so the schedule read afterwards shows the lender alone
    change.update(effective="2026-11-26", changes={"interested_parties": [lender, second]})
    done = post(client, "/policy/policies/POL-2821/cancel", {"reason": "insured_request", "source": "insured",
                                                             "effective_date": "2026-11-26", "refund_method": "pro_rata",
                                                             "cancelled_by": "Maren Oakhill"})
    assert done["interested_parties_to_notify"] == [lender, second]
    assert done["message"] == "POL-2821 is cancelled with effect from 26 Nov 2026. " + both
    assert store.data["policy_transactions"][done["transaction"]["transaction_id"]]["interested_parties_to_notify"] == [lender, second]
    assert get(client, "/policy/policies/POL-2821")["schedule_as_it_stands"]["interested_parties"] == [lender]
    # billing's cancellation for non-payment reads the same days and writes the same sentence: DLQ-9304 cancels POL-2006
    # with effect from 20 Nov 2026, and an endorsement of that day removes nobody. The answer gives the list of the
    # cancellation, not the schedule at the start: an endorsement of 19 Nov 2026, the last day of cover, added the second
    # party, and the answer lists it
    unpaid_policy = store.data["policies"]["POL-2006"]
    unpaid_policy["schedule"]["interested_parties"] = ["Saltcombe Building Society"]
    added = {"endorsement_id": "END-Q", "title": "Second lender", "text": "", "effective": "2026-11-19",
             "changes": {"interested_parties": ["Saltcombe Building Society", second]}}
    unpaid_policy["endorsements"].append(added)
    unpaid_policy["endorsements"].append({"endorsement_id": "END-P", "title": "Lender", "text": "", "effective": "2026-11-20",
                                          "changes": {"interested_parties": []}})
    unpaid = post(client, "/billing/delinquencies/DLQ-9304/cancel-policy", {"requested_by": "Ines Calloway"})
    assert unpaid["interested_parties_to_notify"] == ["Saltcombe Building Society", second]
    assert second in unpaid["interested_parties_to_notify"] and second not in unpaid_policy["schedule"]["interested_parties"]
    assert unpaid["message"] == ("POL-2006 is cancelled for non-payment with effect from 20 Nov 2026. Saltcombe Building Society and "
                                 "Second Charge Finance Ltd are named on the policy as interested parties and must be told of the "
                                 "cancellation.")
    # for a policy cancelled already servicing gives the parties of that cancellation, whatever date is asked
    for on in ("2026-10-01", "2026-11-19", "2026-11-25"):
        again = get(client, f"/servicing/policies/POL-2006/premium-adjustment?effective_on={on}&cancellation=true")
        assert (again["kind"], again["interested_parties_to_notify"]) == ("not_worked_out", ["Saltcombe Building Society", second])
    # it reads them from the cancellation transaction, so a later change of the endorsements does not change the list
    unpaid_policy["endorsements"].remove(added)
    unpaid_policy["endorsements"][-1]["effective"] = "2026-11-10"
    assert get(client, "/servicing/policies/POL-2006/premium-adjustment?effective_on=2026-10-01&cancellation=true")[
        "interested_parties_to_notify"] == ["Saltcombe Building Society", second]


def test_a_policy_built_as_cancelled_names_its_party_on_the_cancellation_transaction(store):
    """The cancellation transaction the build writes lists the parties as cancel_policy writes them: those on the schedule
    on the last day of cover, then those on the day the cancellation was written, which for the build is the day it takes
    effect. The company as built names none on POL-2013, so its transaction carries no such key."""
    import copy
    from datetime import date
    from insurer.seed_policy import build_policy_transactions
    built = next(t for t in store.data["policy_transactions"].values() if t["policy_id"] == "POL-2013" and t["type"] == "cancellation")
    assert "interested_parties_to_notify" not in built
    policies = copy.deepcopy(store.data["policies"])
    policies["POL-2013"]["schedule"]["interested_parties"] = ["Otterbank Home Loans Ltd"]
    # an endorsement dated on the cancellation date was on the schedule on the day the cancellation was written, so the
    # party it names is listed after the party of the last day of cover, though the cancellation then overtook it
    policies["POL-2013"]["endorsements"].append({"endorsement_id": "END-K", "title": "Lender", "text": "", "effective": "2026-10-17",
                                                 "changes": {"interested_parties": ["Second Charge Finance Ltd"]}})
    again = build_policy_transactions(date.fromisoformat(TODAY), policies)
    with_party = next(t for t in again.values() if t["policy_id"] == "POL-2013" and t["type"] == "cancellation")
    assert with_party["interested_parties_to_notify"] == ["Otterbank Home Loans Ltd", "Second Charge Finance Ltd"]
    assert {k: v for k, v in with_party.items() if k != "interested_parties_to_notify"} == built
    assert [t for t in again.values() if "interested_parties_to_notify" in t] == [with_party]
    policies["POL-2013"]["endorsements"][-1]["effective"] = "2026-10-16"       # in effect on the last day of cover
    day_before = build_policy_transactions(date.fromisoformat(TODAY), policies)
    assert next(t for t in day_before.values() if t["policy_id"] == "POL-2013" and t["type"] == "cancellation")[
        "interested_parties_to_notify"] == ["Second Charge Finance Ltd"]


def test_servicing_writes_each_change_from_the_figure_the_earlier_changes_left(client, store):
    """Two endorsements that change one field are each written from the figure before them, whatever order they were added
    in. A buildings change after an endorsement that names the alternative accommodation limit moves the limit from the
    named figure, and one that leaves the limit where it was adds no row for it."""
    policy = store.data["policies"]["POL-2822"]          # contents 50,000.00 from END-2822-1, buildings 220,000.00
    policy["endorsements"] += [
        {"endorsement_id": "END-L", "title": "Contents", "text": "", "effective": "2026-11-20", "changes": {"contents_sum_insured": 70000.0}},
        {"endorsement_id": "END-M", "title": "Contents", "text": "", "effective": "2026-11-10", "changes": {"contents_sum_insured": 60000.0}},
        {"endorsement_id": "END-A", "title": "Accommodation", "text": "", "effective": "2026-11-01",
         "changes": {"alternative_accommodation_limit": 40000.0}},
        {"endorsement_id": "END-B", "title": "Buildings", "text": "", "effective": "2026-11-10", "changes": {"buildings_sum_insured": 300000.0}},
        {"endorsement_id": "END-N", "title": "Buildings", "text": "", "effective": "2026-11-15", "changes": {"buildings_sum_insured": 300000.0}}]
    stands = get(client, f"/servicing/policies/POL-2822/as-it-stands?on={TODAY}")
    rows = {(r["endorsement_id"], r["field"]): r for r in stands["changed_by_endorsement"]}
    assert rows[("END-M", "contents_sum_insured")]["sentence"] == (
        "END-M, effective 10 Nov 2026, changed the contents sum insured from USD 50,000.00 to USD 60,000.00.")
    assert rows[("END-L", "contents_sum_insured")]["sentence"] == (
        "END-L, effective 20 Nov 2026, changed the contents sum insured from USD 60,000.00 to USD 70,000.00.")
    assert (rows[("END-L", "contents_sum_insured")]["from"], rows[("END-L", "contents_sum_insured")]["to"]) == (60000.0, 70000.0)
    assert rows[("END-B", "alternative_accommodation_limit")]["sentence"] == (
        "With it, the alternative accommodation limit, 10 percent of the buildings sum insured by clause 3.3, went from "
        "USD 40,000.00 to USD 30,000.00.")
    assert rows[("END-N", "buildings_sum_insured")]["sentence"].endswith("from USD 300,000.00 to USD 300,000.00.")
    assert ("END-N", "alternative_accommodation_limit") not in rows
    assert stands["schedule_on_the_date"]["alternative_accommodation_limit"] == 30000.0


def test_an_account_names_its_broker_only_when_the_broker_collects_it():
    """An agency bill account names one of the brokers, and a direct bill account names none: the build stops otherwise."""
    from insurer.seed_billing import _account
    from insurer.seed_policy import build_policies
    today = date.fromisoformat(TODAY)
    policies = build_policies(today)
    a, *_ = _account(today, policies, 9199, "POL-2018", "quarterly", 111, 1, billing_method="agency_bill", broker_id="BRK-7501")
    assert (a["broker_id"], a["broker"]) == ("BRK-7501", "Pennywhistle & Crane Insurance Brokers")
    with pytest.raises(ValueError, match="Account BA-9199 for POL-2018 is billed through BRK-7502, but the register gives BRK-7501 "
                                         "as the broker who placed it"):
        _account(today, policies, 9199, "POL-2018", "quarterly", 111, 1, billing_method="agency_bill", broker_id="BRK-7502")
    for broker_id in ("BRK-9999", "PRD-7101"):
        with pytest.raises(ValueError, match=f"Account BA-9199 for POL-2018 is billed through {broker_id}, which is not one of the brokers"):
            _account(today, policies, 9199, "POL-2018", "quarterly", 111, 1, billing_method="agency_bill", broker_id=broker_id)
    with pytest.raises(ValueError, match="Account BA-9199 for POL-2018 is direct_bill with broker BRK-7501"):
        _account(today, policies, 9199, "POL-2018", "quarterly", 111, 1, broker_id="BRK-7501")
    with pytest.raises(ValueError, match="Account BA-9199 for POL-2018 is agency_bill with no broker"):
        _account(today, policies, 9199, "POL-2018", "quarterly", 111, 1, billing_method="agency_bill")


def test_the_clause_3_3_share_is_read_from_one_place(monkeypatch):
    """ACCOMMODATION_SHARE is held once. A company built with another share gives it in the limit of a schedule, of a policy
    issued from a quote, in CRQ-7411, the servicing sentence and the settlement note. The text of clause 3.3 is changed by hand."""
    import insurer.seed_policy as seed_policy
    from conftest import create_app, make_env
    from fastapi.testclient import TestClient
    monkeypatch.setattr(seed_policy, "ACCOMMODATION_SHARE", 0.15)
    app = create_app(make_env())
    client, store = TestClient(app), app.state.ctx.store
    assert get(client, "/policy/policies/POL-2822")["schedule_as_it_stands"]["alternative_accommodation_limit"] == 33000.0
    from insurer.seed_quotes import policy_from
    quote = next(q for q in store.data["qt_quotes"].values() if q["product"] == "home")
    issued = policy_from({**quote, "bound": {"start_date": "2026-12-01"}}, "POL-2901")
    assert issued["schedule"]["alternative_accommodation_limit"] == round(quote["risk"]["buildings_sum_insured"] * 0.15, 2) > 0
    crq = get(client, "/servicing/certificate-requests/CRQ-7411")
    limit = next(r for r in crq["checked_against_the_policy"]["rows"] if r["item_id"] == "CRQ-7411-B")
    assert "accommodation limit of 42,750.00" in crq["text"] and (limit["asked"], limit["result"]) == (42750.0, "matches_the_policy")
    store.data["policies"]["POL-2822"]["endorsements"].append(
        {"endorsement_id": "END-B", "title": "Buildings", "text": "", "effective": "2026-11-01", "changes": {"buildings_sum_insured": 300000.0}})
    rows = {(r["endorsement_id"], r["field"]): r for r in get(client, f"/servicing/policies/POL-2822/as-it-stands?on={TODAY}")["changed_by_endorsement"]}
    assert rows[("END-B", "alternative_accommodation_limit")]["sentence"] == (
        "With it, the alternative accommodation limit, 15 percent of the buildings sum insured by clause 3.3, went from "
        "USD 33,000.00 to USD 45,000.00.")
    claim = store.data["claims"]["CLM-4011"]                 # POL-2015, buildings 330,000.00: limit 49,500.00
    # no claim of the company holds a line for alternative accommodation, so the test adds one
    next(iter(claim["documents"].values())).setdefault("lines", []).append(
        {"line_id": "LX", "description": "Hotel while the kitchen is repaired", "category": "alternative_accommodation", "amount": 60000.0})
    line = next(r for r in post(client, "/claims/claims/CLM-4011/settlement/calculate", {"excluded_lines": []})["lines"] if r["line_id"] == "LX")
    assert (line["allowed"], line["note"]) == (49500.0, "Limited to USD 49,500.00, 15 percent of the buildings sum insured, by clause 3.3.")
