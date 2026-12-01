"""The workflow form of Renewal Preparation (sales, pipeline desk), held to this company's sales system.

../sales/agents/renewal-preparation/workflow/step.py is the logic of the form's Code steps. These tests read each
subscription's renewal from this service at company date 2026-11-30 through get_renewal_preparation, as the workflow's
Tool step does, and hold the step to the draft and the reply SCENARIOS.md gives, to refusing a read that does not hang
together before anything is saved, and to the text of each Code step. The checks every form of the pipeline desk makes
are in workflow_steps_sales_pipeline.py; the ones here are this form's own.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import make_env

import workflow_steps_sales_pipeline as w

AGENT = "renewal-preparation"
if not w.present(AGENT):
    pytest.skip("the Renewal Preparation workflow folder is not next to this copy of the company", allow_module_level=True)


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


@pytest.mark.parametrize("subscription", list(w.KINDS[AGENT]["cases"]))
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, subscription):
    reply = w.check_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, AGENT, subscription)
    assert reply.splitlines()[1].startswith("Renewal preparation for %s, the maintenance subscription of the account ACC-126" % subscription)


def test_a_subscription_not_held_fails_the_read_and_a_bad_message_stops_first(client):
    w.check_a_record_not_held_fails_the_read_and_a_bad_message_stops_first(client, AGENT)
    s = w.step(AGENT)
    assert "must name one maintenance subscription" in w.stops(s.find_subscription, "Prepare the renewal of SUB-2301 and SUB-2302.")
    assert s.find_subscription("SUB-2301: Hollybank Care Estates. Prepare the renewal of SUB-2301.") == "SUB-2301"


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, AGENT)


def test_a_disagreement_or_a_silence_whose_sentence_does_not_say_so_is_refused(client):
    s = w.step(AGENT)
    got = w.read(client, "/subscriptions/SUB-2304/renewal")
    row = got["added_by_the_company"]["rule_measures"][0]
    assert row["standing"] == "disagree"
    row["sentence"] = row["sentence"].replace(" Neither is chosen.", " The contract is taken.")
    assert "does not say that neither is chosen" in w.stops(s.save_body, got, "SUB-2304")
    silent = w.read(client, "/subscriptions/SUB-2305/renewal")
    row = silent["added_by_the_company"]["rule_measures"][0]
    assert row["standing"] == "rules silent"
    row["sentence"] = row["sentence"].split("; the rules hold")[0] + "."
    assert "does not say that the rules hold nothing" in w.stops(s.save_body, silent, "SUB-2305")
    renamed = copy.deepcopy(w.read(client, "/subscriptions/SUB-2301/renewal"))
    renamed["added_by_the_company"]["rule_measures"][3]["item"] = "New price"
    assert "the six checks" in w.stops(s.save_body, renamed, "SUB-2301")
    assert w.listed(client, AGENT, "SUB-2304") == [] and w.listed(client, AGENT, "SUB-2305") == []


def test_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client):
    w.check_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, AGENT)


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, AGENT)


@pytest.mark.parametrize("as_json", [False, True])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_run_end_to_end(client, AGENT, as_json)


def test_the_workflow_file_agrees_with_its_folder_and_with_the_clock():
    w.check_the_workflow_file_agrees_with_its_folder_and_the_clock(AGENT)
