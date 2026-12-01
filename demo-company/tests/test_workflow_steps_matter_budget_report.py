"""Matter Budget Report, the workflow form, held to this company's legal system.

../legal/agents/matter-budget-report/workflow/ holds step.py, the logic of the Code steps. These tests load it, read each
matter's budget for a month from this service at company date 2026-11-30 through the operations the Tool steps call, and
hold the steps to the right answers of SCENARIOS.md and to the agent's own tests.yaml. The form has no model step, so the
read plays the part a model would: a wrong answer is a wrong read of the system, made from a copy of a real read, and a
read that is wrong but hangs together passes, which is the limit of the form. A clock starts this form, so no arrival is
tried. What every form of the matters desk is held to is in matters_desk_workflow.py.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest

import matters_desk_workflow as w
from company_demo import events

AGENT = "matter-budget-report"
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


def test_a_phase_at_exactly_its_budget_is_near_and_not_over(client):
    """The rule that must not fire: MAT-4402's pleadings at exactly 100.0% are near, not over."""
    reply = w.check_a_right_read(client, AGENT, "MAT-4402, October 2026")
    assert "| Pleadings | Budget USD 20,000.00; spend USD 20,000.00; 100.0%, exactly the budget, near. | 100.0% | near |" in reply
    assert "| over |" not in reply


def test_the_month_is_saved_with_the_report_and_the_draft_is_kept_for_the_matter_and_month(client):
    s = w.step(AGENT)
    got = w.read(client, w.get_path(AGENT, "MAT-4404, October 2026"))
    saved = w.post(client, w.save_path(AGENT, "MAT-4404, October 2026"), s.save_body(got, "MAT-4404", "October 2026"))
    assert saved["report_id"] == got["report_id"] == "MBR-MAT-4404-2026-10" and saved["draft"]["month"] == "October 2026"
    assert w.read(client, w.list_path(AGENT, "MAT-4404, September 2026"))["items"] == []


def test_a_month_not_ended_a_matter_with_no_budget_and_a_matter_not_held_fail_the_read_and_nothing_is_saved(client):
    w.check_the_set_replies_and_not_held(client, AGENT)


def test_a_bad_message_stops_before_the_read(client):
    w.check_a_bad_message(client, AGENT)
    s = w.step(AGENT)
    for message in ("Prepare the budget report for MAT-4401.", "Prepare the budget report for MAT-4401 for October 2026 and November 2026."):
        assert "must name one matter by its id and one month" in w.stops(s.find_month, message)
    got = w.read(client, w.get_path(AGENT, "MAT-4401, October 2026"))
    assert "the month that was read is October 2026" in w.stops(s.save_body, got, "MAT-4401", "September 2026")


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, w.get_path(AGENT, "MAT-4406, October 2026"))
    no_mediation = copy.deepcopy(got)
    del no_mediation["added_by_the_company"]["rule_measures"][4]
    no_mediation["added_by_the_company"]["proposal_the_rules_give"] = "for the responsible lawyer, within budget"
    assert "the phases the spend holds outside the budget" in w.stops(s.save_body, no_mediation, "MAT-4406", "October 2026")
    got = w.read(client, w.get_path(AGENT, "MAT-4404, October 2026"))
    other_invoice = copy.deepcopy(got)
    other_invoice["added_by_the_company"]["rule_measures"][4]["item"] = "Firm not engaged, OCI-4698"
    assert "names an invoice the read does not hold" in w.stops(s.save_body, other_invoice, "MAT-4404", "October 2026")
    said_otherwise = copy.deepcopy(got)
    said_otherwise["added_by_the_company"]["rule_measures"][0]["standing"] = "near"
    said_otherwise["added_by_the_company"]["proposal_the_rules_give"] = "for the responsible lawyer, a control point first"
    assert "is marked near and its sentence says otherwise" in w.stops(s.save_body, said_otherwise, "MAT-4404", "October 2026")
    for case in ("MAT-4404, October 2026", "MAT-4406, October 2026"):
        assert w.read(client, w.list_path(AGENT, case))["items"] == []


def test_code_cannot_tell_a_wrong_read_from_a_right_one_when_it_hangs_together(client):
    """The limit of the form, held here on purpose. A read of MAT-4402 for October 2026 whose pleadings at exactly 100.0%
    are marked over, with a sentence to match and the proposal that follows, is well formed and hangs together, so it passes
    the check and is saved. SCENARIOS.md says near. A person reading the draft is the only check left."""
    s = w.step(AGENT)
    case = "MAT-4402, October 2026"
    got = w.read(client, w.get_path(AGENT, case))
    wrong = copy.deepcopy(got)
    wrong["added_by_the_company"]["rule_measures"][0].update(standing="over", sentence="Budget USD 20,000.00; spend USD 20,000.00; 100.0%, over.")
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the responsible lawyer, over budget"
    saved = w.post(client, w.save_path(AGENT, case), s.save_body(wrong, "MAT-4402", "October 2026"))
    assert s.render_reply(wrong, saved).splitlines()[-1] == "Proposal: for the responsible lawyer, over budget"
    assert "`for the responsible lawyer, near the budget`" in w.scenario_row(case)


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, w.get_path(AGENT, "MAT-4401, October 2026"))
    body = s.save_body(got, "MAT-4401", "October 2026")
    september = w.post(client, w.save_path(AGENT, "MAT-4401, October 2026"), dict(body, month="September 2026"))
    assert "No reply was written." in w.stops(s.render_reply, got, september)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_end_to_end(client, AGENT, as_json)


def test_the_workflow_file_is_in_the_newer_form_and_runs_on_the_clock():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert flow["steps"] == [] and [f["id"] for f in flow["form"]] == ["matter_id", "month"]
    assert "fourth working day" in flow["trigger"]["schedule"]["in_words"] and "4 Dec 2026" in flow["trigger"]["schedule"]["in_words"]
