"""Privilege Review Check, the workflow form, held to this company's legal system.

../legal/agents/privilege-review-check/workflow/ holds step.py, the logic of the Code steps. These tests load it, read each
review batch from this service at company date 2026-11-30 through the operations the Tool steps call, and hold the steps
to the right answers of SCENARIOS.md and to the agent's own tests.yaml. The form has no model step, so the read plays the
part a model would: a wrong answer is a wrong read of the system, made from a copy of a real read, and a read that is
wrong but hangs together passes, which is the limit of the form. What every form of the matters desk is held to is in
matters_desk_workflow.py.

The module is skipped when the agent folder is not next to this copy of the company.
"""
import copy

import pytest

import matters_desk_workflow as w
from company_demo import events

AGENT = "privilege-review-check"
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


def test_a_document_already_produced_takes_a_control_point_row_right_after_it(client):
    reply = w.check_a_right_read(client, AGENT, "PRV-4503")
    rows = [x for x in reply.splitlines() if x.startswith("| ") and x[2].isdigit()]
    assert rows[0].startswith("| 1 | PRV-4503-01, Questions on the site diaries |") and rows[0].endswith("| flagged |")
    assert rows[1].startswith("| 2 | Produced before, PRV-4503-01 |") and rows[1].endswith("| control point |")
    assert "The row names the record and no motive." in rows[1]


def test_the_reply_names_authors_recipients_dates_titles_and_reasons_only(client):
    """PV-9: the read holds no document's contents, so the reply cannot give one; it gives the five things the rule names."""
    got = w.read(client, K["get"] % "PRV-4502")
    assert not [d for d in got["documents"] if set(d) - {"id", "date", "kind", "title", "author", "header_author", "recipients",
                                                          "marked_privileged", "produced"}]
    reply = w.check_a_right_read(client, AGENT, "PRV-4502")
    assert "| EMP-3024 to partner@ellingham-rooke.example and buyer@dellow-construction.example, 16 Mar 2026 |" in reply


def test_a_batch_still_being_collected_and_a_batch_not_held_fail_the_read_and_nothing_is_saved(client):
    w.check_the_set_replies_and_not_held(client, AGENT)


def test_a_bad_message_stops_before_the_read(client):
    w.check_a_bad_message(client, AGENT)
    s = w.step(AGENT)
    assert s.find_batch_id("Review batch PRV-4520 for MAT-4401 is collected and ready to check.") == "PRV-4520"
    assert s.find_batch_id("Is PRV-4502-01 in PRV-4502 privileged?") == "PRV-4502", "a document's id is not a batch"


def test_a_read_that_does_not_hang_together_is_refused_and_nothing_is_saved(client):
    w.check_a_read_that_does_not_hang_together(client, AGENT)
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "PRV-4503")
    dropped = copy.deepcopy(got)
    del dropped["added_by_the_company"]["rule_measures"][1]
    dropped["added_by_the_company"]["proposal_the_rules_give"] = "for disputes counsel, documents to review for privilege"
    assert "no control point row follows it" in w.stops(s.save_body, dropped, "PRV-4503")
    stray = copy.deepcopy(w.read(client, K["get"] % "PRV-4501"))
    rows = stray["added_by_the_company"]["rule_measures"]
    rows.insert(1, dict(got["added_by_the_company"]["rule_measures"][1], item="Produced before, PRV-4501-01"))
    stray["added_by_the_company"]["proposal_the_rules_give"] = "for disputes counsel, a control point first"
    assert "not a control point right after a flagged document" in w.stops(s.save_body, stray, "PRV-4501")
    other_author = copy.deepcopy(got)
    other_author["added_by_the_company"]["rule_measures"][0]["source"] = "EMP-3045 to disputes@harcastle-pryde.example, 15 Jun 2026"
    assert "does not give the author the batch holds" in w.stops(s.save_body, other_author, "PRV-4503")
    for case in ("PRV-4501", "PRV-4503"):
        assert w.read(client, K["save"] % case)["items"] == []


def test_code_cannot_tell_a_wrong_read_from_a_right_one_when_it_hangs_together(client):
    """The limit of the form, held here on purpose. A read of PRV-4502 whose first document, written by disputes counsel,
    is given as not flagged with no lawyer and no mark is well formed and hangs together (the proposal still follows from
    the other rows), so it passes the check and is saved. SCENARIOS.md says flagged: a lawyer is the author. A person
    reading the draft is the only check left."""
    s = w.step(AGENT)
    got = w.read(client, K["get"] % "PRV-4502")
    wrong = copy.deepcopy(got)
    wrong["added_by_the_company"]["rule_measures"][0].update(standing="not flagged", sentence="No lawyer and no mark.", rule="PV-3")
    body = s.save_body(wrong, "PRV-4502")
    saved = w.post(client, K["save"] % "PRV-4502", body)
    assert "| PRV-4502-01, The claim and our position | EMP-3442 to EMP-3024, 10 Mar 2026 | No lawyer and no mark. | not flagged |" \
        in s.render_reply(wrong, saved)
    assert "PRV-4502-01, The claim and our position: flagged. A lawyer is the author." in w.scenario_row("PRV-4502")


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked_and_a_held_save_says_so(client):
    w.check_no_reply_when_the_saved_draft_is_not_the_one_checked(client, AGENT)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_the_code_step_texts_run_end_to_end_and_print_what_the_step_file_gives(client, as_json):
    w.check_the_code_step_texts_end_to_end(client, AGENT, as_json)


def test_a_batch_collected_starts_a_run_with_no_document_flagged(client):
    w.check_the_arrivals(client, AGENT)


def test_the_workflow_file_is_in_the_newer_form_with_no_held_step():
    flow = w.check_the_workflow_file(AGENT, events.KINDS)
    assert flow["steps"] == [] and flow["trigger"]["kind"] == "webhook"
