"""The workflow of Payment Arrangement Assessment: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the customer system's
read of the request gives every standing, figure and option, and code writes the assessment.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

PAA = "payment-arrangement-assessment"
if PAA not in FORMS:
    pytest.skip("the workflow folder of Payment Arrangement Assessment is not next to this copy of the utility", allow_module_level=True)

REQUESTS = ("PAR-7101", "PAR-7102", "PAR-7103", "PAR-7104")


def paa_run(client, request_id: str):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(PAA)
    asked = s.find_request_id("Assess payment arrangement request %s." % request_id)
    case = s.checked_read(read(client, "/customer/arrangement-requests/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/customer/arrangement-requests/%s/assessments" % asked, args, "request_id")
    return case, args, saved, s.render_reply(case, saved)


def _without_drafts(record):
    return {k: v for k, v in record.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("request_id", REQUESTS)
def test_paa_a_run_passes_the_checks_of_its_test(client, request_id):
    test = the_test(PAA, "Assess payment arrangement request %s." % request_id)
    before = read(client, "/customer/arrangement-requests/%s" % request_id)
    case, args, saved, reply = paa_run(client, request_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/customer/arrangement-requests/%s/assessments" % request_id) == []
    after = read(client, "/customer/arrangement-requests/%s" % request_id)
    assert _without_drafts(after) == _without_drafts(before) and after["status"] == "being considered"


def test_paa_the_save_holds_one_row_for_each_rule_and_the_options_one_on_each_line(client):
    *_, args, saved, reply = paa_run(client, "PAR-7101")
    latest = read(client, "/customer/arrangement-requests/PAR-7101/assessments")["items"][-1]
    assert [r["rule_id"] for r in latest["rows"]] == ["PA-1", "PA-2", "PA-3", "PA-4", "PA-5", "PA-6"]
    assert [r["mark"] for r in latest["rows"]] == ["met"] * 6
    assert latest["drafted_by"] == "Payment Arrangement Assessment (workflow form)"
    assert latest["options_to_offer"].split("\n") == [
        "Options for USD 642.10, the first instalment on 10 Dec 2026:",
        "6 fortnightly instalments: 5 of USD 107.01 and a last of USD 107.05, from 10 Dec 2026 to 18 Feb 2027.",
        "12 fortnightly instalments: 11 of USD 53.50 and a last of USD 53.60, from 10 Dec 2026 to 13 May 2027.",
        "26 fortnightly instalments: 25 of USD 24.69 and a last of USD 24.85, from 10 Dec 2026 to 25 Nov 2027.",
        "The last instalment takes the rounding.",
        "No arrangement fee: the customer is on the hardship register (PA-4)."]
    assert "\nOptions to offer\n" in reply and latest["rows"][4]["source"] == "UP-4105"


def test_paa_the_broken_arrangements_row_names_each_arrangement_and_each_bill_missed(client):
    *_, args, saved, reply = paa_run(client, "PAR-7102")
    row = args["rows"][2]
    assert row["mark"] == "not met"
    assert row["source"] == "ACC-3007; ARR-3007-1; ARR-3007-2; ARR-3007-3; BIL-5133; BIL-5135; BIL-5136"
    assert "not counted: ARR-3007-1, 17 Nov 2025" in row["what_the_account_shows"]
    assert args["options_to_offer"].endswith("These options wait on the team leader's decision. The care agent offers none of them before it.")


def test_paa_a_note_and_the_register_that_disagree_are_both_shown_and_neither_is_chosen(client):
    *_, args, saved, reply = paa_run(client, "PAR-7104")
    row = args["rows"][3]
    assert row["mark"] == "disagree" and row["source"] == "ACC-3009; CUS-2009"
    assert "21 Oct 2026 at 15:10 by a care agent" in row["what_the_account_shows"] and "holds no entry for CUS-2009" in row["what_the_account_shows"]
    assert "shown without the fee of USD 10.00" in args["options_to_offer"]


def test_paa_a_balance_below_the_limit_has_no_options_and_needs_no_arrangement(client):
    *_, args, saved, reply = paa_run(client, "PAR-7103")
    assert args["options_to_offer"] == "No options: the balance of USD 38.20 is below USD 50.00, so no arrangement is needed (PA-1)."
    assert args["proposal"] == "for the care agent, no arrangement needed"


@pytest.mark.parametrize("arrival, proposal, mark", [(0, "for the care agent to offer", ("PA-1", "met")),
                                                     (1, "for the care agent to offer", ("PA-6", "not stated")),
                                                     (2, "for the team leader, outside the policy", ("PA-2", "rules silent"))])
def test_paa_a_request_that_arrives_by_the_event_is_assessed(client, arrival, proposal, mark):
    """Not tests of tests.yaml: the requests of the arrival, as the workflow.yaml's checks on a cluster name them."""
    for _ in range(arrival + 1):
        made = client.post("/admin/simulate/arrangement-request", headers=H).json()
    *_, args, saved, reply = paa_run(client, made["item_id"])
    assert args["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal
    assert {r["rule_id"]: r["mark"] for r in args["rows"]}[mark[0]] == mark[1]


def test_paa_each_life_support_usage_point_has_a_row_of_its_own(client):
    """Two usage points registered for life support give two rows under PA-5, each with its own usage point."""
    s = step(PAA)
    case = json.loads(json.dumps(read(client, "/customer/arrangement-requests/PAR-7101")))
    case["added_by_the_utility"]["life_support"].append({"usage_point_id": "UP-4199", "premises": "1 Test Row"})
    rows = [r for r in s.assessment_rows(case) if r["rule_id"] == "PA-5"]
    assert [r["source"] for r in rows] == ["UP-4105", "UP-4199"]


@pytest.mark.parametrize("message, fault", [("Assess the request of the bakery.", "It names none."),
                                            ("Compare PAR-7101 with PAR-7102.", "It names PAR-7101, PAR-7102.")])
def test_paa_a_message_without_one_request_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(PAA).find_request_id(message)
    assert fault in str(stop.value) and "Nothing was prepared or saved." in str(stop.value)


def test_paa_the_same_id_in_the_message_and_the_form_is_one_id():
    assert step(PAA).find_request_id("Assess payment arrangement request PAR-7101. PAR-7101") == "PAR-7101"


def test_paa_a_request_the_system_does_not_hold_ends_at_the_read(client):
    """The test of tests.yaml with PAR-7199: the Tool step's read fails with the system's own words, before any save."""
    answer = client.get("/customer/arrangement-requests/PAR-7199", headers=H)
    assert answer.status_code == 404
    assert "No arrangement request with id PAR-7199" in answer.text and "nothing was saved" in answer.text


def test_paa_another_request_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(PAA).checked_read(read(client, "/customer/arrangement-requests/PAR-7101"), "PAR-7102")
    assert "The message names PAR-7102 and the request that was read is PAR-7101." in str(stop.value)
    assert read(client, "/customer/arrangement-requests/PAR-7102/assessments")["items"] == []


def test_paa_a_read_with_a_standing_outside_the_marks_stops(client):
    case = json.loads(json.dumps(read(client, "/customer/arrangement-requests/PAR-7101")))
    case["added_by_the_utility"]["policy_rules"][0]["standing"] = "probably met"
    with pytest.raises(SystemExit) as stop:
        step(PAA).checked_read(case, "PAR-7101")
    assert "PA-1 (probably met)" in str(stop.value)


def test_paa_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(PAA)
    case, args, saved, _ = paa_run(client, "PAR-7101")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the team leader, outside the policy"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the assessment that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the assessment of PAR-7101 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("request_id", ["PAR-7101", "PAR-7104"])
def test_paa_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, request_id):
    s = step(PAA)
    message = "Assess payment arrangement request %s." % request_id
    files = code_files_of(PAA)
    found = run(pasted(files["1"], "", {"trigger.request_id": request_id}, as_json))
    assert found == request_id
    assert run(pasted(files["1"], message, {}, as_json)) == request_id
    case = read(client, "/customer/arrangement-requests/%s" % request_id)
    args = json.loads(run(pasted(files["2"], message, {"get_arrangement_request": case, "find_the_request": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, request_id))
    saved = save(client, "/customer/arrangement-requests/%s/assessments" % request_id, args, "request_id")
    reply = run(pasted(files["3"], message, {"get_arrangement_request": case, "save_arrangement_assessment": saved}, as_json))
    assert reply == s.render_reply(case, saved)
