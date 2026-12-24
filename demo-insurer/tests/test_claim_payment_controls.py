"""The controls on paying and closing a claim: a claim's settlement is paid once, a closed file is reopened before more is
paid, a payment that came back reopens the file and is added up nowhere, the closing outcome agrees with the file, and
the money record names the approver's role."""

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
                      "claim with close_claim once its reserves are set to nothing: the outcome is nothing_payable when no "
                      "indemnity is paid on the claim, and paid_in_full when some is. Nothing was paid.")
    assert get(client, f"{CLAIMS}/CLM-4014")["status"] == "in_assessment"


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
                               "again if it is still owed, or set the reserve to nothing.")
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
                      "claim with close_claim once its reserves are set to nothing: the outcome is nothing_payable when no "
                      "indemnity is paid on the claim, and paid_in_full when some is. Nothing was paid.")
    assert post(client, f"{CLAIMS}/CLM-4014/close", NOTHING_PAYABLE)["outcome"] == "nothing_payable"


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
                          "Close the claim with close_claim once its reserves are set to nothing: the outcome is nothing_payable "
                          "when no indemnity is paid on the claim, and paid_in_full when some is. Nothing was paid.")


def test_the_readme_and_the_scenarios_name_the_two_rules():
    root = Path(__file__).resolve().parent.parent
    for name in ("README.md", "SCENARIOS.md"):
        text = (root / name).read_text(encoding="utf-8")
        assert "A claim's settlement is paid once" in text and "`nothing_payable`" in text, name
        assert "A saved settlement is paid once" not in text and "a further amount needs a new calculation" not in text, name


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
