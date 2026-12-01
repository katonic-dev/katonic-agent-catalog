"""Record Check, the workflow form, held to this company's sales system.

../sales/agents/record-check/workflow/ holds step.py, the logic of the Code steps. These tests load it, read each
opportunity from this service at company date 2026-11-30 through the operations the Tool steps call, and hold the steps
to the right answers of SCENARIOS.md and to the agent's own tests.yaml. The form has no model step, so nothing plays a
model's part: a wrong answer is a wrong read of the system, made from a copy of a real read, and a read that is wrong
but hangs together passes, which is the limit of the form. What every form of the deal desk is held to is in
deal_desk_workflow.py.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest

import deal_desk_workflow as w
from company_demo import events

AGENT = "record-check"
w.skip_unless_written(AGENT)
K = w.KINDS[AGENT]


def test_the_step_file_uses_the_standard_library_only():
    w.check_the_standard_library_only(AGENT)


def test_every_code_step_holds_the_functions_of_the_step_file_unchanged():
    w.check_every_code_step_holds_the_step_file(AGENT)


def test_a_code_step_takes_a_tool_steps_output_whole():
    w.check_a_code_step_takes_a_tool_steps_output_whole(AGENT)


def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs():
    w.check_the_readme(AGENT)


def test_the_proposals_here_are_the_ones_scenarios_gives():
    w.check_the_proposals_are_the_ones_scenarios_gives(AGENT)


@pytest.mark.parametrize("case", list(K["cases"]))
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, case):
    w.check_a_right_read(client, AGENT, case)


def test_a_close_date_of_today_is_not_past_and_is_met(client):
    """The rule that must not fire: RC-2 on the company's date itself."""
    reply = w.check_a_right_read(client, AGENT, "OPP-1501")
    assert "| 2 | Close date | 30 Nov 2026, today, which is not past. | RC-2 | met |" in reply


def test_an_opportunity_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client):
    w.check_not_held_and_a_bad_message(client, AGENT)
    assert w.read(client, "/opportunities/OPP-1501/records")["items"] == []


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together(client, AGENT)


def test_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. It has no model, so it rests wholly on the system's read: a read that
    calls the missing product lines of OPP-1502 held, with each row met and the proposal changed to match, is well formed
    and hangs together, so it passes, and the draft says the record is complete. SCENARIOS.md says those rows are not met."""
    s = w.step(AGENT)
    got = w.read(client, "/opportunities/OPP-1502/record")
    wrong = copy.deepcopy(got)
    for row in wrong["added_by_the_company"]["rule_measures"]:
        if row["standing"] == "not met":
            row["standing"] = "met"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = K["cases"]["OPP-1501"]
    body = s.save_body(wrong, "OPP-1502")
    assert body["proposal"] == K["cases"]["OPP-1501"]
    assert w.post(client, "/opportunities/OPP-1502/records", body)["applied"] is True, "the company keeps a draft it is given"
    assert "Stage fields not met" in w.scenario_row("OPP-1502")


def test_a_wrong_mark_that_does_not_fit_the_proposal_is_caught(client):
    """A read whose mark is changed and whose proposal is not stops: the proposal is held to the marks."""
    s = w.step(AGENT)
    got = w.read(client, "/opportunities/OPP-1504/record")
    wrong = copy.deepcopy(got)
    wrong["added_by_the_company"]["rule_measures"][2]["standing"] = "met"
    assert "is not the one the marks give" in w.stops(s.save_body, wrong, "OPP-1504")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, AGENT)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_end_to_end(client, AGENT, as_json)


def test_the_opportunities_the_arrival_adds_are_checked_and_saved(client):
    w.check_the_arrivals(client, AGENT)


def test_the_workflow_file_is_in_the_newer_form_and_agrees_with_its_folder():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert flow["steps"] == [], "no change waits for a person: the only save is a draft"
