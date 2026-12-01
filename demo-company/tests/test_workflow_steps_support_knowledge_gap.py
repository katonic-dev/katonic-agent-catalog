"""The workflow form of Knowledge Gap (customer service, quality and knowledge desk), held to this company's support system.

../customer-service/agents/knowledge-gap/workflow/step.py is the logic of the form's Code steps. These tests read each
month's knowledge gaps from this service at company date 2026-11-30 through get_knowledge_gaps, as the workflow's Tool
step does, and hold the step to the draft and the reply SCENARIOS.md gives, to the set reply of a month not ended, to
refusing a read that does not hang together before anything is saved, and to the text of each Code step. The checks
every form of the desk makes are in workflow_steps_support_quality.py; the ones here are this form's own.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import make_env

import workflow_steps_support_quality as w

FORM = "knowledge-gap"
if not w.present(FORM):
    pytest.skip("the Knowledge Gap workflow folder is not next to this copy of the company", allow_module_level=True)


@pytest.fixture()
def client():
    return TestClient(create_app(make_env()))


def test_the_step_file_uses_the_standard_library_only():
    w.check_the_step_file_uses_the_standard_library_only(FORM)


def test_every_code_step_holds_the_functions_of_the_step_file_unchanged():
    w.check_every_code_step_holds_the_functions_of_the_step_file_unchanged(FORM)


def test_a_code_step_takes_a_tool_steps_output_whole():
    w.check_a_code_step_takes_a_tool_steps_output_whole(FORM)


def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs():
    w.check_the_readme_names_every_code_step_and_says_how_far_it_was_run(FORM)


def test_the_proposals_here_are_the_ones_scenarios_gives(client):
    w.check_the_proposals_here_are_the_ones_scenarios_gives(client, FORM)


def test_the_record_checks_of_the_tests_file_read_the_newest_versions_proposal():
    w.check_the_record_checks_of_the_tests_file(FORM)


@pytest.mark.parametrize("month", list(w.KINDS[FORM]["cases"]))
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, month):
    reply = w.check_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, FORM, month)
    assert "Knowledge gaps KGL-%s for " % month in reply


def test_a_bad_message_stops_first_and_a_month_not_ended_saves_nothing(client):
    w.check_a_bad_message_stops_first_and_a_case_not_held_or_not_ended_saves_nothing(client, FORM)
    s = w.step(FORM)
    assert s.find_month("List the knowledge gaps for last month.") == "-"
    assert s.find_month("List the knowledge gaps for 2026-10.") == "2026-10"
    assert s.find_month("List the knowledge gaps for Oct 2026.") == "2026-10"
    assert "must name one month" in w.stops(s.find_month, "List the knowledge gaps for October 2026 and September 2026.")
    answer = client.get(w.P + "/knowledge-gaps?month=Smarch 2026", headers=w.H)
    assert answer.status_code == 422 and "Nothing was read" in answer.json()["detail"], "the read step fails with the system's sentence"


def test_last_month_reads_the_month_just_ended_and_saves_it_by_its_name(client):
    s = w.step(FORM)
    got = w.read(client, "/knowledge-gaps?month=-")
    body = s.save_body(got, "-")
    assert got["read"] == "October 2026" and body["month"] == "October 2026"
    saved = w.post(client, "/knowledge-gaps/drafts", body)
    assert saved["applied"] is True and saved["id"] == "KGL-2026-10" and w.listed(client, FORM, "2026-10")[-1]["month"] == "October 2026"


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, FORM)


def test_a_mark_against_the_count_and_a_topic_left_out_are_refused(client):
    """A gap is 3 or more contacts with no published article, 3 included; fewer is below the threshold. A read that marks
    TP-14's 2 contacts a gap, or TP-13's 3 below the threshold, does not hang together, and neither does a read that leaves
    a counted topic out of every row."""
    s = w.step(FORM)
    got = w.read(client, "/knowledge-gaps?month=2026-10")
    rows = {r["item"].split(" ")[0]: i for i, r in enumerate(got["added_by_the_company"]["rule_measures"])}
    low = copy.deepcopy(got)
    low["added_by_the_company"]["rule_measures"][rows["TP-14"]]["standing"] = "gap"
    assert "is marked gap with 2 contacts, below 3" in w.stops(s.save_body, low, "2026-10")
    high = copy.deepcopy(got)
    high["added_by_the_company"]["rule_measures"][rows["TP-13"]]["standing"] = "below the threshold"
    high["added_by_the_company"]["proposal_the_rules_give"] = "for the knowledge base owner: gaps to write"
    assert "is marked below the threshold with 3 contacts" in w.stops(s.save_body, high, "2026-10")
    answered = copy.deepcopy(got)
    answered["added_by_the_company"]["rule_measures"][0]["sentence"] = "No topic asked was answered by a current article."
    assert "the rows are not one for each topic counted" in w.stops(s.save_body, answered, "2026-10")
    no_examples = copy.deepcopy(got)
    no_examples["added_by_the_company"]["rule_measures"][rows["TP-12"]]["sentence"] = "4 contacts; no published article covers it."
    assert "names no example contact" in w.stops(s.save_body, no_examples, "2026-10")
    chosen = w.read(client, "/knowledge-gaps?month=2026-09")
    chosen["added_by_the_company"]["rule_measures"][1]["sentence"] = chosen["added_by_the_company"]["rule_measures"][1]["sentence"].replace(" Neither is chosen.", " KB-12 is taken.")
    assert "does not say that neither is chosen" in w.stops(s.save_body, chosen, "2026-09")
    silent = w.read(client, "/knowledge-gaps?month=2026-08")
    silent["added_by_the_company"]["rule_measures"][1]["sentence"] = "3 contacts coded Other."
    assert "does not say that the rules hold nothing" in w.stops(s.save_body, silent, "2026-08")
    assert w.listed(client, FORM, "2026-10") == [] and w.listed(client, FORM, "2026-09") == []


def test_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client):
    w.check_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, FORM)


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, FORM)


@pytest.mark.parametrize("as_json", [False, True])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_run_end_to_end(client, FORM, as_json)


def test_the_workflow_file_agrees_with_its_folder_and_with_the_clock():
    w.check_the_workflow_file_agrees_with_its_folder_and_the_clock(FORM)
