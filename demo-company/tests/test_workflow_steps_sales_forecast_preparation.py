"""The workflow form of Forecast Preparation (sales, pipeline desk), held to this company's sales system.

../sales/agents/forecast-preparation/workflow/step.py is the logic of the form's Code steps. These tests read each
owner's forecast for the quarter running from this service at company date 2026-11-30 through get_forecast_preparation,
as the workflow's Tool step does, and hold the step to the draft and the reply SCENARIOS.md gives, to refusing a read
that does not hang together before anything is saved, and to the text of each Code step. The checks every form of the
pipeline desk makes are in workflow_steps_sales_pipeline.py; the ones here are this form's own.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import H, make_env

import workflow_steps_sales_pipeline as w

AGENT = "forecast-preparation"
if not w.present(AGENT):
    pytest.skip("the Forecast Preparation workflow folder is not next to this copy of the company", allow_module_level=True)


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


@pytest.mark.parametrize("forecast", list(w.KINDS[AGENT]["cases"]))
def test_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, forecast):
    reply = w.check_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, AGENT, forecast)
    assert "for 2026-Q4, 1 Oct 2026 to 31 Dec 2026." in reply.splitlines()[1]


def test_an_owner_not_held_fails_the_read_and_a_bad_message_stops_first(client):
    w.check_a_record_not_held_fails_the_read_and_a_bad_message_stops_first(client, AGENT)


def test_the_quarter_is_read_from_the_message_and_only_the_quarter_running_is_read(client):
    s = w.step(AGENT)
    for message in ("Prepare the forecast of EMP-3040 for today.", "Prepare the forecast of EMP-3040 for -.",
                    "Prepare the forecast of EMP-3040 for .", "Prepare the forecast of EMP-3040.", "Prepare the forecast of EMP-3040 for Today"):
        assert s.find_forecast(message) == "FCS-EMP-3040", message
    assert s.find_forecast("Prepare the forecast of EMP-3040 for 2026-q4.") == "FCS-EMP-3040-2026-Q4"
    assert s.find_forecast("Forecast, EMP-3040, 2026-Q4: Jonah Kilbride. Prepare the forecast of EMP-3040 for 2026-Q4.") == "FCS-EMP-3040-2026-Q4"
    for message in ("Prepare the forecast of EMP-3040 for 2027 Q1.", "Prepare the forecast of EMP-3040 for 2026-Q4 and 2027-Q1.",
                    "Prepare the forecast of EMP-3040 and EMP-3041 for 2026-Q4.", "Prepare the forecast of EMP-3040 for next quarter."):
        assert "must name one account owner" in w.stops(s.find_forecast, message), message
    other = client.get(w.P + "/forecasts/FCS-EMP-3040-2027-Q1/preparation", headers=H)
    assert other.status_code == 409 and other.json()["detail"] == (
        "A forecast is prepared for the quarter running, 2026-Q4; 2027-Q1 is not it. Nothing was read or saved.")
    running = w.read(client, "/forecasts/FCS-EMP-3040/preparation")
    assert running["id"] == "FCS-EMP-3040-2026-Q4" and s.save_body(running, "FCS-EMP-3040")["forecast_id"] == "FCS-EMP-3040-2026-Q4"
    stale = dict(running, id="FCS-EMP-3040-2026-Q3")
    assert w.stops(s.save_body, stale, "FCS-EMP-3040-2026-Q4").startswith("The message asks for the forecast FCS-EMP-3040-2026-Q4")
    assert w.listed(client, AGENT, "FCS-EMP-3040-2026-Q4") == []


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, AGENT)


def test_a_row_named_otherwise_is_refused(client):
    s = w.step(AGENT)
    got = w.read(client, "/forecasts/FCS-EMP-3040-2026-Q4/preparation")
    renamed = copy.deepcopy(got)
    renamed["added_by_the_company"]["rule_measures"][2]["item"] = "Committed deals"
    assert "the seven figures and checks" in w.stops(s.save_body, renamed, "FCS-EMP-3040-2026-Q4")


def test_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client):
    w.check_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, AGENT)


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, AGENT)


@pytest.mark.parametrize("as_json", [False, True])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_run_end_to_end(client, AGENT, as_json)


def test_the_workflow_file_agrees_with_its_folder_and_with_the_clock():
    w.check_the_workflow_file_agrees_with_its_folder_and_the_clock(AGENT)
