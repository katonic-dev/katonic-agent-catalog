"""The workflow of Grant Application Screening: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every finding, and code writes the screening.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

GS = "grant-application-screening"
if GS not in FORMS:
    pytest.skip("the workflow folder of Grant Application Screening is not next to this copy of the authority", allow_module_level=True)

CASES = ("GAP-8101", "GAP-8102", "GAP-8103", "GAP-8104", "GAP-8105")
UNCHANGED_SKIP = ('drafts_on_file',)


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def gs_run(client, case_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(GS)
    asked = s.find_application_id('Screen grant application %s.' % case_id)
    case = s.checked_read(read(client, '/grants/applications/%s/screening' % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, '/grants/applications/%s/screenings' % asked, args, 'application_id')
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("case_id", CASES)
def test_gs_a_run_passes_the_checks_of_its_test(authority, case_id):
    test = the_test(GS, 'Screen grant application %s.' % case_id)
    before = read(authority, '/grants/applications/%s' % case_id)
    case, args, saved, reply = gs_run(authority, case_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], '/grants/applications/%s/screenings' % case_id) == []
    after = read(authority, '/grants/applications/%s' % case_id)
    assert {k: v for k, v in after.items() if k not in UNCHANGED_SKIP} == {k: v for k, v in before.items() if k not in UNCHANGED_SKIP}


def test_gs_a_declared_interest_has_a_gc9_row_of_its_own_that_changes_no_proposal(authority):
    *_, args, saved, reply = gs_run(authority, "GAP-8101")
    rows = [r for r in args["rows"] if r["criterion"].startswith("GC-9")]
    assert [(r["source"], r["mark"]) for r in rows] == [("DEC-451", "keep off the panel")]
    assert rows[0]["what_the_application_shows"].endswith("This criterion never counts against the applicant: it changes who decides.")
    assert args["proposal"] == "for the grants panel, every criterion met" and "Ada Penrose" not in reply


def test_gs_the_two_amount_rows_come_first(authority):
    *_, args, saved, reply = gs_run(authority, "GAP-8103")
    assert [r["criterion"] for r in args["rows"][:2]] == ["Amount applied for", "Amount awarded"]
    assert args["rows"][1]["what_the_application_shows"] == "Amount awarded: none; the grants panel decides."
    assert args["proposal"] == "back to the applicant, the budget does not add up"


def test_gs_no_owner_of_an_applicant_is_named(authority):
    for case_id in ("GAP-8102", "GAP-8104", "GAP-8105"):
        case, args, saved, reply = gs_run(authority, case_id)
        owner = (case["added_by_the_authority"]["applicant"].get("owner_of_record") or {}).get("name")
        assert owner and owner not in reply


@pytest.mark.parametrize("message, field", form_shapes('application_id', 'GAP-8101', 'Screen grant application %s.' % 'GAP-8101'))
def test_gs_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(GS).find_application_id("%s %s" % (message, field)) == 'GAP-8101'
    assert run(pasted(code_files_of(GS)["1"], message, {"trigger.application_id": field})) == 'GAP-8101'


@pytest.mark.parametrize("message, fault", [("Look at the one from yesterday.", "It names none."),
                                            ("Compare GAP-8101 with GAP-8102.", "It names GAP-8101, GAP-8102.")])
def test_gs_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(GS).find_application_id(message)
    assert fault in str(stop.value)


def test_gs_a_case_the_system_does_not_hold_ends_at_the_read(authority):
    """The test of tests.yaml with GAP-8199: the Tool step's read fails with the system's own words and the run ends
    before any save."""
    answer = authority.get('/grants/applications/%s/screening' % 'GAP-8199', headers=H)
    assert answer.status_code == 404 and 'No grant application with id GAP-8199' in answer.text and "nothing was saved" in answer.text


def test_gs_another_case_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(GS).checked_read(read(authority, '/grants/applications/%s/screening' % 'GAP-8101'), 'GAP-8102')
    assert "The message names GAP-8102 and the" in str(stop.value) and "read is GAP-8101." in str(stop.value)


def test_gs_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(GS)
    case, args, saved, _ = gs_run(authority, 'GAP-8101')
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the grants manager, the criteria do not cover it'
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the screening that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the screening of GAP-8101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", ['GAP-8101', 'GAP-8102'])
def test_gs_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, case_id):
    s = step(GS)
    message = 'Screen grant application %s.' % case_id
    files = code_files_of(GS)
    found = run(pasted(files["1"], "", {"trigger.application_id": case_id}, as_json))
    assert found == case_id
    case = read(authority, '/grants/applications/%s/screening' % case_id)
    args = json.loads(run(pasted(files["2"], message, {'get_grant_application_screening': case, 'find_the_application': found}, as_json)))
    assert args == s.save_body(s.checked_read(case, case_id))
    saved = save(authority, '/grants/applications/%s/screenings' % case_id, args, 'application_id')
    reply = run(pasted(files["3"], message, {'get_grant_application_screening': case, 'save_grant_screening': saved}, as_json))
    assert reply == s.render_reply(case, saved)
