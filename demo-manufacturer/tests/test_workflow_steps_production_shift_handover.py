"""The workflow of Production Shift Handover: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the MES's read
of the shift with its check gives every row with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "production-shift-handover"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Production Shift Handover is not next to this copy of the company", allow_module_level=True)

CASES = ('SFT-3101', 'SFT-3102', 'SFT-3103', 'SFT-3104', 'SFT-3105')


def message(value: str) -> str:
    return 'Write the handover of shift %s.' % value


def case_path(value: str) -> str:
    return "/mes/shifts/%s/check" % value


def drafts_path(value: str) -> str:
    return "/mes/shifts/%s/handovers" % value


def one_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_shift(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["shift_id"]), args, "shift_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("value", CASES)
def test_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(AGENT, message(value))
    case, args, saved, reply = one_run(client, message(value))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["shift_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value, count", [("SFT-3101", 3), ("SFT-3102", 4), ("SFT-3103", 3), ("SFT-3104", 3), ("SFT-3105", 4)])
def test_the_table_has_one_row_for_each_row_of_the_read(client, value, count):
    case, args, saved, reply = one_run(client, message(value))
    assert len(args["rows"]) == count and len(rows_of(reply)) == count
    assert [int(r[0]) for r in rows_of(reply)] == list(range(1, count + 1))
    assert all(len(r) == 6 and r[1] and not r[2].startswith("-") for r in rows_of(reply))
    assert [r["what_the_records_show"] for r in args["rows"]] == [x["sentence"] for x in case["added_by_the_company"]["check_rows"]]
    assert saved["draft"]["rows"] == args["rows"]


def test_the_summary_has_four_lines_and_the_saved_line_last(client):
    for value in CASES:
        case, args, saved, reply = one_run(client, message(value))
        lines = reply.split("\n\n")[0].splitlines()
        assert lines[0] == "Summary" and len(lines) == 5 and lines[-1].startswith("Saved: version ")
        assert lines[1] == case["added_by_the_company"]["headline"] and lines[3] == case["added_by_the_company"]["decides"]
        assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_a_value_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message("SFT-3199"))
    assert step(AGENT).find_shift(message("SFT-3199")) == "SFT-3199"
    answer = client.get(case_path("SFT-3199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ['SFT-3101', 'Write the handover of shift SFT-3101.', 'shift_id: SFT-3101', 'shift_id: SFT-3101 SFT-3101', 'shift_id SFT-3101', '{"shift_id": "SFT-3101"}', '{"shift_id": "SFT-3101"} SFT-3101', 'Write the handover of shift SFT-3101.\nshift_id: SFT-3101'])
def test_the_value_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_shift(sent) == "SFT-3101"


@pytest.mark.parametrize("sent, fault", [
    ('Write the handover of shift SFT-3101 and SFT-3102.', "it names SFT-3101 and SFT-3102."),
    ("Write the handover of the shift.", "The message names no"),
    ('{"shift_id": ""}', "The message names no"),
    ("", "The message names no"),
])
def test_a_message_without_one_value_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_shift, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path("SFT-3101")), "SFT-3102")
    assert "The message names SFT-3102 and the shift that was read is SFT-3101." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)

    def changed_read(value="SFT-3101"):
        return json.loads(json.dumps(read(client, case_path(value))))

    def rows(case):
        return case["added_by_the_company"]["check_rows"]

    def restand(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_company"]["standing_by_row"][rows(case)[n]["item"]] = standing

    changed = changed_read()
    rows(changed)[0]["standing"] = "approved"
    assert 'has the standing "approved"' in stopped(s.checked_read, changed, "SFT-3101")
    changed = changed_read()
    del rows(changed)[0]
    assert "the standing of each row is not the standing the read gives by row" in stopped(s.checked_read, changed, "SFT-3101")
    changed = changed_read()
    del changed["added_by_the_company"]["headline"]
    assert "lacks headline" in stopped(s.checked_read, changed, "SFT-3101")
    changed = changed_read()
    rows(changed)[0]["rule"] = "XX-9"
    assert "turns on XX-9" in stopped(s.checked_read, changed, "SFT-3101")
    changed = changed_read()
    changed["added_by_the_company"]["proposal_the_rules_give"] = 'for the incoming shift supervisor, a line stopped to pick up'
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, "SFT-3101")
    changed = changed_read("SFT-3102")
    restand(changed, 0, "on plan")
    assert "the LN-11 is on plan and its facts give behind plan" in stopped(s.checked_read, changed, "SFT-3102")
    changed = changed_read("SFT-3103")
    restand(changed, 0, "behind plan")
    assert "the LN-21 is behind plan and its facts give stopped" in stopped(s.checked_read, changed, "SFT-3103")
    changed = changed_read("SFT-3101")
    restand(changed, 1, "behind plan")
    assert "the LN-12 is behind plan and its facts give on plan" in stopped(s.checked_read, changed, "SFT-3101")
    changed = changed_read("SFT-3104")
    restand(changed, 0, "on plan")
    assert "the LN-21 is on plan and its facts give cannot tell" in stopped(s.checked_read, changed, "SFT-3104")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message("SFT-3101"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the incoming shift supervisor, a line stopped to pick up'
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of SFT-3101 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message("SFT-3102"), message("SFT-3105"), '{"shift_id": "SFT-3103"} SFT-3103'])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_shift(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_shift_handover": case, "find_the_shift": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["shift_id"]), args, "shift_id")
    reply = run(pasted(files["3"], sent, {"get_shift_handover": case, "save_shift_handover": saved}, as_json))
    assert reply == s.render_reply(case, saved)
