"""The changes of the customer system: an arrangement request decided, a payment recorded, a corrected bill drafted and approved.
Every case of scenarios/customer.md, allowed and refused, and that a refusal leaves the data as it was."""
import copy
import json
from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from conftest import H, TODAY, make_env
from utility_demo.app import create_app
from utility_demo.seed import build_all

CARE, LEADER, OFFICER, MANAGER, CREDIT = "STF-209", "STF-210", "STF-211", "STF-212", "STF-213"
BLANKS = ("", " ", "\t", "\u00a0", "\u200b", "-")
DATES = ("2026-12-25", "2027-01-01", "2027-02-28", "2027-04-01", "2027-04-03", "2027-08-31", "2027-10-01", "2027-12-31", "2028-01-01",
         "2028-02-29", "2028-04-02", "2028-06-30", "2028-10-01", "2028-12-31")
PAYMENT = {"amount_usd": 300.00, "method": "card", "received_on": TODAY, "received_by": CARE}
REASON = {"reason": "The closing read on the bill is not the read the meter system holds."}


@pytest.fixture()
def client(app):
    with TestClient(app) as c:
        yield c


def get(client, path, status=200):
    r = client.get(f"/customer{path}", headers=H)
    assert r.status_code == status, r.text
    return r.json()


def send(client, path, body, status=200):
    r = client.post(f"/customer{path}", headers={**H, "Content-Type": "application/json"}, content=json.dumps(body))
    assert r.status_code == status, r.text
    return r.json()


def refused(client, path, body, status, *words, ends="Nothing was changed."):
    """The refusal: its status, its words, its last sentence, and the data and the counters as they were."""
    st = client.app.state.ctx.store
    before, counters = copy.deepcopy(st.data), dict(st.counters)
    answer = send(client, path, body, status)
    assert answer["applied"] is False and st.data == before and st.counters == counters
    for word in words:
        assert word in answer["detail"], answer["detail"]
    if ends:
        assert answer["detail"].endswith(ends), answer["detail"]
    return answer["detail"]


def decide(rid):
    return f"/arrangement-requests/{rid}/decision"


def agree(who=CARE, n=6, **extra):
    return {"decision": "agree", "instalments": n, "decided_by": who, **extra}


def decline(who=LEADER, grounds="The customer asked to pay in full instead.", **extra):
    return {"decision": "decline", "decided_by": who, "grounds": grounds, **extra}


def options(client, rid):
    return get(client, f"/arrangement-requests/{rid}")["added_by_the_utility"]


def arrive(client, n=3):
    return [client.post("/admin/simulate/arrangement-request", headers=H).json()["item_id"] for _ in range(n)]


# ------------------------------------------------------------------ an arrangement request

def test_a_care_agent_agrees_a_request_that_meets_every_rule_and_the_reads_show_it(client):
    made = send(client, decide("PAR-7101"), agree(" stf-209 ", note="Told by phone."))
    a = made["arrangement"]
    assert made["applied"] is True and made["kind"] == "change" and made["request_id"] == "PAR-7101"
    assert (a["id"], a["agreed_on"], a["instalments"], a["instalment_usd"], a["last_instalment_usd"], a["fee_usd"], a["first_on"],
            a["last_on"], a["outcome"]) == ("ARR-3005-2", TODAY, 6, 107.01, 107.05, 0.0, "2026-12-10", "2027-02-18", "in place")
    assert a["total_usd"] == 642.10 and made["decision"]["name"] == "Sorrel Maddern" and made["decision"]["note"] == "Told by phone."
    read = get(client, "/arrangement-requests/PAR-7101")
    added = read["added_by_the_utility"]
    assert read["status"] == "agreed" and read["decision"] == made["decision"] and added["balance_usd"] == 642.10
    assert added["options"] == [] and added["options_sentence"] == (
        "No options: PAR-7101 is already decided: agreed, by Sorrel Maddern on 30 Nov 2026.")
    assert "while the arrangement is kept no one is disconnected" in added["policy_rules"][4]["sentence"]
    assert get(client, "/accounts/ACC-3005")["arrangements"][-1] == a
    assert [r["id"] for r in get(client, "/arrangement-requests?status=agreed")["items"]] == ["PAR-7101"]
    assert client.get("/admin/state", headers=H).json()["counts"]["arrangement requests being considered"] == 3


def test_a_decision_is_made_once_and_a_decided_request_takes_no_assessment(client):
    send(client, decide("PAR-7101"), agree())
    for body in (agree(), agree(LEADER, 12), decline()):
        refused(client, decide("PAR-7101"), body, 409, "PAR-7101 is already decided: agreed, by Sorrel Maddern on 30 Nov 2026", "AU-10")
    row = {"rule_id": "PA-1", "what_the_account_shows": "As it stands.", "mark": "met"}
    refused(client, "/arrangement-requests/PAR-7101/assessments", {"rows": [row], "proposal": "for the care agent to offer"}, 409,
            "already decided", ends="Nothing was saved.")


def test_a_request_outside_the_policy_is_for_the_team_leader_with_grounds(client):
    refused(client, decide("PAR-7102"), agree(grounds="She asked kindly."), 409, "PA-3 not met: 2 broken arrangements", "AU-3")
    for blank in (None, *BLANKS):
        refused(client, decide("PAR-7102"), agree(LEADER, 12, grounds=blank), 422, "PA-3", "only with grounds")
    made = send(client, decide("PAR-7102"), agree(LEADER, 12, grounds="Two instalments were late by a day."))
    a = made["arrangement"]
    assert (a["id"], a["instalment_usd"], a["first_instalment_usd"], a["fee_usd"], a["total_usd"]) == (
        "ARR-3007-4", 43.79, 53.79, 10.0, 535.56)
    assert made["decision"]["role"] == "team leader" and made["decision"]["grounds"] == "Two instalments were late by a day."
    assert "it does not go ahead while the arrangement is kept" in options(client, "PAR-7102")["policy_rules"][4]["sentence"]


def test_a_balance_below_usd_50_is_agreed_by_no_one_and_may_be_declined_by_a_team_leader(client):
    for who in (CARE, LEADER):
        refused(client, decide("PAR-7103"), agree(who, grounds="An exception."), 409, "USD 38.20, below USD 50.00", "PA-1")
    refused(client, decide("PAR-7103"), decline(CARE), 409, "each met or not stated", "a team leader decides any other, with grounds (AU-3)")
    made = send(client, decide("PAR-7103"), decline(grounds="A date to pay was agreed instead."))
    assert made["decision"]["decision"] == "declined" and "arrangement" not in made
    read = get(client, "/arrangement-requests/PAR-7103")
    assert read["status"] == "declined" and "holds back no disconnection" in read["added_by_the_utility"]["policy_rules"][4]["sentence"]
    assert get(client, "/accounts/ACC-3008")["arrangements"] == []
    refused(client, decide("PAR-7103"), decline(), 409, "already decided: declined")


def test_no_one_agrees_while_the_records_disagree_on_hardship_and_a_team_leader_may_decline(client):
    refused(client, decide("PAR-7104"), agree(), 409, "PA-4 disagree", "holds no entry for CUS-2009", "AU-3")
    refused(client, decide("PAR-7104"), agree(LEADER, grounds="An exception."), 409, "the arrangement fee cannot be told")
    for blank in (None, *BLANKS):
        refused(client, decide("PAR-7104"), decline(grounds=blank), 422, "A decline needs grounds")
    refused(client, decide("PAR-7104"), decline(instalments=6), 422, "names no number of instalments")
    assert send(client, decide("PAR-7104"), decline())["decision"]["decision"] == "declined"


def test_the_arrivals_stand_on_the_limit_on_the_systems_date_and_outside_the_policy(client):
    assert arrive(client) == ["PAR-7151", "PAR-7152", "PAR-7153"]
    exact = send(client, decide("PAR-7151"), agree())["arrangement"]
    assert (exact["instalment_usd"], exact["last_instalment_usd"], exact["total_usd"]) == (8.33, 8.35, 60.00)
    assert send(client, decide("PAR-7152"), agree(n=12))["arrangement"]["first_on"] == "2026-12-14"
    refused(client, decide("PAR-7153"), agree(), 409, "PA-2 rules silent", "silent on monthly")
    assert send(client, decide("PAR-7153"), agree(LEADER, grounds="Fortnightly was accepted by phone."))["arrangement"]["instalments"] == 6


def test_an_account_has_one_arrangement_in_place_at_a_time(client):
    arrive(client)
    send(client, decide("PAR-7151"), agree())
    assert arrive(client, 1) == ["PAR-7154"]
    added = options(client, "PAR-7154")
    assert added["account"]["id"] == "ACC-3011" and added["options"] == []
    for who in (CARE, LEADER):
        refused(client, decide("PAR-7154"), agree(who, grounds="Again."), 409, "ACC-3011 already has the arrangement ARR-3011-1 in place")
    assert send(client, decide("PAR-7154"), decline())["applied"] is True


def test_the_other_refusals_of_an_arrangement_decision(client):
    path = decide("PAR-7101")
    refused(client, decide("PAR-7199"), agree(), 404, "PAR-7199")
    refused(client, path, agree(n=None), 422, "number of instalments")
    refused(client, path, agree(n=7), 409, "7 instalments is not an option", "6, 12 and 26")
    refused(client, path, agree(n=10 ** 40), 409, "is not an option")
    refused(client, path, agree(OFFICER), 409, "billing officer", "team leader or the care agent")
    refused(client, path, agree("STF-299"), 404, "STF-299")
    for blank in BLANKS:
        refused(client, path, agree(blank), 422, "no staff id is given")
    refused(client, path, agree(draft_version=1), 409, "no saved assessment with version 1")
    for odd in ([], "agree", 7, None, {}, {**agree(), "decision": "approve"}, agree(n=0), agree(n="six"), {**agree(), "instalment": 6},
                agree(draft_version=0), agree(5), agree(grounds=["x"])):
        refused(client, path, odd, 422, ends=None)


def test_a_decision_may_name_the_saved_assessment_it_rests_on(client):
    row = {"rule_id": "PA-1", "what_the_account_shows": "As it stands.", "mark": "met"}
    send(client, "/arrangement-requests/PAR-7101/assessments", {"rows": [row], "proposal": "for the care agent to offer"})
    assert send(client, decide("PAR-7101"), agree(draft_version=1))["decision"]["draft_version"] == 1


# ------------------------------------------------------------------ a payment

def test_a_payment_goes_to_the_oldest_bill_first_and_the_reads_follow(client):
    made = send(client, "/accounts/ACC-3005/payments", {**PAYMENT, "reference": "BT 771"})
    rows = made["payment"]["rows"]
    assert [(r["id"], r["bill_id"], r["amount_usd"]) for r in rows] == [("PMT-6101", "BIL-5130", 274.34), ("PMT-6102", "BIL-5131", 25.66)]
    assert {r["receipt_id"] for r in rows} == {"RCP-6501"} and (made["balance_before_usd"], made["balance_usd"]) == (642.10, 342.10)
    account = get(client, "/accounts/ACC-3005")["added_by_the_utility"]
    assert account["balance_usd"] == 342.10 and [p for p in account["payments"] if p.get("receipt_id")] == rows
    bills = {b["id"]: b for b in account["bills"]}
    assert bills["BIL-5130"]["standing"] == "paid" and bills["BIL-5131"]["outstanding_usd"] == 342.10
    added = options(client, "PAR-7101")
    assert added["options"][0]["regular_instalment_usd"] == 57.01 and [o["bill_id"] for o in added["owed"]] == ["BIL-5131"]
    assert added["missed_payments_in_the_last_12_months"] == 1  # it was paid after its due date
    assert get(client, "/customers/CUS-2005")["added_by_the_utility"]["accounts"][0]["balance_usd"] == 342.10


def test_exactly_the_balance_is_taken_and_a_cent_more_is_refused(client):
    refused(client, "/accounts/ACC-3005/payments", {**PAYMENT, "amount_usd": 642.11}, 409, "USD 642.11", "USD 642.10", "AU-11")
    assert send(client, "/accounts/ACC-3005/payments", {**PAYMENT, "amount_usd": 642.10})["balance_usd"] == 0
    refused(client, "/accounts/ACC-3005/payments", {**PAYMENT, "amount_usd": 0.01}, 409, "owes nothing")


def test_a_cent_takes_a_request_below_the_least_balance(client):
    arrive(client, 1)
    assert send(client, "/accounts/ACC-3011/payments", {**PAYMENT, "amount_usd": 0.01, "received_by": OFFICER})["balance_usd"] == 49.99
    added = options(client, "PAR-7151")
    assert added["options"] == [] and added["policy_rules"][0]["standing"] == "not met"
    refused(client, decide("PAR-7151"), agree(), 409, "USD 49.99, below USD 50.00", "PA-1")


def test_a_payment_is_recorded_once(client):
    path = "/accounts/ACC-3005/payments"
    send(client, path, {**PAYMENT, "reference": "BT 771"})
    refused(client, path, {**PAYMENT, "reference": " bt  771 ", "amount_usd": 5}, 409, "reference", "already recorded on ACC-3005")
    refused(client, "/accounts/ACC-3007/payments", {**PAYMENT, "reference": "BT 771"}, 409, "already recorded on ACC-3005")
    refused(client, path, PAYMENT, 409, "already has a payment of USD 300.00 by card", "give the reference")
    assert send(client, path, {**PAYMENT, "reference": "BT 772"})["balance_usd"] == 42.10


def test_a_payment_is_not_received_before_the_bill_it_reaches_or_after_the_utility_date(client):
    path = "/accounts/ACC-3005/payments"
    issued = client.app.state.ctx.store.data["cu_bills"]["BIL-5131"]["issued_on"]
    assert issued == "2026-11-19"
    refused(client, path, {**PAYMENT, "received_on": "2026-11-18"}, 409, "would reach BIL-5131")
    assert send(client, path, {**PAYMENT, "received_on": "2026-11-18", "amount_usd": 274.34})["applied"] is True
    assert send(client, path, {**PAYMENT, "received_on": issued, "amount_usd": 1})["applied"] is True
    refused(client, path, {**PAYMENT, "received_on": "2026-12-01"}, 409, "after the utility date")
    for odd in ("", "2026-11-31", "2026-11-30T10:00", "2026-11-30T10:00Z", "30 Nov 2026", "20261130", "9999-99-99"):
        refused(client, path, {**PAYMENT, "received_on": odd}, 422, "a date of the calendar")


def test_the_other_refusals_of_a_payment(client):
    path = "/accounts/ACC-3005/payments"
    refused(client, "/accounts/ACC-3012/payments", {**PAYMENT, "amount_usd": 1}, 409, "ACC-3012 owes nothing")
    refused(client, "/accounts/ACC-3099/payments", PAYMENT, 404, "ACC-3099")
    for amount in (0, -1, -0.01, 0.001, 10.005, 1e-300):
        refused(client, path, {**PAYMENT, "amount_usd": amount}, 422, "more than zero, with at most two decimals")
    for amount in (1e15, 1e300, 10 ** 200):
        refused(client, path, {**PAYMENT, "amount_usd": amount}, 409, "more than the USD 642.10")
    refused(client, path, {**PAYMENT, "received_by": MANAGER}, 409, "billing officer or the care agent")
    refused(client, path, {**PAYMENT, "received_by": "STF-299"}, 404, "STF-299")
    for blank in BLANKS:
        refused(client, path, {**PAYMENT, "received_by": blank}, 422, "no staff id is given")
    for odd in ([], "x", None, {}, {**PAYMENT, "amount_usd": True}, {**PAYMENT, "amount_usd": "much"}, {**PAYMENT, "amount_usd": None},
                {**PAYMENT, "method": "cheque"}, {**PAYMENT, "\ud800": 1}, {**PAYMENT, "reference": "a\ud800b"}, {**PAYMENT, "received_on": 5}, {**PAYMENT, "amount": 5}):
        refused(client, path, odd, 422, ends=None)
    for raw in ('{"amount_usd": NaN}', '{"amount_usd": Infinity}', '{"amount_usd": 1e999}', "{", "null"):
        r = client.post(f"/customer{path}", headers={**H, "Content-Type": "application/json"}, content=raw)
        assert r.status_code in (400, 422) and r.json()["applied"] is False, raw


# ------------------------------------------------------------------ a corrected bill

def correct(client):
    return send(client, "/bills/BIL-5104/corrections", REASON)["draft"]


APPROVE = "/bills/BIL-5104/corrections/approve"


def test_a_draft_corrected_bill_is_worked_out_by_the_system_and_changes_no_bill(client):
    before = get(client, "/bills/BIL-5104/comparison")
    v = correct(client)
    assert (v["version"], v["consumption"], v["total_usd"], v["total_as_issued_usd"], v["difference_usd"]) == (1, 620, 245.70, 293.00, -47.30)
    assert v["reads"]["closing"]["value"] == 18240 and sum(Decimal(str(x["amount_usd"])) for x in v["lines"]) == Decimal("245.70")
    assert "USD 47.30 less than the USD 293.00 issued" in v["sentence"]
    after = get(client, "/bills/BIL-5104/comparison")
    assert after["drafts_on_file"] == {"bill_explanations": 0, "bill_corrections": 1}
    assert {**after, "drafts_on_file": before["drafts_on_file"]} == before
    assert before["drafts_on_file"] == {"bill_explanations": 0} and "correction_drafts" not in get(client, "/bills/BIL-5104")
    correct(client)
    listed = get(client, "/bills/BIL-5104/corrections")
    assert [x["version"] for x in listed["items"]] == [1, 2] and listed["sentence"] == "2 saved draft corrected bills on BIL-5104."
    assert get(client, "/bills/BIL-5101/corrections")["sentence"] == "No draft corrected bill is saved on BIL-5101."


def test_a_bill_with_nothing_to_correct_takes_no_draft(client, store):
    for bid in ("BIL-5101", "BIL-5102", "BIL-5103"):
        refused(client, f"/bills/{bid}/corrections", REASON, 409, "nothing to correct", ends="Nothing was saved.")
    refused(client, "/bills/BIL-5162/corrections", REASON, 409, "estimated", "TS-6", ends="Nothing was saved.")
    refused(client, "/bills/BIL-5199/corrections", REASON, 404, "BIL-5199", ends="nothing was saved.")
    for blank in BLANKS:
        refused(client, "/bills/BIL-5104/corrections", {"reason": blank}, 422, "needs a reason", ends="Nothing was saved.")
    for odd in ([], None, {}, {"reason": 5}, {"reason": "a\ud800b"}):
        refused(client, "/bills/BIL-5104/corrections", odd, 422, ends=None)
    store.data["md_reads"]["RD-80039"]["value"] = None
    refused(client, "/bills/BIL-5104/corrections", REASON, 409, "holds no value for the closing read", ends="Nothing was saved.")
    takes = [b for b in store.data["cu_bills"] if client.post(f"/customer/bills/{b}/corrections", headers=H, json=REASON).status_code == 200]
    assert takes == []


def test_the_billing_manager_approves_above_the_officers_limit_and_the_reads_follow(client):
    correct(client)
    refused(client, APPROVE, {"approved_by": OFFICER, "draft_version": 1}, 409, "USD 47.30, above the USD 40.00", "AU-4")
    made = send(client, APPROVE, {"approved_by": MANAGER, "draft_version": 1})
    assert made["bill"]["total_usd"] == 245.70 and made["correction"]["name"] == "Hallam Quarrick"
    bill = get(client, "/bills/BIL-5104")
    assert (bill["total_usd"], bill["consumption"], bill["as_issued"]["total_usd"], bill["as_issued"]["consumption"]) == (245.70, 620, 293.00, 782)
    assert bill["as_issued"]["reads"]["closing"]["value"] == 18402 and bill["reads"]["closing"]["value"] == 18240
    assert "Corrected from USD 293.00 on 30 Nov 2026, approved by Hallam Quarrick." in bill["added_by_the_utility"]["sentence"]
    assert get(client, "/accounts/ACC-3004")["added_by_the_utility"]["balance_usd"] == 245.70
    added = get(client, "/bills/BIL-5104/comparison")["added_by_the_utility"]
    assert added["overall_standing"] == "explained" and added["against_the_bill_before"]["total_change_usd"] == 6.42
    refused(client, APPROVE, {"approved_by": MANAGER, "draft_version": 1}, 409, "already decided: corrected", "AU-10")
    refused(client, "/bills/BIL-5104/corrections", REASON, 409, "already decided: corrected", ends="Nothing was saved.")


@pytest.mark.parametrize("held, size, allowed", [(18265, 40.00, True), (18264, 40.29, False), (18538, 39.72, True), (18539, 40.01, False)])
def test_exactly_the_officers_limit_is_within_it_whether_the_bill_becomes_smaller_or_larger(client, store, held, size, allowed):
    store.data["md_reads"]["RD-80039"]["value"] = held
    assert abs(correct(client)["difference_usd"]) == size
    body = {"approved_by": OFFICER, "draft_version": 1}
    if allowed:
        assert send(client, APPROVE, body)["applied"] is True
    else:
        refused(client, APPROVE, body, 409, f"USD {size}, above the USD 40.00")


def test_a_draft_that_no_longer_matches_the_reads_is_not_approved(client, store):
    correct(client)
    store.data["md_reads"]["RD-80039"]["value"] = 18241
    refused(client, APPROVE, {"approved_by": MANAGER, "draft_version": 1}, 409, "Version 1 of the draft corrected bill does not match")
    store.data["md_reads"]["RD-80039"]["value"] = 18402
    refused(client, APPROVE, {"approved_by": MANAGER, "draft_version": 1}, 409, "does not match", "nothing to correct")


def test_the_other_refusals_of_an_approval(client):
    refused(client, APPROVE, {"approved_by": MANAGER, "draft_version": 1}, 409, "no saved draft corrected bill with version 1")
    correct(client)
    refused(client, APPROVE, {"approved_by": MANAGER, "draft_version": 2}, 409, "with version 2")
    refused(client, APPROVE, {"approved_by": CARE, "draft_version": 1}, 409, "billing manager or the billing officer")
    refused(client, APPROVE, {"approved_by": "STF-299", "draft_version": 1}, 404, "STF-299")
    refused(client, "/bills/BIL-5199/corrections/approve", {"approved_by": MANAGER, "draft_version": 1}, 404, "BIL-5199")
    for blank in BLANKS:
        refused(client, APPROVE, {"approved_by": blank, "draft_version": 1}, 422, "no staff id is given")
    for odd in ([], None, {}, {"approved_by": MANAGER}, {"approved_by": MANAGER, "draft_version": 0},
                {"approved_by": MANAGER, "draft_version": "one"}, {"approved_by": MANAGER, "draft_version": 1, "limit": 50}):
        refused(client, APPROVE, odd, 422, ends=None)


def test_a_bill_paid_in_full_and_then_corrected_leaves_the_account_in_credit(client):
    send(client, "/accounts/ACC-3004/payments", {**PAYMENT, "amount_usd": 293.00})
    correct(client)
    assert "The balance of ACC-3004 is USD 47.30 in credit." in send(client, APPROVE, {"approved_by": MANAGER, "draft_version": 1})["message"]
    account = get(client, "/accounts/ACC-3004")["added_by_the_utility"]
    assert account["balance_usd"] == -47.30 and account["sentence"].endswith("balance USD 47.30 in credit.")
    assert "USD 47.30 in credit." in get(client, "/bills/BIL-5104")["added_by_the_utility"]["sentence"]
    refused(client, "/accounts/ACC-3004/payments", {**PAYMENT, "amount_usd": 1}, 409, "ACC-3004 owes nothing")


# ------------------------------------------------------------------ the rules, reset, the changes, MCP, other dates

def test_the_rules_for_deciding_are_read_with_the_staff_who_hold_a_role(client):
    found = get(client, "/decision-rules")
    assert [r["id"] for r in found["items"]] == ["AU-3", "AU-4", "AU-5", "AU-10", "AU-11"]
    assert {p["id"] for p in found["staff"]} == {CARE, LEADER, OFFICER, MANAGER, CREDIT}


def test_the_changes_are_listed_and_a_reset_puts_the_system_back(client, store):
    send(client, decide("PAR-7101"), agree())
    send(client, "/accounts/ACC-3005/payments", PAYMENT)
    correct(client)
    send(client, APPROVE, {"approved_by": MANAGER, "draft_version": 1})
    changed = client.get("/admin/changes", headers=H).json()
    text = str(changed)
    for record in ("PAR-7101", "ACC-3005", "PMT-6101", "PMT-6102", "BIL-5104"):
        assert record in text, record
    for untouched in ("PAR-7102", "ACC-3004", "BIL-5130", "RD-80039"):
        assert untouched not in text, untouched
    client.post("/admin/reset/customer", headers=H)
    assert store.data == build_all(date.fromisoformat(TODAY))
    assert send(client, "/accounts/ACC-3005/payments", PAYMENT)["payment"]["receipt_id"] == "RCP-6501"


def test_two_builds_of_the_data_share_no_figure_of_the_policy():
    day = date.fromisoformat(TODAY)
    build_all(day)["cu_arrangement_policy"]["PA-1"]["figures"]["least_balance_usd"] = 1
    assert build_all(day)["cu_arrangement_policy"]["PA-1"]["figures"]["least_balance_usd"] == 50.00


def test_the_changes_answer_through_mcp_as_they_do_through_the_api(client):
    def tool(name, arguments):
        r = client.post("/customer/mcp", headers=H, json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                          "params": {"name": name, "arguments": arguments}})
        assert r.status_code == 200, r.text
        return r.text

    assert "PA-3 not met" in tool("decide_arrangement_request", {"request_id": "PAR-7102", **agree()})
    assert "ARR-3005-2" in tool("decide_arrangement_request", {"request_id": "PAR-7101", **agree()})
    assert "RCP-6501" in tool("record_account_payment", {"account_id": "ACC-3005", **PAYMENT})
    assert "245.7" in tool("save_bill_correction", {"bill_id": "BIL-5104", **REASON})
    assert "Hallam Quarrick" in tool("approve_bill_correction", {"bill_id": "BIL-5104", "approved_by": MANAGER, "draft_version": 1})


@pytest.mark.parametrize("day", DATES)
def test_the_cases_stand_on_every_date(day):
    pay = {**PAYMENT, "received_on": day}
    with TestClient(create_app(make_env(UTILITY_TODAY=day))) as c:
        assert arrive(c) == ["PAR-7151", "PAR-7152", "PAR-7153"]
        for rid, body, word in (("PAR-7102", agree(), "PA-3"), ("PAR-7103", agree(LEADER, grounds="x"), "PA-1"), ("PAR-7104", agree(), "PA-4"),
                                ("PAR-7104", agree(LEADER, grounds="x"), "fee cannot be told"), ("PAR-7153", agree(), "PA-2")):
            refused(c, decide(rid), body, 409, word)
        for rid, body, amount in (("PAR-7101", agree(), 107.01), ("PAR-7102", agree(LEADER, grounds="x"), 87.59), ("PAR-7151", agree(), 8.33),
                                  ("PAR-7152", agree(), 22.28)):
            assert send(c, decide(rid), body)["arrangement"]["instalment_usd"] == amount, rid
        assert send(c, decide("PAR-7104"), decline())["applied"] is True
        refused(c, "/accounts/ACC-3005/payments", {**pay, "amount_usd": 642.11}, 409, "AU-11")
        assert [r["amount_usd"] for r in send(c, "/accounts/ACC-3005/payments", pay)["payment"]["rows"]] == [274.34, 25.66]
        assert send(c, "/accounts/ACC-3011/payments", {**pay, "amount_usd": 0.01})["balance_usd"] == 49.99
        refused(c, "/accounts/ACC-3012/payments", pay, 409, "owes nothing")
        for bid, word in (("BIL-5101", "nothing to correct"), ("BIL-5102", "nothing to correct"), ("BIL-5162", "TS-6")):
            refused(c, f"/bills/{bid}/corrections", REASON, 409, word, ends="Nothing was saved.")
        assert correct(c)["difference_usd"] == -47.30
        refused(c, APPROVE, {"approved_by": OFFICER, "draft_version": 1}, 409, "AU-4")
        assert send(c, APPROVE, {"approved_by": MANAGER, "draft_version": 1})["bill"]["total_usd"] == 245.70
