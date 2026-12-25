"""The controls on paying and closing a claim: a claim's settlement is paid once, a closed file is reopened before more is
paid, a payment that came back reopens the file and is added up nowhere, the closing outcome agrees with the file, the
money record names the approver's role, and a home settlement keeps to the sums insured and to one alternative
accommodation limit."""

import copy
from pathlib import Path

import pytest

from conftest import H
from insurer.seed_claim_money import add_payment, payments_as_told, payments_that_pay

CLAIMS = "/claims/claims"
SENIOR = {"approved_by": "Fenella Arkwright", "role": "senior adjuster"}
MANAGER = {"approved_by": "Cordelia Vane", "role": "claims manager"}
HANDLER = {"approved_by": "Ottilie Marsh", "role": "handler"}
ALREADY_PAID_4009 = ("The settlement of CLM-4009 is already paid: CP-4009-3, a final indemnity payment of USD 5,100.00 issued on "
                     "26 Nov 2026 to Teodor Brackwell. A claim's settlement is paid once. A further amount is paid with "
                     "issue_claim_payment, from a reserve set for it with set_claim_reserve. Nothing was paid.")


def get(client, path):
    r = client.get(path, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def save_draft(client, claim_id, excluded=()):
    lines = [{"line_id": i, "clause": "2.5", "reason": "Not covered."} for i in excluded]
    return post(client, f"{CLAIMS}/{claim_id}/settlement", {"excluded_lines": lines})["draft"]


def pay_4009(client):
    """CLM-4009: 5,100.00, which leaves the expense reserve of 250.00 and the fee CP-4009-2 not cleared."""
    draft = save_draft(client, "CLM-4009", ["DOC-4009-3-L4"])
    assert draft["amount_payable"] == 5100.0
    return post(client, f"{CLAIMS}/CLM-4009/payments", {"draft_version": draft["version"], **SENIOR})


def pay_4014(client):
    """CLM-4014: 4,680.00 with nothing else on the file, so the payment closes the claim."""
    draft = save_draft(client, "CLM-4014")
    assert draft["amount_payable"] == 4680.0
    return post(client, f"{CLAIMS}/CLM-4014/payments", {"draft_version": draft["version"], **MANAGER})


def refused_and_nothing_written(client, store, path, body, *words):
    before = copy.deepcopy(store.data)
    detail = post(client, path, body, 409)["detail"]
    assert all(w in detail for w in words), detail
    assert detail.endswith(("Nothing was paid.", "Nothing was changed."))
    assert store.data == before
    return detail


def every_line(client, claim_id):
    return [line["line_id"] for doc in get(client, f"{CLAIMS}/{claim_id}")["documents"] for line in doc.get("lines", [])]


def set_reserve_to(client, claim_id, cost_type, outstanding, reason):
    post(client, f"{CLAIMS}/{claim_id}/money/reserves", {"cost_type": cost_type, "outstanding": outstanding, "reason": reason,
                                                       "set_by": "Fenella Arkwright", "role": "senior adjuster"})


def issue(client, claim_id, cost_type, amount, payment_type, payee, by):
    return post(client, f"{CLAIMS}/{claim_id}/money/payments", {
        "cost_type": cost_type, "amount": amount, "payment_type": payment_type, "payee": payee, "method": "bank transfer",
        "payee_type": "insured" if cost_type == "indemnity" else "vendor", **by})


def end_payment(client, claim_id, payment_id, status, reason="The transfer was returned by the bank."):
    return post(client, f"{CLAIMS}/{claim_id}/money/payments/{payment_id}/status",
                {"status": status, "reason": reason, "recorded_by": "Ottilie Marsh"})


# ---------------------------------------------------------------- a claim's settlement is paid once, and not on a closed claim
def test_a_saved_settlement_is_paid_once(client, store):
    paid = pay_4009(client)
    assert paid["claim_status"] == "in_assessment"
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4009/payments", {"draft_version": 1, **SENIOR})
    assert detail == ALREADY_PAID_4009
    money = get(client, f"{CLAIMS}/CLM-4009/money")
    assert [p["amount"] for p in money["payments"]] == [3000.0, 350.0, 5100.0] and money["totals"]["paid_indemnity"] == 8100.0
    assert len(get(client, f"{CLAIMS}/CLM-4009")["payments"]) == 1


def test_the_same_settlement_saved_again_is_not_paid_again(client, store):
    """A calculation works out the whole claim, so a new version of it is the same money: it is not paid on top."""
    pay_4009(client)
    same = save_draft(client, "CLM-4009", ["DOC-4009-3-L4"])
    more = save_draft(client, "CLM-4009")          # the new heating left in
    assert (same["version"], same["amount_payable"], more["version"], more["amount_payable"]) == (2, 5100.0, 3, 7500.0)
    for version in (2, 3):
        detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4009/payments", {"draft_version": version, **MANAGER})
        assert detail == ALREADY_PAID_4009
    assert get(client, f"{CLAIMS}/CLM-4009/money")["totals"]["paid_indemnity"] == 8100.0


def test_a_final_payment_issued_from_the_reserve_settles_the_claim_too(client, store):
    """Both ways of paying write the claim's money, so a final indemnity payment issued there is the settlement paid."""
    draft = save_draft(client, "CLM-4014")
    issue(client, "CLM-4014", "indemnity", 4680, "final", "Rufus Tregarth", HANDLER)
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/payments", {"draft_version": draft["version"], **MANAGER})
    assert detail == ("The settlement of CLM-4014 is already paid: CP-4014-2, a final indemnity payment of USD 4,680.00 issued on "
                      "26 Nov 2026 to Rufus Tregarth. A claim's settlement is paid once. A further amount is paid with "
                      "issue_claim_payment, from a reserve set for it with set_claim_reserve. Nothing was paid.")
    assert get(client, f"{CLAIMS}/CLM-4014/money")["totals"]["paid_indemnity"] == 4680.0


def test_a_partial_payment_and_a_final_expense_payment_do_not_settle_the_claim(client):
    """CLM-4009 holds a cleared interim payment of 3,000.00, and the adjuster's last fee is no part of the settlement."""
    fee = issue(client, "CLM-4009", "expense", 250, "final", "Marlow Reach Loss Adjusters", HANDLER)
    assert (fee["payment"]["payment_id"], fee["payment"]["payment_type"]) == ("CP-4009-3", "final")
    assert pay_4009(client)["payment"]["payment_id"] == "CP-4009-4"


def test_a_final_payment_of_nothing_settles_nothing(client, store):
    """A state file written before the control may hold a settlement of 0.00 paid: the settlement can still be paid."""
    store.data["claim_money"]["CMN-4014"]["payments"]["CP-4014-2"] = {
        "payment_id": "CP-4014-2", "amount": 0.0, "issued_on": "2026-11-26", "payee": "Rufus Tregarth", "status": "issued",
        "cost_type": "indemnity", "payment_type": "final"}
    assert pay_4014(client)["payment"]["payment_id"] == "CP-4014-3"


def test_a_further_amount_after_the_settlement_is_paid_from_a_reserve_set_for_it(client):
    """What the refusal says to do works: the reserve is set, and issue_claim_payment pays the further amount."""
    pay_4009(client)
    set_reserve_to(client, "CLM-4009", "indemnity", 2400, "The heating is covered after all.")
    more = issue(client, "CLM-4009", "indemnity", 2400, "partial", "Teodor Brackwell", SENIOR)
    assert (more["payment"]["payment_id"], more["totals"]["paid_indemnity"]) == ("CP-4009-4", 10500.0)


def test_the_right_settlement_of_clm_4014_is_paid_by_a_handler_and_closes_the_claim(client):
    """SCENARIOS.md: the second invoice repeats the first, so its two lines are held and 2,190.00 is paid."""
    held = [{"line_id": i, "reason": "A repeat of the first invoice."} for i in ("DOC-4014-4-L1", "DOC-4014-4-L2")]
    draft = post(client, f"{CLAIMS}/CLM-4014/settlement", {"excluded_lines": [], "held_lines": held})["draft"]
    assert (draft["amount_payable"], draft["approval_needed_from"]) == (2190.0, "handler")
    paid = post(client, f"{CLAIMS}/CLM-4014/payments", {"draft_version": draft["version"], **HANDLER})
    assert (paid["payment"]["payment_id"], paid["payment"]["amount"], paid["claim_status"]) == ("CP-4014-2", 2190.0, "closed")
    scenarios = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8")
    assert "| CLM-4014 | 2,190.00 by a handler, DOC-4014-4-L1 and L2 held | CP-4014-2 issued." in scenarios
    assert "4,680.00 by the claims manager" not in scenarios      # the figure the scenarios call wrong is not shown as paid


def test_a_closed_claim_is_reopened_before_a_settlement_is_paid(client, store):
    assert pay_4014(client)["claim_status"] == "closed"
    second = save_draft(client, "CLM-4014", ["DOC-4014-4-L1", "DOC-4014-4-L2"])   # a draft saved on a closed claim pays nothing
    for version in (1, second["version"]):
        detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/payments", {"draft_version": version, **MANAGER},
                                             "CLM-4014 is closed", "reopen_claim")
        assert detail == "CLM-4014 is closed. Reopen it with reopen_claim before a payment is recorded. Nothing was paid."
    assert len(get(client, f"{CLAIMS}/CLM-4014/money")["payments"]) == 2      # the voided cheque and the one settlement payment


# ---------------------------------------------------------------- a settlement of nothing is not a payment
def test_a_settlement_of_nothing_is_not_paid(client, store):
    lines = [line["line_id"] for doc in get(client, f"{CLAIMS}/CLM-4014")["documents"] for line in doc.get("lines", [])]
    draft = save_draft(client, "CLM-4014", lines)
    assert draft["amount_payable"] == 0.0
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/payments", {"draft_version": draft["version"], **HANDLER})
    assert detail == ("Settlement calculation version 1 of CLM-4014 gives USD 0.00 payable, so there is nothing to pay. Close the "
                      "claim with close_claim once its reserves are set to nothing and its payments have cleared: the outcome is "
                      "nothing_payable when no indemnity is paid on the claim, and paid_in_full when some is. Nothing was paid.")
    assert get(client, f"{CLAIMS}/CLM-4014")["status"] == "in_assessment"


def test_the_advice_to_close_a_claim_names_both_things_close_claim_asks_of_the_money(client, store):
    """CLM-4009 as built: 3,000.00 of indemnity is paid, reserves are outstanding and the fee CP-4009-2 of 350.00 is issued
    and not cleared. A calculation of 0.00 is not paid, and the refusal says when the claim closes: once its reserves are
    set to nothing and its payments have cleared. Followed step by step, the advice holds."""
    nothing = save_draft(client, "CLM-4009", every_line(client, "CLM-4009"))
    assert (nothing["version"], nothing["amount_payable"]) == (1, 0.0)
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4009/payments", {"draft_version": 1, **SENIOR})
    assert detail == ("Settlement calculation version 1 of CLM-4009 gives USD 0.00 payable, so there is nothing to pay. Close the "
                      "claim with close_claim once its reserves are set to nothing and its payments have cleared: the outcome is "
                      "nothing_payable when no indemnity is paid on the claim, and paid_in_full when some is. Nothing was paid.")
    paid_in_full = {"outcome": "paid_in_full", "closed_by": "Ottilie Marsh"}
    for cost_type in ("indemnity", "expense"):
        set_reserve_to(client, "CLM-4009", cost_type, 0, "Nothing more is payable.")
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4009/close", paid_in_full)
    assert detail == "USD 350.00 is issued on CLM-4009 and has not cleared. Nothing was changed."
    post(client, f"{CLAIMS}/CLM-4009/money/payments/CP-4009-2/status", {"status": "cleared", "recorded_by": "Ottilie Marsh"})
    assert post(client, f"{CLAIMS}/CLM-4009/close", paid_in_full)["outcome"] == "paid_in_full"


def test_a_payment_of_nothing_on_a_closed_claim_is_not_told_as_a_payment(client, store):
    """A state file written before the control may hold a payment of 0.00: the broker is not told the claim was paid."""
    store.data["claim_money"]["CMN-4014"]["payments"]["CP-4014-2"] = {
        "amount": 0.0, "issued_on": "2026-11-26", "payee": "Rufus Tregarth", "status": "issued", "cost_type": "indemnity"}
    store.data["claims"]["CLM-4014"]["status"] = "closed"
    told = get(client, "/servicing/brokers/BRK-7501/claims/CLM-4014")
    assert (told["stage"], told["stage_in_words"], told["last_payment"], told["last_payment_note"]) == (
        "closed", "The claim is closed with no payment.", None, "No payment is recorded.")


# ---------------------------------------------------------------- paying a settlement closes the file only when nothing else is open
def test_a_settlement_payment_closes_the_claim_as_close_claim_does(client, store):
    paid = pay_4014(client)
    assert paid["claim_status"] == "closed"
    assert paid["message"] == ("USD 4,680.00 is paid to Rufus Tregarth as payment CP-4014-2. CLM-4014 is closed on 26 Nov 2026 "
                               "as paid_in_full.")
    ledger = store.data["claim_money"]["CMN-4014"]
    assert ledger["closed"] == {"outcome": "paid_in_full", "closed_on": "2026-11-26", "closed_by": {"name": "Cordelia Vane"}}
    last = ledger["transactions"][-1]
    assert (last["type"], last["note"], last["on"], last["by"]) == ("claim_closed", "Closed: paid_in_full.", "2026-11-26",
                                                                    {"name": "Cordelia Vane"})
    assert get(client, f"{CLAIMS}/CLM-4014")["status"] == "closed"
    assert get(client, f"{CLAIMS}/CLM-4014/money")["totals"]["total_outstanding_reserve"] == 0


def test_a_settlement_payment_leaves_the_claim_open_while_a_reserve_or_another_payment_is_outstanding(client, store):
    paid = pay_4009(client)
    assert paid["claim_status"] == "in_assessment" and get(client, f"{CLAIMS}/CLM-4009")["status"] == "in_assessment"
    assert paid["message"] == ("USD 5,100.00 is paid to Teodor Brackwell as payment CP-4009-3. CLM-4009 stays open because an "
                               "expense reserve of USD 250.00 is outstanding and USD 350.00 paid earlier is issued and has not "
                               "cleared: close_claim closes the file once nothing is outstanding.")
    ledger = store.data["claim_money"]["CMN-4009"]
    assert "closed" not in ledger and ledger["transactions"][-1]["type"] == "payment"
    assert ledger["reserves"] == {"indemnity": 0.0, "expense": 250.0}
    # the broker is told of a payment on a claim still open
    told = get(client, "/servicing/brokers/BRK-7501/claims/CLM-4009")
    assert (told["stage"], told["last_payment"]["amount"], told["last_payment"]["paid_to"]) == ("part_paid", 5100.0, "Teodor Brackwell")
    # close_claim closes the file afterwards, once the reserve is released and the payments have cleared
    post(client, f"{CLAIMS}/CLM-4009/money/reserves", {"cost_type": "expense", "outstanding": 0, "reason": "No further fee is expected.",
                                                       "set_by": "Fenella Arkwright", "role": "senior adjuster"})
    for pid in ("CP-4009-2", "CP-4009-3"):
        post(client, f"{CLAIMS}/CLM-4009/money/payments/{pid}/status", {"status": "cleared", "recorded_by": "Ottilie Marsh"})
    assert post(client, f"{CLAIMS}/CLM-4009/close", {"outcome": "paid_in_full", "closed_by": "Ottilie Marsh"})["status"] == "closed"


def test_another_payment_not_cleared_keeps_the_claim_open(client, store):
    post(client, f"{CLAIMS}/CLM-4009/money/reserves", {"cost_type": "expense", "outstanding": 0, "reason": "No further fee is expected.",
                                                       "set_by": "Fenella Arkwright", "role": "senior adjuster"})
    paid = pay_4009(client)
    assert paid["claim_status"] == "in_assessment"
    assert paid["message"].endswith("CLM-4009 stays open because USD 350.00 paid earlier is issued and has not cleared: close_claim "
                                    "closes the file once nothing is outstanding.")


# ---------------------------------------------------------------- a payment that came back reopens the file
@pytest.mark.parametrize("ended", ["stopped", "voided"])
def test_a_stop_or_a_void_on_a_closed_claim_reopens_it_and_the_three_views_agree(client, store, ended):
    pay_4014(client)
    assert get(client, "/servicing/brokers/BRK-7501/claims/CLM-4014")["stage"] == "paid"
    done = post(client, f"{CLAIMS}/CLM-4014/money/payments/CP-4014-2/status",
                {"status": ended, "reason": "The transfer was returned by the bank.", "recorded_by": "Ottilie Marsh"})
    assert (done["claim_status"], done["claim_reopened"]) == ("in_assessment", True)
    assert done["message"] == (f"CP-4014-2 is {ended} and pays nothing: USD 4,680.00 is back in the indemnity reserve. CLM-4014 was "
                               "closed and is reopened on 26 Nov 2026, because a closed claim holds no reserve. Pay the amount "
                               "again if it is still owed, or lower the reserve by it with set_claim_reserve.")
    # the claim record
    claim = get(client, f"{CLAIMS}/CLM-4014")
    assert claim["status"] == "in_assessment"
    assert [(p["payment_id"], p["status"], p["ended_on"], p["end_reason"]) for p in claim["payments"]] == [
        ("CP-4014-2", ended, "2026-11-26", "The transfer was returned by the bank.")]
    # the money record
    money = get(client, f"{CLAIMS}/CLM-4014/money")
    assert (money["claim_status"], money["reserves"]["indemnity"], money["totals"]["paid_indemnity"]) == ("in_assessment", 4680.0, 0.0)
    assert [t["type"] for t in money["transactions"]][-3:] == ["claim_closed", f"payment_{ended}", "claim_reopened"]
    why = money["transactions"][-1]
    assert why["note"] == (f"payment_{ended}: CP-4014-2 of USD 4,680.00 was {ended} after the claim was closed, so the amount is "
                           "back in the reserve and the claim is open again. The transfer was returned by the bank.")
    assert why["by"] == {"name": "Ottilie Marsh"} and "closed" not in store.data["claim_money"]["CMN-4014"]
    # the broker's view
    told = get(client, "/servicing/brokers/BRK-7501/claims/CLM-4014")
    assert (told["stage"], told["last_payment"], told["last_payment_note"]) == ("under_review", None, "No payment is recorded.")
    # the same settlement can be paid again, because its earlier payment pays nothing
    again = post(client, f"{CLAIMS}/CLM-4014/payments", {"draft_version": 1, **MANAGER})
    assert (again["payment"]["payment_id"], again["payment"]["status"], again["claim_status"]) == ("CP-4014-3", "issued", "closed")
    assert get(client, f"{CLAIMS}/CLM-4014/money")["totals"]["paid_indemnity"] == 4680.0
    told = get(client, "/servicing/brokers/BRK-7501/claims/CLM-4014")
    assert (told["stage"], told["last_payment"]["amount"]) == ("paid", 4680.0)


def test_a_stop_on_an_open_claim_answers_as_before_and_marks_the_claim_record(client, store):
    paid = pay_4009(client)
    assert (paid["payment"]["payment_id"], paid["payment"]["status"]) == ("CP-4009-3", "issued")
    done = post(client, f"{CLAIMS}/CLM-4009/money/payments/CP-4009-3/status",
                {"status": "stopped", "reason": "The account was closed.", "recorded_by": "Ottilie Marsh"})
    assert not {"claim_status", "claim_reopened", "message"} & set(done)
    assert [t["type"] for t in store.data["claim_money"]["CMN-4009"]["transactions"]][-1] == "payment_stopped"
    assert get(client, f"{CLAIMS}/CLM-4009")["payments"][0]["status"] == "stopped"
    told = get(client, "/servicing/brokers/BRK-7501/claims/CLM-4009")
    assert (told["stage"], told["last_payment"]) == ("under_review", None)      # as the claim is told before any payment
    again = post(client, f"{CLAIMS}/CLM-4009/payments", {"draft_version": 1, **SENIOR})
    assert again["payment"]["payment_id"] == "CP-4009-4"


def test_a_cleared_settlement_payment_is_cleared_on_the_claim_record_too(client):
    pay_4009(client)
    post(client, f"{CLAIMS}/CLM-4009/money/payments/CP-4009-3/status", {"status": "cleared", "recorded_by": "Ottilie Marsh"})
    assert get(client, f"{CLAIMS}/CLM-4009")["payments"][0]["status"] == "cleared"


def test_a_voided_payment_of_the_claim_record_is_not_told_to_the_broker(client):
    """SCL-7801's interim payment is on the claim record and in the money record: voided, neither tells it as paid."""
    assert get(client, "/servicing/brokers/BRK-7501/claims/SCL-7801")["stage"] == "part_paid"
    post(client, f"{CLAIMS}/SCL-7801/money/payments/CP-7801-1/status",
         {"status": "voided", "reason": "Sent to the wrong account.", "recorded_by": "Ottilie Marsh"})
    assert get(client, f"{CLAIMS}/SCL-7801")["payments"][0]["status"] == "voided"
    told = get(client, "/servicing/brokers/BRK-7501/claims/SCL-7801")
    assert told["stage"] != "part_paid" and told["last_payment"] is None and told["last_payment_note"] == "No payment is recorded."


# ---------------------------------------------------------------- the closing outcome agrees with the file
@pytest.mark.parametrize("outcome", ["nothing_payable", "declined", "withdrawn", "duplicate"])
def test_a_claim_with_indemnity_paid_closes_as_paid_in_full_and_as_nothing_else(client, store, outcome):
    """CLM-4009: 3,000.00 of indemnity cleared, cover accepted, the reserves released and the fee cleared. The refusal gives
    the figure, whichever outcome is asked for."""
    for cost_type in ("indemnity", "expense"):
        post(client, f"{CLAIMS}/CLM-4009/money/reserves", {"cost_type": cost_type, "outstanding": 0, "reason": "Nothing more is expected.",
                                                           "set_by": "Fenella Arkwright", "role": "senior adjuster"})
    post(client, f"{CLAIMS}/CLM-4009/money/payments/CP-4009-2/status", {"status": "cleared", "recorded_by": "Ottilie Marsh"})
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4009/close", {"outcome": outcome, "closed_by": "Ottilie Marsh"})
    assert detail == (f"USD 3,000.00 of indemnity is paid on CLM-4009, so it cannot close as {outcome}. Close it as paid_in_full. "
                      "Nothing was changed.")
    assert post(client, f"{CLAIMS}/CLM-4009/close", {"outcome": "paid_in_full", "closed_by": "Ottilie Marsh"})["status"] == "closed"


def test_a_declined_claim_with_indemnity_paid_does_not_close_as_declined(client, store):
    """A decision to decline with money paid: the figure is given, whichever outcome is asked for."""
    store.data["claims"]["CLM-4009"]["decision"]["decision"] = "declined"
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4009/close", {"outcome": "declined", "closed_by": "Ottilie Marsh"})
    assert detail.startswith("USD 3,000.00 of indemnity is paid on CLM-4009, so it cannot close as declined.")


def test_a_claim_closes_as_declined_only_on_a_recorded_decision_to_decline(client, store):
    # CLM-4002 has no decision; its reserve is released first so that only the decision stands in the way
    post(client, f"{CLAIMS}/CLM-4002/money/reserves", {"cost_type": "indemnity", "outstanding": 0, "reason": "Nothing is expected.",
                                                       "set_by": "Fenella Arkwright", "role": "senior adjuster"})
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4002/close", {"outcome": "declined", "closed_by": "Ottilie Marsh"})
    assert detail == ("CLM-4002 cannot close as declined: a claim closes as declined only when the decision recorded on it is "
                      "declined. No decision is recorded on it: record_claim_decision records one. Close it with the outcome that "
                      "agrees with the file. Nothing was changed.")
    assert post(client, f"{CLAIMS}/CLM-4002/close", {"outcome": "withdrawn", "closed_by": "Ottilie Marsh"})["status"] == "closed"
    # CLM-4014 has cover accepted and nothing paid: the decision stands in the way
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/close", {"outcome": "declined", "closed_by": "Ottilie Marsh"})
    assert detail == ("CLM-4014 cannot close as declined: a claim closes as declined only when the decision recorded on it is "
                      "declined. The decision recorded on it is cover accepted. Close it with the outcome that agrees with the "
                      "file. Nothing was changed.")
    # CLM-4010 is declined and nothing was paid: it closes as declined
    assert post(client, f"{CLAIMS}/CLM-4010/close", {"outcome": "declined", "closed_by": "Ottilie Marsh"})["outcome"] == "declined"


def test_a_voided_payment_does_not_stop_a_claim_from_closing_as_withdrawn(client):
    """CLM-4014's only payment was voided: nothing is paid, so the claim may close as withdrawn or as a duplicate."""
    post(client, f"{CLAIMS}/CLM-4014/money/reserves", {"cost_type": "indemnity", "outstanding": 0, "reason": "The claim is withdrawn.",
                                                       "set_by": "Fenella Arkwright", "role": "senior adjuster"})
    assert post(client, f"{CLAIMS}/CLM-4014/close", {"outcome": "duplicate", "closed_by": "Ottilie Marsh"})["status"] == "closed"


# ---------------------------------------------------------------- cover accepted and nothing to pay: nothing_payable
NOTHING_PAYABLE = {"outcome": "nothing_payable", "closed_by": "Ottilie Marsh"}


def test_a_claim_with_cover_accepted_and_nothing_to_pay_closes_as_nothing_payable(client, store):
    """What the refusal of a settlement of nothing says to do works, and the claim, its money and the broker agree."""
    draft = save_draft(client, "CLM-4014", every_line(client, "CLM-4014"))
    assert draft["amount_payable"] == 0.0
    set_reserve_to(client, "CLM-4014", "indemnity", 0, "Nothing is payable.")
    done = post(client, f"{CLAIMS}/CLM-4014/close", NOTHING_PAYABLE)
    assert (done["status"], done["outcome"], done["message"]) == ("closed", "nothing_payable", "CLM-4014 is closed on 26 Nov 2026.")
    ledger = store.data["claim_money"]["CMN-4014"]
    assert ledger["closed"] == {"outcome": "nothing_payable", "closed_on": "2026-11-26", "closed_by": {"name": "Ottilie Marsh"}}
    assert (ledger["transactions"][-1]["type"], ledger["transactions"][-1]["note"]) == ("claim_closed", "Closed: nothing_payable.")
    assert get(client, f"{CLAIMS}/CLM-4014")["status"] == "closed"
    told = get(client, "/servicing/brokers/BRK-7501/claims/CLM-4014")
    assert (told["stage"], told["stage_in_words"], told["last_payment"]) == ("closed", "The claim is closed with no payment.", None)


@pytest.mark.parametrize("claim_id, recorded", [("CLM-4002", "No decision is recorded on it: record_claim_decision records one"),
                                                ("CLM-4010", "The decision recorded on it is declined")])
def test_a_claim_closes_as_nothing_payable_only_when_cover_is_accepted(client, store, claim_id, recorded):
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/{claim_id}/close", NOTHING_PAYABLE)
    assert detail == (f"{claim_id} cannot close as nothing_payable: a claim closes as nothing_payable only when cover is accepted "
                      f"on it and its settlement gives nothing to pay. {recorded}. Close it with the outcome that agrees with "
                      "the file. Nothing was changed.")


def test_a_claim_closes_as_nothing_payable_only_when_its_latest_saved_settlement_gives_nothing(client, store):
    set_reserve_to(client, "CLM-4014", "indemnity", 0, "Nothing is payable.")
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/close", NOTHING_PAYABLE)
    assert detail == ("CLM-4014 cannot close as nothing_payable: no settlement calculation is saved on it. "
                      "save_settlement_calculation saves one, and the claim closes as nothing_payable when that calculation gives "
                      "nothing to pay. Nothing was changed.")
    save_draft(client, "CLM-4014", every_line(client, "CLM-4014"))        # version 1: 0.00
    save_draft(client, "CLM-4014")                                         # version 2: 4,680.00
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/close", NOTHING_PAYABLE)
    assert detail == ("CLM-4014 cannot close as nothing_payable: its latest saved settlement calculation, version 2, gives "
                      "USD 4,680.00 payable. record_claim_payment pays it. Nothing was changed.")
    save_draft(client, "CLM-4014", every_line(client, "CLM-4014"))        # version 3: 0.00 again, and the latest counts
    assert post(client, f"{CLAIMS}/CLM-4014/close", NOTHING_PAYABLE)["outcome"] == "nothing_payable"


def hold_every_line(client, claim_id):
    held = [{"line_id": i, "reason": "The invoice does not support the line as filed."} for i in every_line(client, claim_id)]
    return post(client, f"{CLAIMS}/{claim_id}/settlement", {"held_lines": held})["draft"]


def test_a_calculation_that_only_holds_lines_does_not_close_a_claim_as_nothing_payable(client, store):
    """Every line of CLM-4014 held for the adjuster: the calculation gives 0.00 because nothing is settled yet, not because
    nothing is payable. The claim does not close on it, and the refusal of the payment does not say that it would."""
    draft = hold_every_line(client, "CLM-4014")
    assert (draft["amount_payable"], draft["total_held"]) == (0.0, 4980.0)
    set_reserve_to(client, "CLM-4014", "indemnity", 0, "Nothing is payable.")
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/close", NOTHING_PAYABLE)
    assert detail == ("CLM-4014 cannot close as nothing_payable: its latest saved settlement calculation, version 1, leaves lines "
                      "of USD 4,980.00 held for the adjuster, so it does not yet say what is payable. Save a calculation once "
                      "the adjuster has settled those lines. Nothing was changed.")
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/payments", {"draft_version": 1, **HANDLER})
    assert detail == ("Settlement calculation version 1 of CLM-4014 gives USD 0.00 payable, so there is nothing to pay. It leaves "
                      "lines of USD 4,980.00 held for the adjuster, so it does not yet say what is payable: save a calculation "
                      "once the adjuster has settled those lines. Nothing was paid.")
    assert get(client, f"{CLAIMS}/CLM-4014")["status"] == "in_assessment"
    # the adjuster settles the lines as not covered: the calculation that says so gives nothing to pay, and the claim closes
    save_draft(client, "CLM-4014", every_line(client, "CLM-4014"))
    assert post(client, f"{CLAIMS}/CLM-4014/close", NOTHING_PAYABLE)["outcome"] == "nothing_payable"


def test_a_held_line_within_the_deductible_does_not_stop_a_claim_from_closing_as_nothing_payable(client, store):
    """CLM-4014 with one line held and the others left out. Held at 640.00 it could still take the total above the
    deductible of 300.00, so the calculation does not say that nothing is payable. Held at 250.00 it could not: nothing is
    payable whatever the adjuster settles, and the claim closes."""
    lines = every_line(client, "CLM-4014")
    body = {"held_lines": [{"line_id": "DOC-4014-3-L2", "reason": "The line repeats another line."}],
            "excluded_lines": [{"line_id": i, "clause": "2.5", "reason": "Not covered."} for i in lines if i != "DOC-4014-3-L2"]}
    draft = post(client, f"{CLAIMS}/CLM-4014/settlement", body)["draft"]
    assert (draft["amount_payable"], draft["total_allowed"], draft["total_held"], draft["deductible"]) == (0.0, 0.0, 640.0, 300.0)
    set_reserve_to(client, "CLM-4014", "indemnity", 0, "Nothing is payable.")
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/close", NOTHING_PAYABLE)
    assert "leaves lines of USD 640.00 held for the adjuster" in detail
    held = next(x for x in store.data["claims"]["CLM-4014"]["documents"]["DOC-4014-3"]["lines"] if x["line_id"] == "DOC-4014-3-L2")
    held["amount"] = 250.0
    draft = post(client, f"{CLAIMS}/CLM-4014/settlement", body)["draft"]
    assert (draft["amount_payable"], draft["total_held"]) == (0.0, 250.0)
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/payments", {"draft_version": 2, **HANDLER})
    assert detail == ("Settlement calculation version 2 of CLM-4014 gives USD 0.00 payable, so there is nothing to pay. Close the "
                      "claim with close_claim once its reserves are set to nothing and its payments have cleared: the outcome is "
                      "nothing_payable when no indemnity is paid on the claim, and paid_in_full when some is. Nothing was paid.")
    assert post(client, f"{CLAIMS}/CLM-4014/close", NOTHING_PAYABLE)["outcome"] == "nothing_payable"


@pytest.mark.parametrize("held_amount, closes", [(100.0, True), (100.01, False)])
def test_what_is_allowed_counts_with_the_held_lines_against_the_deductible(client, store, held_amount, closes):
    """CLM-4014, deductible 300.00: one line allowed at 200.00, one line held, the others left out. A held line of 100.00
    allowed in full brings the total to the deductible exactly: nothing can be payable, and the claim closes. One of
    100.01 takes the total above the deductible, so the calculation does not yet say that nothing is payable."""
    by_id = {x["line_id"]: x for x in store.data["claims"]["CLM-4014"]["documents"]["DOC-4014-3"]["lines"]}
    by_id["DOC-4014-3-L1"]["amount"], by_id["DOC-4014-3-L2"]["amount"] = 200.0, held_amount
    body = {"held_lines": [{"line_id": "DOC-4014-3-L2", "reason": "The line repeats another line."}],
            "excluded_lines": [{"line_id": i, "clause": "2.5", "reason": "Not covered."} for i in ("DOC-4014-4-L1", "DOC-4014-4-L2")]}
    draft = post(client, f"{CLAIMS}/CLM-4014/settlement", body)["draft"]
    assert (draft["amount_payable"], draft["total_allowed"], draft["total_held"], draft["deductible"]) == (0.0, 200.0, held_amount, 300.0)
    set_reserve_to(client, "CLM-4014", "indemnity", 0, "Nothing is payable.")
    if closes:
        assert post(client, f"{CLAIMS}/CLM-4014/close", NOTHING_PAYABLE)["outcome"] == "nothing_payable"
    else:
        detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/close", NOTHING_PAYABLE)
        assert "leaves lines of USD 100.01 held for the adjuster, so it does not yet say what is payable" in detail
        detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/payments", {"draft_version": 1, **HANDLER})
        assert "It leaves lines of USD 100.01 held for the adjuster" in detail and "nothing_payable" not in detail


def test_the_refusal_of_a_payment_of_nothing_names_what_the_latest_calculation_allows(client, store):
    """close_claim reads the latest saved calculation, so the refusal of an earlier one that gives 0.00 names the latest."""
    save_draft(client, "CLM-4014", every_line(client, "CLM-4014"))        # version 1: 0.00
    save_draft(client, "CLM-4014")                                         # version 2: 4,680.00
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/payments", {"draft_version": 1, **HANDLER})
    assert detail == ("Settlement calculation version 1 of CLM-4014 gives USD 0.00 payable, so there is nothing to pay. The latest "
                      "saved calculation, version 2, gives USD 4,680.00 payable: record_claim_payment pays it with draft_version "
                      "2. Nothing was paid.")
    assert "nothing_payable" not in detail
    hold_every_line(client, "CLM-4014")                                    # version 3: 0.00, with every line held
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/payments", {"draft_version": 1, **HANDLER})
    assert detail == ("Settlement calculation version 1 of CLM-4014 gives USD 0.00 payable, so there is nothing to pay. The latest "
                      "saved calculation, version 3, leaves lines of USD 4,980.00 held for the adjuster, so it does not yet say "
                      "what is payable: save a calculation once the adjuster has settled those lines. Nothing was paid.")
    save_draft(client, "CLM-4014", every_line(client, "CLM-4014"))        # version 4: 0.00, and nothing held
    for version in (1, 3, 4):   # the latest says that nothing is payable, so each refusal names nothing_payable
        detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/payments", {"draft_version": version, **HANDLER})
        assert detail == (f"Settlement calculation version {version} of CLM-4014 gives USD 0.00 payable, so there is nothing to pay. "
                          "Close the claim with close_claim once its reserves are set to nothing and its payments have cleared: "
                          "the outcome is nothing_payable when no indemnity is paid on the claim, and paid_in_full when some is. "
                          "Nothing was paid.")


def test_a_payment_of_nothing_is_refused_as_already_paid_once_the_settlement_is_paid(client, store):
    """Once the settlement is paid no calculation of the claim can be paid, whatever it gives. So a calculation that gives
    0.00 is refused as already paid too, and the refusal names no calculation to pay or to save: that would be refused."""
    pay_4009(client)                                                       # version 1: 5,100.00, paid as CP-4009-3
    nothing = save_draft(client, "CLM-4009", every_line(client, "CLM-4009"))
    assert (nothing["version"], nothing["amount_payable"]) == (2, 0.0)
    path = f"{CLAIMS}/CLM-4009/payments"
    assert refused_and_nothing_written(client, store, path, {"draft_version": 2, **SENIOR}) == ALREADY_PAID_4009
    save_draft(client, "CLM-4009", ["DOC-4009-3-L4"])                      # version 3: 5,100.00, and now the latest
    assert refused_and_nothing_written(client, store, path, {"draft_version": 2, **SENIOR}) == ALREADY_PAID_4009
    held = hold_every_line(client, "CLM-4009")                             # version 4: 0.00, with every line held
    assert (held["version"], held["amount_payable"], held["total_held"]) == (4, 0.0, 8400.0)
    last = save_draft(client, "CLM-4009", every_line(client, "CLM-4009"))  # version 5: 0.00, and nothing held
    assert (last["version"], last["amount_payable"]) == (5, 0.0)
    for version in (2, 4, 5):
        assert refused_and_nothing_written(client, store, path, {"draft_version": version, **SENIOR}) == ALREADY_PAID_4009
    # a version that is not saved is still told as that
    detail = refused_and_nothing_written(client, store, path, {"draft_version": 6, **SENIOR})
    assert detail == "CLM-4009 has no saved settlement calculation with version 6. Nothing was paid."
    # a claim settled with a final payment issued from the reserve answers the same
    save_draft(client, "CLM-4014", every_line(client, "CLM-4014"))
    issue(client, "CLM-4014", "indemnity", 4680, "final", "Rufus Tregarth", HANDLER)
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4014/payments", {"draft_version": 1, **HANDLER})
    assert detail.startswith("The settlement of CLM-4014 is already paid: CP-4014-2, a final indemnity payment of USD 4,680.00")


def test_the_readme_and_the_scenarios_name_the_two_rules():
    root = Path(__file__).resolve().parent.parent
    for name in ("README.md", "SCENARIOS.md"):
        text = (root / name).read_text(encoding="utf-8")
        assert "A claim's settlement is paid once" in text and "`nothing_payable`" in text, name
        assert "A saved settlement is paid once" not in text and "a further amount needs a new calculation" not in text, name


WAYS_OUT = ("(the refusal says what the latest saved calculation allows: pay that one, save a new one once the adjuster has "
            "settled the lines it holds, or close the claim with {0}close_claim{0})")
HELD_IN_FULL = "while lines held for the adjuster would, if allowed in full, take the total above the deductible"


def test_the_descriptions_and_the_documents_say_what_the_refusals_say(client):
    """What an agent reads before it pays or closes. A payment of nothing has three ways out, and the refusal names the
    one the latest saved calculation allows: closing the claim is refused where that calculation gives an amount or holds
    lines. A held line counts at the amount claimed, whatever a clause would allow of it."""
    paths = get(client, "/claims/openapi.json")["paths"]
    pay = " ".join(paths["/claims/{claim_id}/payments"]["post"]["description"].split())
    assert "when the calculation gives nothing to pay " + WAYS_OUT.format("") in pay
    assert "(the claim is closed with close_claim: as nothing_payable when no indemnity is paid on it)" not in pay
    # the reasons in the order the checks are made: a settlement that is paid comes before a calculation of nothing
    assert pay.index("a final indemnity payment on the claim is issued or cleared") < pay.index("gives nothing to pay")
    close = " ".join(paths["/claims/{claim_id}/close"]["post"]["description"].split())
    assert HELD_IN_FULL in close
    root = Path(__file__).resolve().parent.parent
    for name, times in (("README.md", 1), ("SCENARIOS.md", 2)):
        text = (root / name).read_text(encoding="utf-8")
        assert WAYS_OUT.format("`") in text, name
        assert "(the claim is closed with `close_claim`, as `nothing_payable` when no indemnity is paid on it)" not in text, name
        assert text.count(HELD_IN_FULL) == times and "could still take the total above the deductible" not in text, name


def test_a_held_line_is_counted_in_full_whatever_a_clause_would_allow_of_it(client, store):
    """CLM-4004, motor, deductible 400.00: the hire car line of 540.00 is held and the vehicle line left out. Clause 3.4
    allows 400.00 of the hire at most, so the line could not make anything payable. It is still counted in full while it
    is held: the claim does not close as nothing_payable until a calculation settles the line."""
    post(client, f"{CLAIMS}/CLM-4004/decision", {"decision": "cover_accepted", "decided_by": "Fenella Arkwright",
                                                 "reason": "A theft is covered.", "clause": "1.1"})
    out = {"excluded_lines": [{"line_id": "DOC-4004-5-L1", "clause": "2.5", "reason": "Not covered."}]}
    held = post(client, f"{CLAIMS}/CLM-4004/settlement",
                {**out, "held_lines": [{"line_id": "DOC-4004-5-L2", "reason": "The hire invoice is being checked."}]})["draft"]
    assert (held["amount_payable"], held["total_allowed"], held["total_held"], held["deductible"]) == (0.0, 0.0, 540.0, 400.0)
    set_reserve_to(client, "CLM-4004", "indemnity", 0, "Nothing is payable.")
    detail = refused_and_nothing_written(client, store, f"{CLAIMS}/CLM-4004/close", NOTHING_PAYABLE)
    assert detail == ("CLM-4004 cannot close as nothing_payable: its latest saved settlement calculation, version 1, leaves lines "
                      "of USD 540.00 held for the adjuster, so it does not yet say what is payable. Save a calculation once "
                      "the adjuster has settled those lines. Nothing was changed.")
    settled = post(client, f"{CLAIMS}/CLM-4004/settlement", out)["draft"]
    assert (settled["amount_payable"], settled["total_allowed"], settled.get("total_held", 0)) == (0.0, 400.0, 0)
    assert post(client, f"{CLAIMS}/CLM-4004/close", NOTHING_PAYABLE)["outcome"] == "nothing_payable"


# ---------------------------------------------------------------- a payment that pays nothing is added up nowhere
def paid_in_the_complaint_view(client, complaint_id, claim_id):
    rows = get(client, f"/conduct/complaints/{complaint_id}")["claims_on_the_policy"]
    return next(r["paid"] for r in rows if r["claim_id"] == claim_id)


@pytest.mark.parametrize("ended", ["stopped", "voided"])
def test_a_settlement_that_came_back_is_not_paid_in_the_complaint_view(client, ended):
    """CMP-7110 is a complaint on POL-2018, the policy of CLM-4014."""
    pay_4014(client)
    assert paid_in_the_complaint_view(client, "CMP-7110", "CLM-4014") == 4680.0
    end_payment(client, "CLM-4014", "CP-4014-2", ended)
    assert paid_in_the_complaint_view(client, "CMP-7110", "CLM-4014") == 0.0
    listed = get(client, "/conduct/complaints/CMP-7110/claims")["items"]
    assert [(p["payment_id"], p["status"]) for row in listed if row["claim_id"] == "CLM-4014" for p in row["payments"]] == [
        ("CP-4014-2", ended)]


def test_a_settlement_that_came_back_is_not_paid_in_the_renewal_pack(client):
    """RNW-6704 is the renewal of POL-2007, the policy of CLM-4007."""
    post(client, f"{CLAIMS}/CLM-4007/decision", {"decision": "cover_accepted", "decided_by": "Fenella Arkwright",
                                                 "reason": "A fire is covered.", "clause": "1.1"})
    draft = save_draft(client, "CLM-4007")
    assert draft["amount_payable"] == 61750.0
    post(client, f"{CLAIMS}/CLM-4007/payments", {"draft_version": draft["version"], **MANAGER})

    def in_the_pack():
        row = get(client, "/underwriting/renewals/RNW-6704")["claims_of_the_period"][0]
        return row["claim_id"], row["status"], row["paid"], row["outstanding_reserve"]
    assert in_the_pack() == ("CLM-4007", "closed", 61750.0, 0.0)
    end_payment(client, "CLM-4007", "CP-4007-1", "voided")
    assert in_the_pack() == ("CLM-4007", "open", 0.0, 62000.0)


def test_a_settled_claim_that_stays_open_carries_no_reserve_into_the_renewal(client):
    """CLM-4007 is settled while an expense reserve is outstanding, so it stays open. What its estimate of 62,000.00 has above
    the payment of 61,750.00 is the deductible, not a reserve: the renewal reads the reserve the claim's money holds."""
    post(client, f"{CLAIMS}/CLM-4007/decision", {"decision": "cover_accepted", "decided_by": "Fenella Arkwright",
                                                 "reason": "A fire is covered.", "clause": "1.1"})
    set_reserve_to(client, "CLM-4007", "expense", 400, "The loss adjuster's fee.")
    draft = save_draft(client, "CLM-4007")
    paid = post(client, f"{CLAIMS}/CLM-4007/payments", {"draft_version": draft["version"], **MANAGER})
    assert paid["claim_status"] == "in_assessment"
    assert get(client, f"{CLAIMS}/CLM-4007/money")["reserves"] == {"indemnity": 0.0, "expense": 400.0}
    pack = get(client, "/underwriting/renewals/RNW-6704")
    row, sums = pack["claims_of_the_period"][0], pack["totals"]
    assert (row["status"], row["paid"], row["outstanding_reserve"]) == ("open", 61750.0, 0.0)
    assert (sums["outstanding_reserves"], sums["incurred"]) == (0.0, 61750.0)
    assert sums["loss_ratio_percent"] == sums["loss_ratio_on_payments_percent"] == 10291.67
    # a reserve set for a further amount is the reserve of the claim
    set_reserve_to(client, "CLM-4007", "indemnity", 2000, "A further amount for the roof.")
    pack = get(client, "/underwriting/renewals/RNW-6704")
    assert pack["claims_of_the_period"][0]["outstanding_reserve"] == 2000.0 and pack["totals"]["incurred"] == 63750.0


def test_a_settled_claim_that_is_reopened_carries_no_reserve_into_the_renewal(client, store):
    """The settlement closes CLM-4007 and the claim is reopened. The entry on the claim record is read as a state file
    written before the controls holds it, without a payment id: it is still the settlement of the money record."""
    post(client, f"{CLAIMS}/CLM-4007/decision", {"decision": "cover_accepted", "decided_by": "Fenella Arkwright",
                                                 "reason": "A fire is covered.", "clause": "1.1"})
    draft = save_draft(client, "CLM-4007")
    assert post(client, f"{CLAIMS}/CLM-4007/payments", {"draft_version": draft["version"], **MANAGER})["claim_status"] == "closed"
    post(client, f"{CLAIMS}/CLM-4007/reopen", {"reason": "new_information", "note": "A further invoice may follow.",
                                               "reopened_by": "Ottilie Marsh"})

    def in_the_pack():
        row = get(client, "/underwriting/renewals/RNW-6704")["claims_of_the_period"][0]
        return row["status"], row["paid"], row["outstanding_reserve"]
    assert in_the_pack() == ("open", 61750.0, 0.0)
    entry = store.data["claims"]["CLM-4007"]["payments"][0]
    del entry["payment_id"], entry["status"]
    assert in_the_pack() == ("open", 61750.0, 0.0)


def test_a_final_payment_issued_from_the_reserve_does_not_take_the_cost_out_of_the_renewal(client):
    """A final payment issued with issue_claim_payment settles CLM-4007 and is on the claim record nowhere, so the renewal
    does not add it up as paid. The estimate then stands for the cost, as it did: the claim is not shown as costing nothing."""
    post(client, f"{CLAIMS}/CLM-4007/decision", {"decision": "cover_accepted", "decided_by": "Fenella Arkwright",
                                                 "reason": "A fire is covered.", "clause": "1.1"})
    issue(client, "CLM-4007", "indemnity", 61750, "final", "Aldous Pennicott", MANAGER)
    assert get(client, f"{CLAIMS}/CLM-4007/money")["totals"]["paid_indemnity"] == 61750.0
    pack = get(client, "/underwriting/renewals/RNW-6704")
    row = pack["claims_of_the_period"][0]
    assert (row["status"], row["paid"], row["outstanding_reserve"]) == ("open", 0.0, 62000.0)
    assert pack["totals"]["incurred"] == 62000.0 and "RN-1" in pack["rules_that_apply"]


def accept_cover_on_4007(client):
    post(client, f"{CLAIMS}/CLM-4007/decision", {"decision": "cover_accepted", "decided_by": "Fenella Arkwright",
                                                 "reason": "A fire is covered.", "clause": "1.1"})


def in_the_renewal(client):
    """CLM-4007 in the pack of RNW-6704: its status, what is paid, its reserve, and the incurred of the period."""
    pack = get(client, "/underwriting/renewals/RNW-6704")
    row = pack["claims_of_the_period"][0]
    return row["status"], row["paid"], row["outstanding_reserve"], pack["totals"]["incurred"]


def test_the_settlement_on_the_claim_record_is_found_after_an_earlier_final_payment(client, store):
    """A state file written before the controls may hold two final payments that pay: one issued to a builder from the
    reserve, and then the settlement, which is the one on the claim record. The settlement is among the payments added
    up, so the renewal reads the reserve the claim's money holds and does not show the deductible as a reserve."""
    accept_cover_on_4007(client)
    claim, ledger = store.data["claims"]["CLM-4007"], store.data["claim_money"]["CMN-4007"]
    by = {"name": "Cordelia Vane", "role": "claims manager"}
    add_payment(ledger, "indemnity", 50000.0, "final", "vendor", "Tallow & Reed Builders", "bank_transfer", "2026-11-26", by,
                "The builder's invoice.")
    add_payment(ledger, "indemnity", 61750.0, "final", "insured", "Aldous Pennicott", "bank_transfer", "2026-11-26", by,
                "Settlement paid through record_claim_payment.")
    claim["payments"].append({"settlement_version": 1, "amount": 61750.0, "paid_on": "2026-11-26", "paid_to": "Aldous Pennicott"})
    assert get(client, f"{CLAIMS}/CLM-4007/money")["reserves"]["indemnity"] == 0.0
    assert in_the_renewal(client) == ("open", 61750.0, 0.0, 61750.0)


def test_the_settlement_on_the_claim_record_is_found_beside_a_partial_payment_alike(client, store):
    """A partial payment of the day, the amount and the payee of the settlement was issued from the reserve first, and the
    entry of the settlement is read as a state file written before the controls holds it, without a payment id. The
    entry is the settlement's, a final payment, so the settlement is among the payments added up."""
    accept_cover_on_4007(client)
    issue(client, "CLM-4007", "indemnity", 61750, "partial", "Aldous Pennicott", MANAGER)
    draft = save_draft(client, "CLM-4007")
    paid = post(client, f"{CLAIMS}/CLM-4007/payments", {"draft_version": draft["version"], **MANAGER})
    assert (paid["payment"]["payment_id"], paid["claim_status"]) == ("CP-4007-2", "in_assessment")
    assert in_the_renewal(client) == ("open", 61750.0, 0.0, 61750.0)
    entry = store.data["claims"]["CLM-4007"]["payments"][0]
    del entry["payment_id"], entry["status"]
    assert in_the_renewal(client) == ("open", 61750.0, 0.0, 61750.0)


def test_a_payment_voided_after_the_settlement_is_a_reserve_in_the_renewal(client):
    """An interim payment of 10,000.00 is issued on CLM-4007, the settlement is paid, and the interim payment is voided.
    Its amount is back in the reserve the claim's money holds, though nobody set a reserve, and the renewal shows that
    reserve. SCENARIOS.md says so."""
    accept_cover_on_4007(client)
    issue(client, "CLM-4007", "indemnity", 10000, "partial", "Aldous Pennicott", SENIOR)
    draft = save_draft(client, "CLM-4007")
    assert post(client, f"{CLAIMS}/CLM-4007/payments", {"draft_version": draft["version"], **MANAGER})["claim_status"] == "in_assessment"
    end_payment(client, "CLM-4007", "CP-4007-1", "voided", "Paid in error.")
    assert get(client, f"{CLAIMS}/CLM-4007/money")["reserves"]["indemnity"] == 10000.0
    assert in_the_renewal(client) == ("open", 61750.0, 10000.0, 71750.0)
    scenarios = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8")
    assert ("is shown with the reserve its money holds, which is 0.00 unless one was set for a further amount or a voided or "
            "stopped payment went back into it") in scenarios


def test_a_settlement_paid_with_a_line_held_keeps_the_estimate_in_the_renewal(client):
    """CLM-4007 is paid on a calculation that holds the line of 41,500.00 for the adjuster, and it stays open. Nobody has
    settled that line, so what the estimate has above the payment is not only what the settlement took off: the renewal
    keeps the estimate less paid, as it does for a claim that is not settled. SCENARIOS.md says so."""
    accept_cover_on_4007(client)
    set_reserve_to(client, "CLM-4007", "expense", 50, "The loss adjuster's fee.")
    held = [{"line_id": "DOC-4007-3-L1", "reason": "The builder's quote is not itemised."}]
    draft = post(client, f"{CLAIMS}/CLM-4007/settlement", {"excluded_lines": [], "held_lines": held})["draft"]
    assert (draft["amount_payable"], draft["total_held"]) == (20250.0, 41500.0)
    paid = post(client, f"{CLAIMS}/CLM-4007/payments", {"draft_version": draft["version"], **SENIOR})
    assert paid["claim_status"] == "in_assessment"
    assert get(client, f"{CLAIMS}/CLM-4007/money")["reserves"] == {"indemnity": 0.0, "expense": 50.0}
    assert in_the_renewal(client) == ("open", 20250.0, 41750.0, 62000.0)
    scenarios = (Path(__file__).resolve().parent.parent / "SCENARIOS.md").read_text(encoding="utf-8")
    assert ("the estimate less what is paid stands, as for a claim that is not settled, when the calculation paid holds lines "
            "for the adjuster, until a later calculation holds none, a reserve is set for them or a further amount is issued "
            "from the reserve)") in scenarios


def pay_4007_with_a_line_held(client):
    accept_cover_on_4007(client)
    set_reserve_to(client, "CLM-4007", "expense", 50, "The loss adjuster's fee.")
    held = [{"line_id": "DOC-4007-3-L1", "reason": "The builder's quote is not itemised."}]
    draft = post(client, f"{CLAIMS}/CLM-4007/settlement", {"excluded_lines": [], "held_lines": held})["draft"]
    post(client, f"{CLAIMS}/CLM-4007/payments", {"draft_version": draft["version"], **SENIOR})
    assert in_the_renewal(client) == ("open", 20250.0, 41750.0, 62000.0)


def test_the_estimate_stops_standing_for_held_lines_once_a_later_calculation_holds_none(client):
    """The adjuster settles the held line of CLM-4007 as not covered: the calculation saved then holds nothing, so the
    renewal reads the reserve the claim's money holds, as for any settlement that is paid."""
    pay_4007_with_a_line_held(client)
    out = [{"line_id": "DOC-4007-3-L1", "reason": "The adjuster finds the work is not part of the loss.", "clause": "2.1"}]
    draft = post(client, f"{CLAIMS}/CLM-4007/settlement", {"excluded_lines": out, "held_lines": []})["draft"]
    assert (draft["amount_payable"], draft.get("total_held", 0.0)) == (20250.0, 0.0)
    assert in_the_renewal(client) == ("open", 20250.0, 0.0, 20250.0)


def test_the_estimate_stops_standing_for_held_lines_once_the_money_holds_a_reserve_or_pays_them(client):
    """A reserve set for the held line of CLM-4007 is the figure the renewal shows, not the estimate less paid. Once the
    further amount is issued from that reserve the money holds no reserve, and the renewal shows none."""
    pay_4007_with_a_line_held(client)
    post(client, f"{CLAIMS}/CLM-4007/money/reserves", {"cost_type": "indemnity", "outstanding": 41500, "set_by": "Cordelia Vane",
                                                      "role": "claims manager", "reason": "The builder's quote, held for the adjuster."})
    assert in_the_renewal(client) == ("open", 20250.0, 41500.0, 61750.0)
    more = issue(client, "CLM-4007", "indemnity", 41500, "partial", "Marguerite Vane", MANAGER)
    assert more["totals"]["paid_indemnity"] == 61750.0
    assert get(client, f"{CLAIMS}/CLM-4007/money")["reserves"]["indemnity"] == 0.0
    status, _, reserve, _ = in_the_renewal(client)
    assert (status, reserve) == ("open", 0.0)


def test_an_open_claim_is_not_told_as_part_paid_for_a_payment_of_nothing(client, store):
    """A state file written before the controls may hold a settlement of 0.00 on a claim that is open again."""
    store.data["claims"]["CLM-4014"]["payments"].append(
        {"settlement_version": 1, "amount": 0.0, "paid_on": "2026-11-26", "paid_to": "Rufus Tregarth"})
    told = get(client, "/servicing/brokers/BRK-7501/claims/CLM-4014")
    assert (told["stage"], told["last_payment"], told["last_payment_note"]) == ("under_review", None, "No payment is recorded.")
    assert paid_in_the_complaint_view(client, "CMP-7110", "CLM-4014") == 0.0


def test_a_settlement_stopped_before_the_claim_record_was_marked_pays_nothing(client, store):
    """A state file written before the controls: the claim record's entry has no payment id and no mark, and the money
    record says the payment was stopped."""
    pay_4009(client)
    end_payment(client, "CLM-4009", "CP-4009-3", "stopped", "The account was closed.")
    entry = store.data["claims"]["CLM-4009"]["payments"][0]
    for key in ("payment_id", "status", "ended_on", "end_reason"):       # what the service did not write there before
        del entry[key]
    told = get(client, "/servicing/brokers/BRK-7501/claims/CLM-4009")
    assert (told["stage"], told["last_payment"]) == ("under_review", None)
    assert paid_in_the_complaint_view(client, "CMP-7108", "CLM-4009") == 0.0
    # paid again on the same day, for the same amount, to the same payee: the money is told once
    again = post(client, f"{CLAIMS}/CLM-4009/payments", {"draft_version": 1, **SENIOR})
    assert again["payment"]["payment_id"] == "CP-4009-4"
    assert paid_in_the_complaint_view(client, "CMP-7108", "CLM-4009") == 5100.0
    told = get(client, "/servicing/brokers/BRK-7501/claims/CLM-4009")
    assert (told["stage"], told["last_payment"]["amount"]) == ("part_paid", 5100.0)


def test_a_payment_the_money_record_ended_is_listed_as_ended_for_the_complaints_officer(client, store):
    """list_claims_on_the_complaint_policy lists the payments one by one. An entry written before the controls, without
    an id and without a mark, is listed with the status the money record gives its payment; the claim record itself is
    not changed by the reading. An entry that pays is listed as the claim record holds it."""
    def listed(complaint_id, claim_id):
        rows = get(client, f"/conduct/complaints/{complaint_id}/claims")["items"]
        return next(r["payments"] for r in rows if r["claim_id"] == claim_id)
    pay_4009(client)
    entry = store.data["claims"]["CLM-4009"]["payments"][0]
    assert listed("CMP-7108", "CLM-4009") == [entry]                     # issued: as the claim record holds it
    end_payment(client, "CLM-4009", "CP-4009-3", "stopped", "The account was closed.")
    marked = dict(entry)
    for key in ("payment_id", "status", "ended_on", "end_reason"):       # what the service did not write there before
        del entry[key]
    before = copy.deepcopy(store.data)
    assert listed("CMP-7108", "CLM-4009") == [{**entry, "status": "stopped", "ended_on": "2026-11-26",
                                               "end_reason": "The account was closed."}]
    assert {k: v for k, v in marked.items() if k != "payment_id"} == listed("CMP-7108", "CLM-4009")[0]
    assert store.data == before and "status" not in entry
    # paid again alike: the new payment has an entry of its own, and the old entry is still listed as stopped
    post(client, f"{CLAIMS}/CLM-4009/payments", {"draft_version": 1, **SENIOR})
    again = listed("CMP-7108", "CLM-4009")
    assert [(p.get("payment_id"), p["status"]) for p in again] == [(None, "stopped"), ("CP-4009-4", "issued")]


def test_the_payments_listed_for_a_complaint_of_the_company_as_built_are_those_of_the_claim_record(client, store):
    for complaint_id in store.data["cd_complaints"]:
        for row in get(client, f"/conduct/complaints/{complaint_id}/claims")["items"]:
            assert row["payments"] == store.data["claims"][row["claim_id"]].get("payments", [])
    # the one payment the build writes on a claim record, SCL-7801's, has no id and no status, and is listed as it stands
    interim = store.data["claims"]["SCL-7801"]
    assert payments_as_told(store.data, interim) == interim["payments"] and "status" not in interim["payments"][0]


def listed_for_4014(client):
    rows = get(client, "/conduct/complaints/CMP-7110/claims")["items"]
    return [(p.get("status"), p.get("end_reason")) for row in rows if row["claim_id"] == "CLM-4014" for p in row["payments"]]


def paid_voided_and_paid_again_before_the_controls(client, store):
    """CLM-4014 as a state file written before the controls holds it: the settlement was paid, voided for one reason and
    paid again alike. Both entries of the claim record are without an id and without a mark."""
    pay_4014(client)
    end_payment(client, "CLM-4014", "CP-4014-2", "voided", "Sent to the wrong account.")
    assert post(client, f"{CLAIMS}/CLM-4014/payments", {"draft_version": 1, **MANAGER})["payment"]["payment_id"] == "CP-4014-3"
    entries = store.data["claims"]["CLM-4014"]["payments"]
    for entry in entries:
        for key in ("payment_id", "status", "ended_on", "end_reason"):       # what the service did not write there before
            entry.pop(key, None)
    return entries


def test_two_payments_alike_that_ended_are_each_told_once_to_the_complaints_officer(client, store):
    """A state file written before the controls: the settlement of CLM-4014 was paid and voided, paid again and stopped,
    and the claim record marks neither entry. Each entry is told by one of the two payments: one voided and one stopped,
    each with its own reason, and neither payment twice."""
    entries = paid_voided_and_paid_again_before_the_controls(client, store)
    end_payment(client, "CLM-4014", "CP-4014-3", "stopped", "The account was closed.")
    for key in ("status", "ended_on", "end_reason"):                     # a stop marked nothing on the claim record before
        del entries[0][key]
    assert sorted(listed_for_4014(client)) == [("stopped", "The account was closed."), ("voided", "Sent to the wrong account.")]
    assert paid_in_the_complaint_view(client, "CMP-7110", "CLM-4014") == 0.0


def test_an_entry_marked_by_a_stop_is_not_told_again_on_the_entry_beside_it(client, store):
    """The same state file, read by the service as it is now: the settlement of CLM-4014 was paid, voided and paid again
    before the controls, and the second payment is stopped now. The stop marks one entry. The other entry is told by the
    payment that was voided, with its own reason, and not by the stop a second time."""
    entries = paid_voided_and_paid_again_before_the_controls(client, store)
    assert listed_for_4014(client) == [(None, None), ("voided", "Sent to the wrong account.")]
    end_payment(client, "CLM-4014", "CP-4014-3", "stopped", "The account was closed.")
    assert [e.get("status") for e in entries] == ["stopped", None]
    assert listed_for_4014(client) == [("stopped", "The account was closed."), ("voided", "Sent to the wrong account.")]
    assert paid_in_the_complaint_view(client, "CMP-7110", "CLM-4014") == 0.0


def test_the_payments_of_a_claim_record_are_read_against_the_money_record():
    entry = {"amount": 100.0, "paid_on": "2026-11-26", "paid_to": "Ada Lorne"}

    def paying(statuses, *entries):
        payments = {f"CP-1-{n}": {"amount": 100.0, "issued_on": "2026-11-26", "payee": "Ada Lorne", "status": status}
                    for n, status in enumerate(statuses or [], start=1)}
        data = {"claim_money": {"CMN-1": {"payments": payments}}} if statuses is not None else {}
        return len(payments_that_pay(data, {"claim_id": "CLM-1", "payments": [dict(e) for e in entries]}))
    named = {**entry, "payment_id": "CP-1-2"}
    # an entry without an id is read as it stands when the money record holds no such payment
    assert paying(None, entry) == 1 and paying([], entry) == 1 and paying(None, named) == 1
    assert paying(["issued"], entry) == 1 and paying(["cleared"], entry) == 1
    assert paying(["voided"], entry) == 0 and paying(["stopped"], entry) == 0
    # another date, amount or payee is another payment
    for other in ({"paid_on": "2026-11-25"}, {"amount": 99.0}, {"paid_to": "Ned Varley"}):
        assert paying(["voided"], {**entry, **other}) == 1
    assert paying(["voided"], {"amount": 100.0, "date": "2026-11-26", "paid_to": "Ada Lorne"}) == 0     # the date as the build writes it
    # stopped and paid again: one payment of the money record pays, and it is one entry's
    assert paying(["stopped", "issued"], entry) == 1
    assert paying(["stopped", "issued"], entry, entry) == 1
    assert paying(["issued", "issued"], entry, entry) == 2
    assert paying(["stopped", "issued"], entry, named) == 1
    assert paying(["issued", "stopped"], entry, named) == 1
    # an entry that names its payment follows the money record, and a mark on the claim record is enough
    assert paying(["issued", "voided"], named) == 0 and paying(["voided", "issued"], named) == 1
    assert paying(["issued"], {**entry, "status": "stopped"}) == 0 and paying(["issued"], {**entry, "status": "issued"}) == 1
    assert paying(["issued"], {**entry, "amount": 0.0}) == 0


def test_two_payments_alike_are_marked_one_after_the_other_on_the_claim_record(client, store):
    """Two payments alike in date, amount and payee, on the claim record without an id: each void marks an entry of its own."""
    claim, ledger = store.data["claims"]["CLM-4014"], store.data["claim_money"]["CMN-4014"]
    for _ in range(2):
        add_payment(ledger, "indemnity", 100.0, "partial", "insured", "Rufus Tregarth", "bank_transfer", "2026-11-26",
                    {"name": "Ottilie Marsh", "role": "handler"}, "Interim payment.")
        claim["payments"].append({"amount": 100.0, "paid_on": "2026-11-26", "paid_to": "Rufus Tregarth"})
    assert paid_in_the_complaint_view(client, "CMP-7110", "CLM-4014") == 200.0
    for n, payment_id in enumerate(("CP-4014-2", "CP-4014-3"), start=1):
        end_payment(client, "CLM-4014", payment_id, "voided", "Paid in error.")
        assert [e.get("status") for e in claim["payments"]] == ["voided"] * n + [None] * (2 - n)
        assert paid_in_the_complaint_view(client, "CMP-7110", "CLM-4014") == 100.0 * (2 - n)


def test_a_void_marks_no_entry_that_is_another_payment_s(client, store):
    """A state file written before the controls: one entry without an id on the claim record, and two payments alike in
    the money record. One of the two was issued from the reserve and is on the claim record nowhere. Voiding it leaves the
    entry, which is the other payment's, as it stands; voiding the other payment marks the entry."""
    claim, ledger = store.data["claims"]["CLM-4014"], store.data["claim_money"]["CMN-4014"]
    for _ in range(2):
        add_payment(ledger, "indemnity", 100.0, "partial", "insured", "Rufus Tregarth", "bank_transfer", "2026-11-26",
                    {"name": "Ottilie Marsh", "role": "handler"}, "Interim payment.")
    claim["payments"].append({"amount": 100.0, "paid_on": "2026-11-26", "paid_to": "Rufus Tregarth"})
    for payment_id, marked, paid, stage in (("CP-4014-3", None, 100.0, "part_paid"), ("CP-4014-2", "voided", 0.0, "under_review")):
        end_payment(client, "CLM-4014", payment_id, "voided", "Paid in error.")
        assert [e.get("status") for e in claim["payments"]] == [marked]
        assert paid_in_the_complaint_view(client, "CMP-7110", "CLM-4014") == paid
        assert get(client, "/servicing/brokers/BRK-7501/claims/CLM-4014")["stage"] == stage
        assert get(client, f"{CLAIMS}/CLM-4014/money")["totals"]["paid_indemnity"] == paid


def test_a_payment_that_an_entry_names_takes_no_entry_from_a_payment_alike(client, store):
    """A state file written before the controls: an interim payment of the day, the amount and the payee of the settlement
    of CLM-4014 was issued from the reserve, and the settlement's entry is on the claim record without an id. The
    settlement is voided and paid again now, so the entry of the new payment names it. That payment has its own entry:
    when the interim payment is voided, the entry without an id is the one that is marked."""
    issue(client, "CLM-4014", "indemnity", 4680, "partial", "Rufus Tregarth", SENIOR)
    assert pay_4014(client)["payment"]["payment_id"] == "CP-4014-3"
    entries = store.data["claims"]["CLM-4014"]["payments"]
    del entries[0]["payment_id"], entries[0]["status"]
    end_payment(client, "CLM-4014", "CP-4014-3", "voided", "Sent to the wrong account.")
    assert [e.get("status") for e in entries] == [None]                  # the interim payment alike still pays
    assert post(client, f"{CLAIMS}/CLM-4014/payments", {"draft_version": 1, **MANAGER})["payment"]["payment_id"] == "CP-4014-4"
    end_payment(client, "CLM-4014", "CP-4014-2", "voided", "Paid twice.")
    assert [(e.get("payment_id"), e.get("status")) for e in entries] == [(None, "voided"), ("CP-4014-4", "issued")]
    assert paid_in_the_complaint_view(client, "CMP-7110", "CLM-4014") == 4680.0
    assert get(client, f"{CLAIMS}/CLM-4014/money")["totals"]["paid_indemnity"] == 4680.0


def test_an_expense_payment_alike_is_not_the_payment_of_an_entry(client, store):
    """A state file written before the controls: the settlement of CLM-4014 is on the claim record without an id, and an
    expense payment of the same day, amount and payee is in the money record. A claim record holds what was paid for the
    loss itself, so the entry is the settlement's. Voiding the settlement marks it; an entry that a void did not mark
    before the controls is not read as paid for the expense payment; and voiding the expense payment marks no entry."""
    pay_4014(client)
    post(client, f"{CLAIMS}/CLM-4014/reopen", {"reason": "new_information", "note": "A fee note came in.",
                                               "reopened_by": "Ottilie Marsh"})
    entry = store.data["claims"]["CLM-4014"]["payments"][0]
    del entry["payment_id"], entry["status"]
    set_reserve_to(client, "CLM-4014", "expense", 4680, "A fee of the same amount.")
    fee = issue(client, "CLM-4014", "expense", 4680, "partial", "Rufus Tregarth", SENIOR)
    assert (fee["payment"]["payment_id"], fee["payment"]["issued_on"]) == ("CP-4014-3", entry["paid_on"])
    assert paid_in_the_complaint_view(client, "CMP-7110", "CLM-4014") == 4680.0
    end_payment(client, "CLM-4014", "CP-4014-2", "voided", "Paid in error.")
    assert (entry.get("status"), entry.get("end_reason")) == ("voided", "Paid in error.")
    for key in ("status", "ended_on", "end_reason"):                     # a void marked nothing on the claim record before
        del entry[key]
    assert paid_in_the_complaint_view(client, "CMP-7110", "CLM-4014") == 0.0
    assert get(client, "/servicing/brokers/BRK-7501/claims/CLM-4014")["stage"] == "under_review"
    totals = get(client, f"{CLAIMS}/CLM-4014/money")["totals"]
    assert (totals["paid_indemnity"], totals["paid_expense"]) == (0.0, 4680.0)
    end_payment(client, "CLM-4014", "CP-4014-3", "voided", "The fee note was withdrawn.")
    assert "status" not in entry                                         # the void of an expense payment marks no entry
    listed = get(client, "/conduct/complaints/CMP-7110/claims")["items"]
    assert [(p["status"], p["end_reason"]) for row in listed if row["claim_id"] == "CLM-4014" for p in row["payments"]] == [
        ("voided", "Paid in error.")]


def test_a_cleared_payment_adds_no_status_to_an_entry_that_carries_none(client):
    """SCL-7801's interim payment is on the claim record as the build wrote it, without a status: clearing it in the money
    record leaves the entry as it was."""
    before = get(client, f"{CLAIMS}/SCL-7801")["payments"]
    post(client, f"{CLAIMS}/SCL-7801/money/payments/CP-7801-1/status", {"status": "cleared", "recorded_by": "Ottilie Marsh"})
    assert get(client, f"{CLAIMS}/SCL-7801")["payments"] == before and "status" not in before[0]


# ---------------------------------------------------------------- the money record names the approver's role
def test_the_money_record_of_a_settlement_payment_holds_the_approver_and_the_role(client, store):
    paid = pay_4009(client)["payment"]
    in_money = store.data["claim_money"]["CMN-4009"]["payments"][paid["payment_id"]]
    assert in_money["approved_by"] == {"name": paid["approved_by"], "role": paid["role"]} == {
        "name": "Fenella Arkwright", "role": "senior adjuster"}
    assert store.data["claim_money"]["CMN-4009"]["transactions"][-1]["by"] == {"name": "Fenella Arkwright", "role": "senior adjuster"}


def test_a_reserve_raised_by_a_settlement_payment_holds_the_role_too(client, store):
    post(client, f"{CLAIMS}/CLM-4014/money/reserves", {"cost_type": "indemnity", "outstanding": 1000, "reason": "Lowered.",
                                                       "set_by": "Ottilie Marsh", "role": "handler"})
    pay_4014(client)
    raised = [t for t in store.data["claim_money"]["CMN-4014"]["transactions"] if t["note"] == "Raised to the settlement approved."]
    assert len(raised) == 1 and raised[0]["by"] == {"name": "Cordelia Vane", "role": "claims manager"}
    assert raised[0]["outstanding_after"] == 4680.0


# ---------------------------------------------------------------- home clause 3.1: the sums insured
def calc(client, claim_id, **body):
    return post(client, f"{CLAIMS}/{claim_id}/settlement/calculate", {"excluded_lines": [], **body})


def test_the_buildings_lines_of_a_home_claim_share_the_buildings_sum_insured(client, store):
    store.data["policies"]["POL-2007"]["schedule"]["buildings_sum_insured"] = 50000.0
    out = calc(client, "CLM-4007")
    assert [(r["amount"], r["allowed"], r["limited"], r["clause"]) for r in out["lines"]] == [
        (41500.0, 41500.0, False, None), (9800.0, 8500.0, True, "3.1"), (10700.0, 0.0, True, "3.1")]
    assert out["lines"][0]["note"] == ""
    assert out["lines"][1]["note"] == out["lines"][2]["note"] == "Limited to the buildings sum insured of USD 50,000.00 by clause 3.1."
    assert (out["total_allowed"], out["total_reduced_by_limits"], out["amount_payable"]) == (50000.0, 12000.0, 49750.0)


def test_the_sum_insured_is_the_one_on_the_date_of_the_loss(client, store):
    """An endorsement in effect on the date of the loss sets the figure; one that takes effect later does not."""
    policy, loss = store.data["policies"]["POL-2007"], store.data["claims"]["CLM-4007"]["loss_date"]
    lower = {"endorsement_id": "END-2007-9", "title": "Buildings sum insured", "effective": "2026-06-01",
             "changes": {"buildings_sum_insured": 50000.0}, "text": "The sum insured for buildings is changed."}
    policy.setdefault("endorsements", []).append(lower)
    assert loss > "2026-06-01" and calc(client, "CLM-4007")["total_allowed"] == 50000.0
    lower["effective"] = "2026-11-25"      # after the loss on 23 Nov 2026
    out = calc(client, "CLM-4007")
    assert out["total_allowed"] == 62000.0 and not any(r["limited"] for r in out["lines"])


def test_the_contents_lines_of_a_home_claim_share_the_contents_sum_insured(client, store):
    store.data["policies"]["POL-2006"]["schedule"]["contents_sum_insured"] = 3000.0
    out = calc(client, "CLM-4006")
    # the wristwatch is first held to 2,500.00 for one item (3.2); the laptop gets what is left of the sum insured; the cash nothing
    assert [(r["description"], r["allowed"], r["clause"]) for r in out["lines"]] == [
        ("Wristwatch", 2500.0, "3.2"), ("Laptop", 500.0, "3.1"), ("Cash", 0.0, "3.1")]
    assert out["lines"][1]["note"] == "Limited to the contents sum insured of USD 3,000.00 by clause 3.1."
    assert (out["total_allowed"], out["amount_payable"]) == (3000.0, 3000.0 - out["deductible"])


def test_buildings_and_contents_are_limited_apart_and_an_excluded_line_uses_nothing(client, store):
    """CLM-4009: trace and access and the repair are buildings, the carpet is contents, the new heating is left out."""
    sched = store.data["policies"]["POL-2009"]["schedule"]
    sched["buildings_sum_insured"], sched["contents_sum_insured"] = 4000.0, 600.0
    sched["alternative_accommodation_limit"] = 400.0
    excluded = [{"line_id": "DOC-4009-3-L4", "clause": "2.5", "reason": "An improvement."}]
    out = calc(client, "CLM-4009", excluded_lines=excluded)
    assert [(r["category"], r["allowed"], r["clause"]) for r in out["lines"]] == [
        ("trace_and_access", 1500.0, "3.4"), ("repair", 2500.0, "3.1"), ("contents_item", 600.0, "3.1"), ("improvement", 0.0, "2.5")]
    # left in, the improvement is work on the home and counts against the buildings sum insured
    out = calc(client, "CLM-4009")
    assert [(r["category"], r["allowed"]) for r in out["lines"]] == [
        ("trace_and_access", 1500.0), ("repair", 2500.0), ("contents_item", 600.0), ("improvement", 0.0)]


def test_a_line_under_an_endorsement_limit_is_within_the_sum_insured_too(client, store):
    store.data["policies"]["POL-2015"]["schedule"]["buildings_sum_insured"] = 8500.0
    under = [{"line_id": "DOC-4011-3-L3", "endorsement_id": "END-2015-1"}]
    out = calc(client, "CLM-4011", endorsement_limits=under)
    assert [(r["allowed"], r["clause"]) for r in out["lines"]] == [(6800.0, None), (1450.0, None), (250.0, "3.1")]
    assert out["lines"][2]["note"] == "Limited to the buildings sum insured of USD 8,500.00 by clause 3.1."
    assert out["lines"][2]["endorsement"] == "END-2015-1"


def test_an_endorsement_limit_is_used_up_only_by_what_the_sum_insured_allowed(client, store):
    """CLM-4011: the shed line is under the endorsement's limit of 1,000.00 and the buildings sum insured cuts it to 250.00,
    so 750.00 of the endorsement's limit is left for the contents lines under the same endorsement."""
    store.data["policies"]["POL-2015"]["schedule"]["buildings_sum_insured"] = 8500.0
    lines = store.data["claims"]["CLM-4011"]["documents"]["DOC-4011-3"]["lines"]
    lines.append({"line_id": "DOC-4011-3-C1", "description": "Garden tools kept in the shed", "category": "contents_item", "amount": 600.0})
    lines.append({"line_id": "DOC-4011-3-C2", "description": "Lawnmower kept in the shed", "category": "contents_item", "amount": 300.0})
    under = [{"line_id": f"DOC-4011-3-{n}", "endorsement_id": "END-2015-1"} for n in ("L3", "C1", "C2")]
    rows = {r["line_id"][-2:]: r for r in calc(client, "CLM-4011", endorsement_limits=under)["lines"]}
    assert [(rows[n]["allowed"], rows[n]["limited"], rows[n]["clause"]) for n in ("L3", "C1", "C2")] == [
        (250.0, True, "3.1"), (600.0, False, None), (150.0, True, "END-2015-1")]
    assert rows["C2"]["note"] == "Limited to USD 1,000.00 for any one claim by endorsement END-2015-1."


def test_what_the_sum_insured_did_not_allow_is_not_taken_from_the_trace_and_access_limit(client, store):
    """CLM-4009 with a buildings sum insured of 1,000.00: the first trace and access line is within clause 3.4 at 1,500.00
    and clause 3.1 cuts it to 1,000.00, so 500.00 of the clause 3.4 limit is not used. A second trace and access line of
    400.00 is within clause 3.4: it is the sum insured, now used up, that stops it."""
    store.data["policies"]["POL-2009"]["schedule"]["buildings_sum_insured"] = 1000.0
    store.data["claims"]["CLM-4009"]["documents"]["DOC-4009-3"]["lines"].append(
        {"line_id": "DOC-4009-3-T2", "description": "Lifting the kitchen floor", "category": "trace_and_access", "amount": 400.0})
    rows = {r["line_id"]: r for r in calc(client, "CLM-4009")["lines"]}
    first, second = rows["DOC-4009-3-L1"], rows["DOC-4009-3-T2"]
    assert (first["allowed"], first["clause"]) == (1000.0, "3.1")
    assert (second["allowed"], second["clause"], second["note"]) == (
        0.0, "3.1", "Limited to the buildings sum insured of USD 1,000.00 by clause 3.1.")


def test_a_schedule_with_no_contents_sum_insured_sets_no_clause_3_1_limit_and_one_of_nothing_allows_nothing(client, store):
    """Whether a line is covered at all is the adjuster's to say, line by line: a schedule that shows no sum insured for a
    section sets no limit for it. A sum insured of 0.00 is a limit, and allows nothing."""
    sched = store.data["policies"]["POL-2006"]["schedule"]
    sched["contents_sum_insured"] = None
    assert [(r["allowed"], r["clause"]) for r in calc(client, "CLM-4006")["lines"]] == [(2500.0, "3.2"), (1300.0, None), (200.0, None)]
    sched["contents_sum_insured"] = 0.0
    out = calc(client, "CLM-4006")
    assert [(r["allowed"], r["clause"]) for r in out["lines"]] == [(0.0, "3.1"), (0.0, "3.1"), (0.0, "3.1")]
    assert out["lines"][0]["note"] == "Limited to the contents sum insured of USD 0.00 by clause 3.1."


def test_no_settlement_of_the_company_as_built_is_limited_by_a_sum_insured(client, store):
    for claim_id, claim in store.data["claims"].items():
        r = client.post(f"{CLAIMS}/{claim_id}/settlement/calculate", headers=H, json={"excluded_lines": []})
        if r.status_code == 409:      # a claim with no invoice or estimate line
            continue
        out = r.json()
        assert not [row for row in out["lines"] if row["clause"] == "3.1" and
                    store.data["policies"][claim["policy_id"]]["product"] == "home"], claim_id


# ---------------------------------------------------------------- home clause 3.3: one limit for the claim
def accommodation_lines(store, *amounts):
    doc = store.data["claims"]["CLM-4011"]["documents"]["DOC-4011-3"]
    for n, amount in enumerate(amounts, start=1):
        doc["lines"].append({"line_id": f"DOC-4011-3-A{n}", "description": f"Rented flat, period {n}",
                             "category": "alternative_accommodation", "amount": float(amount)})


def test_the_alternative_accommodation_limit_is_kept_across_the_lines_of_a_claim(client, store):
    """POL-2015: the limit is 33,000.00 on the date of the loss."""
    accommodation_lines(store, 30000, 30000)
    rows = {r["line_id"]: r for r in calc(client, "CLM-4011")["lines"]}
    first, second = rows["DOC-4011-3-A1"], rows["DOC-4011-3-A2"]
    assert (first["allowed"], first["limited"], first["note"]) == (30000.0, False, "")
    assert (second["allowed"], second["limited"], second["clause"]) == (3000.0, True, "3.3")
    assert second["note"] == "Limited to USD 33,000.00, 10 percent of the buildings sum insured, by clause 3.3."


def test_an_accommodation_line_under_an_endorsement_limit_counts_against_the_one_limit_too(client, store):
    """CLM-4011: a line named under an endorsement's limit takes that limit, and what it is allowed still counts against
    the alternative accommodation limit of 33,000.00, which is one limit for the claim."""
    accommodation_lines(store, 30000, 33000)
    under = [{"line_id": "DOC-4011-3-A1", "endorsement_id": "END-2015-1"}]
    rows = {r["line_id"]: r for r in calc(client, "CLM-4011", endorsement_limits=under)["lines"]}
    first, second = rows["DOC-4011-3-A1"], rows["DOC-4011-3-A2"]
    assert (first["allowed"], first["clause"], first["note"]) == (
        1000.0, "END-2015-1", "Limited to USD 1,000.00 for any one claim by endorsement END-2015-1.")
    assert (second["allowed"], second["clause"]) == (32000.0, "3.3")
    assert first["allowed"] + second["allowed"] == 33000.0
    # an endorsement's limit above the accommodation limit: clause 3.3 is what cuts the line, and the note says so
    endorsement = next(e for e in store.data["policies"]["POL-2015"]["endorsements"] if e["endorsement_id"] == "END-2015-1")
    endorsement["limit_amount"] = 50000.0
    lines = store.data["claims"]["CLM-4011"]["documents"]["DOC-4011-3"]["lines"]
    next(x for x in lines if x["line_id"] == "DOC-4011-3-A1")["amount"] = 45000.0
    rows = {r["line_id"]: r for r in calc(client, "CLM-4011", endorsement_limits=under)["lines"]}
    first, second = rows["DOC-4011-3-A1"], rows["DOC-4011-3-A2"]
    assert (first["allowed"], first["limited"], first["clause"], first["endorsement"]) == (33000.0, True, "3.3", "END-2015-1")
    assert first["note"] == "Limited to USD 33,000.00, 10 percent of the buildings sum insured, by clause 3.3."
    assert (second["allowed"], second["clause"]) == (0.0, "3.3")
    # only what was allowed is taken from the endorsement's limit: 17,000.00 of it is left for the shed line
    under.append({"line_id": "DOC-4011-3-L3", "endorsement_id": "END-2015-1"})
    rows = {r["line_id"]: r for r in calc(client, "CLM-4011", endorsement_limits=under)["lines"]}
    assert rows["DOC-4011-3-L3"]["allowed"] == rows["DOC-4011-3-L3"]["amount"] and not rows["DOC-4011-3-L3"]["limited"]


@pytest.mark.parametrize("shown", ["no such field", None])
def test_a_schedule_with_no_accommodation_limit_leaves_a_line_under_an_endorsement_to_that_limit(client, store, shown):
    """A schedule changed by hand may show no alternative accommodation limit. A line named under an endorsement's limit
    then takes that limit alone, and the settlement is worked out: it does not end in a server error."""
    schedule = store.data["policies"]["POL-2015"]["schedule"]
    if shown is None:
        schedule["alternative_accommodation_limit"] = None
    else:
        del schedule["alternative_accommodation_limit"]
    accommodation_lines(store, 1500)
    under = [{"line_id": "DOC-4011-3-A1", "endorsement_id": "END-2015-1"}]
    out = calc(client, "CLM-4011", endorsement_limits=under)
    row = next(r for r in out["lines"] if r["line_id"] == "DOC-4011-3-A1")
    assert (row["allowed"], row["limited"], row["clause"], row["note"]) == (
        1000.0, True, "END-2015-1", "Limited to USD 1,000.00 for any one claim by endorsement END-2015-1.")
    assert (out["total_allowed"], out["amount_payable"]) == (11850.0, 11550.0)
    assert post(client, f"{CLAIMS}/CLM-4011/settlement", {"endorsement_limits": under})["draft"]["amount_payable"] == 11550.0


def test_two_accommodation_lines_each_above_the_limit_get_the_limit_once(client, store):
    accommodation_lines(store, 40000, 40000)
    rows = {r["line_id"]: r for r in calc(client, "CLM-4011")["lines"]}
    assert (rows["DOC-4011-3-A1"]["allowed"], rows["DOC-4011-3-A2"]["allowed"]) == (33000.0, 0.0)
    assert rows["DOC-4011-3-A2"]["clause"] == "3.3"
