"""Quote Check, the workflow form, held to this company's sales system.

../sales/agents/quote-check/workflow/ holds step.py, the logic of the Code steps. These tests load it, read each quote
from this service at company date 2026-11-30 through the operations the Tool steps call, and hold the steps to the right
answers of SCENARIOS.md and to the agent's own tests.yaml. The form has no model step, so nothing plays a model's part: a
wrong answer is a wrong read of the system, made from a copy of a real read, and a read that is wrong but hangs together
passes, which is the limit of the form. What every form of the deal desk is held to is in deal_desk_workflow.py.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest

import deal_desk_workflow as w
from company_demo import events

AGENT = "quote-check"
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


def test_a_discount_of_exactly_five_percent_and_thirty_days_do_not_fire(client):
    """The rules that must not fire: QC-4 at exactly 5.0% and QC-6 at exactly 30 days."""
    reply = w.check_a_right_read(client, AGENT, "QUO-1801")
    assert "5.0%, exactly 5.0%, which needs no approval. | QC-3, QC-4 | within |" in reply
    assert "30 days, exactly 30, which is met. | QC-6 | met |" in reply


def test_a_quote_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client):
    w.check_not_held_and_a_bad_message(client, AGENT)


def test_a_line_missing_from_the_rows_or_a_check_named_wrongly_is_refused(client):
    s = w.step(AGENT)
    got = w.read(client, "/quotes/QUO-1801/check")
    bad = copy.deepcopy(got)
    bad["lines"] = bad["lines"][:1]
    assert "the rows are not one for each line" in w.stops(s.save_body, bad, "QUO-1801")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"][0]["item"] = "Line 1, "
    assert "the rows are not one for each line" in w.stops(s.save_body, bad, "QUO-1801")


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together(client, AGENT)


def test_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. A read that calls the discount of QUO-1803 within, with the approver
    row does not apply and the proposal changed to match, is well formed and hangs together, so it passes, and the draft
    says the quote follows the rules. SCENARIOS.md says the discount is 14.1% and needs the sales director."""
    s = w.step(AGENT)
    got = w.read(client, "/quotes/QUO-1803/check")
    wrong = copy.deepcopy(got)
    rows = wrong["added_by_the_company"]["rule_measures"]
    rows[2]["standing"], rows[-1]["standing"] = "within", "does not apply"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = K["cases"]["QUO-1801"]
    assert s.save_body(wrong, "QUO-1803")["proposal"] == K["cases"]["QUO-1801"]
    assert "Discount approval needed: USD 960.00 on a list of USD 6,820.00, 14.1%" in w.scenario_row("QUO-1803")


def test_an_approval_needed_that_the_proposal_leaves_out_is_caught(client):
    s = w.step(AGENT)
    got = w.read(client, "/quotes/QUO-1803/check")
    wrong = copy.deepcopy(got)
    wrong["added_by_the_company"]["proposal_the_rules_give"] = K["cases"]["QUO-1801"]
    assert "is not the one the marks give" in w.stops(s.save_body, wrong, "QUO-1803")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, AGENT)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_end_to_end(client, AGENT, as_json)


def test_the_quotes_the_arrival_adds_are_checked_and_saved(client):
    w.check_the_arrivals(client, AGENT)


def test_the_workflow_file_is_in_the_newer_form_and_agrees_with_its_folder():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert flow["steps"] == [], "no change waits for a person: the only save is a draft"
