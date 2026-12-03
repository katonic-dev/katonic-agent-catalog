"""The workflow of Variable Pay Check: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the payroll system's read of a quarter gives
every row of the check and the summary sentence, and code writes the reply. The quarter is read from the message in
every shape a run can send it.
"""
import json

import pytest

from conftest import H
from hr_workflow_steps import (as_mcp, changed, code_files_of, failures, has_form, pasted, read, run, save,
                               single_message_inputs, step, stops, table_rows, the_test)

VP = "variable-pay-check"
if not has_form(VP):
    pytest.skip("the workflow folder of Variable Pay Check is not next to this copy of the company", allow_module_level=True)

CHECK, CHECKS = "/payroll/variable-pay/check", "/payroll/variable-pay/checks"
RUNS = ["Check variable pay results for the third quarter of 2026.", "Check variable pay results for the second quarter of 2026.",
        "Check variable pay results for the first quarter of 2026.", "Check variable pay results for the fourth quarter of 2025.",
        "Check variable pay results for ."]


def vp_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(VP)
    found = s.find_the_quarter(message)
    got = read(client, CHECK, json.loads(found))
    args = json.loads(json.dumps(s.save_body(got, found)))
    saved = save(client, CHECKS, args)
    return got, args, saved, s.render_reply(got, saved)


def test_vp_every_test_that_sends_one_message_is_a_case_here():
    wanted = RUNS + ["Check variable pay results for the fourth quarter of 2026.",
                     "Check variable pay results for the third quarter of 2025.", "Check variable pay result VPR-6299."]
    assert sorted(single_message_inputs(VP)) == sorted(wanted)


@pytest.mark.parametrize("message", RUNS)
def test_vp_a_run_passes_the_checks_of_its_test(client, message):
    got, args, saved, reply = vp_run(client, message)
    test = the_test(VP, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"][0]
    latest = client.get(CHECKS, headers=H, params={"quarter": holds["with"]["quarter"]}).json()["items"][-1]
    for key, want in (holds.get("latest") or {}).items():
        assert latest.get(key) == want
    assert latest["rows"] and latest["summary"]
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


def test_vp_the_summary_gives_the_quarter_and_the_systems_own_sentence(client):
    got, args, saved, reply = vp_run(client, RUNS[0])
    lines = reply.splitlines()
    assert lines[1] == "The third quarter of 2026, sales incentive plan 2026, payment date 31 Dec 2026."
    assert lines[2] == got["added_by_the_company"]["summary"]
    assert "Personal data point: VPR-6207, a note withheld by the system and not used." in reply
    assert "2026-Q3" not in reply


@pytest.mark.parametrize("message, words", [("Check variable pay results for the fourth quarter of 2026.",
                                             "The fourth quarter of 2026 has not closed, and no result for it is held. Nothing was saved."),
                                            ("Check variable pay results for the third quarter of 2025.",
                                             "The payroll system holds no variable pay result for the third quarter of 2025. Nothing was checked or saved.")])
def test_vp_a_quarter_not_closed_or_with_no_result_stops_with_the_systems_sentence(client, message, words):
    s = step(VP)
    found = s.find_the_quarter(message)
    got = read(client, CHECK, json.loads(found))
    assert stops(s.save_body, got, found) == words
    assert client.get(CHECKS, headers=H, params={"quarter": json.loads(found)["quarter"]}).json()["items"] == []


def test_vp_a_result_the_system_does_not_hold_ends_at_the_read(client):
    """Test 9 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    found = json.loads(step(VP).find_the_quarter("Check variable pay result VPR-6299."))
    answer = client.get(CHECK, headers=H, params=found)
    assert answer.status_code == 404 and "VPR-6299" in answer.text and "nothing was saved" in answer.text


def test_vp_a_result_named_reads_its_quarter(client):
    got, args, saved, reply = vp_run(client, "Check variable pay result VPR-6202.")
    assert got["quarter"] == "2026-Q3" and args["result_id"] == "VPR-6202"


Q3 = {"quarter": "2026-Q3", "result_id": ""}


@pytest.mark.parametrize("message", ["the third quarter of 2026", "Check variable pay results for the third quarter of 2026.",
                                     "Q3 2026", "2026-Q3", "quarter: the third quarter of 2026", "quarter the third quarter of 2026",
                                     "quarter: Q3 2026", json.dumps({"quarter": "the third quarter of 2026"}),
                                     json.dumps({"quarter": "Q3 2026"}) + " Q3 2026",
                                     "quarter: the third quarter of 2026 the third quarter of 2026",
                                     "Check variable pay results for the Third Quarter of 2026."])
def test_vp_the_first_step_reads_the_quarter_in_every_shape_a_run_sends(message):
    assert json.loads(step(VP).find_the_quarter(message)) == Q3


@pytest.mark.parametrize("message", ["Check variable pay results for .", "", "quarter:", json.dumps({"quarter": ""}),
                                     "Check variable pay results for null."])
def test_vp_a_message_that_names_no_quarter_reads_the_last_quarter_closed(message):
    assert json.loads(step(VP).find_the_quarter(message)) == {"quarter": "", "result_id": ""}


@pytest.mark.parametrize("message", ["VPR-6202", "Check variable pay result VPR-6202.", "result_id: VPR-6202",
                                     json.dumps({"result_id": "VPR-6202"})])
def test_vp_the_first_step_reads_a_result_id_in_every_shape(message):
    assert json.loads(step(VP).find_the_quarter(message)) == {"quarter": "", "result_id": "VPR-6202"}


@pytest.mark.parametrize("message, fault", [("Compare Q2 2026 with Q3 2026.", "it names 2026-Q2, 2026-Q3."),
                                            ("Check VPR-6202 in the third quarter of 2026.", "it names 2026-Q3, VPR-6202.")])
def test_vp_a_message_with_two_quarters_or_a_quarter_and_a_result_stops_first(message, fault):
    assert fault in stops(step(VP).find_the_quarter, message)


def test_vp_another_quarter_than_the_one_asked_for_stops(client):
    s = step(VP)
    said = stops(s.save_body, read(client, CHECK, {"quarter": "2026-Q3"}), s.find_the_quarter("Q2 2026"))
    assert said.startswith("The message names 2026-Q2 and the quarter that was read is 2026-Q3.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the reward manager, every result agrees with the plan"
    return "is not the one the rows give"


def _result_left_out(got):
    del got["added_by_the_company"]["check_rows"][2]
    return "are not each result of the quarter once"


def _withheld_note_dropped(got):
    del got["added_by_the_company"]["check_rows"][-1]
    return "the personal data point rows do not match"


def _a_mark_that_judges(got):
    got["added_by_the_company"]["check_rows"][3]["standing"] = "overpaid on purpose"
    return 'has the standing "overpaid on purpose"'


def _quiet_result_with_a_row(got):
    got["added_by_the_company"]["results_taking_no_row"].append("VPR-6201")
    return "are not each result of the quarter once"


@pytest.mark.parametrize("wrong", [_wrong_proposal, _result_left_out, _withheld_note_dropped, _a_mark_that_judges,
                                   _quiet_result_with_a_row], ids=lambda f: f.__name__.strip("_"))
def test_vp_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read(client, CHECK, {"quarter": "2026-Q3"}))
    fault = wrong(got)
    said = stops(step(VP).save_body, got, step(VP).find_the_quarter(RUNS[0]))
    assert fault in said and said.endswith("Nothing was checked or saved."), said
    assert client.get(CHECKS, headers=H, params={"quarter": "2026-Q3"}).json()["items"] == []


def test_vp_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(VP)
    got, args, saved, _ = vp_run(client, RUNS[2])
    other = changed(saved)
    other["draft"]["rows"][0]["mark"] = "agrees"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the check of the first quarter of 2026 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "The call needs approval by an administrator."})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", [RUNS[0], RUNS[4]])
def test_vp_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(VP)
    files = code_files_of(VP)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == s.find_the_quarter(message)
    assert run(pasted(files["1"], "", {"trigger.quarter": message}, as_json)) == found
    got = read(client, CHECK, json.loads(found))
    args = json.loads(run(pasted(files["2"], message, {"get_variable_pay_check": got, "find_the_quarter": found}, as_json)))
    assert args == s.save_body(got, found)
    assert json.loads(run(pasted(files["2"], message, {"get_variable_pay_check": as_mcp(got), "find_the_quarter": found},
                                 as_json))) == args
    saved = save(client, CHECKS, args)
    reply = run(pasted(files["3"], message, {"get_variable_pay_check": got, "save_variable_pay_check": saved}, as_json))
    assert reply == s.render_reply(got, saved)
