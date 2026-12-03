"""The workflow of Ground Handling Service Level Report: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the airport system's
read gives every row with its standing, sentence and source, and code writes the service level report.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "ground-handling-service-level-report"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Ground Handling Service Level Report is not next to this copy of the company", allow_module_level=True)

CASES = ('2026-11', '2026-10', '2026-09', '2026-08')


def message(value: str) -> str:
    return "Report the ground handling service levels for %s." % value


def case_path(value: str) -> str:
    return "/airport/handling-months/%s/service-levels" % value


def drafts_path(value: str) -> str:
    return "/airport/handling-months/%s/service-level-reports" % value


def handling_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_month(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["month"]), args, "month")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("value", CASES)
def test_handling_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(AGENT, message(value))
    case, args, saved, reply = handling_run(client, message(value))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["month"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value", CASES)
def test_handling_each_row_is_the_systems_sentence_and_standing(client, value):
    case, args, saved, reply = handling_run(client, message(value))
    rows = case["added_by_the_system"]["rows"]
    assert [r["item"] for r in args["rows"]] == [r["item"] for r in rows]
    assert [r["mark"] for r in args["rows"]] == [r["standing"] for r in rows]
    assert [r["what_the_records_show"] for r in args["rows"]] == [r["sentence"] for r in rows]
    table = rows_of(reply)
    assert len(table) == len(rows) and all(len(r) == 5 and not r[1].startswith("-") for r in table)
    assert [r[0] for r in table] == [str(n) for n in range(1, len(rows) + 1)]
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


def test_handling_a_month_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message("2026-05"))
    assert step(AGENT).find_month(message("2026-05")) == "2026-05"
    answer = client.get(case_path("2026-05"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"].lower()


@pytest.mark.parametrize("sent", ['2026-11', 'Report the ground handling service levels for 2026-11.', 'month: 2026-11', 'month 2026-11', '{"month": "2026-11"}', 'Report the ground handling service levels for November 2026.', 'Report the ground handling service levels for Nov 2026.\nmonth: 2026-11'])
def test_handling_the_month_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_month(sent) == "2026-11"


@pytest.mark.parametrize("sent, fault", [('Report the ground handling service levels for 2026-11 and 2026-10.', 'must name one month')])
def test_handling_a_message_without_one_month_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_month, sent)


def test_handling_another_month_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path(CASES[0])), CASES[1])
    assert "The message names %s and the read is of %s." % (CASES[1], CASES[0]) in said


def test_handling_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)
    case = read(client, case_path(CASES[0]))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_system"])
        return stopped(s.checked_read, changed, CASES[0])

    assert 'has the standing "approved"' in changed_with(lambda w: w["rows"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["rows"][0]["item"]: "cannot tell" if w["rows"][0]["standing"] != "cannot tell" else "met target"}))
    assert "an item is given twice" in changed_with(lambda w: w["rows"].append(dict(w["rows"][0])))
    assert "it holds no row" in changed_with(lambda w: w.update(rows=[], standing_by_item={}))
    assert "lacks rows" in changed_with(lambda w: w.pop("rows"))
    assert "handler's figures" in changed_with(lambda w: w["rows"][0]["facts"].pop("measured"))


def test_handling_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = handling_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the ground operations manager, a service level below target" if args["proposal"] != "for the ground operations manager, a service level below target" else "for the ground operations manager, every service level met"
    assert "does not hold the service level report that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the service level report of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message(CASES[0]), message(CASES[1]), '{"month": "%s"} %s' % (CASES[2], CASES[2])])
def test_handling_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_month(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_service_level_report": case, "find_the_month": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["month"]), args, "month")
    reply = run(pasted(files["3"], sent, {"get_service_level_report": case, "save_service_level_report": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_handling_an_empty_field_reads_the_month_before(client):
    s = step(AGENT)
    assert s.find_month(message("")) == "last"
    case = s.checked_read(read(client, case_path("last")), "last")
    assert case["id"] == "2026-10"
    assert s.save_body(case)["month"] == "2026-10"
