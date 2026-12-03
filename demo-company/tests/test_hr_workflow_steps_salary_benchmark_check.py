"""The workflow of Salary Benchmark Check: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read gives every row of the
check with the band and every amount worked out, and code writes the reply.
"""
import json

import pytest

from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               shapes_of, single_message_inputs, step, stops, table_rows)

PM = "salary-benchmark-check"
if not has_form(PM):
    pytest.skip("the workflow folder of Salary Benchmark Check is not next to this copy of the company", allow_module_level=True)

P = "/people/salary-proposals/%s"
CASES = ("SBP-5501", "SBP-5502", "SBP-5503", "SBP-5504", "SBP-5505")
MESSAGE = "Check the salary proposal %s against its band."


def pm_run(client, nid: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(PM)
    asked = s.find_proposal_id(MESSAGE % nid)
    got = read(client, P % asked + "/benchmark")
    args = json.loads(json.dumps(s.save_body(got, asked)))
    saved = save(client, P % asked + "/benchmarks", args)
    return got, args, saved, s.render_reply(got, saved)


def test_pm_every_test_that_sends_one_message_is_a_case_here():
    assert sorted(single_message_inputs(PM)) == sorted(MESSAGE % c for c in CASES + ("SBP-5599",))


@pytest.mark.parametrize("nid", CASES)
def test_pm_a_run_passes_the_checks_of_its_test(client, nid):
    got, args, saved, reply = pm_run(client, nid)
    passes_its_test(client, PM, MESSAGE % nid, reply, P % nid + "/benchmarks")
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


def test_pm_the_summary_gives_the_case_sentence_and_what_the_records_show(client):
    got, args, saved, reply = pm_run(client, "SBP-5501")
    assert reply.splitlines()[1] == got["added_by_the_company"]["case_sentence"]
    assert "What the records show: the salary is inside the band." in reply
    *_, args, saved, reply = pm_run(client, "SBP-5504")
    assert [r["mark"] for r in args["rows"]] == ["cannot tell", "does not apply", "cannot tell", "met"]
    assert "What the records show: Cannot tell: SB-1 band for the grade and location; SB-3 against the band, each" in reply


def test_pm_a_proposal_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get(P % "SBP-5599" + "/benchmark", headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "SBP-5599" in answer.text and "nothing was saved" in answer.text


@pytest.mark.parametrize("message", shapes_of("proposal_id", "SBP-5501", MESSAGE % "SBP-5501"))
def test_pm_the_first_step_reads_the_id_in_every_shape_a_run_sends(message):
    assert step(PM).find_proposal_id(message) == "SBP-5501"


@pytest.mark.parametrize("message, fault", [("Check the salary of the planner.", "It names none."),
                                            ("Compare SBP-5501 with SBP-5502.", "It names SBP-5501, SBP-5502.")])
def test_pm_a_message_without_one_id_stops_first(message, fault):
    assert fault in stops(step(PM).find_proposal_id, message)


def test_pm_another_proposal_than_the_one_asked_for_stops(client):
    said = stops(step(PM).save_body, read(client, P % "SBP-5501" + "/benchmark"), "SBP-5502")
    assert said.startswith("The message names SBP-5502 and the salary proposal that was read is SBP-5501.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the reward manager, inside the band"
    return "is not the one the rows give"


def _disagree_read_as_met(got):
    for row in got["added_by_the_company"]["rule_measures"]:
        if row["rule"] == "SB-4":
            row["standing"] = "met"
    return 'the proposal "for the reward manager, the records disagree" is not the one the rows give'


def _check_missing(got):
    del got["added_by_the_company"]["rule_measures"][2]
    return "do not start with SB-1"


def _withheld_note_added(got):
    got["notes_withheld"] = 1
    return "the withheld note row does not match"


def _unknown_mark(got):
    got["added_by_the_company"]["rule_measures"][1]["standing"] = "underpaid"
    return 'has the standing "underpaid"'


@pytest.mark.parametrize("wrong", [_wrong_proposal, _disagree_read_as_met, _check_missing, _withheld_note_added, _unknown_mark],
                         ids=lambda f: f.__name__.strip("_"))
def test_pm_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "SBP-5505" + "/benchmark"))
    fault = wrong(got)
    said = stops(step(PM).save_body, got, "SBP-5505")
    assert fault in said and said.endswith("Nothing was checked or saved."), said
    assert read(client, P % "SBP-5505" + "/benchmarks")["items"] == []


def test_pm_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(PM)
    got, args, saved, _ = pm_run(client, "SBP-5502")
    other = changed(saved)
    other["draft"]["rows"][0]["mark"] = "cannot tell"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the check of salary proposal SBP-5502 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "The call needs approval by an administrator."})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("nid", ["SBP-5503", "SBP-5505"])
def test_pm_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, nid):
    s = step(PM)
    message = MESSAGE % nid
    files = code_files_of(PM)
    assert run(pasted(files["1"], message, {}, as_json)) == nid
    found = run(pasted(files["1"], "", {"trigger.proposal_id": nid}, as_json))
    assert found == nid
    got = read(client, P % nid + "/benchmark")
    args = json.loads(run(pasted(files["2"], message, {"get_salary_benchmark": got, "find_the_proposal": found}, as_json)))
    assert args == s.save_body(got, nid)
    assert json.loads(run(pasted(files["2"], message, {"get_salary_benchmark": as_mcp(got), "find_the_proposal": found},
                                 as_json))) == args
    saved = save(client, P % nid + "/benchmarks", args)
    reply = run(pasted(files["3"], message, {"get_salary_benchmark": got, "save_salary_benchmark": saved}, as_json))
    assert reply == s.render_reply(got, saved)
