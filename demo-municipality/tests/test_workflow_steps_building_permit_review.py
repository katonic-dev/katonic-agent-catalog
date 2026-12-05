"""The workflow of Building Permit Review: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the system's read
gives every finding, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

BP = "building-permit-review"
if BP not in FORMS:
    pytest.skip("the workflow folder of Building Permit Review is not next to this copy of the authority", allow_module_level=True)

CASES = ("BPA-5301", "BPA-5302", "BPA-5303", "BPA-5304", "BPA-5305")
UNCHANGED_SKIP = ('drafts_on_file',)


@pytest.fixture(scope="module")
def authority():
    return one_authority()


def bp_run(client, case_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(BP)
    asked = s.find_application_id('Review building permit application %s.' % case_id)
    case = s.checked_read(read(client, '/licensing/building-permit-applications/%s' % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, '/licensing/building-permit-applications/%s/reviews' % asked, args, 'application_id')
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("case_id", CASES)
def test_bp_a_run_passes_the_checks_of_its_test(authority, case_id):
    test = the_test(BP, 'Review building permit application %s.' % case_id)
    before = read(authority, '/licensing/building-permit-applications/%s' % case_id)
    case, args, saved, reply = bp_run(authority, case_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], '/licensing/building-permit-applications/%s/reviews' % case_id) == []
    after = read(authority, '/licensing/building-permit-applications/%s' % case_id)
    assert {k: v for k, v in after.items() if k not in UNCHANGED_SKIP} == {k: v for k, v in before.items() if k not in UNCHANGED_SKIP}


def test_bp_an_objection_stands_in_the_row_on_the_notice_and_nothing_is_said_of_the_objector(authority):
    *_, args, saved, reply = bp_run(authority, "BPA-5301")
    names = [r["rule"].split()[0] for r in args["rows"]]
    assert names[-1] == "BR-9" and len(names) == 9 and "RES-3131" in args["rows"][-1]["what_the_drawings_show"]
    assert "12 Nov 2026" in args["rows"][-1]["what_the_drawings_show"]
    said = (json.dumps(args) + reply).lower()
    assert "vulnerab" not in said and "disability" not in said
    assert args["proposal"] == "back to the applicant, the drawings do not meet the rules"


def test_bp_the_drawings_cell_gives_the_figures_as_received_and_nothing_worked_out(authority):
    *_, args, saved, reply = bp_run(authority, "BPA-5301")
    cells = {r["rule"].split()[0]: r["what_the_drawings_show"] for r in args["rows"]}
    assert cells["BR-1"] == "plot area 400 square metres; footprint after the work 252 square metres"
    assert cells["BR-4"] == "west side 1.2 m; east side 0.8 m" and "%" not in " ".join(cells.values())
    assert cells["BR-5"] == "shop 220 square metres; two flats 190 square metres; 2 dwellings; 6 spaces shown"


def test_bp_two_heights_on_two_sides_of_the_heritage_limit_are_both_given(authority):
    *_, args, saved, reply = bp_run(authority, "BPA-5303")
    row = [r for r in args["rows"] if r["rule"].startswith("BR-8 height")][0]
    assert row["mark"] == "disagree" and "13.1 m by the drawings; 11.8 m by the application form" in row["what_the_drawings_show"]
    assert args["proposal"] == "for the building control officer, the records disagree"


def test_bp_a_site_the_registry_does_not_hold_starts_each_drawings_cell_with_the_site(authority):
    *_, args, saved, reply = bp_run(authority, "BPA-5304")
    assert all(r["what_the_drawings_show"].startswith("site: Berth 4, Old Harbour quay") for r in args["rows"])


def test_bp_a_case_that_arrives_by_the_event_is_handled(client):
    """The arrival building-permit-application adds a new case. The run reads it, saves the draft and writes the reply."""
    made = client.post("/admin/simulate/building-permit-application", headers=H).json()
    *_, args, saved, reply = bp_run(client, made["item_id"])
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")
    assert table_faults(reply) == [], reply


@pytest.mark.parametrize("message, field", form_shapes('application_id', 'BPA-5301', 'Review building permit application %s.' % 'BPA-5301'))
def test_bp_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(BP).find_application_id("%s %s" % (message, field)) == 'BPA-5301'
    assert run(pasted(code_files_of(BP)["1"], message, {"trigger.application_id": field})) == 'BPA-5301'


@pytest.mark.parametrize("message, fault", [("Look at the one from yesterday.", "It names none."),
                                            ("Compare BPA-5301 with BPA-5302.", "It names BPA-5301, BPA-5302.")])
def test_bp_a_message_without_one_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(BP).find_application_id(message)
    assert fault in str(stop.value)


def test_bp_a_case_the_system_does_not_hold_ends_at_the_read(authority):
    """The test of tests.yaml with BPA-5399: the Tool step's read fails with the system's own words and the run ends
    before any save."""
    answer = authority.get('/licensing/building-permit-applications/%s' % 'BPA-5399', headers=H)
    assert answer.status_code == 404 and 'No building permit application with id BPA-5399' in answer.text and "nothing was saved" in answer.text


def test_bp_another_case_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(BP).checked_read(read(authority, '/licensing/building-permit-applications/%s' % 'BPA-5301'), 'BPA-5302')
    assert "The message names BPA-5302 and the" in str(stop.value) and "read is BPA-5301." in str(stop.value)


def test_bp_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(BP)
    case, args, saved, _ = bp_run(authority, 'BPA-5301')
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = 'for the building control officer to decide, every rule met'
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the review of BPA-5301 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case_id", ['BPA-5301', 'BPA-5302'])
def test_bp_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, case_id):
    s = step(BP)
    message = 'Review building permit application %s.' % case_id
    files = code_files_of(BP)
    found = run(pasted(files["1"], "", {"trigger.application_id": case_id}, as_json))
    assert found == case_id
    case = read(authority, '/licensing/building-permit-applications/%s' % case_id)
    args = json.loads(run(pasted(files["2"], message, {'get_building_permit_review': case, 'find_the_application': found}, as_json)))
    assert args == s.save_body(s.checked_read(case, case_id))
    saved = save(authority, '/licensing/building-permit-applications/%s/reviews' % case_id, args, 'application_id')
    reply = run(pasted(files["3"], message, {'get_building_permit_review': case, 'save_building_permit_review': saved}, as_json))
    assert reply == s.render_reply(case, saved)
