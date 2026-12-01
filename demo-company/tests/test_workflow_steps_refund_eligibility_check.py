"""Refund Eligibility Check, the workflow form, held to this company's support system.

../customer-service/agents/refund-eligibility-check/workflow/ holds step.py, the logic of the Code steps. These tests load
it, read each refund request from this service at company date 2026-11-30 through the operations the Tool steps call, and
hold the steps to the right answers of SCENARIOS.md and to the agent's own tests.yaml. The form has no model step, so
nothing plays a model's part: a wrong answer is a wrong read of the system, made from a copy of a real read, and a read
that is wrong but hangs together passes, which is the limit of the form. What every form of the resolutions desk is held
to is in resolutions_desk_workflow.py.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest

import resolutions_desk_workflow as w
from company_demo import events
from conftest import H

AGENT = "refund-eligibility-check"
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


def test_a_change_of_mind_exactly_thirty_days_after_delivery_is_within_the_window(client):
    """The rule that must not fire: RF-2 at exactly 30 days, and the restocking charge of 15.0%."""
    reply = w.check_a_right_read(client, AGENT, "RFD-4601")
    assert "Delivered 31 Oct 2026, asked 30 Nov 2026, 30 days, exactly the window. | RF-2 | met |" in reply
    assert "USD 250.00 less 15.0%, USD 37.50, gives USD 212.50, as asked. | RF-5 | met |" in reply


def test_the_rows_of_a_faulty_and_of_a_wrong_item_and_of_another_currency(client):
    s = w.step(AGENT)
    names = lambda case: [r["check"] for r in s.save_body(w.read(client, K["get"] % case), case)["rows"]]  # noqa: E731
    assert names("RFD-4603")[1] == "Window or warranty" and names("RFD-4604")[1] == "Warranty"
    reply = w.check_a_right_read(client, AGENT, "RFD-4606")
    assert "at the rate of the payment (0.7200), USD 691.20; at the rate of the request date (0.6850), USD 657.60" in reply
    assert "asked USD 657.60 to the account ending 6034" in reply


def test_a_request_the_system_does_not_hold_fails_the_read_and_a_bad_message_stops_first(client):
    w.check_not_held_and_a_bad_message(client, AGENT)


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "RFD-4601")
    bad = copy.deepcopy(got)
    bad["added_by_the_company"]["rule_measures"][1]["item"] = "Delivery"
    assert "the rows are not the order and payment" in w.stops(s.save_body, bad, "RFD-4601")
    # an order the system does not hold gives one row, and that read hangs together
    alone = copy.deepcopy(got)
    alone["added_by_the_company"]["rule_measures"] = [dict(got["added_by_the_company"]["rule_measures"][0], standing="not met",
                                                           sentence="ORD-4531 is not held.")]
    alone["added_by_the_company"]["proposal_the_rules_give"] = K["cases"]["RFD-4602"]
    assert [r["check"] for r in s.save_body(alone, "RFD-4601")["rows"]] == ["Order and payment"]


def test_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. A read of RFD-4604 that gives the account as the one that paid, met,
    with the proposal changed to match, is well formed and hangs together, so it passes, and the draft says eligible as
    asked. SCENARIOS.md says the refund is asked to the account ending 9921 and the invoice was paid from 3307."""
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "RFD-4604")
    wrong = copy.deepcopy(got)
    for row in wrong["added_by_the_company"]["rule_measures"]:
        if row["item"] == "Account":
            row.update(standing="met", sentence="To the account ending 3307, the one that paid.")
    wrong["added_by_the_company"]["proposal_the_rules_give"] = K["cases"]["RFD-4601"]
    assert s.save_body(wrong, "RFD-4604")["proposal"] == K["cases"]["RFD-4601"]
    assert "Account control point: The refund is asked to the account ending 9921" in w.scenario_row("RFD-4604")


def test_a_control_point_the_proposal_leaves_out_is_caught(client):
    s = w.step(AGENT)
    wrong = copy.deepcopy(w.read(client, K["get"] % "RFD-4604"))
    wrong["added_by_the_company"]["proposal_the_rules_give"] = K["cases"]["RFD-4601"]
    assert "is not the one the marks give" in w.stops(s.save_body, wrong, "RFD-4604")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, AGENT)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_end_to_end(client, AGENT, as_json)


def test_the_request_the_arrival_adds_is_checked_and_saved_eligible_as_asked(client):
    s = w.step(AGENT)
    came = client.post("/admin/simulate/refund-requested", headers=H)
    assert came.status_code == 200, came.text
    case = s.find_refund_id(came.json()["message"])
    assert case == came.json()["item_id"] == "RFD-4670" and (K["ask"] % case) in came.json()["message"]
    got = w.read(client, K["get"] % case)
    body = s.save_body(got, case)
    assert body["proposal"] == K["cases"]["RFD-4601"]
    saved = w.post(client, K["save"] % case, body)
    assert s.render_reply(got, saved).splitlines()[-1] == "Proposal: " + K["cases"]["RFD-4601"]


def test_the_workflow_file_is_in_the_newer_form_and_agrees_with_its_folder():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert flow["steps"] == [], "no change waits for a person: the only save is a draft"
