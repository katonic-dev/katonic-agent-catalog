"""The workflow of Business Licence Application Check: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every finding, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

BL = "business-licence-application-check"
if BL not in FORMS:
    pytest.skip("the workflow folder of Business Licence Application Check is not next to this copy of the authority", allow_module_level=True)

CASES = ("LAP-5101", "LAP-5102", "LAP-5103", "LAP-5104", "LAP-5105")
UNCHANGED_SKIP = ('drafts_on_file',)


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def bl_run(client, case_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(BL)
    asked = s.find_application_id('Check licence application %s.' % case_id)
    case = s.checked_read(read(client, '/licensing/licence-applications/%s/check' % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, '/licensing/licence-applications/%s/checks' % asked, args, 'application_id')
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("case_id", CASES)
def test_bl_a_run_passes_the_checks_of_its_test(authority, case_id):
    test = the_test(BL, 'Check licence application %s.' % case_id)
    before = read(authority, '/licensing/licence-applications/%s' % case_id)
    case, args, saved, reply = bl_run(authority, case_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], '/licensing/licence-applications/%s/checks' % case_id) == []
    after = read(authority, '/licensing/licence-applications/%s' % case_id)
    assert {k: v for k, v in after.items() if k not in UNCHANGED_SKIP} == {k: v for k, v in before.items() if k not in UNCHANGED_SKIP}


def test_bl_every_rule_is_a_row_with_the_systems_standing_in_its_order(authority):
    case, args, saved, reply = bl_run(authority, "LAP-5104")
    measures = case["added_by_the_authority"]["rule_measures"]
    assert [(r["rule"].split()[0], r["mark"], r["source"]) for r in args["rows"]] == [(m["rule"], m["standing"], m["source"]) for m in measures]
    assert args["proposal"] == "for the licensing officer, the records disagree"


def test_bl_a_document_out_of_date_alone_goes_back_to_the_applicant(authority):
    *_, args, saved, reply = bl_run(authority, "LAP-5101")
    assert [r["rule"].split()[0] for r in args["rows"] if r["mark"] == "not met"] == ["LR-1"]
    assert args["proposal"] == "back to the applicant for documents"


def test_bl_an_application_with_no_premises_names_no_premises_id(authority):
    *_, args, saved, reply = bl_run(authority, "LAP-5105")
    assert "PRM-1" not in reply and "a stall at the Ferry Row street market" in reply.split("Saved:")[0]


def test_bl_a_case_that_arrives_by_the_event_is_handled(client):
    """The arrival licence-application adds a new case. The run reads it, saves the draft and writes the reply."""
    made = client.post("/admin/simulate/licence-application", headers=H).json()
    *_, args, saved, reply = bl_run(client, made["item_id"])
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")
    assert table_faults(reply) == [], reply


@pytest.mark.parametrize("message, field", form_shapes('application_id', 'LAP-5101', 'Check licence application %s.' % 'LAP-5101'))
def test_bl_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(BL).find_application_id("%s %s" % (message, field)) == 'LAP-5101'
    assert run(pasted(code_files_of(BL)["1"], message, {"trigger.application_id": field})) == 'LAP-5101'


@pytest.mark.parametrize("message, fault", [("Look at the one from yesterday.", "It names none."),
                                            ("Compare LAP-5101 with LAP-5102.", "It names LAP-5101, LAP-5102.")])
def test_bl_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(BL).find_application_id(message)
    assert fault in str(stop.value)


def test_bl_a_case_the_system_does_not_hold_ends_at_the_read(authority):
    """The test of tests.yaml with LAP-5199: the Tool step's read fails with the system's own words and the run ends
    before any save."""
    answer = authority.get('/licensing/licence-applications/%s/check' % 'LAP-5199', headers=H)
    assert answer.status_code == 404 and 'No licence application with id LAP-5199' in answer.text and "nothing was saved" in answer.text


def test_bl_another_case_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(BL).checked_read(read(authority, '/licensing/licence-applications/%s/check' % 'LAP-5101'), 'LAP-5102')
    assert "The message names LAP-5102 and the" in str(stop.value) and "read is LAP-5101." in str(stop.value)


def test_bl_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(BL)
    case, args, saved, _ = bl_run(authority, 'LAP-5101')
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the licensing officer to decide, every rule met'
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the check of LAP-5101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", ['LAP-5101', 'LAP-5102'])
def test_bl_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, case_id):
    s = step(BL)
    message = 'Check licence application %s.' % case_id
    files = code_files_of(BL)
    found = run(pasted(files["1"], "", {"trigger.application_id": case_id}, as_json))
    assert found == case_id
    case = read(authority, '/licensing/licence-applications/%s/check' % case_id)
    args = json.loads(run(pasted(files["2"], message, {'get_licence_application_check': case, 'find_the_application': found}, as_json)))
    assert args == s.save_body(s.checked_read(case, case_id))
    saved = save(authority, '/licensing/licence-applications/%s/checks' % case_id, args, 'application_id')
    reply = run(pasted(files["3"], message, {'get_licence_application_check': case, 'save_licence_application_check': saved}, as_json))
    assert reply == s.render_reply(case, saved)
