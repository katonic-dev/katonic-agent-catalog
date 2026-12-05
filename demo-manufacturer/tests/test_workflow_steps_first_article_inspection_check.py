"""The workflow of First Article Inspection Check: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the QMS's read
of the first article report with its check gives every row with its standing and sentence, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "first-article-inspection-check"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of First Article Inspection Check is not next to this copy of the company", allow_module_level=True)

CASES = ('FAI-8001', 'FAI-8002', 'FAI-8003', 'FAI-8004', 'FAI-8005', 'FAI-8006',)


def message(value: str) -> str:
    return "Check first article report %s." % value


def case_path(value: str) -> str:
    return "/qms/first-articles/%s/check" % value


def drafts_path(value: str) -> str:
    return "/qms/first-articles/%s/first-article-checks" % value


def one_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_report(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["report_id"]), args, "report_id")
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
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["report_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value, count", [("FAI-8001", 4), ("FAI-8002", 4), ("FAI-8003", 4), ("FAI-8004", 3), ("FAI-8005", 3), ("FAI-8006", 1)])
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
    test = the_test(AGENT, message("FAI-8099"))
    assert step(AGENT).find_report(message("FAI-8099")) == "FAI-8099"
    answer = client.get(case_path("FAI-8099"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ["FAI-8001", "Check first article report FAI-8001.", "report_id: FAI-8001", "report_id: FAI-8001 FAI-8001", "report_id FAI-8001", "{\"report_id\": \"FAI-8001\"}", "{\"report_id\": \"FAI-8001\"} FAI-8001", "Check first article report FAI-8001.\nreport_id: FAI-8001"])
def test_the_value_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_report(sent) == "FAI-8001"


@pytest.mark.parametrize("sent, fault", [
    ("Check first article report FAI-8001 and FAI-8002.", "it names FAI-8001 and FAI-8002."),
    ("Check the first article report submitted.", "The message names no"),
    ("{\"report_id\": \"\"}", "The message names no"),
    ("", "The message names no"),
])
def test_a_message_without_one_value_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_report, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path("FAI-8001")), "FAI-8002")
    assert "The message names FAI-8002 and the first article report that was read is FAI-8001." in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)

    def changed_read(value="FAI-8001"):
        return json.loads(json.dumps(read(client, case_path(value))))

    def rows(case):
        return case["added_by_the_company"]["check_rows"]

    def restand(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_company"]["standing_by_row"][rows(case)[n]["item"]] = standing

    changed = changed_read()
    rows(changed)[0]["standing"] = "approved"
    assert 'has the standing "approved"' in stopped(s.checked_read, changed, "FAI-8001")
    changed = changed_read()
    del rows(changed)[0]
    assert "the standing of each row is not the standing the read gives by row" in stopped(s.checked_read, changed, "FAI-8001")
    changed = changed_read()
    del changed["added_by_the_company"]["headline"]
    assert "lacks headline" in stopped(s.checked_read, changed, "FAI-8001")
    changed = changed_read()
    rows(changed)[0]["rule"] = "XX-9"
    assert "turns on XX-9" in stopped(s.checked_read, changed, "FAI-8001")
    changed = changed_read()
    changed["added_by_the_company"]["proposal_the_rules_give"] = "for the quality engineer, first article inspected to the wrong revision"
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, "FAI-8001")
    changed = changed_read("FAI-8001")
    restand(changed, [r["item"] for r in rows(changed)].index("balloon 1"), "out of tolerance")
    assert "the balloon 1 is out of tolerance and its facts give in tolerance" in stopped(s.checked_read, changed, "FAI-8001")
    changed = changed_read("FAI-8002")
    restand(changed, [r["item"] for r in rows(changed)].index("balloon 1"), "in tolerance")
    assert "the balloon 1 is in tolerance and its facts give out of tolerance" in stopped(s.checked_read, changed, "FAI-8002")
    changed = changed_read("FAI-8004")
    restand(changed, [r["item"] for r in rows(changed)].index("drawing"), "revision checked")
    assert "the drawing is revision checked and its facts give wrong revision" in stopped(s.checked_read, changed, "FAI-8004")
    changed = changed_read("FAI-8005")
    restand(changed, [r["item"] for r in rows(changed)].index("balloon 1"), "in tolerance")
    assert "the balloon 1 is in tolerance and its facts give cannot tell" in stopped(s.checked_read, changed, "FAI-8005")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message("FAI-8001"))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the quality engineer, first article inspected to the wrong revision"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of FAI-8001 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", ["Check first article report FAI-8002.", "Check first article report FAI-8003.", "{\"report_id\": \"FAI-8006\"} FAI-8006"])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_report(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_first_article_check": case, "find_the_report": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["report_id"]), args, "report_id")
    reply = run(pasted(files["3"], sent, {"get_first_article_check": case, "save_first_article_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_a_record_that_arrives_is_checked_from_the_arrivals_message(client):
    for _ in range(2):
        made = client.post("/admin/simulate/first-article-submitted", headers=H).json()
        assert made["item_id"] in made["message"]
        case, args, saved, reply = one_run(client, made["message"])
        assert case["id"] == made["item_id"] and reply.splitlines()[-1].startswith("Proposal: ")
