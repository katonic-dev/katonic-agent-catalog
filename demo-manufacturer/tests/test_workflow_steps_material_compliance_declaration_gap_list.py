"""The workflow of Material Compliance Declaration Gap List: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the QMS's read
of the compliance scope with its check gives every row with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "material-compliance-declaration-gap-list"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Material Compliance Declaration Gap List is not next to this copy of the company", allow_module_level=True)

CASES = ('MCG-9001', 'MCG-9002', 'MCG-9003',)


def message(value: str) -> str:
    return "List the declaration gaps of compliance scope %s." % value


def case_path(value: str) -> str:
    return "/qms/compliance-scopes/%s/check" % value


def drafts_path(value: str) -> str:
    return "/qms/compliance-scopes/%s/declaration-gap-lists" % value


def one_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_scope(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["scope_id"]), args, "scope_id")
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
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["scope_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value, count", [("MCG-9001", 2), ("MCG-9002", 1), ("MCG-9003", 2)])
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
    test = the_test(AGENT, message("MCG-9099"))
    assert step(AGENT).find_scope(message("MCG-9099")) == "MCG-9099"
    answer = client.get(case_path("MCG-9099"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ["MCG-9001", "List the declaration gaps of compliance scope MCG-9001.", "scope_id: MCG-9001", "scope_id: MCG-9001 MCG-9001", "scope_id MCG-9001", "{\"scope_id\": \"MCG-9001\"}", "{\"scope_id\": \"MCG-9001\"} MCG-9001", "List the declaration gaps of compliance scope MCG-9001.\nscope_id: MCG-9001"])
def test_the_value_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_scope(sent) == "MCG-9001"


@pytest.mark.parametrize("sent, fault", [
    ("List the declaration gaps of compliance scope MCG-9001 and MCG-9002.", "it names MCG-9001 and MCG-9002."),
    ("List the declaration gaps of the week.", "The message names no"),
    ("{\"scope_id\": \"\"}", "The message names no"),
    ("", "The message names no"),
])
def test_a_message_without_one_value_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_scope, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path("MCG-9001")), "MCG-9002")
    assert "The message names MCG-9002 and the compliance scope that was read is MCG-9001." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)

    def changed_read(value="MCG-9001"):
        return json.loads(json.dumps(read(client, case_path(value))))

    def rows(case):
        return case["added_by_the_company"]["check_rows"]

    def restand(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_company"]["standing_by_row"][rows(case)[n]["item"]] = standing

    changed = changed_read()
    rows(changed)[0]["standing"] = "accepted as is"
    assert 'has the standing "accepted as is"' in stopped(s.checked_read, changed, "MCG-9001")
    changed = changed_read()
    del rows(changed)[0]
    assert "the standing of each row is not the standing the read gives by row" in stopped(s.checked_read, changed, "MCG-9001")
    changed = changed_read()
    del changed["added_by_the_company"]["headline"]
    assert "lacks headline" in stopped(s.checked_read, changed, "MCG-9001")
    changed = changed_read()
    rows(changed)[0]["rule"] = "XX-9"
    assert "turns on XX-9" in stopped(s.checked_read, changed, "MCG-9001")
    changed = changed_read()
    changed["added_by_the_company"]["proposal_the_rules_give"] = "for the quality manager, cannot tell: declarations incomplete"
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, "MCG-9001")
    changed = changed_read("MCG-9001")
    restand(changed, [r["item"] for r in rows(changed)].index("item ITM-1001"), "declared")
    assert "the item ITM-1001 is declared and its facts give expired" in stopped(s.checked_read, changed, "MCG-9001")
    changed = changed_read("MCG-9001")
    restand(changed, [r["item"] for r in rows(changed)].index("item ITM-1002"), "expired")
    assert "the item ITM-1002 is expired and its facts give missing" in stopped(s.checked_read, changed, "MCG-9001")
    changed = changed_read("MCG-9002")
    restand(changed, [r["item"] for r in rows(changed)].index("item ITM-1003"), "cannot tell")
    assert "the item ITM-1003 is cannot tell and its facts give failing" in stopped(s.checked_read, changed, "MCG-9002")
    changed = changed_read("MCG-9003")
    restand(changed, [r["item"] for r in rows(changed)].index("item ITM-2203"), "missing")
    assert "the item ITM-2203 is missing and its facts give declared" in stopped(s.checked_read, changed, "MCG-9003")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message("MCG-9001"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the quality manager, cannot tell: declarations incomplete"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of MCG-9001 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", ["List the declaration gaps of compliance scope MCG-9002.", "List the declaration gaps of compliance scope MCG-9003.", "{\"scope_id\": \"MCG-9003\"} MCG-9003"])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_scope(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_declaration_gaps": case, "find_the_scope": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["scope_id"]), args, "scope_id")
    reply = run(pasted(files["3"], sent, {"get_declaration_gaps": case, "save_declaration_gap_list": saved}, as_json))
    assert reply == s.render_reply(case, saved)
