"""The workflow of Material Planning Exception Review: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the ERP's read
of the planning run with its check gives every row with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "material-planning-exception-review"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Material Planning Exception Review is not next to this copy of the company", allow_module_level=True)

CASES = ('MPR-7701', 'MPR-7702', 'MPR-7703', 'MPR-7704', 'MPR-7705', 'MPR-7706',)


def message(value: str) -> str:
    return "Review the exception messages of planning run %s." % value


def case_path(value: str) -> str:
    return "/erp/planning-runs/%s/check" % value


def drafts_path(value: str) -> str:
    return "/erp/planning-runs/%s/exception-reviews" % value


def one_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_run(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["run_id"]), args, "run_id")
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
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["run_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value, count", [("MPR-7701", 2), ("MPR-7702", 2), ("MPR-7703", 2), ("MPR-7704", 2), ("MPR-7705", 2), ("MPR-7706", 1)])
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
    test = the_test(AGENT, message("MPR-7799"))
    assert step(AGENT).find_run(message("MPR-7799")) == "MPR-7799"
    answer = client.get(case_path("MPR-7799"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ["MPR-7701", "Review the exception messages of planning run MPR-7701.", "run_id: MPR-7701", "run_id: MPR-7701 MPR-7701", "run_id MPR-7701", "{\"run_id\": \"MPR-7701\"}", "{\"run_id\": \"MPR-7701\"} MPR-7701", "Review the exception messages of planning run MPR-7701.\nrun_id: MPR-7701"])
def test_the_value_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_run(sent) == "MPR-7701"


@pytest.mark.parametrize("sent, fault", [
    ("Review the exception messages of planning run MPR-7701 and MPR-7702.", "it names MPR-7701 and MPR-7702."),
    ("Review the exception messages of the night's planning run.", "The message names no"),
    ("{\"run_id\": \"\"}", "The message names no"),
    ("", "The message names no"),
])
def test_a_message_without_one_value_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_run, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path("MPR-7701")), "MPR-7702")
    assert "The message names MPR-7702 and the planning run that was read is MPR-7701." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)

    def changed_read(value="MPR-7701"):
        return json.loads(json.dumps(read(client, case_path(value))))

    def rows(case):
        return case["added_by_the_company"]["check_rows"]

    def restand(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_company"]["standing_by_row"][rows(case)[n]["item"]] = standing

    changed = changed_read()
    rows(changed)[0]["standing"] = "approved"
    assert 'has the standing "approved"' in stopped(s.checked_read, changed, "MPR-7701")
    changed = changed_read()
    del rows(changed)[0]
    assert "the standing of each row is not the standing the read gives by row" in stopped(s.checked_read, changed, "MPR-7701")
    changed = changed_read()
    del changed["added_by_the_company"]["headline"]
    assert "lacks headline" in stopped(s.checked_read, changed, "MPR-7701")
    changed = changed_read()
    rows(changed)[0]["rule"] = "XX-9"
    assert "turns on XX-9" in stopped(s.checked_read, changed, "MPR-7701")
    changed = changed_read()
    changed["added_by_the_company"]["proposal_the_rules_give"] = "for the production planner, cannot tell: records missing"
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, "MPR-7701")
    changed = changed_read("MPR-7701")
    restand(changed, [r["item"] for r in rows(changed)].index("message PEX-7711"), "settled")
    assert "the message PEX-7711 is settled and its facts give pull in" in stopped(s.checked_read, changed, "MPR-7701")
    changed = changed_read("MPR-7703")
    restand(changed, [r["item"] for r in rows(changed)].index("message PEX-7731"), "pull in")
    assert "the message PEX-7731 is pull in and its facts give settled" in stopped(s.checked_read, changed, "MPR-7703")
    changed = changed_read("MPR-7705")
    restand(changed, [r["item"] for r in rows(changed)].index("message PEX-7751"), "past due")
    assert "the message PEX-7751 is past due and its facts give settled" in stopped(s.checked_read, changed, "MPR-7705")
    changed = changed_read("MPR-7704")
    restand(changed, [r["item"] for r in rows(changed)].index("message PEX-7742"), "pull in")
    assert "the message PEX-7742 is pull in and its facts give cannot tell" in stopped(s.checked_read, changed, "MPR-7704")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message("MPR-7701"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the production planner, cannot tell: records missing"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of MPR-7701 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", ["Review the exception messages of planning run MPR-7702.", "Review the exception messages of planning run MPR-7703.", "{\"run_id\": \"MPR-7706\"} MPR-7706"])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_run(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_exception_review": case, "find_the_run": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["run_id"]), args, "run_id")
    reply = run(pasted(files["3"], sent, {"get_exception_review": case, "save_exception_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
