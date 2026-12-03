"""The workflow of Student Attendance Exception Review: its code steps, held to this university at university date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the records system's
read of a month gives every row with its title, standing, sentence and source, and code writes the attendance review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "attendance-exception-review"
if AG not in FORMS:
    pytest.skip("the workflow folder of Student Attendance Exception Review is not next to this copy of the university", allow_module_level=True)

CASES = ('2026-10', '2026-09', '2026-11')
UNKNOWN = "2026-12"
FIELD = "month"


def message(ident: str) -> str:
    return "Review the attendance for %s." % ident


def case_path(ident: str) -> str:
    return "/records/attendance/%s/review" % ident


def drafts_path(ident: str) -> str:
    return "/records/attendance/%s/reviews" % ident


def ag_run(client, sent: str):
    """One run of the workflow on this university: steps 2 to 6 of workflow/README.md."""
    s = step(AG)
    asked = s.find_month(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("ident", CASES)
def test_a_run_passes_the_checks_of_its_test(client, ident):
    test = the_test(AG, message(ident))
    case, args, saved, reply = ag_run(client, message(ident))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"][FIELD])) == []
    after = read(client, case_path(ident))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("ident", CASES)
def test_each_row_is_the_systems_sentence_and_standing(client, ident):
    case, args, saved, reply = ag_run(client, message(ident))
    measures = case["added_by_the_university"]["measures"]
    assert [r["item"] for r in args["rows"]] == ["%s %s" % (m["item"], m["title"]) for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert [r["what_the_records_show"] for r in args["rows"]] == [" ".join(m["sentence"].split()) for m in measures]
    table = rows_of(reply)
    assert len(table) == len(measures) and all(len(r) == 5 and not r[1].startswith("-") and not r[2].startswith("-") for r in table)
    assert [r[0] for r in table] == [str(n) for n in range(1, len(measures) + 1)]
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_a_percentage_exactly_on_a_threshold_is_not_below_it(client):
    *_, args, saved, reply = ag_run(client, message("2026-09"))
    row = [r for r in args["rows"] if r["item"].startswith("STU-24002")][0]
    assert row["mark"] == "clear" and "exactly 80%" in row["what_the_records_show"]
    *_, args, saved, reply = ag_run(client, message("2026-10"))
    row = [r for r in args["rows"] if r["item"].startswith("STU-24003")][0]
    assert row["mark"] == "first threshold" and "exactly 60%" in row["what_the_records_show"]


def test_registers_missing_is_cannot_tell_and_settled_first(client):
    *_, args, saved, reply = ag_run(client, message("2026-11"))
    marks = {r["item"].split()[0]: r["mark"] for r in args["rows"]}
    assert marks["STU-24002"] == "cannot tell" and marks["STU-24011"] == "clear" and marks["STU-24003"] == "clear"
    assert "To settle first: STU-24002, where more than a quarter of the registers are missing." in args["summary"]
    assert args["proposal"] == "for the student attendance officer, registers missing"


def test_a_part_time_student_is_not_monitored(client):
    *_, args, saved, reply = ag_run(client, message("2026-10"))
    assert [r["mark"] for r in args["rows"] if r["item"].startswith("STU-24012")] == ["not monitored"]


def test_an_id_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).find_month(message(UNKNOWN)) == UNKNOWN
    answer = client.get(case_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    "2026-10",
    message("2026-10"),
    FIELD + ": 2026-10",
    FIELD + ": 2026-10 2026-10",
    FIELD + " 2026-10",
    '{"%s": "2026-10"}' % FIELD,
    '{"%s": "2026-10"} 2026-10' % FIELD,
    message("2026-10".lower()),
    message("2026-10") + "\n" + FIELD + ": 2026-10",
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).find_month(sent) == "2026-10"


@pytest.mark.parametrize("sent, fault", [
    (message("2026-10") + " and 2026-09", "it names 2026-10 and 2026-09."),
    ("Check it, please.", "The message names no month."),
    ('{"%s": ""}' % FIELD, "The message names no month."),
    ("", "The message names no month."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).find_month, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AG).checked_read, read(client, case_path("2026-10")), "2026-09")
    assert "The message names 2026-09 and the month that was read is 2026-10." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = read(client, case_path("2026-10"))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_university"])
        return stopped(s.checked_read, changed, "2026-10")

    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["measures"][0]["item"]: "x"}))
    assert "lacks measures" in changed_with(lambda w: w.pop("measures"))
    assert "lacks title" in changed_with(lambda w: w["measures"][0].pop("title"))
    assert "one item twice" in changed_with(lambda w: w["measures"].append(dict(w["measures"][0])))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, args, saved, _ = ag_run(client, message("2026-10"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the attendance review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the attendance review of 2026-10 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_month(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_attendance_review": case, "find_the_month": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    reply = run(pasted(files["3"], sent, {"get_attendance_review": case, "save_attendance_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
