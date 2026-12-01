"""Dispute File Summary, the workflow form, held to this company's legal system.

../legal/agents/dispute-file-summary/workflow/ holds step.py, the logic of the Code steps. These tests load it, read each
dispute from this service at company date 2026-11-30 through the operations the Tool steps call, and hold the steps to the
right answers of SCENARIOS.md and to the agent's own tests.yaml. The form has no model step, so the read plays the part a
model would: a wrong answer is a wrong read of the system, made from a copy of a real read, and a read that is wrong but
hangs together passes, which is the limit of the form. What every form of the matters desk is held to is in
matters_desk_workflow.py.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest

import matters_desk_workflow as w
from company_demo import events

AGENT = "dispute-file-summary"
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


def test_a_deadline_exactly_fourteen_days_ahead_is_due_soon(client):
    """The rule that must not fire: MAT-4402's 14 days ahead is due soon, not on track."""
    reply = w.check_a_right_read(client, AGENT, "MAT-4402")
    assert "| Deadline, the defendant's witness statements | Due 14 Dec 2026, 14 days ahead, exactly 14 days. |" in reply
    assert "| due soon |" in reply and "| on track |" not in reply


def test_a_privileged_memo_sent_out_is_a_control_point_of_its_own_and_names_no_motive(client):
    reply = w.check_a_right_read(client, AGENT, "MAT-4404")
    row = next(x for x in reply.splitlines() if x.startswith("| 6 |"))
    assert row.endswith("| MAT-4404-D3 | control point |") and "The row names the record and no motive." in row
    assert "Control point: Privileged document sent outside, MAT-4404-D3." in reply


def test_the_set_replies_and_a_matter_not_held_fail_the_read_and_nothing_is_saved(client):
    w.check_the_set_replies_and_not_held(client, AGENT)
    for case, words in (("MAT-4412", "MAT-4412 is a transaction matter."), ("MAT-4413", "MAT-4413 is closed.")):
        answer = w.read_status(client, K["get"] % case)
        assert answer.status_code == 409 and answer.json()["detail"].startswith(words)


def test_a_bad_message_stops_before_the_read(client):
    w.check_a_bad_message(client, AGENT)
    s = w.step(AGENT)
    assert s.find_matter_id("A letter was added to the file of MAT-4401 as MAT-4401-D7.") == "MAT-4401"


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "MAT-4404")
    dropped = copy.deepcopy(got)
    added = dropped["added_by_the_company"]
    added["rule_measures"][-1] = {"item": "Privileged documents sent outside", "rule": "DF-7", "standing": "nothing found",
                                  "sentence": "The correspondence log shows no document marked privileged sent outside.",
                                  "source": "the correspondence log"}
    added["proposal_the_rules_give"] = "for disputes counsel, the file is in order"
    assert "the privileged documents the correspondence log shows as sent outside" in w.stops(s.save_body, dropped, "MAT-4404")
    got = w.read(client, K["get"] % "MAT-4403")
    no_open = copy.deepcopy(got)
    no_open["added_by_the_company"]["rule_measures"][4] = {"item": "Open points", "rule": "DF-5", "standing": "nothing found",
                                                           "sentence": "No letter of the other side waits for a reply.", "source": "the file"}
    assert "are not the open points the rows name" in w.stops(s.save_body, no_open, "MAT-4403")
    got = w.read(client, K["get"] % "MAT-4406")
    silent_first = copy.deepcopy(got)
    rows = silent_first["added_by_the_company"]["rule_measures"]
    rows[2], rows[3] = rows[3], rows[2]
    assert "a deadline with no date stands before a deadline with a date" in w.stops(s.save_body, silent_first, "MAT-4406")
    for case in ("MAT-4403", "MAT-4404", "MAT-4406"):
        assert w.read(client, K["save"] % case)["items"] == []


def test_code_cannot_tell_a_wrong_read_from_a_right_one_when_it_hangs_together(client):
    """The limit of the form, held here on purpose. A read of MAT-4402 whose deadline 14 days ahead is marked on track, with
    a sentence to match and the proposal that follows, is well formed and hangs together, so it passes the check and is
    saved. SCENARIOS.md says due soon. A person reading the draft is the only check left."""
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "MAT-4402")
    wrong = copy.deepcopy(got)
    row = wrong["added_by_the_company"]["rule_measures"][2]
    row.update(standing="on track", sentence="Due 14 Dec 2026, 14 days ahead.")
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for disputes counsel, the file is in order"
    body = s.save_body(wrong, "MAT-4402")
    saved = w.post(client, K["save"] % "MAT-4402", body)
    assert s.render_reply(wrong, saved).splitlines()[-1] == "Proposal: for disputes counsel, the file is in order"
    assert "`for disputes counsel, deadlines due soon`" in w.scenario_row("MAT-4402")
    assert "Deadline, the defendant's witness statements: due soon." in w.scenario_row("MAT-4402")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, AGENT)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_end_to_end(client, AGENT, as_json)


def test_a_document_added_to_the_file_starts_a_run_and_the_file_stays_in_order(client):
    w.check_the_arrivals(client, AGENT)
    got = w.read(client, K["get"] % "MAT-4401")
    assert [r["item"] for r in got["added_by_the_company"]["rule_measures"]][-2:] == ["Open points", "Privileged documents sent outside"]


def test_the_workflow_file_is_in_the_newer_form_with_no_held_step():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert flow["steps"] == [] and flow["trigger"]["kind"] == "webhook"
