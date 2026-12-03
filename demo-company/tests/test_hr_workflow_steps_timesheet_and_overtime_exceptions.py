"""The workflow of Timesheet and Overtime Exceptions: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read of a week gives
every row of the review and the summary sentence, and code writes the reply. The week is read from the message in every
shape a run can send it.

The read of the week of 23 Nov 2026 is about 48,600 characters, over the 30,000 a Code step should be handed. The test
of that size is marked as an expected failure, so that it fails loudly once the people system can leave the time
sheets out of the read: see the workflow's README.
"""
import json

import pytest

from conftest import H
from hr_workflow_steps import (READ_LIMIT, as_mcp, changed, code_files_of, failures, has_form, pasted, run, save,
                               single_message_inputs, step, stops, table_rows, the_test)

TS = "timesheet-and-overtime-exceptions"
if not has_form(TS):
    pytest.skip("the workflow folder of Timesheet and Overtime Exceptions is not next to this copy of the company", allow_module_level=True)

READ, REVIEWS = "/people/time-sheets/exceptions", "/people/time-sheets/exception-reviews"
RUNS = ["Review time sheets for the week of 23 Nov 2026.", "Review time sheets for the week of 16 Nov 2026.",
        "Review time sheets for the week of 9 Nov 2026.", "Review time sheets for the week of 2 Nov 2026.",
        "Review time sheets for the week of ."]


def read_week(client, params: dict) -> dict:
    """One read of the week, as the Tool step gets it. Its size is held by its own test below."""
    answer = client.get(READ, headers=H, params=params)
    assert answer.status_code == 200, answer.text
    return answer.json()


def ts_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(TS)
    found = s.find_the_week(message)
    got = read_week(client, json.loads(found))
    args = json.loads(json.dumps(s.save_body(got, found)))
    saved = save(client, REVIEWS, args)
    return got, args, saved, s.render_reply(got, saved)


def test_ts_every_test_that_sends_one_message_is_a_case_here():
    wanted = RUNS + ["Review time sheets for the week of 30 Nov 2026.", "Review time sheets for the week of 26 Oct 2026.",
                     "Review time sheet TS-5699."]
    assert sorted(single_message_inputs(TS)) == sorted(wanted)


@pytest.mark.parametrize("message", RUNS)
def test_ts_a_run_passes_the_checks_of_its_test(client, message):
    got, args, saved, reply = ts_run(client, message)
    test = the_test(TS, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"][0]
    latest = client.get(REVIEWS, headers=H, params={"week": holds["with"]["week"]}).json()["items"][-1]
    for key, want in (holds.get("latest") or {}).items():
        assert latest.get(key) == want
    assert latest["rows"] and latest["summary"]
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


@pytest.mark.parametrize("week", [pytest.param("2026-11-23", marks=pytest.mark.xfail(strict=True, reason=(
    "the read of the week of 23 Nov 2026 holds every time sheet whole, about 48,600 characters"))),
    "2026-11-16", "2026-11-09", "2026-11-02"])
def test_ts_each_read_is_under_the_limit_a_code_step_is_handed(client, week):
    answer = client.get(READ, headers=H, params={"week": week})
    assert len(answer.text) < READ_LIMIT, len(answer.text)


def test_ts_the_summary_gives_the_week_and_the_systems_own_sentence(client):
    got, args, saved, reply = ts_run(client, RUNS[0])
    lines = reply.splitlines()
    assert lines[1] == "Week of 23 Nov 2026; no public holiday falls in it."
    assert lines[2] == got["added_by_the_company"]["summary"]
    assert "Personal data point: TS-5604, a note withheld by the system and not used." in reply
    *_, reply = ts_run(client, RUNS[1])
    assert reply.splitlines()[1] == "Week of 16 Nov 2026; public holidays: Charter Day, 16 Nov 2026."


@pytest.mark.parametrize("message, words", [("Review time sheets for the week of 30 Nov 2026.",
                                             "The week of 30 Nov 2026 has not ended, and no time sheet for it is closed. Nothing was saved."),
                                            ("Review time sheets for the week of 26 Oct 2026.",
                                             "The people system holds no closed time sheet for the week of 26 Oct 2026. Nothing was reviewed or saved.")])
def test_ts_a_week_not_ended_or_with_no_closed_sheet_stops_with_the_systems_sentence(client, message, words):
    s = step(TS)
    found = s.find_the_week(message)
    got = read_week(client, json.loads(found))
    assert stops(s.save_body, got, found) == words
    assert client.get(REVIEWS, headers=H, params={"week": json.loads(found)["week"]}).json()["items"] == []


def test_ts_a_time_sheet_the_system_does_not_hold_ends_at_the_read(client):
    """Test 9 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    found = json.loads(step(TS).find_the_week("Review time sheet TS-5699."))
    answer = client.get(READ, headers=H, params=found)
    assert answer.status_code == 404 and "TS-5699" in answer.text and "nothing was saved" in answer.text


def test_ts_a_time_sheet_named_reads_its_week(client):
    got, args, saved, reply = ts_run(client, "Review time sheet TS-5617.")
    assert got["week_start"] == "2026-11-09" and args["time_sheet_id"] == "TS-5617"


W = {"week": "2026-11-23", "time_sheet_id": ""}


@pytest.mark.parametrize("message", ["23 Nov 2026", "Review time sheets for the week of 23 Nov 2026.", "2026-11-23",
                                     "week: 23 Nov 2026", "week 23 Nov 2026", "week: 2026-11-23", json.dumps({"week": "23 Nov 2026"}),
                                     json.dumps({"week": "23 Nov 2026"}) + " 23 Nov 2026", "week: 23 Nov 2026 23 Nov 2026",
                                     "Review time sheets for the week of 23 November 2026.", "the week of 23 nov 2026"])
def test_ts_the_first_step_reads_the_week_in_every_shape_a_run_sends(message):
    assert json.loads(step(TS).find_the_week(message)) == W


@pytest.mark.parametrize("message", ["Review time sheets for the week of .", "", "week:", json.dumps({"week": ""}),
                                     "Review time sheets for the week of null."])
def test_ts_a_message_that_names_no_week_reads_the_latest_week_ended(message):
    assert json.loads(step(TS).find_the_week(message)) == {"week": "", "time_sheet_id": ""}


@pytest.mark.parametrize("message", ["TS-5617", "Review time sheet TS-5617.", "time_sheet_id: TS-5617",
                                     json.dumps({"time_sheet_id": "TS-5617"})])
def test_ts_the_first_step_reads_a_time_sheet_id_in_every_shape(message):
    assert json.loads(step(TS).find_the_week(message)) == {"week": "", "time_sheet_id": "TS-5617"}


@pytest.mark.parametrize("message, fault", [("Compare the week of 16 Nov 2026 with the week of 23 Nov 2026.", "it names 2026-11-16, 2026-11-23."),
                                            ("Review TS-5603 in the week of 23 Nov 2026.", "it names 2026-11-23, TS-5603.")])
def test_ts_a_message_with_two_weeks_or_a_week_and_a_sheet_stops_first(message, fault):
    assert fault in stops(step(TS).find_the_week, message)


def test_ts_another_week_than_the_one_asked_for_stops(client):
    s = step(TS)
    said = stops(s.save_body, read_week(client, {"week": "2026-11-09"}), s.find_the_week("16 Nov 2026"))
    assert said.startswith("The message names the week of 16 Nov 2026 and the week that was read is the week of 9 Nov 2026.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for payroll, overtime to pay as approved"
    return "is not the one the rows give"


def _sheet_left_out(got):
    rows = got["added_by_the_company"]["exception_rows"]
    rows[:] = [r for r in rows if "TS-5605" not in r["item"]]
    return "are not each time sheet of the week once"


def _withheld_note_dropped(got):
    rows = got["added_by_the_company"]["exception_rows"]
    rows[:] = [r for r in rows if r["standing"] != "personal data point"]
    return "the personal data point rows do not match"


def _a_mark_that_blames(got):
    got["added_by_the_company"]["exception_rows"][1]["standing"] = "employee at fault"
    return 'has the standing "employee at fault"'


def _quiet_sheet_with_a_row(got):
    got["added_by_the_company"]["time_sheets_taking_no_row"].append("TS-5601")
    return "are not each time sheet of the week once"


@pytest.mark.parametrize("wrong", [_wrong_proposal, _sheet_left_out, _withheld_note_dropped, _a_mark_that_blames,
                                   _quiet_sheet_with_a_row], ids=lambda f: f.__name__.strip("_"))
def test_ts_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read_week(client, {"week": "2026-11-23"}))
    fault = wrong(got)
    said = stops(step(TS).save_body, got, step(TS).find_the_week(RUNS[0]))
    assert fault in said and said.endswith("Nothing was reviewed or saved."), said
    assert client.get(REVIEWS, headers=H, params={"week": "2026-11-23"}).json()["items"] == []


def test_ts_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(TS)
    got, args, saved, _ = ts_run(client, RUNS[2])
    other = changed(saved)
    other["draft"]["rows"][0]["mark"] = "exception"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the review of the week of 9 Nov 2026 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "The call needs approval by an administrator."})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", [RUNS[0], RUNS[4], RUNS[3]])
def test_ts_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(TS)
    files = code_files_of(TS)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == s.find_the_week(message)
    assert run(pasted(files["1"], "", {"trigger.week": message}, as_json)) == found
    got = read_week(client, json.loads(found))
    args = json.loads(run(pasted(files["2"], message, {"get_time_sheet_exceptions": got, "find_the_week": found}, as_json)))
    assert args == s.save_body(got, found)
    assert json.loads(run(pasted(files["2"], message, {"get_time_sheet_exceptions": as_mcp(got), "find_the_week": found},
                                 as_json))) == args
    saved = save(client, REVIEWS, args)
    reply = run(pasted(files["3"], message, {"get_time_sheet_exceptions": got, "save_time_sheet_exceptions": saved}, as_json))
    assert reply == s.render_reply(got, saved)
