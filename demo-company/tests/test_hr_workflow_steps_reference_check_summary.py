"""The workflow of Reference Check Summary: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read gives every row of the
summary, with a referee's opinions, the candidate's name and a note marked as personal never read, and code writes the
reply.
"""
import json

import pytest

from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               shapes_of, single_message_inputs, step, stops, table_rows)

PM = "reference-check-summary"
if not has_form(PM):
    pytest.skip("the workflow folder of Reference Check Summary is not next to this copy of the company", allow_module_level=True)

P = "/people/reference-checks/%s"
CASES = ("RFC-5401", "RFC-5402", "RFC-5403", "RFC-5404")
MESSAGE = "Summarise the references for reference check %s."


def pm_run(client, nid: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(PM)
    asked = s.find_check_id(MESSAGE % nid)
    got = read(client, P % asked + "/summary")
    args = json.loads(json.dumps(s.save_body(got, asked)))
    saved = save(client, P % asked + "/summaries", args)
    return got, args, saved, s.render_reply(got, saved)


def test_pm_every_test_that_sends_one_message_is_a_case_here():
    assert sorted(single_message_inputs(PM)) == sorted(MESSAGE % c for c in CASES + ("RFC-5499",))


@pytest.mark.parametrize("nid", CASES)
def test_pm_a_run_passes_the_checks_of_its_test(client, nid):
    got, args, saved, reply = pm_run(client, nid)
    passes_its_test(client, PM, MESSAGE % nid, reply, P % nid + "/summaries")
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


def test_pm_the_summary_gives_the_case_sentence_and_the_withheld_note(client):
    got, args, saved, reply = pm_run(client, "RFC-5401")
    assert reply.splitlines()[1] == got["added_by_the_company"]["case_sentence"]
    *_, args, saved, reply = pm_run(client, "RFC-5404")
    assert args["rows"][-1]["mark"] == "personal data point"
    assert "Personal data point: a note on the reference check withheld by the system and not used." in reply
    assert "What the records show: Cannot tell: RK-3 the 36 months confirmed; RK-4 reference from Lanyon Engineering, each" in reply


def test_pm_a_check_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get(P % "RFC-5499" + "/summary", headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "RFC-5499" in answer.text and "nothing was saved" in answer.text


@pytest.mark.parametrize("message", shapes_of("check_id", "RFC-5401", MESSAGE % "RFC-5401"))
def test_pm_the_first_step_reads_the_id_in_every_shape_a_run_sends(message):
    assert step(PM).find_check_id(message) == "RFC-5401"


@pytest.mark.parametrize("message, fault", [("Summarise the references of the planner.", "It names none."),
                                            ("Compare RFC-5401 with RFC-5402.", "It names RFC-5401, RFC-5402."),
                                            ("Read reference RFC-5401-1.", "It names none.")])
def test_pm_a_message_without_one_id_stops_first(message, fault):
    assert fault in stops(step(PM).find_check_id, message)


def test_pm_another_check_than_the_one_asked_for_stops(client):
    said = stops(step(PM).save_body, read(client, P % "RFC-5401" + "/summary"), "RFC-5402")
    assert said.startswith("The message names RFC-5402 and the reference check that was read is RFC-5401.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the HR business partner, the reference conditions are met"
    return "is not the one the rows give"


def _contradiction_read_as_met(got):
    for row in got["added_by_the_company"]["rule_measures"]:
        if row["standing"] == "contradiction":
            row["standing"] = "met"
    return 'the proposal "for the HR business partner, contradictions to resolve before the offer is confirmed" is not the one the rows give'


def _reference_row_missing(got):
    del got["added_by_the_company"]["rule_measures"][4]
    return "then an RK-4 row for each of the 2 references"


def _withheld_note_added(got):
    got["notes_withheld"] = 1
    return "the withheld note row does not match"


def _unknown_mark(got):
    got["added_by_the_company"]["rule_measures"][1]["standing"] = "dishonest"
    return 'has the standing "dishonest"'


@pytest.mark.parametrize("wrong", [_wrong_proposal, _contradiction_read_as_met, _reference_row_missing, _withheld_note_added, _unknown_mark],
                         ids=lambda f: f.__name__.strip("_"))
def test_pm_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "RFC-5403" + "/summary"))
    fault = wrong(got)
    said = stops(step(PM).save_body, got, "RFC-5403")
    assert fault in said and said.endswith("Nothing was summarised or saved."), said
    assert read(client, P % "RFC-5403" + "/summaries")["items"] == []


def test_pm_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(PM)
    got, args, saved, _ = pm_run(client, "RFC-5402")
    other = changed(saved)
    other["draft"]["rows"][0]["mark"] = "met"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the summary of reference check RFC-5402 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "The call needs approval by an administrator."})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("nid", ["RFC-5403", "RFC-5404"])
def test_pm_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, nid):
    s = step(PM)
    message = MESSAGE % nid
    files = code_files_of(PM)
    assert run(pasted(files["1"], message, {}, as_json)) == nid
    found = run(pasted(files["1"], "", {"trigger.check_id": nid}, as_json))
    assert found == nid
    got = read(client, P % nid + "/summary")
    args = json.loads(run(pasted(files["2"], message, {"get_reference_check_summary": got, "find_the_reference_check": found}, as_json)))
    assert args == s.save_body(got, nid)
    assert json.loads(run(pasted(files["2"], message, {"get_reference_check_summary": as_mcp(got), "find_the_reference_check": found},
                                 as_json))) == args
    saved = save(client, P % nid + "/summaries", args)
    reply = run(pasted(files["3"], message, {"get_reference_check_summary": got, "save_reference_check_summary": saved}, as_json))
    assert reply == s.render_reply(got, saved)
