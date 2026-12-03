"""The workflow of Expense Claim Review: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the payables system's read gives every
line and check with its standing and sentence, and code writes the review.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused, run,
                                    save, shapes, skip_unless, step, stopped, the_test)

EC = "expense-claim-review"
skip_unless(EC)

P = "/payables/expense-claims/%s"
RIGHT = ("EXP-7501", "EXP-7502", "EXP-7503", "EXP-7504", "EXP-7505", "EXP-7513")


def ec_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(EC)
    asked = s.find_claim_id(message)
    case = s.checked_read(read(client, P % asked + "/review"), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, P % asked + "/reviews", args, ("claim_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("claim_id", RIGHT)
def test_ec_a_run_passes_the_checks_of_its_test(client, claim_id):
    message = "Review expense claim %s." % claim_id
    test = the_test(EC, message)
    before = read(client, P % claim_id + "/review")
    case, args, saved, reply = ec_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], P % claim_id + "/reviews") == []
    after = read(client, P % claim_id + "/review")
    assert {k: after[k] for k in ("state", "lines", "approved_on", "paid_on")} == {k: before[k] for k in ("state", "lines", "approved_on", "paid_on")}
    assert all(r["line_or_check"] and not r["line_or_check"].startswith("-") for r in args["rows"])


def test_ec_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(EC)}
    assert sent == {"Review expense claim %s." % c for c in RIGHT + ("EXP-7599",)}


def test_ec_two_control_points_each_have_a_row_and_the_summary_names_both(client):
    *_, args, saved, reply = ec_run(client, "Review expense claim EXP-7503.")
    assert [r["line_or_check"] for r in args["rows"] if r["mark"] == "control point"] == ["Approver", "Split check"]
    assert "Control point: Approver: The approver named is Viggo Larkspur (EMP-3036), the claimant" in args["summary"]


def test_ec_two_amounts_are_both_given_and_neither_is_chosen(client):
    *_, args, saved, reply = ec_run(client, "Review expense claim EXP-7504.")
    rows = [r for r in args["rows"] if r["mark"] == "disagree"]
    assert len(rows) == 1 and "USD 190.00" in rows[0]["what_the_records_show"] and "USD 214.00" in rows[0]["what_the_records_show"]
    assert "neither is chosen" in args["summary"]


def test_ec_a_claim_the_system_does_not_hold_ends_at_the_read(client):
    status, said = refused(client, P % "EXP-7599" + "/review")
    assert status == 404 and "EXP-7599" in said
    assert failures(said, the_test(EC, "Review expense claim EXP-7599.")["checks"]) == []


@pytest.mark.parametrize("message", shapes("claim_id", "EXP-7501", "Review expense claim EXP-7501."))
def test_ec_the_first_step_reads_every_shape_of_the_input(message):
    assert step(EC).find_claim_id(message) == "EXP-7501"


@pytest.mark.parametrize("message, fault", [("Review the expense claim of Viggo Larkspur.", "It names none."),
                                            ("Compare EXP-7503 with EXP-7513.", "It names EXP-7503, EXP-7513.")])
def test_ec_a_message_without_one_claim_id_stops_first(message, fault):
    assert fault in stopped(step(EC).find_claim_id, message)


def test_ec_the_arrival_starts_a_run_from_its_item_id(client):
    made = client.post("/admin/simulate/expense-claim", headers=H).json()
    *_, args, saved, reply = ec_run(client, made["item_id"])
    assert args["proposal"] == "for the expenses team lead, within policy" and saved["applied"] is True


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="EXP-7502"), "The message names EXP-7501 and the claim that was read is EXP-7502."),
    (lambda c: c["added_by_the_company"].pop("claimant"), "lacks claimant"),
    (lambda c: c["added_by_the_company"]["rule_measures"].pop(), "not a row for each line, then the approver and the split check"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the expenses team lead, a control point first"),
     "and its rows give 'for the expenses team lead, within policy'"),
])
def test_ec_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, P % "EXP-7501" + "/review"))
    change(case)
    assert fault in stopped(step(EC).checked_read, case, "EXP-7501")


def test_ec_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(EC)
    case, args, saved, _ = ec_run(client, "Review expense claim EXP-7501.")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the review of EXP-7501 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("claim_id", ["EXP-7502", "EXP-7503"])
def test_ec_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, claim_id):
    s = step(EC)
    message = "Review expense claim %s." % claim_id
    files = code_files_of(EC)
    assert run(pasted(files["1"], "", {"trigger.claim_id": claim_id}, as_json)) == claim_id
    found = run(pasted(files["1"], message, {"trigger.claim_id": claim_id}, as_json))
    assert found == claim_id
    case = read(client, P % claim_id + "/review")
    args = json.loads(run(pasted(files["2"], message, {"get_expense_claim_review": case, "find_the_claim": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, claim_id))
    saved = save(client, P % claim_id + "/reviews", args, ("claim_id",))
    reply = run(pasted(files["3"], message, {"get_expense_claim_review": case, "save_expense_claim_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
