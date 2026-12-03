"""The workflow form of Commission Statement Check (sales, group 4), held to this company's sales system.

../sales/agents/commission-statement-check/workflow/step.py is the logic of the form's Code steps. These tests read each case of the agent's
tests.yaml from this service at company date 2026-11-30 through get_commission_statement_check, as the workflow's Tool step does, and hold the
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

AGENT = "commission-statement-check"
if not w.present(AGENT):
    pytest.skip("the Commission Statement Check workflow folder is not next to this copy of the company", allow_module_level=True)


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
    assert reply.splitlines()[1].startswith("Commission statement ")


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


def test_one_row_for_each_deal_of_the_month_then_the_total_and_who_prepared_it(client):
    s = w.step(AGENT)
    got = w.read(client, "/commission-statements/CMS-2503/check")
    deals = got["added_by_the_company"]["deals"]
    body = s.save_body(got, "CMS-2503")
    assert [r["line_or_check"].split(",")[0] for r in body["rows"]][:len(deals)] == deals
    assert [r["line_or_check"] for r in body["rows"]][len(deals):] == ["Total", "Prepared by"]
    assert "missing" in [r["mark"] for r in body["rows"]]
    dropped = copy.deepcopy(got)
    dropped["added_by_the_company"]["deals"] = deals[:-1]
    assert "the rows are not" in w.stops(s.save_body, dropped, "CMS-2503")


def test_a_deal_of_exactly_fifty_thousand_earns_the_higher_rate(client):
    got = w.read(client, "/commission-statements/CMS-2501/check")
    first = got["added_by_the_company"]["rule_measures"][0]
    assert first["standing"] == "agrees" and "5.0%" in first["sentence"] and "USD 2,500.00" in first["sentence"]
