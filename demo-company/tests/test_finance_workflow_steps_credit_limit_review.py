"""The workflow of Credit Limit Review: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the receivables system's read gives every
check with its standing and sentence, and code writes the review.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused, run,
                                    save, shapes, skip_unless, step, stopped, the_test)

CL = "credit-limit-review"
skip_unless(CL)

R = "/receivables/customers/%s"
RIGHT = ("CUS-601", "CUS-602", "CUS-603", "CUS-604", "CUS-605")


def cl_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(CL)
    asked = s.find_customer_id(message)
    case = s.checked_read(read(client, R % asked + "/credit-review"), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, R % asked + "/credit-reviews", args, ("customer_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("customer_id", RIGHT)
def test_cl_a_run_passes_the_checks_of_its_test(client, customer_id):
    message = "Review credit limit request for %s." % customer_id
    test = the_test(CL, message)
    before = read(client, R % customer_id + "/credit-review")
    case, args, saved, reply = cl_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], R % customer_id + "/credit-reviews") == []
    after = read(client, R % customer_id + "/credit-review")
    assert after["state"] == "open" and after["limit_on_file"] == before["limit_on_file"]
    assert len(args["rows"]) == 9 and all(r["check"] and not r["check"].startswith("-") for r in args["rows"])


def test_cl_every_test_a_workflow_can_run_is_run_here():
    """Every one-message test of tests.yaml with the company connected is one of the runs of this file."""
    sent = {t["input"] for t in one_message_tests(CL)}
    ran = {"Review credit limit request for %s." % c for c in RIGHT + ("CUS-606", "CUS-699")}
    assert sent == ran


def test_cl_a_control_point_has_a_row_of_its_own_and_a_line_of_the_summary(client):
    *_, args, saved, reply = cl_run(client, "Review credit limit request for CUS-603.")
    rows = [r for r in args["rows"] if r["mark"] == "control point"]
    assert [r["check"] for r in rows] == ["Approver"]
    assert "Control point: Approver (CR-5) on CLR-9503: Halla Prothero (EMP-3012)" in args["summary"]


def test_cl_two_balances_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = cl_run(client, "Review credit limit request for CUS-604.")
    row = [r for r in args["rows"] if r["mark"] == "disagree"][0]
    assert row["check"] == "Balance" and "USD 21,500.00" in row["what_the_records_show"] and "USD 12,000.00" in row["what_the_records_show"]
    assert "neither is chosen" in args["summary"]


def test_cl_a_customer_with_no_open_request_stops_with_the_systems_sentence(client):
    """The test of CUS-606: the read answers with the system's sentence, step 4 stops with it, and nothing is saved."""
    s = step(CL)
    said = stopped(s.checked_read, read(client, R % "CUS-606" + "/credit-review"), "CUS-606")
    assert said == "No credit limit request is open for CUS-606. Nothing was reviewed or saved."
    assert failures(said, the_test(CL, "Review credit limit request for CUS-606.")["checks"]) == []


def test_cl_a_customer_the_register_does_not_hold_ends_at_the_read(client):
    """The test of CUS-699: the Tool step's read fails with the system's own words, and the run ends before any save."""
    status, said = refused(client, R % "CUS-699" + "/credit-review")
    assert status == 404 and "CUS-699" in said
    assert failures(said, the_test(CL, "Review credit limit request for CUS-699.")["checks"]) == []


@pytest.mark.parametrize("message", shapes("customer_id", "CUS-601", "Review credit limit request for CUS-601."))
def test_cl_the_first_step_reads_every_shape_of_the_input(message):
    assert step(CL).find_customer_id(message) == "CUS-601"


@pytest.mark.parametrize("message, fault", [("Review the credit limit request of Brightwell.", "It names none."),
                                            ("Compare CUS-601 with CUS-602.", "It names CUS-601, CUS-602.")])
def test_cl_a_message_without_one_customer_id_stops_first(message, fault):
    assert fault in stopped(step(CL).find_customer_id, message)


def test_cl_the_arrival_starts_a_run_from_its_message(client):
    """The arrival's item id is the request's id; its message names the customer, which is what step 2 takes."""
    made = client.post("/admin/simulate/credit-limit-request", headers=H).json()
    assert made["item_id"].startswith("CLR-") and step(CL).find_customer_id(made["message"]) == "CUS-640"
    *_, args, saved, reply = cl_run(client, made["message"])
    assert args["proposal"] == "for the credit controller, every rule met" and saved["applied"] is True


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(customer_id="CUS-602"), "The message names CUS-601 and the customer that was read is CUS-602."),
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"].reverse(), "not the nine checks in the system's order"),
    (lambda c: c["added_by_the_company"]["rule_measures"][1].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the credit controller, a control point first"),
     "and its rows give 'for the credit controller, every rule met'"),
])
def test_cl_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, R % "CUS-601" + "/credit-review"))
    change(case)
    assert fault in stopped(step(CL).checked_read, case, "CUS-601")


def test_cl_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CL)
    case, args, saved, _ = cl_run(client, "Review credit limit request for CUS-601.")
    changed = copy.deepcopy(saved)
    changed["draft"]["proposal"] = "for the credit controller, rules not met to weigh"
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the review of CLR-9501 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("customer_id", ["CUS-601", "CUS-604"])
def test_cl_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, customer_id):
    s = step(CL)
    message = "Review credit limit request for %s." % customer_id
    files = code_files_of(CL)
    assert run(pasted(files["1"], "", {"trigger.customer_id": customer_id}, as_json)) == customer_id
    found = run(pasted(files["1"], message, {"trigger.customer_id": customer_id}, as_json))
    assert found == customer_id
    case = read(client, R % customer_id + "/credit-review")
    args = json.loads(run(pasted(files["2"], message, {"get_credit_limit_review": case, "find_the_customer": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, customer_id))
    saved = save(client, R % customer_id + "/credit-reviews", args, ("customer_id",))
    reply = run(pasted(files["3"], message, {"get_credit_limit_review": case, "save_credit_limit_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
