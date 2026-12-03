"""The workflow of Promotion Case Preparation: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read gives every row of the
case, with a formal warning's detail and a note marked as personal never read, and code writes the reply.
"""
import json

import pytest

from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               shapes_of, single_message_inputs, step, stops, table_rows)

PM = "promotion-case-preparation"
if not has_form(PM):
    pytest.skip("the workflow folder of Promotion Case Preparation is not next to this copy of the company", allow_module_level=True)

P = "/people/promotion-nominations/%s"
CASES = ("PRN-5601", "PRN-5602", "PRN-5603", "PRN-5604", "PRN-5605")
MESSAGE = "Prepare the promotion case for nomination %s."


def pm_run(client, nid: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(PM)
    asked = s.find_nomination_id(MESSAGE % nid)
    got = read(client, P % asked + "/case")
    args = json.loads(json.dumps(s.save_body(got, asked)))
    saved = save(client, P % asked + "/cases", args)
    return got, args, saved, s.render_reply(got, saved)


def test_pm_every_test_that_sends_one_message_is_a_case_here():
    assert sorted(single_message_inputs(PM)) == sorted(MESSAGE % c for c in CASES + ("PRN-5699",))


@pytest.mark.parametrize("nid", CASES)
def test_pm_a_run_passes_the_checks_of_its_test(client, nid):
    got, args, saved, reply = pm_run(client, nid)
    passes_its_test(client, PM, MESSAGE % nid, reply, P % nid + "/cases")
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


def test_pm_the_summary_gives_the_case_sentence_and_the_withheld_note(client):
    got, args, saved, reply = pm_run(client, "PRN-5601")
    assert reply.splitlines()[1] == got["added_by_the_company"]["case_sentence"]
    *_, args, saved, reply = pm_run(client, "PRN-5604")
    assert args["rows"][-1]["mark"] == "personal data point"
    assert "Personal data point: a note on the nomination withheld by the system and not used." in reply
    assert "What the records show: Cannot tell: PM-3 performance ratings; PM-4 mandatory training, each with" in reply


def test_pm_a_nomination_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get(P % "PRN-5699" + "/case", headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "PRN-5699" in answer.text and "nothing was saved" in answer.text


@pytest.mark.parametrize("message", shapes_of("nomination_id", "PRN-5601", MESSAGE % "PRN-5601"))
def test_pm_the_first_step_reads_the_id_in_every_shape_a_run_sends(message):
    assert step(PM).find_nomination_id(message) == "PRN-5601"


@pytest.mark.parametrize("message, fault", [("Prepare the promotion case for the driver.", "It names none."),
                                            ("Compare PRN-5601 with PRN-5602.", "It names PRN-5601, PRN-5602.")])
def test_pm_a_message_without_one_id_stops_first(message, fault):
    assert fault in stops(step(PM).find_nomination_id, message)


def test_pm_another_nomination_than_the_one_asked_for_stops(client):
    said = stops(step(PM).save_body, read(client, P % "PRN-5601" + "/case"), "PRN-5602")
    assert said.startswith("The message names PRN-5602 and the nomination that was read is PRN-5601.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the promotion panel, every criterion met"
    return "is not the one the rows give"


def _disagree_read_as_met(got):
    for row in got["added_by_the_company"]["rule_measures"]:
        if row["rule"] == "PM-2":
            row["standing"] = "met"
    return 'the proposal "for the line manager, the records disagree" is not the one the rows give'


def _criterion_missing(got):
    del got["added_by_the_company"]["rule_measures"][4]
    return "do not start with PM-1"


def _withheld_note_added(got):
    got["notes_withheld"] = 1
    return "the withheld note row does not match"


def _unknown_mark(got):
    got["added_by_the_company"]["rule_measures"][1]["standing"] = "promote"
    return 'has the standing "promote"'


@pytest.mark.parametrize("wrong", [_wrong_proposal, _disagree_read_as_met, _criterion_missing, _withheld_note_added, _unknown_mark],
                         ids=lambda f: f.__name__.strip("_"))
def test_pm_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "PRN-5603" + "/case"))
    fault = wrong(got)
    said = stops(step(PM).save_body, got, "PRN-5603")
    assert fault in said and said.endswith("Nothing was prepared or saved."), said
    assert read(client, P % "PRN-5603" + "/cases")["items"] == []


def test_pm_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(PM)
    got, args, saved, _ = pm_run(client, "PRN-5602")
    other = changed(saved)
    other["draft"]["rows"][0]["mark"] = "met"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the case for nomination PRN-5602 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "The call needs approval by an administrator."})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("nid", ["PRN-5603", "PRN-5604"])
def test_pm_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, nid):
    s = step(PM)
    message = MESSAGE % nid
    files = code_files_of(PM)
    assert run(pasted(files["1"], message, {}, as_json)) == nid
    found = run(pasted(files["1"], "", {"trigger.nomination_id": nid}, as_json))
    assert found == nid
    got = read(client, P % nid + "/case")
    args = json.loads(run(pasted(files["2"], message, {"get_promotion_case": got, "find_the_nomination": found}, as_json)))
    assert args == s.save_body(got, nid)
    assert json.loads(run(pasted(files["2"], message, {"get_promotion_case": as_mcp(got), "find_the_nomination": found},
                                 as_json))) == args
    saved = save(client, P % nid + "/cases", args)
    reply = run(pasted(files["3"], message, {"get_promotion_case": got, "save_promotion_case": saved}, as_json))
    assert reply == s.render_reply(got, saved)
