"""The workflow form of Stalled Deal List (sales, pipeline desk), held to this company's sales system.

../sales/agents/stalled-deal-list/workflow/step.py is the logic of the form's Code steps. These tests read each owner's
list from this service at company date 2026-11-30 through get_stalled_deals, as the workflow's Tool step does, and hold
the step to the draft and the reply SCENARIOS.md gives, to refusing a read that does not hang together before anything
is saved, and to the text of each Code step. The checks every form of the pipeline desk makes are in
workflow_steps_sales_pipeline.py; the ones here are this form's own.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import make_env

import workflow_steps_sales_pipeline as w

AGENT = "stalled-deal-list"
if not w.present(AGENT):
    pytest.skip("the Stalled Deal List workflow folder is not next to this copy of the company", allow_module_level=True)


@pytest.fixture()
def client():
    return TestClient(create_app(make_env()))


def test_the_step_file_uses_the_standard_library_only():
    w.check_the_step_file_uses_the_standard_library_only(AGENT)


def test_every_code_step_holds_the_functions_of_the_step_file_unchanged():
    w.check_every_code_step_holds_the_functions_of_the_step_file_unchanged(AGENT)


def test_a_code_step_takes_a_tool_steps_output_whole():
    w.check_a_code_step_takes_a_tool_steps_output_whole(AGENT)


def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs():
    w.check_the_readme_names_every_code_step_and_says_how_far_it_was_run(AGENT)


def test_the_proposals_here_are_the_ones_scenarios_gives(client):
    w.check_the_proposals_here_are_the_ones_scenarios_gives(client, AGENT)


def test_the_record_checks_of_the_tests_file_read_the_newest_versions_proposal():
    w.check_the_record_checks_of_the_tests_file(AGENT)


@pytest.mark.parametrize("owner", list(w.KINDS[AGENT]["cases"]))
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, owner):
    reply = w.check_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, AGENT, owner)
    assert "Stalled deal list STL-%s-2026-11-30 of " % owner in reply


def test_an_owner_not_held_fails_the_read_and_a_bad_message_stops_first(client):
    w.check_a_record_not_held_fails_the_read_and_a_bad_message_stops_first(client, AGENT)
    s = w.step(AGENT)
    assert "must name one account owner" in w.stops(s.find_owner, "List the stalled deals of EMP-3040 and EMP-3041.")
    assert s.find_owner("Stalled deals, EMP-3040: Jonah Kilbride. List the stalled deals of EMP-3040.") == "EMP-3040"


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, AGENT)


def test_opportunities_out_of_order_and_marks_whose_sentence_does_not_say_so_are_refused(client):
    s = w.step(AGENT)
    got = w.read(client, "/owners/EMP-3352/stalled-deals")
    reordered = copy.deepcopy(got)
    added = reordered["added_by_the_company"]
    added["opportunities"].reverse()
    added["rule_measures"].reverse()
    assert "not in order of close date" in w.stops(s.save_body, reordered, "EMP-3352")
    chosen = copy.deepcopy(got)
    row = next(r for r in chosen["added_by_the_company"]["rule_measures"] if r["standing"] == "disagree")
    row["sentence"] = row["sentence"].replace(" Neither is chosen.", " The calendar is taken.")
    assert "does not say that neither is chosen" in w.stops(s.save_body, chosen, "EMP-3352")
    silent = w.read(client, "/owners/EMP-3353/stalled-deals")
    row = next(r for r in silent["added_by_the_company"]["rule_measures"] if r["standing"] == "rules silent")
    row["sentence"] = row["sentence"].split(" The opportunity is on hold")[0]
    assert "does not say that the rules hold nothing" in w.stops(s.save_body, silent, "EMP-3353")
    found = copy.deepcopy(got)
    found["added_by_the_company"]["rule_measures"][0]["standing"] = "nothing found"
    assert "says nothing was found" in w.stops(s.save_body, found, "EMP-3352")
    assert w.listed(client, AGENT, "EMP-3352") == [] and w.listed(client, AGENT, "EMP-3353") == []


def test_an_owner_with_no_open_opportunity_gets_the_one_row_and_nothing_stalled(client):
    """The sales director holds no open opportunity: the system gives one row, Open opportunities, nothing found."""
    s = w.step(AGENT)
    got = w.read(client, "/owners/EMP-3039/stalled-deals")
    body = s.save_body(got, "EMP-3039")
    assert [(r["opportunity"], r["mark"]) for r in body["rows"]] == [("Open opportunities", "nothing found")]
    assert body["proposal"] == "for the sales director, nothing stalled"
    saved = w.post(client, "/owners/EMP-3039/stalled-deal-lists", body)
    assert saved["applied"] is True and s.render_reply(got, saved).endswith("Proposal: for the sales director, nothing stalled")


def test_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client):
    w.check_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, AGENT)


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, AGENT)


@pytest.mark.parametrize("as_json", [False, True])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_run_end_to_end(client, AGENT, as_json)


def test_the_workflow_file_agrees_with_its_folder_and_with_the_clock():
    w.check_the_workflow_file_agrees_with_its_folder_and_the_clock(AGENT)
