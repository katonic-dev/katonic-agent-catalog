"""The workflow of Premises Inspection Due List: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every part of the due list, and code writes it.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

PID = "premises-inspection-due-list"
if PID not in FORMS:
    pytest.skip("the workflow folder of Premises Inspection Due List is not next to this copy of the authority", allow_module_level=True)

CASES = ('2026-12', '2026-11', '2027-01', '2027-02')
MESSAGE = "List the food inspections due in %s."
READ = "/licensing/inspection-due/%s"
SAVES = "/licensing/inspection-due/%s/drafts"


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def pid_run(client, case_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(PID)
    asked = s.find_month(MESSAGE % case_id)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "month")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("case_id", CASES)
def test_pid_a_run_passes_the_checks_of_its_test(authority, case_id):
    test = the_test(PID, MESSAGE % case_id)
    before = read(authority, READ % case_id)
    case, args, saved, reply = pid_run(authority, case_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], SAVES % case_id) == []
    after = read(authority, READ % case_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_pid_each_part_is_a_row_with_the_systems_standing(authority):
    for case_id in CASES:
        case, args, saved, reply = pid_run(authority, case_id)
        parts = case["added_by_the_authority"]["parts"]
        assert [r["standing"] for r in args["rows"]] == [p["standing"] for p in parts]
        assert all(p["sentence"].rstrip(".") in r["what_the_records_show"] for r, p in zip(args["rows"], parts))


def test_pid_a_month_in_words_is_read_as_its_year_and_month():
    s = step(PID)
    assert s.find_month("List the food inspections due in December 2026.") == "2026-12"
    assert s.find_month("month: january 2027") == "2027-01"
    assert s.find_month("Inspections due in 2026-12, as of 2026-11-30.") == "2026-12"


def test_pid_a_due_date_on_the_first_or_last_day_is_in_its_month_and_no_other(authority):
    december = read(authority, READ % "2026-12")["added_by_the_authority"]["parts"]
    january = read(authority, READ % "2027-01")["added_by_the_authority"]["parts"]
    assert any("PRM-1151" in p["part"] and "31 Dec 2026, the last day of the month" in p["sentence"] for p in december)
    assert not any("PRM-1150" in p["part"] for p in december)
    assert any("PRM-1150" in p["part"] and "1 Jan 2027, the first day of the month" in p["sentence"] for p in january)
    assert not any("PRM-1151" in p["part"] for p in january)


@pytest.mark.parametrize("message, field", form_shapes("month", "2026-12", MESSAGE % "2026-12"))
def test_pid_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(PID).find_month("%s %s" % (message, field)) == "2026-12"
    assert run(pasted(code_files_of(PID)["1"], message, {"trigger.month": field})) == "2026-12"


@pytest.mark.parametrize("message, fault", [("List the inspections due next month.", "It names none."), ("Compare 2026-12 with January 2027.", "It names 2026-12, 2027-01.")])
def test_pid_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PID).find_month(message)
    assert fault in str(stop.value)


def test_pid_a_case_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get(READ % "2027-06", headers=H)
    assert answer.status_code == 404 and "2027-06" in answer.text and "nothing was saved" in answer.text


def test_pid_another_case_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(PID).checked_read(read(authority, READ % CASES[0]), CASES[1])
    assert "The message names %s and the" % CASES[1] in str(stop.value) and "read is %s." % CASES[0] in str(stop.value)


def test_pid_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(PID)
    case, args, saved, _ = pid_run(authority, CASES[0])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the due list that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the due list of %s was saved" % CASES[0] in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", CASES[:2])
def test_pid_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, case_id):
    s = step(PID)
    files = code_files_of(PID)
    found = run(pasted(files["1"], "", {"trigger.month": case_id}, as_json))
    assert found == case_id
    case = read(authority, READ % case_id)
    args = json.loads(run(pasted(files["2"], MESSAGE % case_id, {"get_inspection_due_list": case, "find_the_month": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, case_id))
    saved = save(authority, SAVES % case_id, args, "month")
    reply = run(pasted(files["3"], MESSAGE % case_id, {"get_inspection_due_list": case, "save_inspection_due_list": saved}, as_json))
    assert reply == s.render_reply(case, saved)
