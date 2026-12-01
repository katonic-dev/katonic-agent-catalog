"""The workflow form of Conversation Review (customer service, quality and knowledge desk), held to this company's support
system.

../customer-service/agents/conversation-review/workflow/step.py is the logic of the form's Code steps. The agent is built
as two workflows from that one folder: one conversation, started by hand or from the desk, and a week's sample, started
by the clock. These tests read each conversation and the week of 23 Nov 2026 from this service at company date
2026-11-30 through get_conversation_review and get_review_sample, as the workflows' Tool steps do, and hold the step to
the draft and the reply SCENARIOS.md gives, to refusing a read that does not hang together or that names an adviser
before anything is saved, and to the text of each Code step. The checks every form of the desk makes are in
workflow_steps_support_quality.py; the ones here are this form's own.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy
import json
import re

import pytest
from fastapi.testclient import TestClient

from company_demo.app import create_app
from conftest import make_env

import workflow_steps_support_quality as w

ONE, WEEK = "conversation-review", "conversation-review-week"
if not w.present(ONE):
    pytest.skip("the Conversation Review workflow folder is not next to this copy of the company", allow_module_level=True)


@pytest.fixture()
def app():
    return create_app(make_env())


@pytest.fixture()
def client(app):
    return TestClient(app)


def test_the_step_file_uses_the_standard_library_only():
    w.check_the_step_file_uses_the_standard_library_only(ONE)


@pytest.mark.parametrize("form", [ONE, WEEK])
def test_every_code_step_holds_the_functions_of_the_step_file_unchanged(form):
    w.check_every_code_step_holds_the_functions_of_the_step_file_unchanged(form)


@pytest.mark.parametrize("form", [ONE, WEEK])
def test_a_code_step_takes_a_tool_steps_output_whole(form):
    w.check_a_code_step_takes_a_tool_steps_output_whole(form)


def test_the_readme_names_every_code_step_and_keeps_no_record_of_our_own_runs():
    w.check_the_readme_names_every_code_step_and_says_how_far_it_was_run(ONE)
    readme = (w.workflow(ONE) / "README.md").read_text(encoding="utf-8")
    assert "two workflows" in readme and "Branch step" in readme


@pytest.mark.parametrize("form", [ONE, WEEK])
def test_the_proposals_here_are_the_ones_scenarios_gives(client, form):
    w.check_the_proposals_here_are_the_ones_scenarios_gives(client, form)


@pytest.mark.parametrize("form", [ONE, WEEK])
def test_the_record_checks_of_the_tests_file_read_the_newest_versions_proposal(form):
    w.check_the_record_checks_of_the_tests_file(form)


@pytest.mark.parametrize("conversation", list(w.KINDS[ONE]["cases"]))
def test_a_right_read_of_one_conversation_leads_to_the_draft_and_the_reply_of_scenarios(client, conversation):
    reply = w.check_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, ONE, conversation)
    assert reply.splitlines()[1].startswith("Conversation review of %s, a " % conversation)
    assert "EMP-" not in reply and "No adviser is named" in reply


def test_a_right_read_of_the_weeks_sample_leads_to_the_draft_and_the_reply_of_scenarios(client):
    reply = w.check_a_right_read_leads_to_the_draft_and_the_reply_of_scenarios(client, WEEK, "2026-11-23")
    lines = reply.splitlines()
    assert lines[1].startswith("Review of the sample SMP-2026-11-23, the week of 23 Nov 2026: CHT-4401,")
    assert lines[2] == "Gaps by topic: Missing or short items 3; Returns for a change of mind 2; no topic 1."
    assert "| 8 | CHT-4403 |" in reply and "| 9 | CHT-4404 |" in reply and "| 10 | CHT-4405 |" in reply


@pytest.mark.parametrize("form", [ONE, WEEK])
def test_a_bad_message_stops_first_and_a_case_not_held_or_not_ended_saves_nothing(client, form):
    w.check_a_bad_message_stops_first_and_a_case_not_held_or_not_ended_saves_nothing(client, form)


def test_the_two_finders_take_one_pattern_each():
    s = w.step(ONE)
    assert "must name one call or chat" in w.stops(s.find_conversation, "Review conversation CHT-4401 and CALL-4311.")
    assert s.find_conversation("Conversation review, CHT-4402: CUS-615. Review conversation CHT-4402.") == "CHT-4402"
    assert s.find_week("Review the sample for last week.") == "-"
    assert s.find_week("Review the sample for the week of 2026-11-23.") == "2026-11-23"
    assert s.find_week("Review the sample for the week of 23 November 2026.") == "2026-11-23"
    assert "must name one week" in w.stops(s.find_week, "Review the sample for the week of 23 Nov 2026 and 16 Nov 2026.")
    assert "must name one week" in w.stops(s.find_week, "Review conversation CHT-4401.")


def test_last_week_reads_the_week_just_ended_and_a_week_with_no_sample_fails_the_read(client):
    s = w.step(ONE)
    got = w.read(client, "/review-samples?week=-")
    assert got["id"] == "SMP-2026-11-23" and s.save_body(got, "-")["week"] == "SMP-2026-11-23"
    answer = client.get(w.P + "/review-samples?week=2026-11-09", headers=w.H)
    assert answer.status_code == 404 and "SMP-2026-11-09" in answer.json()["detail"]
    older = w.read(client, "/review-samples?week=2026-11-16")
    assert "The message asks for the review of 2026-11-23" in w.stops(s.save_body, older, "2026-11-23")


@pytest.mark.parametrize("form", [ONE, WEEK])
def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, form):
    w.check_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client, form)


def test_no_read_names_an_adviser_and_a_read_that_names_one_is_refused(client, store):
    """The support system gives a conversation without its adviser. No real read holds an employee's id or name; a read
    with the adviser's id put back, or an employee id in a line, is refused before anything is saved."""
    s = w.step(ONE)
    names = [e["name"] for e in store.data["rg_employees"].values()]
    for conversation in w.KINDS[ONE]["cases"]:
        got = w.read(client, "/conversations/%s/review" % conversation)
        text = json.dumps(got, ensure_ascii=False)
        assert "adviser_id" not in got and not re.search(r"\bEMP-\d{4}\b", text)
        assert not [n for n in names if n in text], conversation
        assert "EMP-" not in s.save_body(got, conversation)["summary"]
    got = w.read(client, "/conversations/CHT-4402/review")
    back = dict(copy.deepcopy(got), adviser_id="EMP-3384")
    assert "the read names an adviser (EMP-3384, adviser_id)" in w.stops(s.save_body, back, "CHT-4402")
    said = copy.deepcopy(got)
    said["lines"][0]["text"] = "Hello, this is EMP-3384 at customer service."
    assert "names an adviser" in w.stops(s.save_body, said, "CHT-4402")
    assert w.listed(client, ONE, "CHT-4402") == []


@pytest.fixture()
def store(app):
    return app.state.ctx.store


def test_marks_whose_sentence_does_not_say_so_and_week_rows_out_of_place_are_refused(client):
    s = w.step(ONE)
    control = w.read(client, "/conversations/CHT-4403/review")
    row = next(r for r in control["added_by_the_company"]["rule_measures"] if r["standing"] == "control point")
    row["sentence"] = row["sentence"].split(" The row names")[0]
    assert "does not say that it names the records only" in w.stops(s.save_body, control, "CHT-4403")
    chosen = w.read(client, "/conversations/CHT-4404/review")
    row = next(r for r in chosen["added_by_the_company"]["rule_measures"] if r["standing"] == "disagree")
    row["sentence"] = row["sentence"].replace(" Neither is chosen.", " The ticket is taken.")
    assert "does not say that neither is chosen" in w.stops(s.save_body, chosen, "CHT-4404")
    silent = w.read(client, "/conversations/CHT-4405/review")
    row = next(r for r in silent["added_by_the_company"]["rule_measures"] if r["standing"] == "rules silent")
    row["sentence"] = row["sentence"].split(" The rules hold")[0]
    assert "does not say that the rules hold nothing" in w.stops(s.save_body, silent, "CHT-4405")
    week = w.read(client, "/review-samples?week=2026-11-23")
    marked = copy.deepcopy(week)
    marked["added_by_the_company"]["rule_measures"][0]["standing"] = "met"
    assert "the rows are not the steps QR-1 to QR-7" in w.stops(s.save_body, marked, "2026-11-23")
    stranger = copy.deepcopy(week)
    stranger["added_by_the_company"]["rule_measures"][0]["sentence"] = "1 gap in 7 conversations: CHT-4410 (Delivery days)."
    assert "names a conversation that is not in the sample" in w.stops(s.save_body, stranger, "2026-11-23")
    empty = copy.deepcopy(week)
    empty["added_by_the_company"]["rule_measures"][1]["sentence"] = "1 gap in 7 conversations: CHT-4401 (Delivery days)."
    assert "is marked no gap and names a conversation" in w.stops(s.save_body, empty, "2026-11-23")
    one_mark = w.read(client, "/conversations/CHT-4401/review")
    one_mark["added_by_the_company"]["rule_measures"][0]["standing"] = "gaps found"
    assert "which is not a mark of this review" in w.stops(s.save_body, one_mark, "CHT-4401")
    assert w.listed(client, ONE, "CHT-4403") == [] and w.listed(client, WEEK, "2026-11-23") == []


@pytest.mark.parametrize("form", [ONE, WEEK])
def test_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, form):
    w.check_code_cannot_tell_a_well_formed_wrong_read_from_a_right_one(client, form)


@pytest.mark.parametrize("form", [ONE, WEEK])
def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, form):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client, form)


@pytest.mark.parametrize("form", [ONE, WEEK])
@pytest.mark.parametrize("as_json", [False, True])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, form, as_json):
    w.check_the_code_step_texts_run_end_to_end(client, form, as_json)


def test_the_workflow_file_agrees_with_its_folder_the_clock_and_the_second_workflow():
    flow = w.check_the_workflow_file_agrees_with_its_folder_and_the_clock(WEEK)
    one = flow["also_built"]
    assert one["name"] == "Conversation Review, one conversation" and one["built_from"] == "workflow/"
    assert [f["id"] for f in one["form"]] == ["conversation"] and one["message"] == w.KINDS[ONE]["message"]
    assert one["trigger"]["kind"] == "by_hand" and one["steps"] == [] and one["result"] == "workflow"
    w.check_the_workflow_file_agrees_with_its_folder_and_the_clock(ONE, clock=False)
