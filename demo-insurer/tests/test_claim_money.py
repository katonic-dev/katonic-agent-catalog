"""The money of a claim: reserves, payments with their own life, recoveries, closing and reopening."""

from conftest import H


def get(client, path):
    r = client.get(path, headers=H)
    assert r.status_code == 200, r.text
    return r.json()


def post(client, path, body, status=200):
    r = client.post(path, headers=H, json=body)
    assert r.status_code == status, r.text
    return r.json()


def test_every_claim_with_an_estimate_starts_with_one_indemnity_reserve(client, store):
    for claim in store.data["claims"].values():
        ledger = store.data["claim_money"].get("CMN-" + claim["claim_id"].split("-", 1)[1])
        assert (ledger is not None) == (claim["estimate"] is not None)
        if ledger:
            first = ledger["transactions"][0]
            assert (first["type"], first["amount"], first["on"]) == ("reserve_set", claim["estimate"], claim["reported_date"])
    m = get(client, "/claims/claims/CLM-4001/money")
    assert m["reserves"] == {"indemnity": 2350.0, "expense": 0.0} and m["totals"]["gross_incurred"] == 2350.0


def test_the_sums_of_a_claim_with_payments(client):
    t = get(client, "/claims/claims/CLM-4009/money")["totals"]
    assert (t["paid_indemnity"], t["paid_expense"], t["total_paid"], t["paid_and_not_yet_cleared"]) == (3000.0, 350.0, 3350.0, 350.0)
    assert (t["outstanding_indemnity_reserve"], t["outstanding_expense_reserve"], t["gross_incurred"], t["net_incurred"]) == (
        5400.0, 250.0, 9000.0, 9000.0)


def test_a_voided_payment_pays_nothing(client):
    m = get(client, "/claims/claims/CLM-4014/money")
    assert m["payments"][0]["status"] == "voided" and m["totals"]["total_paid"] == 0
    assert m["reserves"]["indemnity"] == 4980.0 and [t["type"] for t in m["transactions"]] == ["reserve_set", "payment", "payment_voided"]


def test_a_declined_claim_holds_no_reserve_and_a_raised_reserve_shows_its_change(client):
    assert get(client, "/claims/claims/CLM-4010/money")["totals"]["gross_incurred"] == 0
    raised = get(client, "/claims/claims/CLM-4011/money")
    assert raised["reserves"]["indemnity"] == 12400.0 and raised["estimate_on_the_claim_record"] == 10850.0
    assert raised["transactions"][1]["amount"] == 1550.0


def test_a_reserve_proposal_is_a_draft(client, store):
    saved = post(client, "/claims/claims/CLM-4013/money/reserve-proposals",
                 {"cost_type": "indemnity", "proposed_outstanding": 2100, "reason": "The valuation in DOC-4013-3 is higher."})
    assert saved["kind"] == "draft" and saved["draft"]["version"] == 1
    assert store.data["claim_money"]["CMN-4013"]["reserves"]["indemnity"] == 1845.0
    assert get(client, "/claims/claims/CLM-4013/money")["reserve_proposals_on_file"] == 1
    assert get(client, "/claims/claims/CLM-4013/money/reserve-proposals")["count"] == 1


def test_a_reserve_is_held_to_the_authority_of_rule_hg_5(client):
    body = {"cost_type": "indemnity", "outstanding": 5000.01, "reason": "Second estimate.", "set_by": "Ottilie Marsh", "role": "handler"}
    assert "senior adjuster" in post(client, "/claims/claims/CLM-4013/money/reserves", body, 409)["detail"]
    done = post(client, "/claims/claims/CLM-4013/money/reserves", {**body, "outstanding": 5000})  # exactly on the limit
    assert done["transaction"]["type"] == "reserve_change" and done["transaction"]["amount"] == 3155.0
    post(client, "/claims/claims/CLM-4013/money/reserves", {**body, "outstanding": 5000}, 409)  # the same figure
    post(client, "/claims/claims/CLM-4013/money/reserves", {**body, "outstanding": 30000, "role": "senior adjuster"}, 409)
    assert post(client, "/claims/claims/CLM-4013/money/reserves", {**body, "outstanding": 30000, "role": "claims manager"})["applied"]


PAY = {"cost_type": "indemnity", "amount": 1000, "payment_type": "partial", "payee_type": "insured", "payee": "Ottoline Pembrey",
       "method": "bank transfer", "approved_by": "Ottilie Marsh", "role": "handler"}


def test_a_payment_needs_cover_a_reserve_and_the_authority(client):
    assert "accepted cover" in post(client, "/claims/claims/CLM-4001/money/payments", PAY, 409)["detail"]
    assert "more than the indemnity reserve" in post(client, "/claims/claims/CLM-4013/money/payments", {**PAY, "amount": 2000}, 409)["detail"]
    assert "senior adjuster" in post(client, "/claims/claims/CLM-4009/money/payments", {**PAY, "amount": 5400}, 409)["detail"]
    done = post(client, "/claims/claims/CLM-4013/money/payments", PAY)
    assert done["payment"]["payment_id"] == "CP-4013-1" and done["payment"]["status"] == "issued" and done["reserves"]["indemnity"] == 845.0
    final = post(client, "/claims/claims/CLM-4013/money/payments", {**PAY, "amount": 800, "payment_type": "final"})
    assert final["reserves"]["indemnity"] == 0 and final["payment"]["reserve_released_by_a_final_payment"] == 45.0
    assert final["totals"]["gross_incurred"] == 1800.0


def test_the_life_of_a_payment(client):
    base = "/claims/claims/CLM-4009/money/payments"
    post(client, f"{base}/CP-4009-1/status", {"status": "voided", "reason": "x", "recorded_by": "Ottilie Marsh"}, 409)  # it has cleared
    post(client, f"{base}/CP-4009-2/status", {"status": "stopped", "recorded_by": "Ottilie Marsh"}, 409)  # no reason
    assert client.post(f"{base}/CP-4009-9/status", headers=H, json={"status": "cleared", "recorded_by": "x"}).status_code == 404
    stopped = post(client, f"{base}/CP-4009-2/status", {"status": "stopped", "reason": "Fee note withdrawn.", "recorded_by": "Ottilie Marsh"})
    assert stopped["reserves"]["expense"] == 600.0 and stopped["totals"]["paid_expense"] == 0
    post(client, f"{base}/CP-4009-2/status", {"status": "cleared", "recorded_by": "Ottilie Marsh"}, 409)


def test_from_reserve_to_payment_recovery_close_and_reopen(client, store):
    claim = "/claims/claims/CLM-4014"
    rec = {"category": "subrogation", "against": "Halewood Vans", "expected_amount": 2000, "reason": "Named in DOC-4014-2.",
           "opened_by": "Piers Lathom"}
    assert "nothing to recover" in post(client, f"{claim}/money/recoveries", rec, 409)["detail"]
    assert "outstanding reserve" in post(client, f"{claim}/close", {"outcome": "paid_in_full", "closed_by": "Ottilie Marsh"}, 409)["detail"]
    paid = post(client, f"{claim}/money/payments", {**PAY, "amount": 4600, "payment_type": "final", "payee": "Rufus Tregarth"})
    assert paid["payment"]["payment_id"] == "CP-4014-2" and paid["totals"]["total_paid"] == 4600.0
    assert "has not cleared" in post(client, f"{claim}/close", {"outcome": "paid_in_full", "closed_by": "Ottilie Marsh"}, 409)["detail"]
    post(client, f"{claim}/money/payments/CP-4014-2/status", {"status": "cleared", "recorded_by": "Ottilie Marsh"})
    opened = post(client, f"{claim}/money/recoveries", rec)
    assert opened["recovery"]["recovery_id"] == "RC-4014-1" and opened["totals"]["recoveries_still_expected"] == 2000.0
    assert post(client, f"{claim}/close", {"outcome": "paid in full", "closed_by": "Ottilie Marsh"})["status"] == "closed"
    assert get(client, "/claims/claims/CLM-4014")["status"] == "closed"
    post(client, f"{claim}/money/reserves", {"cost_type": "expense", "outstanding": 100, "reason": "x", "set_by": "y", "role": "handler"}, 409)
    post(client, f"{claim}/close", {"outcome": "paid_in_full", "closed_by": "Ottilie Marsh"}, 409)
    post(client, f"{claim}/reopen", {"reason": "recovery_received", "note": "Money from the other party.", "reopened_by": "Piers Lathom"})
    post(client, f"{claim}/reopen", {"reason": "recovery_received", "note": "x", "reopened_by": "Piers Lathom"}, 409)
    part = post(client, f"{claim}/money/recoveries/RC-4014-1/receipts", {"amount": 1500, "received_by": "Piers Lathom"})
    assert part["recovery"]["status"] == "open" and part["totals"]["net_incurred"] == 3100.0
    rest = post(client, f"{claim}/money/recoveries/RC-4014-1/receipts", {"amount": 500, "received_by": "Piers Lathom"})
    assert rest["recovery"]["status"] == "closed" and rest["totals"]["recoveries_still_expected"] == 0
    post(client, f"{claim}/money/recoveries/RC-4014-1/receipts", {"amount": 1, "received_by": "Piers Lathom"}, 409)
    kinds = [t["type"] for t in get(client, f"{claim}/money")["transactions"]]
    assert kinds[3:] == ["payment", "recovery_opened", "claim_closed", "claim_reopened", "recovery_received", "recovery_received"]


def test_a_settlement_paid_the_old_way_is_in_the_money_too(client):
    post(client, "/claims/claims/CLM-4013/settlement", {"excluded_lines": []})
    paid = post(client, "/claims/claims/CLM-4013/payments", {"draft_version": 1, "approved_by": "Ottilie Marsh", "role": "handler"})["payment"]
    m = get(client, "/claims/claims/CLM-4013/money")
    assert m["claim_status"] == "closed" and m["totals"]["total_paid"] == paid["amount"] and m["reserves"]["indemnity"] == 0
    assert m["payments"][-1]["payment_type"] == "final"


def test_a_settlement_is_paid_only_by_a_role_with_the_authority(client):
    """CLM-4009's settlement is 5,100.00, which rule HG-5 gives to the senior adjuster: both ways to pay hold to it."""
    draft = post(client, "/claims/claims/CLM-4009/settlement", {"excluded_lines": [
        {"line_id": "DOC-4009-3-L4", "clause": "2.5", "reason": "Underfloor heating is an improvement."}]})["draft"]
    assert draft["amount_payable"] == 5100.0
    body = {"draft_version": draft["version"], "approved_by": "Ottilie Marsh"}
    before = get(client, "/claims/claims/CLM-4009/money")["totals"]["total_paid"]
    assert client.post("/claims/claims/CLM-4009/payments", headers=H, json=body).status_code == 422
    refused = post(client, "/claims/claims/CLM-4009/payments", {**body, "role": "handler"}, 409)
    assert "senior adjuster" in refused["detail"] and get(client, "/claims/claims/CLM-4009/money")["totals"]["total_paid"] == before
    paid = post(client, "/claims/claims/CLM-4009/payments", {**body, "approved_by": "Piers Lathom", "role": "senior adjuster"})
    assert paid["payment"]["amount"] == 5100.0


def test_the_young_driver_deductible_is_taken(client):
    """Motor clause 4.2: a further 300.00 when the driver was under 25 on the date of the loss. CLM-4008's driver was 19."""
    calc = post(client, "/claims/claims/CLM-4008/settlement/calculate", {"excluded_lines": []})
    policy = get(client, "/policy/policies/POL-2008")
    assert calc["deductible_clause"] == "4.1 and 4.2" and calc["young_driver_deductible"] == 300.0
    assert calc["deductible"] == policy["schedule"]["deductible"] + 300.0
    older = post(client, "/claims/claims/CLM-4001/settlement/calculate", {"excluded_lines": []})
    assert older["deductible_clause"] == "4.1" and "young_driver_deductible" not in older
