"""The workflow of Benefit Eligibility Assessment: its code steps, held to this authority at the authority's date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the benefits system's read
gives every rule measured, and code writes the assessment.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import (FORMS, code_files_of, failures, form_shapes, one_authority, pasted, read, record_holds, run,
                                 save, step, table_faults, the_test)

BE = "benefit-eligibility-assessment"
if BE not in FORMS:
    pytest.skip("the workflow folder of Benefit Eligibility Assessment is not next to this copy of the authority", allow_module_level=True)



@pytest.fixture(scope="module")
def authority():
    return one_authority()


APPLICATIONS = ("HAA-7101", "HAA-7102", "HAA-7103", "HAA-7104", "HAA-7105")


def be_run(client, application_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(BE)
    asked = s.find_application_id("Assess assistance application %s." % application_id)
    case = s.checked_read(read(client, "/benefits/applications/%s/assessment" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/benefits/applications/%s/assessments" % asked, args, "application_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("application_id", APPLICATIONS)
def test_be_a_run_passes_the_checks_of_its_test(authority, application_id):
    test = the_test(BE, "Assess assistance application %s." % application_id)
    before = read(authority, "/benefits/applications/%s" % application_id)
    case, args, saved, reply = be_run(authority, application_id)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(authority, holds[0], "/benefits/applications/%s/assessments" % application_id) == []
    after = read(authority, "/benefits/applications/%s" % application_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


def test_be_the_applicant_is_named_by_id_only_and_a_vulnerable_member_has_a_row(authority):
    case, args, saved, reply = be_run(authority, "HAA-7102")
    assert [r["rule"] for r in args["rows"][:2]] == ["Amount applied for", "Vulnerable household member"]
    assert args["rows"][1]["source"] == "RES-3184" and "Edda Sarn" in args["rows"][1]["what_the_application_shows"]
    assert case["added_by_the_authority"]["applicant"]["name"] not in reply


def test_be_the_questions_ask_for_each_item_of_evidence_with_no_premises_id(authority):
    *_, args, saved, reply = be_run(authority, "HAA-7102")
    assert args["questions_for_the_applicant"] == [
        "1. Please send income evidence dated on or after 30 Aug 2026.",
        "2. Please send a tenancy agreement or proof of ownership for 30 Saltmarsh Lane."]
    assert reply.split("Questions for the applicant")[1].count("PRM-") == 0


def test_be_every_rule_is_a_row_with_the_systems_standing(authority):
    case, args, saved, reply = be_run(authority, "HAA-7105")
    measures = case["added_by_the_authority"]["rule_measures"]
    rows = [r for r in args["rows"] if r["rule"][:3] == "EL-"]
    assert [(r["rule"].split()[0], r["mark"]) for r in rows] == [(m["rule"], m["standing"]) for m in measures]
    assert args["proposal"] == "for the benefits officer, the records disagree"


def test_be_an_application_that_arrives_by_the_event_is_assessed(client):
    made = client.post("/admin/simulate/assistance-application", headers=H)
    if made.status_code != 200:
        pytest.skip("no arrival of assistance applications")
    *_, args, saved, reply = be_run(client, made.json()["item_id"])
    assert saved["applied"] is True and reply.splitlines()[-1].startswith("Proposal: ")


@pytest.mark.parametrize("message, field", form_shapes("application_id", "HAA-7101", "Assess assistance application HAA-7101."))
def test_be_the_first_step_reads_the_id_in_every_shape_the_platform_sends(message, field):
    assert step(BE).find_application_id("%s %s" % (message, field)) == "HAA-7101"
    assert run(pasted(code_files_of(BE)["1"], message, {"trigger.application_id": field})) == "HAA-7101"


@pytest.mark.parametrize("message, fault", [("Assess the application of the Velt household.", "It names none."),
                                            ("Compare HAA-7101 with HAA-7102.", "It names HAA-7101, HAA-7102.")])
def test_be_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(BE).find_application_id(message)
    assert fault in str(stop.value)


def test_be_an_application_the_system_does_not_hold_ends_at_the_read(authority):
    """The test of tests.yaml with HAA-7199: the Tool step's read fails with the system's own words."""
    answer = authority.get("/benefits/applications/HAA-7199/assessment", headers=H)
    assert answer.status_code == 404 and "HAA-7199" in answer.text and "nothing was saved" in answer.text


def test_be_another_application_than_the_one_asked_for_stops(authority):
    with pytest.raises(SystemExit) as stop:
        step(BE).checked_read(read(authority, "/benefits/applications/HAA-7101/assessment"), "HAA-7102")
    assert "The message names HAA-7102 and the application that was read is HAA-7101." in str(stop.value)


def test_be_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(authority):
    s = step(BE)
    case, args, saved, _ = be_run(authority, "HAA-7101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "back to the applicant for evidence"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the assessment that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the assessment of HAA-7101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("application_id", ["HAA-7101", "HAA-7102"])
def test_be_the_code_steps_as_pasted_give_what_step_py_gives(authority, as_json, application_id):
    s = step(BE)
    message = "Assess assistance application %s." % application_id
    files = code_files_of(BE)
    found = run(pasted(files["1"], "", {"trigger.application_id": application_id}, as_json))
    assert found == application_id
    case = read(authority, "/benefits/applications/%s/assessment" % application_id)
    args = json.loads(run(pasted(files["2"], message, {"get_assistance_assessment": case, "find_the_application": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, application_id))
    saved = save(authority, "/benefits/applications/%s/assessments" % application_id, args, "application_id")
    reply = run(pasted(files["3"], message, {"get_assistance_assessment": case, "save_eligibility_assessment": saved}, as_json))
    assert reply == s.render_reply(case, saved)
