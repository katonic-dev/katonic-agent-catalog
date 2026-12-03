"""The workflow of Capital Project Status Report: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the assets system's read
of a capital project gives every milestone and the forecast at completion with its rule, standing and sentence, and code
writes the report.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CP = "capital-project-status-report"
if CP not in FORMS:
    pytest.skip("the workflow folder of Capital Project Status Report is not next to this copy of the utility", allow_module_level=True)

PROJECTS = ("CPX-1101", "CPX-1102", "CPX-1103", "CPX-1104")
MESSAGE = "Prepare the status report of capital project %s."


def cp_run(client, project_id: str, case=None):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(CP)
    asked = s.find_project_id(MESSAGE % project_id)
    case = s.checked_read(case or read(client, "/assets/capital-projects/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/assets/capital-projects/%s/status-reports" % asked, args, "project_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("project_id", PROJECTS)
def test_cp_a_run_passes_the_checks_of_its_test(client, project_id):
    test = the_test(CP, MESSAGE % project_id)
    before = read(client, "/assets/capital-projects/%s" % project_id)
    case, args, saved, reply = cp_run(client, project_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/assets/capital-projects/%s/status-reports" % project_id) == []
    after = read(client, "/assets/capital-projects/%s" % project_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("project_id, rows, proposal", [
    ("CPX-1101", [("CP-1", "on track")] * 4 + [("CP-4", "on track")], "for the project sponsor, on track"),
    ("CPX-1102", [("CP-2", "slipped")] * 3 + [("CP-4", "on track")], "for the project sponsor, slippage or overspend to review"),
    ("CPX-1103", [("CP-1", "on track")] * 3 + [("CP-4", "over budget")], "for the project sponsor, slippage or overspend to review"),
    ("CPX-1104", [("CP-1", "on track"), ("CP-3", "cannot be told"), ("CP-1", "on track"), ("CP-4", "on track")],
     "for the project sponsor, a record to settle first")])
def test_cp_the_save_holds_one_row_for_each_milestone_then_the_spend(client, project_id, rows, proposal):
    case, args, saved, reply = cp_run(client, project_id)
    assert [(r["rule"], r["mark"]) for r in saved["draft"]["rows"]] == rows
    assert saved["draft"]["proposal"] == proposal
    assert saved["draft"]["drafted_by"] == "Capital Project Status Report (workflow form)"
    assert saved["draft"]["summary"] == args["summary"] and len(args["summary"].splitlines()) == 5


def test_cp_the_figures_come_from_the_system(client):
    *_, args, saved, reply = cp_run(client, "CPX-1103")
    assert "forecast at completion USD 3,440,000, USD 240,000 over the budget, 7.5% of it." in args["rows"][-1]["what_the_records_show"]
    *_, args, saved, reply = cp_run(client, "CPX-1101")
    assert args["rows"][0]["what_the_records_show"] == "M1, design approved: baseline 14 May 2026, done on 9 May 2026, 5 days before the baseline."
    assert "USD 59,600 under the budget." in args["rows"][-1]["what_the_records_show"]


@pytest.mark.parametrize("message", ["CPX-1103", "Report on CPX-1103 for the sponsor.", "project_id: CPX-1103",
                                     "project_id CPX-1103", '{"project_id": "CPX-1103"}', "Prepare the status report of capital project CPX-1103. CPX-1103"])
def test_cp_the_first_step_reads_the_id_in_every_shape(message):
    assert step(CP).find_project_id(message) == "CPX-1103"


@pytest.mark.parametrize("message, fault", [("Report on the Kiln Street main.", "It names none."),
                                            ("Compare CPX-1101 with CPX-1102.", "It names CPX-1101, CPX-1102.")])
def test_cp_a_message_without_one_project_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CP).find_project_id(message)
    assert fault in str(stop.value) and "Nothing was reported or saved." in str(stop.value)


def test_cp_a_project_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/assets/capital-projects/CPX-1199", headers=H)
    assert answer.status_code == 404 and "No capital project with id CPX-1199" in answer.text and "nothing was saved" in answer.text


def test_cp_another_project_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CP).checked_read(read(client, "/assets/capital-projects/CPX-1101"), "CPX-1102")
    assert "The message names CPX-1102 and the project that was read is CPX-1101." in str(stop.value)


def test_cp_a_read_that_lacks_a_milestone_stops(client):
    case = read(client, "/assets/capital-projects/CPX-1102")
    case["added_by_the_utility"]["item_measures"].pop(1)
    with pytest.raises(SystemExit) as stop:
        step(CP).checked_read(case, "CPX-1102")
    assert "one measure for each milestone in order" in str(stop.value)


def test_cp_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CP)
    case, args, saved, _ = cp_run(client, "CPX-1102")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "on track"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the report that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the status report of CPX-1102 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("project_id", ["CPX-1103", "CPX-1104"])
def test_cp_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, project_id):
    s = step(CP)
    message = MESSAGE % project_id
    files = code_files_of(CP)
    found = run(pasted(files["1"], "", {"trigger.project_id": project_id}, as_json))
    assert found == project_id
    assert run(pasted(files["1"], message, {}, as_json)) == project_id
    case = read(client, "/assets/capital-projects/%s" % project_id)
    args = json.loads(run(pasted(files["2"], message, {"get_capital_project": case, "find_the_project": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, project_id))
    saved = save(client, "/assets/capital-projects/%s/status-reports" % project_id, args, "project_id")
    reply = run(pasted(files["3"], message, {"get_capital_project": case, "save_project_status_report": saved}, as_json))
    assert reply == s.render_reply(case, saved)
