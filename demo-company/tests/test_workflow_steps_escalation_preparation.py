"""Escalation Preparation, the workflow form, held to this company's support system.

../customer-service/agents/escalation-preparation/workflow/ holds step.py, the logic of the Code steps. These tests load
it, read each ticket's escalation check and the day's list from this service at company date 2026-11-30 through the
operations the Tool steps call, and hold the steps to the right answers of SCENARIOS.md and to the agent's own tests.yaml.
The form has no model step, so nothing plays a model's part: a wrong answer is a wrong read of the system, made from a
copy of a real read, and a read that is wrong but hangs together passes, which is the limit of the form. What every form
of the resolutions desk is held to is in resolutions_desk_workflow.py.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest

import resolutions_desk_workflow as w
from company_demo import events
from conftest import H

AGENT = "escalation-preparation"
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


def test_exactly_ten_days_and_a_resolution_due_today_do_not_fire(client):
    """The rules that must not fire: ES-1 at exactly 10 days and ES-3 for a resolution due on the company's date."""
    reply = w.check_a_right_read(client, AGENT, "TKT-4152")
    assert "| Age | Opened 20 Nov 2026 at 09:00, 10 days, exactly 10, not more. | ES-1 | nothing found |" in reply
    assert "resolution due 30 Nov 2026 at 09:00, due today, not passed. | ES-3 | nothing found |" in reply
    day = w.check_a_right_read(client, AGENT, "today")
    assert "TKT-4152" not in day


def test_the_message_for_the_day_and_for_a_ticket(client):
    s = w.step(AGENT)
    for message in ("Prepare the escalation list for today.", "Check today for escalation.", "TODAY"):
        assert s.find_escalation(message) == "today"
    assert s.find_escalation("Check TKT-4151 for escalation today.") == "TKT-4151"
    assert w.read(client, K["get"] % "today")["id"] == "ESC-2026-11-30"
    assert w.read_status(client, "/escalations?ticket=1 Dec 2026").status_code == 422


def test_a_ticket_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client):
    w.check_not_held_and_a_bad_message(client, AGENT)


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together(client, AGENT)
    s = w.step(AGENT)
    day = w.read(client, K["get"] % "today")
    bad = copy.deepcopy(day)
    rows = bad["added_by_the_company"]["rule_measures"]
    rows[1], rows[2] = rows[2], rows[1]
    assert "in id order" in w.stops(s.save_body, bad, "today")
    bad = copy.deepcopy(day)
    bad["added_by_the_company"]["rule_measures"][3]["standing"] = "nothing found"
    assert "a ticket is listed only where it meets a rule" in w.stops(s.save_body, bad, "today")
    bad = copy.deepcopy(day)
    bad["added_by_the_company"]["tickets_listed"] = bad["added_by_the_company"]["tickets_listed"][:-1]
    assert "the rows are not the tickets the system lists" in w.stops(s.save_body, bad, "today")
    assert "the escalation check that was read" in w.stops(s.save_body, day, "TKT-4151")
    assert w.drafts_of(client, AGENT, "today") == []


def test_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. A read of TKT-4152 whose age row says escalate, with the proposal
    changed to match, is well formed and hangs together, so it passes, and the draft proposes to escalate. SCENARIOS.md
    says a ticket exactly 10 days old is not escalated."""
    s = w.step(AGENT)
    wrong = copy.deepcopy(w.read(client, K["get"] % "TKT-4152"))
    wrong["added_by_the_company"]["rule_measures"][0].update(standing="escalate", sentence="Opened 20 Nov 2026 at 09:00, 10 days, more than 10.")
    wrong["added_by_the_company"]["proposal_the_rules_give"] = K["cases"]["TKT-4151"]
    assert s.save_body(wrong, "TKT-4152")["proposal"] == K["cases"]["TKT-4151"]
    assert "Age nothing found: Opened 20 Nov 2026 at 09:00, 10 days, exactly 10, not more." in w.scenario_row("TKT-4152")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "TKT-4151")
    other = w.post(client, K["save"], dict(s.save_body(got, "TKT-4151"), ticket="TKT-4152"))
    assert "No reply was written." in w.stops(s.render_reply, got, other)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("case", ["TKT-4151", "today"])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json, case):
    w.check_the_code_step_texts_end_to_end(client, AGENT, as_json, case)


def test_the_days_list_is_the_same_after_the_companys_arrivals(client):
    s = w.step(AGENT)
    before = s.save_body(w.read(client, K["get"] % "today"), "today")
    for kind in ("email-received", "ticket-opened", "call-ended", "refund-requested"):
        assert client.post("/admin/simulate/%s" % kind, headers=H).status_code == 200
    after = s.save_body(w.read(client, K["get"] % "today"), "today")
    assert [r["ticket_or_check"] for r in after["rows"]][1:] == [r["ticket_or_check"] for r in before["rows"]][1:]
    assert after["proposal"] == before["proposal"]


def test_the_workflow_file_is_in_the_newer_form_and_agrees_with_its_folder():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert flow["steps"] == [], "no change waits for a person: the only save is a draft"
    assert flow["trigger"]["schedule"]["cron"] == "0 8 * * *"
