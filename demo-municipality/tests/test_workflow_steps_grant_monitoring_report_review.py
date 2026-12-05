"""The workflow of Grant Monitoring Report Review: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every part of the review draft, and code writes it.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

GM = "grant-monitoring-report-review"
if GM not in FORMS:
    pytest.skip("the workflow folder of Grant Monitoring Report Review is not next to this copy of the authority", allow_module_level=True)

CASES = ('GPR-8401', 'GPR-8402', 'GPR-8403', 'GPR-8404')
MESSAGE = "Review the progress report %s."
READ = "/grants/progress-reports/%s"
SAVES = "/grants/progress-reports/%s/drafts"


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def gm_run(client, case_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(GM)
    asked = s.find_id(MESSAGE % case_id)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "report_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("case_id", CASES)
def test_gm_a_run_passes_the_checks_of_its_test(authority, case_id):
    test = the_test(GM, MESSAGE % case_id)
    before = read(authority, READ % case_id)
    case, args, saved, reply = gm_run(authority, case_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], SAVES % case_id) == []
    after = read(authority, READ % case_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_gm_each_part_is_a_row_with_the_systems_standing(authority):
    for case_id in CASES:
        case, args, saved, reply = gm_run(authority, case_id)
        parts = case["added_by_the_authority"]["parts"]
        assert [r["standing"] for r in args["rows"]] == [p["standing"] for p in parts]
        assert all(p["sentence"].rstrip(".") in r["what_the_records_show"] for r, p in zip(args["rows"], parts))


@pytest.mark.parametrize("message, field", form_shapes("report_id", "GPR-8401", MESSAGE % "GPR-8401"))
def test_gm_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(GM).find_id("%s %s" % (message, field)) == "GPR-8401"
    assert run(pasted(code_files_of(GM)["1"], message, {"trigger.report_id": field})) == "GPR-8401"


@pytest.mark.parametrize("message, fault", [("Review the latest progress report.", "It names none."), ("Compare GPR-8401 with GPR-8402.", "It names GPR-8401, GPR-8402.")])
def test_gm_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(GM).find_id(message)
    assert fault in str(stop.value)


def test_gm_a_case_the_system_does_not_hold_ends_at_the_read(authority):
    answer = authority.get(READ % "GPR-8499", headers=H)
    assert answer.status_code == 404 and "GPR-8499" in answer.text and "nothing was saved" in answer.text


def test_gm_another_case_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(GM).checked_read(read(authority, READ % CASES[0]), CASES[1])
    assert "The message names %s and the" % CASES[1] in str(stop.value) and "read is %s." % CASES[0] in str(stop.value)


def test_gm_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(GM)
    case, args, saved, _ = gm_run(authority, CASES[0])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the review draft that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the review draft of %s was saved" % CASES[0] in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", CASES[:2])
def test_gm_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, case_id):
    s = step(GM)
    files = code_files_of(GM)
    found = run(pasted(files["1"], "", {"trigger.report_id": case_id}, as_json))
    assert found == case_id
    case = read(authority, READ % case_id)
    args = json.loads(run(pasted(files["2"], MESSAGE % case_id, {"get_progress_report_review": case, "find_the_report": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, case_id))
    saved = save(authority, SAVES % case_id, args, "report_id")
    reply = run(pasted(files["3"], MESSAGE % case_id, {"get_progress_report_review": case, "save_progress_report_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
