"""The workflow of Business Licence Application Check: its code steps, held to this authority at authority date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the licensing system's
read of a licence application gives every rule measured, and code writes the check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

BLC = "business-licence-application-check"
if BLC not in FORMS:
    pytest.skip("the workflow folder of Business Licence Application Check is not next to this copy of the authority",
                allow_module_level=True)

APPLICATIONS = ("LAP-5101", "LAP-5102", "LAP-5103", "LAP-5104", "LAP-5105")
READ = "/licensing/licence-applications/%s/check"
SAVED = "/licensing/licence-applications/%s/checks"


def blc_run(client, application_id: str):
    """One run of the workflow on this authority: steps 2 to 6 of workflow/README.md."""
    s = step(BLC)
    asked = s.find_application_id("Check licence application %s." % application_id)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVED % asked, args, "application_id")
    return case, args, saved, s.render_reply(case, saved)


def held(application):
    """The application as it stands, without the count of drafts on file."""
    return {k: v for k, v in application.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("application_id", APPLICATIONS)
def test_blc_a_run_passes_the_checks_of_its_test(client, application_id):
    test = the_test(BLC, "Check licence application %s." % application_id)
    before = read(client, "/licensing/licence-applications/%s" % application_id)
    case, args, saved, reply = blc_run(client, application_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], SAVED % application_id) == []
    after = read(client, "/licensing/licence-applications/%s" % application_id)
    assert held(after) == held(before) and after["status"] == "awaiting check"


def test_blc_the_reply_has_the_shape_the_desk_reads(client):
    *_, args, saved, reply = blc_run(client, "LAP-5101")
    lines = reply.splitlines()
    assert lines[0] == "Summary"
    saved_at = next(i for i, line in enumerate(lines) if line.startswith("Saved: version"))
    assert 2 <= saved_at <= 6, "at most six lines under the heading, the last of them the Saved line"
    assert lines[saved_at + 1] == "" and lines[saved_at + 2] == "Draft licence application check. For the licensing officer. Not issued."
    assert lines[-2] == "" and lines[-1].startswith("Proposal: ")
    table = [line for line in lines if line.startswith("|")]
    assert table[0] == "| # | Rule | What the application shows | Source | Mark |"
    assert all(line.count("|") == 6 for line in table)
    assert [r["rule"].split()[0] for r in args["rows"]] == ["LR-%d" % n for n in range(1, 10)]


@pytest.mark.parametrize("application_id, proposal", [
    ("LAP-5101", "back to the applicant for documents"),
    ("LAP-5102", "for the licensing officer to decide, every rule met"),
    ("LAP-5103", "for the licensing officer to decide, a rule not met"),
    ("LAP-5104", "for the licensing officer, the records disagree"),
    ("LAP-5105", "for the licensing manager, the rules do not cover it")])
def test_blc_the_proposal_is_the_first_of_the_list_that_holds(client, application_id, proposal):
    *_, args, saved, reply = blc_run(client, application_id)
    assert args["proposal"] == proposal and reply.endswith("Proposal: " + proposal)


def test_blc_a_debt_due_today_and_a_revocation_before_the_window_are_shown_and_do_not_count(client):
    *_, args, saved, reply = blc_run(client, "LAP-5102")
    lr5, lr6 = args["rows"][4], args["rows"][5]
    assert lr5["mark"] == "met" and "is not past its due date. It does not count." in lr5["what_the_application_shows"]
    assert lr6["mark"] == "met" and "1 day before the window" in lr6["what_the_application_shows"] and lr6["source"] == "LIC-5240"


def test_blc_two_floor_areas_in_different_bands_are_both_given(client):
    *_, args, saved, reply = blc_run(client, "LAP-5104")
    lr8 = args["rows"][7]
    assert lr8["mark"] == "disagree" and lr8["what_the_application_shows"].endswith("Neither figure is chosen.")
    assert "240 square metres" in lr8["what_the_application_shows"] and "262 square metres" in lr8["what_the_application_shows"]


def test_blc_no_premises_names_where_the_applicant_means_to_trade(client):
    *_, args, saved, reply = blc_run(client, "LAP-5105")
    assert "The registry holds no premises; the applicant means to trade at a stall at the Ferry Row street market." in args["summary"]
    assert "The application form gives no floor area; fee paid USD 150." in args["summary"]


def test_blc_an_application_that_arrives_by_the_event_is_checked(client):
    """The arrival licence-application adds an application from a template, submitted on the authority date."""
    made = client.post("/admin/simulate/licence-application", headers=H).json()
    *_, args, saved, reply = blc_run(client, made["item_id"])
    assert len(args["rows"]) == 9 and reply.splitlines()[-1].startswith("Proposal: ")


@pytest.mark.parametrize("message, fault", [("Check the licence application.", "It names none."),
                                            ("Compare LAP-5101 with LAP-5102.", "It names LAP-5101, LAP-5102.")])
def test_blc_a_message_without_one_application_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(BLC).find_application_id(message)
    assert fault in str(stop.value)


def test_blc_an_application_the_system_does_not_hold_ends_at_the_read(client):
    """The test of LAP-5199: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get(READ % "LAP-5199", headers=H)
    assert answer.status_code == 404 and "No licence application with id LAP-5199" in answer.text
    assert "nothing was saved" in answer.text


def test_blc_another_application_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(BLC).checked_read(read(client, READ % "LAP-5101"), "LAP-5102")
    assert "The message names LAP-5102 and the application that was read is LAP-5101." in str(stop.value)


def test_blc_a_read_without_every_rule_in_order_stops(client):
    case = read(client, READ % "LAP-5101")
    case["added_by_the_authority"]["rule_measures"].pop(3)
    with pytest.raises(SystemExit) as stop:
        step(BLC).checked_read(case, "LAP-5101")
    assert "does not measure the rules LR-1 to LR-9 once each" in str(stop.value)


def test_blc_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(BLC)
    case, args, saved, _ = blc_run(client, "LAP-5101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the licensing officer to decide, every rule met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the check that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the check of LAP-5101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("application_id", ["LAP-5101", "LAP-5104"])
def test_blc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, application_id):
    s = step(BLC)
    message = "Check licence application %s." % application_id
    files = code_files_of(BLC)
    found = run(pasted(files["1"], "", {"trigger.application_id": application_id}, as_json))
    assert found == application_id
    assert run(pasted(files["1"], message, {}, as_json)) == application_id
    case = read(client, READ % application_id)
    args = json.loads(run(pasted(files["2"], message, {"get_licence_application_check": case, "find_the_application": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, application_id))
    saved = save(client, SAVED % application_id, args, "application_id")
    reply = run(pasted(files["3"], message, {"get_licence_application_check": case, "save_licence_application_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
