"""The workflow form of Reference Customer Check (sales, group 4), held to this company's sales system.

../sales/agents/reference-customer-check/workflow/step.py is the logic of the form's Code steps. These tests read each case of the agent's
tests.yaml from this service at company date 2026-11-30 through get_reference_check, as the workflow's Tool step does, and hold the
step to the draft and the reply SCENARIOS.md gives, to refusing a read that does not hang together before anything is
saved, and to the text of each Code step. The checks every form of group 4 makes are in workflow_steps_sales_accounts.py;
the ones at the end here are this form's own.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import make_env

import workflow_steps_sales_accounts as w

AGENT = "reference-customer-check"
if not w.present(AGENT):
    pytest.skip("the Reference Customer Check workflow folder is not next to this copy of the company", allow_module_level=True)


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
    w.check_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs(AGENT)


def test_the_find_step_reads_every_shape_of_message():
    w.check_the_find_step_reads_every_shape_of_message(AGENT)


def test_the_proposals_here_are_the_ones_scenarios_gives(client):
    w.check_the_proposals_here_are_the_ones_scenarios_gives(client, AGENT)


def test_every_case_of_the_tests_file_is_a_case_here():
    w.check_every_case_of_the_tests_file_is_a_case_here(AGENT)


def test_the_record_checks_of_the_tests_file_read_the_newest_versions_proposal():
    w.check_the_record_checks_of_the_tests_file(AGENT)


@pytest.mark.parametrize("case", list(w.KINDS[AGENT]["cases"]))
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, case):
    reply = w.check_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, AGENT, case)
    assert reply.splitlines()[1].startswith("Reference request ")


def test_a_case_not_held_fails_the_read_and_a_bad_message_stops_first(client):
    w.check_a_record_not_held_fails_the_read_and_a_bad_message_stops_first(client, AGENT)


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, AGENT)


def test_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client):
    w.check_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, AGENT)


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, AGENT)


@pytest.mark.parametrize("as_json", [False, True])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_run_end_to_end(client, AGENT, as_json)


def test_the_workflow_file_agrees_with_its_folder_and_its_trigger():
    w.check_the_workflow_file_agrees_with_its_folder_and_its_trigger(AGENT)


def test_a_use_exactly_ninety_days_before_counts_and_makes_the_reference_overused(client):
    s = w.step(AGENT)
    got = w.read(client, "/reference-requests/RRQ-2703/check")
    use = next(r for r in s.save_body(got, "RRQ-2703")["rows"] if r["check"] == "Recent use")
    assert use["mark"] == "overused" and "exactly 90 days before, which counts" in use["what_the_records_show"]
    older = w.read(client, "/reference-requests/RRQ-2701/check")
    use = next(r for r in s.save_body(older, "RRQ-2701")["rows"] if r["check"] == "Recent use")
    assert use["mark"] == "within" and "not counted" in use["what_the_records_show"]


def test_the_four_checks_come_in_their_order(client):
    s = w.step(AGENT)
    got = w.read(client, "/reference-requests/RRQ-2704/check")
    assert [r["check"] for r in s.save_body(got, "RRQ-2704")["rows"]] == list(s.HEAD)
