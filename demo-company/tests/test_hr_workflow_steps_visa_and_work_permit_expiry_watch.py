"""The workflow of Visa and Work Permit Expiry Watch: its code steps, held to this company at company date 2026-11-30.

The helpers are in hr_workflow_steps.py. The workflow has no model step: the people system's read from a date gives
every row of the watch and the summary sentence, and code writes the reply. The date is read from the message in every
shape a run can send it.
"""
import json

import pytest

from conftest import H
from hr_workflow_steps import (READ_LIMIT, as_mcp, changed, code_files_of, failures, has_form, pasted, run, save,
                               single_message_inputs, step, stops, table_rows, the_test)

WP = "visa-and-work-permit-expiry-watch"
if not has_form(WP):
    pytest.skip("the workflow folder of Visa and Work Permit Expiry Watch is not next to this copy of the company", allow_module_level=True)

READ, WATCHES = "/people/work-permits/expiry-watch", "/people/work-permits/expiry-watches"
RUNS = ["Watch permit expiries as at 30 Nov 2026.", "Watch permit expiries as at .",
        "Watch permit expiries as at EMP-3027.", "Watch permit expiries as at EMP-3029.",
        "Watch permit expiries as at EMP-3022.", "Watch permit expiries as at EMP-3044.",
        "Watch permit expiries as at EMP-3053.", "Watch permit expiries as at EMP-3209."]
STOPS = {"Watch permit expiries as at 1 Oct 2026.": "The watch looks forward from the company date, 30 Nov 2026; 1 Oct 2026 "
                                                    "is before it. Nothing was checked or saved.",
         "Watch permit expiries as at EMP-3060.": "The people system holds no work permit or visa for Aurelio Banfield "
                                                  "(EMP-3060). Nothing was checked or saved."}
NOT_HELD = "Watch permit expiries as at EMP-4299."


def read_watch(client, params: dict) -> dict:
    answer = client.get(READ, headers=H, params=params)
    assert answer.status_code == 200, answer.text
    assert len(answer.text) < READ_LIMIT, len(answer.text)
    return answer.json()


def wp_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(WP)
    found = s.find_the_date(message)
    got = read_watch(client, json.loads(found))
    args = json.loads(json.dumps(s.save_body(got, found)))
    saved = save(client, WATCHES, args)
    return got, args, saved, s.render_reply(got, saved)


def test_wp_every_test_that_sends_one_message_is_a_case_here():
    assert sorted(single_message_inputs(WP)) == sorted(RUNS + list(STOPS) + [NOT_HELD])


@pytest.mark.parametrize("message", RUNS)
def test_wp_a_run_passes_the_checks_of_its_test(client, message):
    got, args, saved, reply = wp_run(client, message)
    test = the_test(WP, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"][0]
    latest = client.get(WATCHES, headers=H, params=holds["with"]).json()["items"][-1]
    for key, want in (holds.get("latest") or {}).items():
        assert latest.get(key) == want
    assert latest["rows"] and latest["summary"]
    assert [r[4] for r in table_rows(reply)] == [r["mark"] for r in args["rows"]]


def test_wp_the_summary_gives_the_90_days_the_scope_and_the_systems_own_sentence(client):
    got, args, saved, reply = wp_run(client, RUNS[0])
    lines = reply.splitlines()
    assert lines[1] == "Watch from 30 Nov 2026 to 28 Feb 2027, the 90th day; every employee with a work permit or visa."
    assert lines[2] == got["added_by_the_company"]["summary"]
    assert "Personal data point: WPM-5802, a note withheld by the system and not used." in reply
    *_, reply = wp_run(client, RUNS[2])
    assert reply.splitlines()[1] == "Watch from 30 Nov 2026 to 28 Feb 2027, the 90th day; Juno Pettigrew (EMP-3027), machine operator."


@pytest.mark.parametrize("message", list(STOPS))
def test_wp_a_date_before_the_company_date_or_a_scope_with_no_permit_stops_with_the_systems_sentence(client, message):
    s = step(WP)
    found = s.find_the_date(message)
    got = read_watch(client, json.loads(found))
    assert stops(s.save_body, got, found) == STOPS[message]


def test_wp_an_employee_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save."""
    found = json.loads(step(WP).find_the_date(NOT_HELD))
    answer = client.get(READ, headers=H, params=found)
    assert answer.status_code == 404 and "EMP-4299" in answer.text and "nothing was saved" in answer.text


D = {"as_at": "2026-11-30", "employee_id": ""}


@pytest.mark.parametrize("message", ["30 Nov 2026", "Watch permit expiries as at 30 Nov 2026.", "2026-11-30",
                                     "as_at: 30 Nov 2026", "as_at 30 Nov 2026", "as_at: 2026-11-30", json.dumps({"as_at": "30 Nov 2026"}),
                                     json.dumps({"as_at": "30 Nov 2026"}) + " 30 Nov 2026", "as_at: 30 Nov 2026 30 Nov 2026",
                                     "Watch permit expiries as at 30 November 2026.", "as at 30 nov 2026"])
def test_wp_the_first_step_reads_the_date_in_every_shape_a_run_sends(message):
    assert json.loads(step(WP).find_the_date(message)) == D


@pytest.mark.parametrize("message", ["Watch permit expiries as at .", "", "as_at:", json.dumps({"as_at": ""}),
                                     "Watch permit expiries as at null."])
def test_wp_a_message_that_names_no_date_reads_the_company_date(message):
    assert json.loads(step(WP).find_the_date(message)) == {"as_at": "", "employee_id": ""}


@pytest.mark.parametrize("message", ["EMP-3044", "Watch permit expiries as at EMP-3044.", "as_at: EMP-3044",
                                     json.dumps({"as_at": "EMP-3044"})])
def test_wp_the_first_step_reads_an_employee_id_in_every_shape(message):
    assert json.loads(step(WP).find_the_date(message)) == {"as_at": "", "employee_id": "EMP-3044"}


def test_wp_a_later_date_and_an_employee_together_are_read_together(client):
    got, args, saved, reply = wp_run(client, "Watch permit expiries for EMP-3042 as at 15 Dec 2026.")
    assert args["as_at"] == "2026-12-15" and args["employee_id"] == "EMP-3042"
    assert "Work permit expires 1 Mar 2027, 76 days after 15 Dec 2026" in reply


@pytest.mark.parametrize("message, fault", [("Compare 30 Nov 2026 with 7 Dec 2026.", "it names 2026-11-30, 2026-12-07."),
                                            ("Watch EMP-3044 and EMP-3053.", "it names EMP-3044, EMP-3053.")])
def test_wp_a_message_with_two_dates_or_two_employees_stops_first(message, fault):
    assert fault in stops(step(WP).find_the_date, message)


def test_wp_another_date_or_scope_than_the_one_asked_for_stops(client):
    s = step(WP)
    said = stops(s.save_body, read_watch(client, {"as_at": "2026-12-07"}), s.find_the_date("30 Nov 2026"))
    assert said.startswith("The message names 30 Nov 2026 and the date that was read is 7 Dec 2026.")
    said = stops(s.save_body, read_watch(client, {}), s.find_the_date("EMP-3044"))
    assert said.startswith("The message names EMP-3044 and the read is of every employee.")


def _wrong_proposal(got):
    got["added_by_the_company"]["proposal_the_rules_give"] = "for the HR officer, renewals in hand"
    return "is not the one the rows give"


def _permit_left_out(got):
    rows = got["added_by_the_company"]["rows"]
    rows[:] = [r for r in rows if "WPM-5803" not in r["item"]]
    return "are not each permit read once"


def _withheld_note_dropped(got):
    rows = got["added_by_the_company"]["rows"]
    rows[:] = [r for r in rows if r["standing"] != "personal data point"]
    return "the personal data point rows do not match"


def _a_mark_that_judges(got):
    got["added_by_the_company"]["rows"][0]["standing"] = "may not work"
    return 'has the standing "may not work"'


def _quiet_permit_with_a_row(got):
    got["added_by_the_company"]["permits_taking_no_row"].append("WPM-5801")
    return "are not each permit read once"


@pytest.mark.parametrize("wrong", [_wrong_proposal, _permit_left_out, _withheld_note_dropped, _a_mark_that_judges,
                                   _quiet_permit_with_a_row], ids=lambda f: f.__name__.strip("_"))
def test_wp_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, wrong):
    got = changed(read_watch(client, {"as_at": "30 Nov 2026"}))
    fault = wrong(got)
    said = stops(step(WP).save_body, got, step(WP).find_the_date(RUNS[0]))
    assert fault in said and said.endswith("Nothing was checked or saved."), said
    assert client.get(WATCHES, headers=H, params={"as_at": "30 Nov 2026"}).json()["items"] == []


def test_wp_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(WP)
    got, args, saved, _ = wp_run(client, RUNS[3])
    other = changed(saved)
    other["draft"]["rows"][0]["mark"] = "expired"
    assert "does not hold the rows and the proposal that were checked" in stops(s.render_reply, got, other)
    assert "did not say that the watch from 30 Nov 2026 was saved" in stops(s.render_reply, got, {"applied": False})
    assert "Saved: not yet." in s.render_reply(got, {"error": "The call needs approval by an administrator."})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", [RUNS[0], RUNS[1], RUNS[2]])
def test_wp_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(WP)
    files = code_files_of(WP)
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == s.find_the_date(message)
    assert run(pasted(files["1"], "", {"trigger.as_at": message}, as_json)) == found
    got = read_watch(client, json.loads(found))
    args = json.loads(run(pasted(files["2"], message, {"get_permit_expiry_watch": got, "find_the_date": found}, as_json)))
    assert args == s.save_body(got, found)
    assert json.loads(run(pasted(files["2"], message, {"get_permit_expiry_watch": as_mcp(got), "find_the_date": found},
                                 as_json))) == args
    saved = save(client, WATCHES, args)
    reply = run(pasted(files["3"], message, {"get_permit_expiry_watch": got, "save_permit_expiry_watch": saved}, as_json))
    assert reply == s.render_reply(got, saved)
