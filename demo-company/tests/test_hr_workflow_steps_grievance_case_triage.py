"""The workflow of Grievance Case Triage: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read gives every row of
the triage, with the statement, the evidence and a note marked as personal never read, and code writes the reply.
"""
import json

import pytest

from conftest import H
from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               shapes_of, single_message_inputs, step, stops, table_rows)

GT = "grievance-case-triage"
if not has_form(GT):
    pytest.skip("the workflow folder of Grievance Case Triage is not next to this copy of the company", allow_module_level=True)

P = "/people/grievances/%s"
CASES = ("GRV-5801", "GRV-5802", "GRV-5803", "GRV-5804", "GRV-5805", "GRV-5806")


def gt_run(client, grievance_id: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(GT)
    asked = s.find_grievance_id("Triage grievance case %s." % grievance_id)
    got = read(client, P % asked + "/triage")
    args = json.loads(json.dumps(s.save_body(got, asked)))
    saved = save(client, P % asked + "/triages", args)
    return got, args, saved, s.render_reply(got, saved)


def test_gt_every_test_that_sends_one_message_is_a_case_here():
    assert sorted(single_message_inputs(GT)) == sorted(["Triage grievance case %s." % c for c in CASES + ("GRV-5899",)])


@pytest.mark.parametrize("grievance_id", CASES)
def test_gt_a_run_passes_the_checks_of_its_test(client, grievance_id):
    got, args, saved, reply = gt_run(client, grievance_id)
    passes_its_test(client, GT, "Triage grievance case %s." % grievance_id, reply, P % grievance_id + "/triages")
    assert read(client, P % grievance_id + "/triage")["status"] == got["status"]
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


def test_gt_the_summary_quotes_the_officers_line_and_names_the_route(client):
    *_, reply = gt_run(client, "GRV-5802")
    assert reply.splitlines()[1] == ('Grievance GRV-5802: raised by Tamara Keast (EMP-3241), field technician; category '
                                     '"treatment by a manager"; about Cormick Bale (EMP-3050), field maintenance manager; '
                                     'summary as the HR officer wrote it: "how work is allocated in the maintenance crew"; '
                                     'status open.')
    assert ("What the records show: Stage: informal stage. Due: Acknowledgement; Meeting; Outcome. Conflict of interest: "
            "Hearer, each with the system's sentence in its row.") in reply
    *_, args, saved, reply = gt_run(client, "GRV-5803")
    assert args["rows"][-1]["mark"] == "personal data point"
    assert "Personal data point: a note on the case withheld by the system and not used." in reply


def test_gt_a_grievance_that_arrives_by_the_event_is_triaged(client):
    made = client.post("/admin/simulate/grievance-raised", headers=H).json()
    *_, reply = gt_run(client, made["item_id"])
    assert reply.splitlines()[-1].startswith("Proposal: for the employee relations lead")


def test_gt_a_grievance_the_system_does_not_hold_ends_at_the_read(client):
    """Test 8 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get(P % "GRV-5899" + "/triage", headers=H)
    assert answer.status_code == 404 and "GRV-5899" in answer.text and "nothing was saved" in answer.text


@pytest.mark.parametrize("message", shapes_of("grievance_id", "GRV-5801", "Triage grievance case GRV-5801."))
def test_gt_the_first_step_reads_the_id_in_every_shape_a_run_sends(message):
    assert step(GT).find_grievance_id(message) == "GRV-5801"


@pytest.mark.parametrize("message, fault", [("Triage the grievance about the rota.", "It names none."),
                                            ("Compare GRV-5801 with GRV-5802.", "It names GRV-5801, GRV-5802.")])
def test_gt_a_message_without_one_grievance_id_stops_first(message, fault):
    assert fault in stops(step(GT).find_grievance_id, message)


def test_gt_another_grievance_than_the_one_asked_for_stops(client):
    said = stops(step(GT).save_body, read(client, P % "GRV-5801" + "/triage"), "GRV-5802")
    assert said.startswith("The message names GRV-5802 and the grievance that was read is GRV-5801.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the employee relations lead, the formal stage as routed"
    return "is not the one the rows give"


def _specialist_route_dropped(got):
    del got["added_by_the_company"]["rule_measures"][5]
    return "the rows are not the stage, the three last dates"


def _withheld_note_dropped(got):
    del got["added_by_the_company"]["rule_measures"][-1]
    return "the withheld note row does not match"


def _a_weighing_mark(got):
    got["added_by_the_company"]["rule_measures"][0]["standing"] = "credible"
    return 'has the standing "credible"'


def _route_without_the_specialist(got):
    got["added_by_the_company"]["rule_measures"][5]["standing"] = "does not apply"
    return 'the proposal "for the employee relations lead, to the equality case specialist" is not the one the rows give'


@pytest.mark.parametrize("wrong", [_wrong_proposal, _specialist_route_dropped, _withheld_note_dropped, _a_weighing_mark,
                                   _route_without_the_specialist], ids=lambda f: f.__name__.strip("_"))
def test_gt_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "GRV-5803" + "/triage"))
    fault = wrong(got)
    said = stops(step(GT).save_body, got, "GRV-5803")
    assert fault in said and said.endswith("Nothing was triaged or saved."), said
    assert read(client, P % "GRV-5803" + "/triages")["items"] == []


def test_gt_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(GT)
    got, args, saved, _ = gt_run(client, "GRV-5804")
    other = changed(saved)
    other["draft"]["rows"][1]["mark"] = "met"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the triage of grievance GRV-5804 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "The call needs approval by an administrator."})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("grievance_id", ["GRV-5803", "GRV-5805"])
def test_gt_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, grievance_id):
    s = step(GT)
    message = "Triage grievance case %s." % grievance_id
    files = code_files_of(GT)
    assert run(pasted(files["1"], message, {}, as_json)) == grievance_id
    found = run(pasted(files["1"], "", {"trigger.grievance_id": grievance_id}, as_json))
    assert found == grievance_id
    got = read(client, P % grievance_id + "/triage")
    args = json.loads(run(pasted(files["2"], message, {"get_grievance_triage": got, "find_the_grievance": found}, as_json)))
    assert args == s.save_body(got, grievance_id)
    assert json.loads(run(pasted(files["2"], message, {"get_grievance_triage": as_mcp(got), "find_the_grievance": found},
                                 as_json))) == args
    saved = save(client, P % grievance_id + "/triages", args)
    reply = run(pasted(files["3"], message, {"get_grievance_triage": got, "save_grievance_triage": saved}, as_json))
    assert reply == s.render_reply(got, saved)
