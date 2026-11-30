"""The workflow of Benefit Eligibility Assessment: its code steps, held to this authority at authority date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the benefits system's
read of an application for assessment measures every rule, and code writes the assessment.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

BEA = "benefit-eligibility-assessment"
if BEA not in FORMS:
    pytest.skip("the workflow folder of Benefit Eligibility Assessment is not next to this copy of the authority",
                allow_module_level=True)

APPLICATIONS = ("HAA-7101", "HAA-7102", "HAA-7103", "HAA-7104", "HAA-7105")


def bea_run(client, application_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(BEA)
    asked = s.find_application_id("Assess assistance application %s." % application_id)
    case = s.checked_read(read(client, "/benefits/applications/%s/assessment" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/benefits/applications/%s/assessments" % asked, args, "application_id")
    return case, args, saved, s.render_reply(case, saved)


def held(application):
    """The application as it stands, without the count of drafts on file."""
    return {k: v for k, v in application.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("application_id", APPLICATIONS)
def test_bea_a_run_passes_the_checks_of_its_test(client, application_id):
    test = the_test(BEA, "Assess assistance application %s." % application_id)
    before = read(client, "/benefits/applications/%s" % application_id)
    case, args, saved, reply = bea_run(client, application_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/benefits/applications/%s/assessments" % application_id) == []
    after = read(client, "/benefits/applications/%s" % application_id)
    assert held(after) == held(before)
    assert after["status"] == "submitted" and after["amount_awarded_usd"] is None


def test_bea_the_reply_has_the_shape_the_desk_reads(client):
    *_, reply = bea_run(client, "HAA-7102")
    lines = reply.splitlines()
    assert lines[0] == "Summary"
    saved_at = next(i for i, line in enumerate(lines) if line.startswith("Saved: version"))
    assert 2 <= saved_at <= 6, "at most six lines under the heading, the last of them the Saved line"
    assert lines[saved_at + 1] == "" and lines[saved_at + 2] == "Draft eligibility assessment. For the benefits officer. Not issued."
    assert lines[-2] == "" and lines[-1].startswith("Proposal: ")
    table = [line for line in lines if line.startswith("|")]
    assert table[0] == "| # | Rule | What the application shows | Source | Mark |"
    assert all(line.count("|") == 6 for line in table)
    assert "Questions for the applicant" in lines


def test_bea_the_rows_are_the_amount_each_vulnerable_member_and_each_rule(client):
    *_, args, saved, reply = bea_run(client, "HAA-7102")
    assert [r["rule"] for r in args["rows"]][:3] == ["Amount applied for", "Vulnerable household member", "EL-1 Residence"]
    assert len(args["rows"]) == 11 and [r["rule"].split()[0] for r in args["rows"][2:]] == ["EL-%d" % n for n in range(1, 10)]
    member = args["rows"][1]
    assert member["source"] == "RES-3184" and member["mark"] == "recorded"
    assert member["what_the_application_shows"] == "The registry flags RES-3184 Edda Sarn as vulnerable: a registered disability."
    assert args["questions_for_the_applicant"] == ["1. Please send income evidence dated on or after 30 Aug 2026.",
                                                   "2. Please send a tenancy agreement or proof of ownership for 30 Saltmarsh Lane."]
    assert "PRM-1182" not in " ".join(args["questions_for_the_applicant"])
    assert args["proposal"] == "back to the applicant for evidence"


def test_bea_the_amount_is_kept_apart_from_any_amount_awarded(client):
    *_, args, saved, reply = bea_run(client, "HAA-7101")
    amount = args["rows"][0]
    assert amount["mark"] == "recorded" and amount["source"] == "HAA-7101"
    assert amount["what_the_application_shows"].startswith("USD 310.00 applied for help with utility bills, loss of income")
    assert amount["what_the_application_shows"].endswith("Amount awarded: none; the benefits officer decides")
    assert len(args["rows"]) == 10 and args["questions_for_the_applicant"] == []


@pytest.mark.parametrize("application_id, proposal", [("HAA-7101", "for the benefits officer, the rules are met"),
                                                      ("HAA-7103", "for the benefits officer, a rule is not met"),
                                                      ("HAA-7104", "for the team leader, the rules do not cover it"),
                                                      ("HAA-7105", "for the benefits officer, the records disagree")])
def test_bea_the_proposal_is_the_first_of_the_list_that_holds(client, application_id, proposal):
    *_, args, saved, reply = bea_run(client, application_id)
    assert args["proposal"] == proposal


def test_bea_every_mark_is_the_systems_standing_and_every_sentence_is_whole(client):
    case, args, saved, reply = bea_run(client, "HAA-7105")
    measures = case["added_by_the_authority"]["rule_measures"]
    for row, m in zip(args["rows"][1:], measures):
        assert row["mark"] == m["standing"] and row["what_the_application_shows"] == " ".join(m["sentence"].split())


def test_bea_the_applicants_name_is_written_nowhere(client):
    for application_id, name in (("HAA-7101", "Nadia Velt"), ("HAA-7102", "Emil Sarn"), ("HAA-7103", "Tobin Vance")):
        *_, args, saved, reply = bea_run(client, application_id)
        assert name not in reply and name not in json.dumps(args)


def test_bea_an_application_that_arrives_by_the_event_is_assessed(client):
    made = client.post("/admin/simulate/assistance-application", headers=H).json()
    *_, args, saved, reply = bea_run(client, made["item_id"])
    assert args["proposal"] == "for the benefits officer, the rules are met"


@pytest.mark.parametrize("message, fault", [("Assess the hardship application.", "It names none."),
                                            ("Compare HAA-7101 with HAA-7102.", "It names HAA-7101, HAA-7102.")])
def test_bea_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(BEA).find_application_id(message)
    assert fault in str(stop.value)


def test_bea_an_application_the_system_does_not_hold_ends_at_the_read(client):
    """The test of HAA-7199: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/benefits/applications/HAA-7199/assessment", headers=H)
    assert answer.status_code == 404 and "HAA-7199" in answer.text and "nothing was saved" in answer.text


def test_bea_another_application_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(BEA).checked_read(read(client, "/benefits/applications/HAA-7101/assessment"), "HAA-7102")
    assert "The message names HAA-7102 and the application that was read is HAA-7101." in str(stop.value)


def test_bea_a_read_with_a_rule_missing_or_a_standing_outside_the_six_stops(client):
    s = step(BEA)
    case = read(client, "/benefits/applications/HAA-7101/assessment")
    case["added_by_the_authority"]["rule_measures"].pop(3)
    with pytest.raises(SystemExit) as stop:
        s.checked_read(case, "HAA-7101")
    assert "does not measure the rules EL-1 to EL-9 in order" in str(stop.value)
    case = read(client, "/benefits/applications/HAA-7101/assessment")
    case["added_by_the_authority"]["rule_measures"][0]["standing"] = "probably met"
    with pytest.raises(SystemExit) as stop:
        s.checked_read(case, "HAA-7101")
    assert "EL-1" in str(stop.value) and str(stop.value).endswith("Nothing was prepared or saved.")


def test_bea_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(BEA)
    case, args, saved, _ = bea_run(client, "HAA-7101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the benefits officer, a rule is not met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the assessment that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the assessment of HAA-7101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("application_id", ["HAA-7101", "HAA-7102"])
def test_bea_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, application_id):
    s = step(BEA)
    message = "Assess assistance application %s." % application_id
    files = code_files_of(BEA)
    found = run(pasted(files["1"], "", {"trigger.application_id": application_id}, as_json))
    assert found == application_id
    assert run(pasted(files["1"], message, {}, as_json)) == application_id
    case = read(client, "/benefits/applications/%s/assessment" % application_id)
    args = json.loads(run(pasted(files["2"], message, {"get_assistance_assessment": case, "find_the_application": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, application_id))
    saved = save(client, "/benefits/applications/%s/assessments" % application_id, args, "application_id")
    reply = run(pasted(files["3"], message, {"get_assistance_assessment": case, "save_eligibility_assessment": saved}, as_json))
    assert reply == s.render_reply(case, saved)
