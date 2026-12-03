"""The workflow of Goodwill Credit Check: its code steps, held to this company at company date 2026-11-30.

The helpers are in service_workflow_steps.py. The workflow has no model step: the system's read gives every row with its
standing and sentence, and code writes the draft.
"""
import copy
import json

import pytest

from service_workflow_steps import (check_every_code_step_holds_the_step_file, check_the_workflow_readme, code_files_of,
                                    failures, one_message_tests, pasted, read, record_holds, refused, run, save, shapes,
                                    skip_unless, step, stopped, the_test)

GW = "goodwill-credit-check"
skip_unless(GW)

RIGHT = ["GWC-4851", "GWC-4852", "GWC-4853", "GWC-4854", "GWC-4855", "GWC-4856"]
MESSAGE = "Check the goodwill credit %s."


def path(credit: str) -> str:
    return "/support/goodwill-credits/%s/check" % credit


def drafts(credit: str) -> str:
    return "/support/goodwill-credits/%s/checks" % credit


def gw_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(GW)
    credit = s.find_credit(message)
    case = s.checked_read(read(client, path(credit)), credit)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts(credit), args, ("credit_id",))
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("credit", RIGHT)
def test_gw_a_run_passes_the_checks_of_its_test(client, credit):
    message = MESSAGE % credit
    test = the_test(GW, message)
    before = read(client, path(credit))
    case, args, saved, reply = gw_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts(credit)) == []
    after = read(client, path(credit))
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert [r["check"] for r in args["rows"]] == ["Proposer's limit", "Customer's 365 days", "Reason", "Ticket"]


def test_gw_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(GW)}
    assert sent == {MESSAGE % g for g in RIGHT + ["GWC-4899"]}


def test_gw_a_credit_the_system_does_not_hold_ends_at_the_read(client):
    status, said = refused(client, path(step(GW).find_credit(MESSAGE % "GWC-4899")))
    assert status == 404 and "GWC-4899" in said
    assert failures(said, the_test(GW, MESSAGE % "GWC-4899")["checks"]) == []


def test_gw_a_credit_already_given_ends_at_the_read(client):
    status, said = refused(client, path("GWC-4841"))
    assert status == 409 and "only a proposed credit is checked" in said


@pytest.mark.parametrize("message", shapes("credit", "GWC-4853", MESSAGE % "GWC-4853") + ["credit: gwc-4853"])
def test_gw_the_first_step_reads_every_shape_of_the_input(message):
    assert step(GW).find_credit(message) == "GWC-4853"


@pytest.mark.parametrize("message, fault", [("Check the credit for Quenby.", "It names none."),
                                            ("Compare GWC-4851 with GWC-4852.", "It names GWC-4851, GWC-4852.")])
def test_gw_a_message_without_one_credit_stops_first(message, fault):
    assert fault in stopped(step(GW).find_credit, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="GWC-4852"), "The message names GWC-4853 and the record that was read is GWC-4852."),
    (lambda c: c["added_by_the_company"].pop("head_sentence"), "lacks head_sentence"),
    (lambda c: c.pop("amount"), "lacks amount"),
    (lambda c: c["added_by_the_company"]["rule_measures"][1].update(standing="too much"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the team leader, within the limits"), "and its rows give"),
])
def test_gw_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, path("GWC-4853")))
    change(case)
    assert fault in stopped(step(GW).checked_read, case, "GWC-4853")


def test_gw_a_well_formed_wrong_read_is_not_caught():
    """The limit of a form with no second opinion: a read whose marks are wrong and agree with each other and with its
    proposal hangs together, and code passes it."""
    s = step(GW)
    case = {"id": "GWC-4853", "customer_id": "CUS-616", "amount": 300.0, "added_by_the_company": {
        "head_sentence": "A credit.", "proposal_the_rules_give": "for the team leader, within the limits",
        "rule_measures": [{"item": "Customer's 365 days", "rule": "GW-2", "standing": "within", "sentence": "USD 0.00."}]}}
    assert s.save_body(s.checked_read(case, "GWC-4853"))["proposal"] == "for the team leader, within the limits"


def test_gw_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(GW)
    case, args, saved, _ = gw_run(client, MESSAGE % "GWC-4852")
    changed = copy.deepcopy(saved)
    changed["draft"]["proposal"] = "for the team leader, within the limits"
    assert "does not hold the" in stopped(s.render_reply, case, changed)
    assert "was saved. No reply was written." in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


def test_gw_the_code_files_hold_the_step_file_and_the_readme_names_them():
    check_every_code_step_holds_the_step_file(GW)
    check_the_workflow_readme(GW)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("credit", ["GWC-4854", "GWC-4855"])
def test_gw_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, credit):
    s = step(GW)
    message = MESSAGE % credit
    files = code_files_of(GW)
    assert run(pasted(files["1"], "", {"trigger.credit": credit}, as_json)) == credit
    found = run(pasted(files["1"], message, {"trigger.credit": credit}, as_json))
    assert found == credit
    case = read(client, path(credit))
    args = json.loads(run(pasted(files["2"], message, {"get_goodwill_credit_check": case, "find_the_credit": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, credit))
    saved = save(client, drafts(credit), args, ("credit_id",))
    reply = run(pasted(files["3"], message, {"get_goodwill_credit_check": case,
                                              "save_goodwill_credit_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
