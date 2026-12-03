"""The workflow of Job Requisition Check: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read gives every row
of the check, and code writes the reply.
"""
import json

import pytest

from conftest import H
from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               shapes_of, single_message_inputs, step, stops, table_rows)

JR = "job-requisition-check"
if not has_form(JR):
    pytest.skip("the workflow folder of Job Requisition Check is not next to this copy of the company", allow_module_level=True)

P = "/people/requisitions/%s"
CASES = ("REQ-5101", "REQ-5102", "REQ-5103", "REQ-5104", "REQ-5105")


def jr_run(client, requisition_id: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(JR)
    asked = s.find_requisition_id("Check job requisition %s." % requisition_id)
    got = read(client, P % asked + "/check")
    args = json.loads(json.dumps(s.save_body(got, asked)))
    saved = save(client, P % asked + "/checks", args)
    return got, args, saved, s.render_reply(got, saved)


def test_jr_every_test_that_sends_one_message_is_a_case_here():
    assert sorted(single_message_inputs(JR)) == sorted(["Check job requisition %s." % c for c in CASES + ("REQ-5199",)])


@pytest.mark.parametrize("requisition_id", CASES)
def test_jr_a_run_passes_the_checks_of_its_test(client, requisition_id):
    before = read(client, P % requisition_id)
    got, args, saved, reply = jr_run(client, requisition_id)
    passes_its_test(client, JR, "Check job requisition %s." % requisition_id, reply, P % requisition_id + "/checks")
    after = read(client, P % requisition_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]
    assert all(not r[1].startswith("-") for r in table_rows(reply))


def test_jr_the_fairness_point_and_the_control_point_each_take_a_row_and_a_summary_line(client):
    *_, args, saved, reply = jr_run(client, "REQ-5102")
    assert [r["mark"] for r in args["rows"]][-2:] == ["fairness point", "control point"]
    assert len(args["rows"]) == 9
    line = [x for x in reply.splitlines() if x.startswith("Fairness point:")]
    assert line == ["Fairness point: Criterion 3; Control point: requester and approver, as the requisition shows it. "
                    "Each names the record only, and no person is accused."]
    assert "Not met: RQ-3 approver's limit; RQ-4 approver and requester; RQ-5 headcount; RQ-6 criteria" in reply


def test_jr_the_summary_gives_the_requisition_in_the_systems_words(client):
    *_, reply = jr_run(client, "REQ-5101")
    assert reply.splitlines()[1] == ("Job requisition REQ-5101: POS-2101 service planner, ENT-3, CC-127, grade G3, range "
                                     "44,000 to 50,000, 1 position, permanent, a replacement, raised on 16 Oct 2026 at "
                                     "10:00, state approved.")
    assert "What the records show: every rule is met or does not apply." in reply


def test_jr_a_requisition_that_arrives_by_the_event_meets_every_rule(client):
    made = client.post("/admin/simulate/requisition-raised", headers=H).json()
    *_, args, saved, reply = jr_run(client, made["item_id"])
    assert args["proposal"] == "for the HR business partner, every rule met"
    assert reply.splitlines()[-1] == "Proposal: for the HR business partner, every rule met"


def test_jr_a_requisition_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get(P % "REQ-5199" + "/check", headers=H)
    assert answer.status_code == 404
    assert "The people system holds no requisition with that id" in answer.text and "REQ-5199" in answer.text
    assert "nothing was saved" in answer.text


@pytest.mark.parametrize("message", shapes_of("requisition_id", "REQ-5101", "Check job requisition REQ-5101."))
def test_jr_the_first_step_reads_the_id_in_every_shape_a_run_sends(message):
    assert step(JR).find_requisition_id(message) == "REQ-5101"


@pytest.mark.parametrize("message, fault", [("Check the warehouse requisition.", "It names none."),
                                            ("Compare REQ-5101 with REQ-5102.", "It names REQ-5101, REQ-5102.")])
def test_jr_a_message_without_one_requisition_id_stops_first(message, fault):
    assert fault in stops(step(JR).find_requisition_id, message)


def test_jr_another_requisition_than_the_one_asked_for_stops(client):
    said = stops(step(JR).save_body, read(client, P % "REQ-5101" + "/check"), "REQ-5102")
    assert said.startswith("The message names REQ-5102 and the requisition that was read is REQ-5101.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the HR business partner, every rule met"
    return "is not the one the rows give"


def _unknown_mark(got):
    got["added_by_the_company"]["rule_measures"][2]["standing"] = "within"
    return 'has the standing "within"'


def _rule_missing(got):
    del got["added_by_the_company"]["rule_measures"][4]
    return "do not start with RQ-1"


def _control_point_dropped(got):
    del got["added_by_the_company"]["rule_measures"][-1]
    return "the control point row does not match"


def _fairness_point_dropped(got):
    del got["added_by_the_company"]["rule_measures"][7]
    return "RQ-6 is not met and the read holds no fairness point"


def _row_named_by_a_dash(got):
    got["added_by_the_company"]["rule_measures"][7]["item"] = "- criterion 3"
    return "a row has no name"


@pytest.mark.parametrize("wrong", [_wrong_proposal, _unknown_mark, _rule_missing, _control_point_dropped,
                                   _fairness_point_dropped, _row_named_by_a_dash], ids=lambda f: f.__name__.strip("_"))
def test_jr_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "REQ-5102" + "/check"))
    fault = wrong(got)
    said = stops(step(JR).save_body, got, "REQ-5102")
    assert fault in said and said.endswith("Nothing was checked or saved."), said
    assert read(client, P % "REQ-5102" + "/checks")["items"] == []


def test_jr_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(JR)
    got, args, saved, _ = jr_run(client, "REQ-5104")
    other = changed(saved)
    other["draft"]["proposal"] = "for the HR business partner, every rule met"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the check of requisition REQ-5104 was saved" in stops(s.render_reply, got, {"applied": False})
    waits = s.render_reply(got, {"error": "This tool call requires approval by an administrator."})
    assert "Saved: not yet. The draft waits for an administrator's approval." in waits and "Saved: version" not in waits


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("requisition_id", ["REQ-5102", "REQ-5105"])
def test_jr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, requisition_id):
    s = step(JR)
    message = "Check job requisition %s." % requisition_id
    files = code_files_of(JR)
    assert run(pasted(files["1"], message, {}, as_json)) == requisition_id
    found = run(pasted(files["1"], "", {"trigger.requisition_id": requisition_id}, as_json))
    assert found == requisition_id
    got = read(client, P % requisition_id + "/check")
    args = json.loads(run(pasted(files["2"], message, {"get_requisition_check": got, "find_the_requisition": found}, as_json)))
    assert args == s.save_body(got, requisition_id)
    assert json.loads(run(pasted(files["2"], message, {"get_requisition_check": as_mcp(got), "find_the_requisition": found},
                                 as_json))) == args
    saved = save(client, P % requisition_id + "/checks", args)
    reply = run(pasted(files["3"], message, {"get_requisition_check": got, "save_requisition_check": saved}, as_json))
    assert reply == s.render_reply(got, saved)
