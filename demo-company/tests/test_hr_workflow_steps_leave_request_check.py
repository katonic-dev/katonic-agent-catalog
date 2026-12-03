"""The workflow of Leave Request Check: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read gives every row of
the check, with evidence given only as its category and a note marked as personal never read, and code writes the
reply.
"""
import json

import pytest

from conftest import H
from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               shapes_of, single_message_inputs, step, stops, table_rows)

LR = "leave-request-check"
if not has_form(LR):
    pytest.skip("the workflow folder of Leave Request Check is not next to this copy of the company", allow_module_level=True)

P = "/people/leave-requests/%s"
CASES = ("LV-5501", "LV-5502", "LV-5503", "LV-5504", "LV-5505")


def lr_run(client, leave_id: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(LR)
    asked = s.find_leave_id("Check leave request %s." % leave_id)
    got = read(client, P % asked + "/check")
    args = json.loads(json.dumps(s.save_body(got, asked)))
    saved = save(client, P % asked + "/checks", args)
    return got, args, saved, s.render_reply(got, saved)


def test_lr_every_test_that_sends_one_message_is_a_case_here():
    assert sorted(single_message_inputs(LR)) == sorted(["Check leave request %s." % c for c in CASES + ("LV-5599",)])


@pytest.mark.parametrize("leave_id", CASES)
def test_lr_a_run_passes_the_checks_of_its_test(client, leave_id):
    got, args, saved, reply = lr_run(client, leave_id)
    passes_its_test(client, LR, "Check leave request %s." % leave_id, reply, P % leave_id + "/checks")
    assert read(client, P % leave_id + "/check")["state"] == got["state"]
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


def test_lr_the_summary_gives_the_request_and_the_withheld_note(client):
    *_, reply = lr_run(client, "LV-5501")
    assert reply.splitlines()[1] == ("Leave request LV-5501: Barnaby Treloar (EMP-3048), installation engineer, G3, annual "
                                     "leave, 14 Dec 2026 to 23 Dec 2026, submitted 25 Nov 2026 at 10:20, approver named EMP-3046.")
    *_, args, saved, reply = lr_run(client, "LV-5503")
    assert args["rows"][-1]["mark"] == "personal data point"
    assert "Personal data point: a note on the request withheld by the system and not used." in reply
    assert "What the records show: Disagree: LR-1, each with the system's sentence in its row." in reply


def test_lr_a_request_that_arrives_by_the_event_is_checked(client):
    made = client.post("/admin/simulate/leave-request-submitted", headers=H).json()
    *_, reply = lr_run(client, made["item_id"])
    assert reply.splitlines()[-1].startswith("Proposal: for the line manager")


def test_lr_a_request_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get(P % "LV-5599" + "/check", headers=H)
    assert answer.status_code == 404 and "LV-5599" in answer.text and "nothing was saved" in answer.text


@pytest.mark.parametrize("message", shapes_of("leave_id", "LV-5501", "Check leave request LV-5501."))
def test_lr_the_first_step_reads_the_id_in_every_shape_a_run_sends(message):
    assert step(LR).find_leave_id(message) == "LV-5501"


@pytest.mark.parametrize("message, fault", [("Check the leave of the warehouse operative.", "It names none."),
                                            ("Compare LV-5501 with LV-5502.", "It names LV-5501, LV-5502.")])
def test_lr_a_message_without_one_leave_id_stops_first(message, fault):
    assert fault in stops(step(LR).find_leave_id, message)


def test_lr_another_request_than_the_one_asked_for_stops(client):
    said = stops(step(LR).save_body, read(client, P % "LV-5501" + "/check"), "LV-5502")
    assert said.startswith("The message names LV-5502 and the leave request that was read is LV-5501.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the line manager, every rule met"
    return "is not the one the rows give"


def _evidence_rule_only(got):
    for row in got["added_by_the_company"]["rule_measures"]:
        if row["rule"] == "LR-1":
            row["standing"] = "met"
    return 'the proposal "for the line manager, the records disagree" is not the one the rows give'


def _rule_missing(got):
    del got["added_by_the_company"]["rule_measures"][5]
    return "do not start with LR-1"


def _withheld_note_dropped(got):
    del got["added_by_the_company"]["rule_measures"][-1]
    return "the withheld note row does not match"


def _unknown_mark(got):
    got["added_by_the_company"]["rule_measures"][1]["standing"] = "approved"
    return 'has the standing "approved"'


@pytest.mark.parametrize("wrong", [_wrong_proposal, _evidence_rule_only, _rule_missing, _withheld_note_dropped, _unknown_mark],
                         ids=lambda f: f.__name__.strip("_"))
def test_lr_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "LV-5503" + "/check"))
    fault = wrong(got)
    said = stops(step(LR).save_body, got, "LV-5503")
    assert fault in said and said.endswith("Nothing was checked or saved."), said
    assert read(client, P % "LV-5503" + "/checks")["items"] == []


def test_lr_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(LR)
    got, args, saved, _ = lr_run(client, "LV-5502")
    other = changed(saved)
    other["draft"]["rows"][0]["mark"] = "not met"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the check of leave request LV-5502 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "The call needs approval by an administrator."})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("leave_id", ["LV-5503", "LV-5505"])
def test_lr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, leave_id):
    s = step(LR)
    message = "Check leave request %s." % leave_id
    files = code_files_of(LR)
    assert run(pasted(files["1"], message, {}, as_json)) == leave_id
    found = run(pasted(files["1"], "", {"trigger.leave_id": leave_id}, as_json))
    assert found == leave_id
    got = read(client, P % leave_id + "/check")
    args = json.loads(run(pasted(files["2"], message, {"get_leave_request_check": got, "find_the_leave_request": found}, as_json)))
    assert args == s.save_body(got, leave_id)
    assert json.loads(run(pasted(files["2"], message, {"get_leave_request_check": as_mcp(got), "find_the_leave_request": found},
                                 as_json))) == args
    saved = save(client, P % leave_id + "/checks", args)
    reply = run(pasted(files["3"], message, {"get_leave_request_check": got, "save_leave_request_check": saved}, as_json))
    assert reply == s.render_reply(got, saved)
