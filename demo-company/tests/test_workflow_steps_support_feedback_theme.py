"""The workflow form of Feedback Theme (customer service, quality and knowledge desk), held to this company's support system.

../customer-service/agents/feedback-theme/workflow/step.py is the logic of the form's Code steps. These tests read each
month's feedback themes from this service at company date 2026-11-30 through get_feedback_themes, as the workflow's Tool
step does, and hold the step to the draft and the reply SCENARIOS.md gives, to the set reply of a month not ended, to
refusing a read that does not hang together or that leaves an email address or a phone number in a comment before
anything is saved, and to the text of each Code step. The checks every form of the desk makes are in
workflow_steps_support_quality.py; the ones here are this form's own.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy
import json

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import make_env

import workflow_steps_support_quality as w

FORM = "feedback-theme"
if not w.present(FORM):
    pytest.skip("the Feedback Theme workflow folder is not next to this copy of the company", allow_module_level=True)


@pytest.fixture()
def app():
    return create_app(make_env())


@pytest.fixture()
def client(app):
    return TestClient(app)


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
    assert "Feedback themes FTH-%s for " % month in reply
    assert "Every name, email address and phone number is removed from the comments." in reply


def test_no_name_address_or_phone_number_the_comments_held_reaches_a_reply(client, app):
    """The comments of October held a contact's name, a first name, a phone number and an email address before removal.
    None of them reaches the draft or the reply."""
    s = w.step(FORM)
    held = [x["text"] for x in app.state.ctx.store.data["su_feedback"].values()]
    assert any("@" in x for x in held) and any("0700" in x for x in held)
    for month in w.KINDS[FORM]["cases"]:
        got = w.read(client, "/feedback-themes?month=%s" % month)
        saved = w.post(client, "/feedback-themes/drafts", s.save_body(got, month))
        reply = s.render_reply(got, saved)
        for gone in ("Hester", "Lanyon", "Agathe", "tessa.rayne", "quenby-estates", "0700 555 0142"):
            assert gone not in reply and gone not in json.dumps(saved), (month, gone)


def test_a_bad_message_stops_first_and_a_month_not_ended_saves_nothing(client):
    w.check_a_bad_message_stops_first_and_a_case_not_held_or_not_ended_saves_nothing(client, FORM)
    s = w.step(FORM)
    assert s.find_month("Group the feedback for last month.") == "-"
    assert s.find_month("Group the feedback for Sept 2026.") == "2026-09"
    assert "must name one month" in w.stops(s.find_month, "Group the feedback.")


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, FORM)


def test_a_mark_against_the_count_a_left_in_address_and_a_complaint_row_out_of_place_are_refused(client):
    """A theme with 5 or more comments is reported, 5 included. A read that marks FT-2's 5 comments below the threshold,
    leaves an email address or a phone number in a comment, or names a comment for the complaints handler that was not
    read does not hang together."""
    s = w.step(FORM)
    got = w.read(client, "/feedback-themes?month=2026-10")
    low = copy.deepcopy(got)
    low["added_by_the_company"]["rule_measures"][1]["standing"] = "below the threshold"
    assert "is marked below the threshold with 5 comments, against 5" in w.stops(s.save_body, low, "2026-10")
    unmoved = copy.deepcopy(got)
    unmoved["added_by_the_company"]["rule_measures"][1]["standing"] = "moved"
    assert "does not say the average moved by 1.00 or more" in w.stops(s.save_body, unmoved, "2026-10")
    left = copy.deepcopy(got)
    comment = next(c for c in left["added_by_the_company"]["comments_shown"] if c["id"] == "FBK-4820")
    comment["text_without_names"] = comment["text_without_names"].replace("[removed]", "tessa.rayne@quenby-estates.example")
    assert "an email address or a phone number is left in the comments" in w.stops(s.save_body, left, "2026-10")
    phone = copy.deepcopy(got)
    phone["added_by_the_company"]["rule_measures"][0]["sentence"] += " Ring 0700 555 0142."
    assert "an email address or a phone number is left" in w.stops(s.save_body, phone, "2026-10")
    september = w.read(client, "/feedback-themes?month=2026-09")
    stranger = copy.deepcopy(september)
    stranger["added_by_the_company"]["rule_measures"][-1]["item"] = "For complaints, FBK-4801"
    assert "is not a comment read in the month named for the complaints handler" in w.stops(s.save_body, stranger, "2026-09")
    august = w.read(client, "/feedback-themes?month=2026-08")
    silent = copy.deepcopy(august)
    silent["added_by_the_company"]["rule_measures"][-1]["sentence"] = "1 comment not in English: FBK-4835."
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
