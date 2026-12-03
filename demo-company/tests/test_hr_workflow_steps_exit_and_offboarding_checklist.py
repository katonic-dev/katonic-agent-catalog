"""The workflow of Exit and Offboarding Checklist: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read gives every row of
the check, with what was said at an exit interview and a note marked as personal never read, and code writes the reply.
"""
import json

import pytest

from conftest import H
from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               shapes_of, single_message_inputs, step, stops, table_rows)

OB = "exit-and-offboarding-checklist"
if not has_form(OB):
    pytest.skip("the workflow folder of Exit and Offboarding Checklist is not next to this copy of the company", allow_module_level=True)

P = "/people/leavers/%s"
CASES = ("LVR-5901", "LVR-5902", "LVR-5903", "LVR-5904", "LVR-5905")


def ob_run(client, leaver_id: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(OB)
    asked = s.find_leaver_id("Check offboarding for leaver %s." % leaver_id)
    got = read(client, P % asked + "/offboarding")
    args = json.loads(json.dumps(s.save_body(got, asked)))
    saved = save(client, P % asked + "/offboarding-checks", args)
    return got, args, saved, s.render_reply(got, saved)


def test_ob_every_test_that_sends_one_message_is_a_case_here():
    assert sorted(single_message_inputs(OB)) == sorted(["Check offboarding for leaver %s." % c for c in CASES + ("LVR-5999",)])


@pytest.mark.parametrize("leaver_id", CASES)
def test_ob_a_run_passes_the_checks_of_its_test(client, leaver_id):
    got, args, saved, reply = ob_run(client, leaver_id)
    passes_its_test(client, OB, "Check offboarding for leaver %s." % leaver_id, reply, P % leaver_id + "/offboarding-checks")
    assert read(client, P % leaver_id + "/offboarding")["employee_id"] == got["employee_id"]
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


def test_ob_the_summary_gives_the_leaver_and_names_the_control_point(client):
    *_, reply = ob_run(client, "LVR-5903")
    assert reply.splitlines()[1] == ("Leaver LVR-5903: Jowan Sleeman (EMP-3261), yard operative, G1, reason as the record words "
                                     "it: resigned, last day 27 Nov 2026. The last day was 27 Nov 2026.")
    assert "Personal data point: a note on the leaver record withheld by the system and not used." in reply
    *_, args, saved, reply = ob_run(client, "LVR-5902")
    assert args["rows"][-1]["mark"] == "control point"
    assert "Control point: final statement marked ready, as the final statement shows it." in reply


def test_ob_a_leaver_who_arrives_by_the_event_is_checked(client):
    made = client.post("/admin/simulate/leaver-recorded", headers=H).json()
    *_, reply = ob_run(client, made["item_id"])
    assert reply.splitlines()[-1].startswith("Proposal: for the HR operations officer")


def test_ob_a_leaver_the_system_does_not_hold_ends_at_the_read(client):
    """Test 7 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get(P % "LVR-5999" + "/offboarding", headers=H)
    assert answer.status_code == 404 and "LVR-5999" in answer.text and "nothing was saved" in answer.text


@pytest.mark.parametrize("message", shapes_of("leaver_id", "LVR-5901", "Check offboarding for leaver LVR-5901."))
def test_ob_the_first_step_reads_the_id_in_every_shape_a_run_sends(message):
    assert step(OB).find_leaver_id(message) == "LVR-5901"


@pytest.mark.parametrize("message, fault", [("Check the leaver from the warehouse.", "It names none."),
                                            ("Compare LVR-5901 with LVR-5902.", "It names LVR-5901, LVR-5902.")])
def test_ob_a_message_without_one_leaver_id_stops_first(message, fault):
    assert fault in stops(step(OB).find_leaver_id, message)


def test_ob_another_leaver_than_the_one_asked_for_stops(client):
    said = stops(step(OB).save_body, read(client, P % "LVR-5901" + "/offboarding"), "LVR-5902")
    assert said.startswith("The message names LVR-5902 and the leaver that was read is LVR-5901.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the HR operations officer, on track for the last day"
    return "is not the one the rows give"


def _control_point_dropped(got):
    del got["added_by_the_company"]["rule_measures"][-1]
    return 'the proposal "for the HR operations officer, hold the final statement" is not the one the rows give'


def _access_missing(got):
    rows = got["added_by_the_company"]["rule_measures"]
    rows[:] = [r for r in rows if r["rule"] != "OB-5"]
    return "the rows are not the notice, the holiday"


def _returned_marked_verified(got):
    got["added_by_the_company"]["rule_measures"][3]["standing"] = "verified"
    return 'has the standing "verified"'


def _withheld_note_without_a_note(got):
    got["added_by_the_company"]["rule_measures"].append(
        {"item": "Note on the leaver record", "rule": "OB-9", "standing": "personal data point",
         "sentence": "1 note withheld.", "source": "the leaver record"})
    return "the withheld note row does not match"


@pytest.mark.parametrize("wrong", [_wrong_proposal, _control_point_dropped, _access_missing, _returned_marked_verified,
                                   _withheld_note_without_a_note], ids=lambda f: f.__name__.strip("_"))
def test_ob_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "LVR-5902" + "/offboarding"))
    fault = wrong(got)
    said = stops(step(OB).save_body, got, "LVR-5902")
    assert fault in said and said.endswith("Nothing was checked or saved."), said
    assert read(client, P % "LVR-5902" + "/offboarding-checks")["items"] == []


def test_ob_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(OB)
    got, args, saved, _ = ob_run(client, "LVR-5904")
    other = changed(saved)
    other["draft"]["rows"][1]["mark"] = "met"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the check of leaver LVR-5904 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "The call needs approval by an administrator."})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("leaver_id", ["LVR-5903", "LVR-5905"])
def test_ob_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, leaver_id):
    s = step(OB)
    message = "Check offboarding for leaver %s." % leaver_id
    files = code_files_of(OB)
    assert run(pasted(files["1"], message, {}, as_json)) == leaver_id
    found = run(pasted(files["1"], "", {"trigger.leaver_id": leaver_id}, as_json))
    assert found == leaver_id
    got = read(client, P % leaver_id + "/offboarding")
    args = json.loads(run(pasted(files["2"], message, {"get_offboarding_check": got, "find_the_leaver": found}, as_json)))
    assert args == s.save_body(got, leaver_id)
    assert json.loads(run(pasted(files["2"], message, {"get_offboarding_check": as_mcp(got), "find_the_leaver": found},
                                 as_json))) == args
    saved = save(client, P % leaver_id + "/offboarding-checks", args)
    reply = run(pasted(files["3"], message, {"get_offboarding_check": got, "save_offboarding_check": saved}, as_json))
    assert reply == s.render_reply(got, saved)
