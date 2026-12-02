"""The workflow of Payroll Change Review: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the payroll system's read gives every row of
the review, with a personal reason given only as its category and a note marked as personal never read, and code
writes the reply.
"""
import json

import pytest

from conftest import H
from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               shapes_of, single_message_inputs, step, stops, table_rows)

PC = "payroll-change-review"
if not has_form(PC):
    pytest.skip("the workflow folder of Payroll Change Review is not next to this copy of the company", allow_module_level=True)

P = "/payroll/payroll-changes/%s"
CASES = ("PCH-6101", "PCH-6102", "PCH-6103", "PCH-6104", "PCH-6105")


def pc_run(client, change_id: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(PC)
    asked = s.find_change_id("Review payroll change %s." % change_id)
    got = read(client, P % asked + "/review")
    args = json.loads(json.dumps(s.save_body(got, asked)))
    saved = save(client, P % asked + "/reviews", args)
    return got, args, saved, s.render_reply(got, saved)


def test_pc_every_test_that_sends_one_message_is_a_case_here():
    assert sorted(single_message_inputs(PC)) == sorted(["Review payroll change %s." % c for c in CASES + ("PCH-6199",)])


@pytest.mark.parametrize("change_id", CASES)
def test_pc_a_run_passes_the_checks_of_its_test(client, change_id):
    got, args, saved, reply = pc_run(client, change_id)
    passes_its_test(client, PC, "Review payroll change %s." % change_id, reply, P % change_id + "/reviews")
    assert read(client, P % change_id + "/review")["state"] == got["state"]
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


def test_pc_the_summary_gives_the_change_and_names_the_control_point(client):
    *_, reply = pc_run(client, "PCH-6101")
    assert reply.splitlines()[1] == ("Payroll change PCH-6101: Jonah Kilbride (EMP-3040), account manager, G4, base salary from "
                                     "54,000.00 to 57,600.00 (yearly), effective 1 Oct 2026, received 20 Nov 2026 at 18:00, "
                                     "submitted by Freya Tullock (EMP-3016), HR officer, approver named Saskia Brandreth "
                                     "(EMP-3039), sales director.")
    *_, args, saved, reply = pc_run(client, "PCH-6102")
    assert args["rows"][-1]["mark"] == "control point"
    assert "Control point: approver, as the change shows it. The record only, and no person is accused." in reply
    *_, args, saved, reply = pc_run(client, "PCH-6105")
    assert args["rows"][-1]["mark"] == "personal data point" and "family" not in args["summary"]


def test_pc_a_change_that_arrives_by_the_event_is_reviewed(client):
    made = client.post("/admin/simulate/payroll-change-submitted", headers=H).json()
    *_, reply = pc_run(client, made["item_id"])
    assert reply.splitlines()[-1].startswith("Proposal: ")


def test_pc_a_change_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get(P % "PCH-6199" + "/review", headers=H)
    assert answer.status_code == 404 and "PCH-6199" in answer.text and "nothing was saved" in answer.text


@pytest.mark.parametrize("message", shapes_of("change_id", "PCH-6101", "Check payroll change PCH-6101."))
def test_pc_the_first_step_reads_the_id_in_every_shape_a_run_sends(message):
    assert step(PC).find_change_id(message) == "PCH-6101"


@pytest.mark.parametrize("message, fault", [("Review the warehouse manager's raise.", "It names none."),
                                            ("Compare PCH-6101 with PCH-6102.", "It names PCH-6101, PCH-6102.")])
def test_pc_a_message_without_one_change_id_stops_first(message, fault):
    assert fault in stops(step(PC).find_change_id, message)


def test_pc_another_change_than_the_one_asked_for_stops(client):
    said = stops(step(PC).save_body, read(client, P % "PCH-6101" + "/review"), "PCH-6102")
    assert said.startswith("The message names PCH-6102 and the payroll change that was read is PCH-6101.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the payroll officer, ready for the payroll"
    return "is not the one the rows give"


def _control_point_dropped(got):
    del got["added_by_the_company"]["rule_measures"][-1]
    return "PC-5 is not met and the read holds no control point"


def _rule_missing(got):
    del got["added_by_the_company"]["rule_measures"][5]
    return "do not start with PC-1"


def _approver_cleared_but_point_kept(got):
    got["added_by_the_company"]["rule_measures"][4]["standing"] = "met"
    return "PC-5 is met and the read holds a control point"


def _unknown_mark(got):
    got["added_by_the_company"]["rule_measures"][0]["standing"] = "over the band"
    return 'has the standing "over the band"'


@pytest.mark.parametrize("wrong", [_wrong_proposal, _control_point_dropped, _rule_missing, _approver_cleared_but_point_kept, _unknown_mark],
                         ids=lambda f: f.__name__.strip("_"))
def test_pc_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "PCH-6102" + "/review"))
    fault = wrong(got)
    said = stops(step(PC).save_body, got, "PCH-6102")
    assert fault in said and said.endswith("Nothing was reviewed or saved."), said
    assert read(client, P % "PCH-6102" + "/reviews")["items"] == []


def test_pc_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(PC)
    got, args, saved, _ = pc_run(client, "PCH-6102")
    other = changed(saved)
    other["draft"]["rows"][0]["mark"] = "met"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the review of payroll change PCH-6102 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "The call needs approval by an administrator."})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("change_id", ["PCH-6103", "PCH-6105"])
def test_pc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, change_id):
    s = step(PC)
    message = "Review payroll change %s." % change_id
    files = code_files_of(PC)
    assert run(pasted(files["1"], message, {}, as_json)) == change_id
    found = run(pasted(files["1"], "", {"trigger.change_id": change_id}, as_json))
    assert found == change_id
    got = read(client, P % change_id + "/review")
    args = json.loads(run(pasted(files["2"], message, {"get_payroll_change_review": got, "find_the_payroll_change": found}, as_json)))
    assert args == s.save_body(got, change_id)
    assert json.loads(run(pasted(files["2"], message, {"get_payroll_change_review": as_mcp(got), "find_the_payroll_change": found},
                                 as_json))) == args
    saved = save(client, P % change_id + "/reviews", args)
    reply = run(pasted(files["3"], message, {"get_payroll_change_review": got, "save_payroll_change_review": saved}, as_json))
    assert reply == s.render_reply(got, saved)
