"""The workflow of Onboarding Readiness: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read gives every row of
the check with its proposed action, and code writes the reply. A run whose message names no case, as the clock's does,
checks the first case the list of cases due gives.
"""
import json

import pytest

from hr_workflow_steps import (as_mcp, changed, code_files_of, has_form, pasted, passes_its_test, read, run, save,
                               shapes_of, single_message_inputs, step, stops, table_rows)

OR = "onboarding-readiness"
if not has_form(OR):
    pytest.skip("the workflow folder of Onboarding Readiness is not next to this copy of the company", allow_module_level=True)

P = "/people/onboarding/%s"
CASES = ("ONB-5401", "ONB-5402", "ONB-5403", "ONB-5404", "ONB-5405")
EMPTY = "Check onboarding readiness for ."


def or_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 8 of workflow/README.md."""
    s = step(OR)
    named = s.find_case_id(message)
    due = read(client, "/people/onboarding", {"on_date": ""})
    case = s.choose_case(named, due)
    got = read(client, P % case + "/readiness")
    args = json.loads(json.dumps(s.save_body(got, case, due, named)))
    saved = save(client, P % case + "/readiness-checks", args)
    return case, got, args, saved, s.render_reply(got, saved, due, named)


def tasks_of(client, case_id: str) -> list:
    return read(client, P % case_id + "/readiness")["tasks"]


def test_or_every_test_that_sends_one_message_is_a_case_here():
    wanted = ["Check onboarding readiness for %s." % c for c in CASES + ("ONB-5499",)] + [EMPTY]
    assert sorted(single_message_inputs(OR)) == sorted(wanted)


@pytest.mark.parametrize("message", ["Check onboarding readiness for %s." % c for c in CASES] + [EMPTY])
def test_or_a_run_passes_the_checks_of_its_test(client, message):
    s = step(OR)
    named = s.find_case_id(message) or "ONB-5402"
    before = tasks_of(client, named)
    case, got, args, saved, reply = or_run(client, message)
    assert case == named
    passes_its_test(client, OR, message, reply, P % case + "/readiness-checks")
    assert tasks_of(client, case) == before
    assert [r[3] for r in table_rows(reply)] == [r["proposed_action"] for r in args["rows"]]


def test_or_a_run_with_no_case_names_the_list_and_the_cases_not_checked(client):
    *_, reply = or_run(client, EMPTY)
    assert reply.splitlines()[1] == ("5 cases start from 1 Dec 2026 to 14 Dec 2026. The first case it lists, ONB-5402, is "
                                     "checked; not checked in this run: ONB-5405, ONB-5401, ONB-5404, ONB-5403.")
    *_, named = or_run(client, "Check onboarding readiness for ONB-5402.")
    assert "not checked in this run" not in named


def test_or_the_summary_names_each_task_to_follow_with_its_owner_and_due_date(client):
    *_, reply = or_run(client, "Check onboarding readiness for ONB-5401.")
    assert ("What the records show: Due today: ON-5 system accounts requested (the hiring manager, due 30 Nov 2026). "
            "Reported done: ON-7 induction booked (the onboarding coordinator, due 2 Dec 2026), each with the system's "
            "sentence in its row.") in reply
    *_, reply = or_run(client, "Check onboarding readiness for ONB-5405.")
    assert "Tarnwell Manufacturing, manager Kit Sandercock (EMP-3018), IT manager, start 3 Dec 2026, rejoining." in reply


def test_or_an_empty_list_ends_the_run_with_the_systems_sentence(client):
    due = read(client, "/people/onboarding", {"on_date": "2027-06-01"})
    assert due["items"] == []
    said = stops(step(OR).choose_case, "", due)
    assert said == "%s Nothing was checked or saved." % due["sentence"]


def test_or_a_case_the_system_does_not_hold_ends_at_the_read(client):
    """Test 8 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get(P % "ONB-5499" + "/readiness", headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404
    assert "The people system holds no onboarding case with that id" in answer.text and "ONB-5499" in answer.text


@pytest.mark.parametrize("message", shapes_of("case_id", "ONB-5401", "Check onboarding readiness for ONB-5401."))
def test_or_the_first_step_reads_the_id_in_every_shape_a_run_sends(message):
    assert step(OR).find_case_id(message) == "ONB-5401"


@pytest.mark.parametrize("message", [EMPTY, "", "case_id:", json.dumps({"case_id": ""}), "Check onboarding readiness for null.",
                                     "Run today's onboarding check."])
def test_or_a_message_that_names_no_case_asks_for_the_first_case_due(message):
    assert step(OR).find_case_id(message) == ""


def test_or_a_message_with_two_cases_stops_first():
    assert "it names ONB-5401, ONB-5402." in stops(step(OR).find_case_id, "Check ONB-5401 and ONB-5402.")


def test_or_another_case_than_the_one_chosen_stops(client):
    said = stops(step(OR).save_body, read(client, P % "ONB-5401" + "/readiness"), "ONB-5402")
    assert said.startswith("The case to check is ONB-5402 and the case that was read is ONB-5401.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the onboarding coordinator, on track"
    return "is not the one the rows give"


def _late_called_done(got):
    got["added_by_the_company"]["rule_measures"][3]["standing"] = "done"
    return "proposes \"chase the owner today\", which is not the action of its mark"


def _task_missing(got):
    del got["added_by_the_company"]["rule_measures"][2]
    return "do not start with ON-1"


def _withheld_note_dropped(got):
    del got["added_by_the_company"]["rule_measures"][-1]
    return "the withheld note row does not match"


def _unknown_mark(got):
    got["added_by_the_company"]["rule_measures"][0]["standing"] = "checked"
    return 'has the standing "checked"'


@pytest.mark.parametrize("wrong", [_wrong_proposal, _late_called_done, _task_missing, _withheld_note_dropped, _unknown_mark],
                         ids=lambda f: f.__name__.strip("_"))
def test_or_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, P % "ONB-5402" + "/readiness"))
    fault = wrong(got)
    said = stops(step(OR).save_body, got, "ONB-5402")
    assert fault in said and said.endswith("Nothing was checked or saved."), said
    assert read(client, P % "ONB-5402" + "/readiness-checks")["items"] == []


def test_or_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(OR)
    case, got, args, saved, _ = or_run(client, "Check onboarding readiness for ONB-5404.")
    other = changed(saved)
    other["draft"]["proposal"] = "for the onboarding coordinator, on track"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the check of case ONB-5404 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "awaiting approval by an administrator"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", ["Check onboarding readiness for ONB-5401.", EMPTY])
def test_or_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(OR)
    files = code_files_of(OR)
    named = run(pasted(files["1"], message, {}, as_json))
    assert named == s.find_case_id(message)
    assert run(pasted(files["1"], "", {"trigger.case_id": named}, as_json)) == named
    due = read(client, "/people/onboarding", {"on_date": ""})
    case = run(pasted(files["2"], message, {"list_onboarding_due": as_mcp(due), "find_the_case": named}, as_json))
    assert case == s.choose_case(named, due)
    got = read(client, P % case + "/readiness")
    values = {"get_onboarding_readiness": got, "list_onboarding_due": due, "find_the_case": named, "choose_the_case": case}
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == s.save_body(got, case, due, named)
    saved = save(client, P % case + "/readiness-checks", args)
    reply = run(pasted(files["4"], message, dict(values, save_onboarding_readiness=saved), as_json))
    assert reply == s.render_reply(got, saved, due, named)
