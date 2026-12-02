"""The workflow of Inspection Report Review: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every finding, and code writes the follow-up.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

IN = "inspection-report-review"
if IN not in FORMS:
    pytest.skip("the workflow folder of Inspection Report Review is not next to this copy of the authority", allow_module_level=True)

CASES = ("INR-5401", "INR-5402", "INR-5403")
UNCHANGED_SKIP = ('drafts_on_file',)


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def in_run(client, case_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(IN)
    asked = s.find_report_id('Review inspection report %s.' % case_id)
    case = s.checked_read(read(client, '/licensing/inspection-reports/%s' % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, '/licensing/inspection-reports/%s/follow-ups' % asked, args, 'report_id')
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("case_id", CASES)
def test_in_a_run_passes_the_checks_of_its_test(authority, case_id):
    test = the_test(IN, 'Review inspection report %s.' % case_id)
    before = read(authority, '/licensing/inspection-reports/%s' % case_id)
    case, args, saved, reply = in_run(authority, case_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], '/licensing/inspection-reports/%s/follow-ups' % case_id) == []
    after = read(authority, '/licensing/inspection-reports/%s' % case_id)
    assert {k: v for k, v in after.items() if k not in UNCHANGED_SKIP} == {k: v for k, v in before.items() if k not in UNCHANGED_SKIP}


def test_in_each_finding_is_a_row_with_the_systems_follow_up(authority):
    case, args, saved, reply = in_run(authority, "INR-5401")
    assert [r["proposed_follow_up"] for r in args["rows"]] == [m["follow_up"] for m in case["added_by_the_authority"]["finding_measures"]]
    rows = {r["finding"]: r for r in args["rows"]}
    assert rows["FND-5503"]["standard_item_and_severity"] == "IS-4, no severity applied"
    assert rows["FND-5504"]["standard_item_and_severity"] == "-" and rows["FND-5504"]["earlier_findings_here"] == "-"
    assert "probe log PL-5401-3 at 10:35, 66.0" in rows["FND-5503"]["what_the_report_shows"]


def test_in_an_earlier_finding_before_the_window_makes_no_repeat(authority):
    *_, args, saved, reply = in_run(authority, "INR-5402")
    row = [r for r in args["rows"] if r["finding"] == "FND-5513"][0]
    assert row["earlier_findings_here"] == "FND-5592 in INR-5482 on 26 Nov 2024, before the window; the window starts 27 Nov 2024; not a repeat"
    assert args["proposal"] == "for the building control officer, every finding has a follow-up"
    assert "Draft inspection follow-up. For the building control officer. Not issued." in reply


def test_in_a_reading_exactly_on_its_limit_meets_the_item(authority):
    *_, args, saved, reply = in_run(authority, "INR-5403")
    row = [r for r in args["rows"] if r["finding"] == "FND-5523"][0]
    assert row["standard_item_and_severity"] == "IS-3, meets the item" and row["proposed_follow_up"] == "no action"


@pytest.mark.parametrize("message, field", form_shapes('report_id', 'INR-5401', 'Review inspection report %s.' % 'INR-5401'))
def test_in_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(IN).find_report_id("%s %s" % (message, field)) == 'INR-5401'
    assert run(pasted(code_files_of(IN)["1"], message, {"trigger.report_id": field})) == 'INR-5401'


@pytest.mark.parametrize("message, fault", [("Look at the one from yesterday.", "It names none."),
                                            ("Compare INR-5401 with INR-5402.", "It names INR-5401, INR-5402.")])
def test_in_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(IN).find_report_id(message)
    assert fault in str(stop.value)


def test_in_a_case_the_system_does_not_hold_ends_at_the_read(authority):
    """The test of tests.yaml with INR-5499: the Tool step's read fails with the system's own words and the run ends
    before any save."""
    answer = authority.get('/licensing/inspection-reports/%s' % 'INR-5499', headers=H)
    assert answer.status_code == 404 and 'No inspection report with id INR-5499' in answer.text and "nothing was saved" in answer.text


def test_in_another_case_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(IN).checked_read(read(authority, '/licensing/inspection-reports/%s' % 'INR-5401'), 'INR-5402')
    assert "The message names INR-5402 and the" in str(stop.value) and "read is INR-5401." in str(stop.value)


def test_in_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(IN)
    case, args, saved, _ = in_run(authority, 'INR-5401')
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the environmental health manager, every finding has a follow-up'
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the follow-up that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the follow-up of INR-5401 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", ['INR-5401', 'INR-5402'])
def test_in_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, case_id):
    s = step(IN)
    message = 'Review inspection report %s.' % case_id
    files = code_files_of(IN)
    found = run(pasted(files["1"], "", {"trigger.report_id": case_id}, as_json))
    assert found == case_id
    case = read(authority, '/licensing/inspection-reports/%s' % case_id)
    args = json.loads(run(pasted(files["2"], message, {'get_inspection_report_review': case, 'find_the_report': found}, as_json)))
    assert args == s.save_body(s.checked_read(case, case_id))
    saved = save(authority, '/licensing/inspection-reports/%s/follow-ups' % case_id, args, 'report_id')
    reply = run(pasted(files["3"], message, {'get_inspection_report_review': case, 'save_inspection_follow_up': saved}, as_json))
    assert reply == s.render_reply(case, saved)
