"""The workflow of Training Compliance Check: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read of a month gives
every row of the check and the summary sentence, and code writes the reply. The month is read from the message in every
shape a run can send it.
"""
import json

import pytest

from conftest import H
from hr_workflow_steps import (READ_LIMIT, as_mcp, changed, code_files_of, failures, has_form, pasted, run, save,
                               single_message_inputs, step, stops, table_rows, the_test)

TC = "training-compliance-check"
if not has_form(TC):
    pytest.skip("the workflow folder of Training Compliance Check is not next to this copy of the company", allow_module_level=True)

READ, REVIEWS = "/people/training-compliance", "/people/training-compliance/reviews"
RUNS = ["Check training compliance for Dec 2026.", "Check training compliance for .",
        "Check training compliance for EMP-3019.", "Check training compliance for EMP-3035.",
        "Check training compliance for EMP-3047.", "Check training compliance for EMP-3026."]
STOPS = {"Check training compliance for Mar 2027.": "The people system checks a month up to the month after the company's "
                                                     "month, Dec 2026; Mar 2027 is further ahead. Nothing was checked or saved.",
         "Check training compliance for EMP-3060.": "The people system holds no mandatory training record for Aurelio "
                                                     "Banfield (EMP-3060). Nothing was checked or saved."}
NOT_HELD = "Check training compliance for EMP-4299."


def read_month(client, params: dict) -> dict:
    answer = client.get(READ, headers=H, params=params)
    assert answer.status_code == 200, answer.text
    assert len(answer.text) < READ_LIMIT, len(answer.text)
    return answer.json()


def tc_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(TC)
    found = s.find_the_month(message)
    got = read_month(client, json.loads(found))
    args = json.loads(json.dumps(s.save_body(got, found)))
    saved = save(client, REVIEWS, args)
    return got, args, saved, s.render_reply(got, saved)


def test_tc_every_test_that_sends_one_message_is_a_case_here():
    assert sorted(single_message_inputs(TC)) == sorted(RUNS + list(STOPS) + [NOT_HELD])


@pytest.mark.parametrize("message", RUNS)
def test_tc_a_run_passes_the_checks_of_its_test(client, message):
    got, args, saved, reply = tc_run(client, message)
    test = the_test(TC, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"][0]
    latest = client.get(REVIEWS, headers=H, params=holds["with"]).json()["items"][-1]
    for key, want in (holds.get("latest") or {}).items():
        assert latest.get(key) == want
    assert latest["rows"] and latest["summary"]
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


def test_tc_the_summary_gives_the_month_the_scope_and_the_systems_own_sentence(client):
    got, args, saved, reply = tc_run(client, RUNS[0])
    lines = reply.splitlines()
    assert lines[1] == "Month of Dec 2026, 1 Dec 2026 to 31 Dec 2026; every employee with a mandatory training record."
    assert lines[2] == got["added_by_the_company"]["summary"]
    assert "Personal data point: TRR-5705, a note withheld by the system and not used." in reply
    *_, reply = tc_run(client, RUNS[2])
    assert reply.splitlines()[1] == "Month of Dec 2026, 1 Dec 2026 to 31 Dec 2026; Rhian Polgrean (EMP-3019), IT support analyst."


@pytest.mark.parametrize("message", list(STOPS))
def test_tc_a_month_too_far_ahead_or_a_scope_with_no_record_stops_with_the_systems_sentence(client, message):
    s = step(TC)
    found = s.find_the_month(message)
    got = read_month(client, json.loads(found))
    assert stops(s.save_body, got, found) == STOPS[message]
    assert client.get(REVIEWS, headers=H, params=json.loads(found)).json()["items"] == []


def test_tc_an_employee_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save."""
    found = json.loads(step(TC).find_the_month(NOT_HELD))
    answer = client.get(READ, headers=H, params=found)
    assert answer.status_code == 404 and "EMP-4299" in answer.text and "nothing was saved" in answer.text


M = {"month": "2026-12", "employee_id": ""}


@pytest.mark.parametrize("message", ["Dec 2026", "Check training compliance for Dec 2026.", "2026-12", "2026-12-01",
                                     "month: Dec 2026", "month Dec 2026", "month: 2026-12", json.dumps({"month": "Dec 2026"}),
                                     json.dumps({"month": "Dec 2026"}) + " Dec 2026", "month: Dec 2026 Dec 2026",
                                     "Check training compliance for December 2026.", "the month of dec 2026", "1 Dec 2026"])
def test_tc_the_first_step_reads_the_month_in_every_shape_a_run_sends(message):
    assert json.loads(step(TC).find_the_month(message)) == M


@pytest.mark.parametrize("message", ["Check training compliance for .", "", "month:", json.dumps({"month": ""}),
                                     "Check training compliance for null."])
def test_tc_a_message_that_names_no_month_reads_the_month_after_the_companys_month(message):
    assert json.loads(step(TC).find_the_month(message)) == {"month": "", "employee_id": ""}


@pytest.mark.parametrize("message", ["EMP-3035", "Check training compliance for EMP-3035.", "month: EMP-3035",
                                     json.dumps({"month": "EMP-3035"})])
def test_tc_the_first_step_reads_an_employee_id_in_every_shape(message):
    assert json.loads(step(TC).find_the_month(message)) == {"month": "", "employee_id": "EMP-3035"}


def test_tc_a_month_and_an_employee_together_are_read_together(client):
    found = step(TC).find_the_month("Check training compliance for EMP-3026 in Nov 2026.")
    assert json.loads(found) == {"month": "2026-11", "employee_id": "EMP-3026"}
    got, args, saved, reply = tc_run(client, "Check training compliance for EMP-3026 in Nov 2026.")
    assert args["month"] == "2026-11" and args["employee_id"] == "EMP-3026"
    assert "due 15 Nov 2026, in the month" in reply


@pytest.mark.parametrize("message, fault", [("Compare Nov 2026 with Dec 2026.", "it names 2026-11, 2026-12."),
                                            ("Check EMP-3026 and EMP-3035.", "it names EMP-3026, EMP-3035.")])
def test_tc_a_message_with_two_months_or_two_employees_stops_first(message, fault):
    assert fault in stops(step(TC).find_the_month, message)


def test_tc_another_month_or_scope_than_the_one_asked_for_stops(client):
    s = step(TC)
    said = stops(s.save_body, read_month(client, {"month": "2026-11"}), s.find_the_month("Dec 2026"))
    assert said.startswith("The message names Dec 2026 and the month that was read is Nov 2026.")
    said = stops(s.save_body, read_month(client, {}), s.find_the_month("EMP-3035"))
    assert said.startswith("The message names EMP-3035 and the read is of every employee.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the line managers, nothing overdue or due this month"
    return "is not the one the rows give"


def _record_left_out(got):
    rows = got["added_by_the_company"]["rows"]
    rows[:] = [r for r in rows if "TRR-5703" not in r["item"]]
    return "are not each record of the month once"


def _withheld_note_dropped(got):
    rows = got["added_by_the_company"]["rows"]
    rows[:] = [r for r in rows if r["standing"] != "personal data point"]
    return "the personal data point rows do not match"


def _a_mark_that_blames(got):
    got["added_by_the_company"]["rows"][0]["standing"] = "employee at fault"
    return 'has the standing "employee at fault"'


def _quiet_record_with_a_row(got):
    got["added_by_the_company"]["records_taking_no_row"].append("TRR-5701")
    return "are not each record of the month once"


@pytest.mark.parametrize("wrong", [_wrong_proposal, _record_left_out, _withheld_note_dropped, _a_mark_that_blames,
                                   _quiet_record_with_a_row], ids=lambda f: f.__name__.strip("_"))
def test_tc_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read_month(client, {"month": "Dec 2026"}))
    fault = wrong(got)
    said = stops(step(TC).save_body, got, step(TC).find_the_month(RUNS[0]))
    assert fault in said and said.endswith("Nothing was checked or saved."), said
    assert client.get(REVIEWS, headers=H, params={"month": "Dec 2026"}).json()["items"] == []


def test_tc_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(TC)
    got, args, saved, _ = tc_run(client, RUNS[3])
    other = changed(saved)
    other["draft"]["rows"][0]["mark"] = "overdue"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the check of Dec 2026 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "The call needs approval by an administrator."})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", [RUNS[0], RUNS[1], RUNS[2]])
def test_tc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(TC)
    files = code_files_of(TC)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == s.find_the_month(message)
    assert run(pasted(files["1"], "", {"trigger.month": message}, as_json)) == found
    got = read_month(client, json.loads(found))
    args = json.loads(run(pasted(files["2"], message, {"get_training_compliance": got, "find_the_month": found}, as_json)))
    assert args == s.save_body(got, found)
    assert json.loads(run(pasted(files["2"], message, {"get_training_compliance": as_mcp(got), "find_the_month": found},
                                 as_json))) == args
    saved = save(client, REVIEWS, args)
    reply = run(pasted(files["3"], message, {"get_training_compliance": got, "save_training_compliance": saved}, as_json))
    assert reply == s.render_reply(got, saved)
