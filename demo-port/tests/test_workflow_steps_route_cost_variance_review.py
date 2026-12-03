"""The workflow of Route Cost Variance Review: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the freight system's
read gives every measure, standing and sentence, and code writes the route cost review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

RCV = "route-cost-variance-review"
if RCV not in FORMS:
    pytest.skip("the workflow folder of Route Cost Variance Review is not next to this copy of the operator", allow_module_level=True)

CASES = ['October 2026', 'November 2026', 'September 2026', 'August 2026', 'July 2026']
MARKS = {'October 2026': [('RTE-7801 Port Ilvane to Eastquay Distribution Centre (QMILV to DEP-59)', 'within plan'), ('RTE-7802 Port Ilvane to Saltmarsh Cross-dock (QMILV to DEP-58)', 'under plan'), ('RTE-7803 Port Ilvane to Ropewalk Inland Depot (QMILV to DEP-54)', 'within plan')], 'November 2026': [('RTE-7801 Port Ilvane to Eastquay Distribution Centre (QMILV to DEP-59)', 'over plan'), ('RTE-7802 Port Ilvane to Saltmarsh Cross-dock (QMILV to DEP-58)', 'within plan'), ('RTE-7804 Eastquay Distribution Centre to Tannery Lane Reefer Depot (DEP-59 to DEP-56)', 'over plan')], 'September 2026': [('RTE-7801 Port Ilvane to Eastquay Distribution Centre (QMILV to DEP-59)', 'within plan'), ('RTE-7803 Port Ilvane to Ropewalk Inland Depot (QMILV to DEP-54)', 'over plan, no cause recorded'), ('RTE-7805 Port Ilvane to Northgate Empty Depot (QMILV to DEP-52)', 'over plan')], 'August 2026': [('RTE-7801 Port Ilvane to Eastquay Distribution Centre (QMILV to DEP-59)', 'within plan'), ('RTE-7802 Port Ilvane to Saltmarsh Cross-dock (QMILV to DEP-58)', 'cannot tell')], 'July 2026': [('RTE-7801 Port Ilvane to Eastquay Distribution Centre (QMILV to DEP-59)', 'within plan'), ('RTE-7805 Port Ilvane to Northgate Empty Depot (QMILV to DEP-52)', 'rules silent')]}
MESSAGE = "Review route cost variance for %s."
READ = "/freight/route-costs/%s/review"
SAVES = "/freight/route-costs/%s/route-cost-reviews"
RECORD = "/freight/route-costs/%s"
ASKED = {'October 2026': '2026-10', 'November 2026': '2026-11', 'September 2026': '2026-09', 'August 2026': '2026-08', 'July 2026': '2026-07'}  # the record's id for a case whose message names it another way


def key(asked_for):
    return ASKED.get(asked_for, asked_for)


def a_run(client, asked_for: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(RCV)
    asked = s.find_month(MESSAGE % asked_for)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "month")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("asked_for", CASES)
def test_a_run_passes_the_checks_of_its_test(client, asked_for):
    test = the_test(RCV, MESSAGE % asked_for)
    before = read(client, RECORD % key(asked_for))
    case, args, saved, reply = a_run(client, asked_for)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], SAVES % key(asked_for)) == []
    after = read(client, RECORD % key(asked_for))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("asked_for", CASES)
def test_each_case_gives_the_marks_of_the_scenarios_page(client, asked_for):
    case, args, saved, reply = a_run(client, asked_for)
    assert [(r["item"], r["mark"]) for r in args["rows"]] == MARKS[asked_for]


def test_every_row_is_a_measure_of_the_system_word_for_word(client):
    case, args, saved, reply = a_run(client, CASES[0])
    measures = case["added_by_the_operator"]["rule_measures"]
    assert [tuple(r.values()) for r in args["rows"]] == [(m["item"], m["sentence"], m["rule"], m["standing"]) for m in measures]
    assert saved["draft"]["drafted_by"] == "Route Cost Variance Review (workflow form)"


def test_a_record_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    asked = step(RCV).find_month(MESSAGE % "December 2026")
    answer = client.get(READ % asked, headers=H)
    assert answer.status_code == 404 and "December 2026" in answer.text
    said = stopped(step(RCV).checked_read, answer.json(), asked)
    assert "December 2026" in said and "Nothing was reviewed or saved." in said and "Proposal:" not in said
    test = the_test(RCV, MESSAGE % "December 2026")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message", ['November 2026', 'Review route cost variance for November 2026.', 'month: November 2026', 'month November 2026', '{"month": "November 2026"}', 'Nov 2026', '2026-11', 'November 2026 2026-11'], ids=['bare', 'sentence', 'field colon', 'field space', 'form JSON', 'short', 'iso', 'twice'])
def test_the_first_step_reads_the_value_in_every_shape(message):
    assert step(RCV).find_month(message) == "2026-11"


@pytest.mark.parametrize("message, fault", [('Review the route costs.', 'for example November 2026'), ('Compare October 2026 with November 2026.', 'it names 2026-10 and 2026-11'), ('', 'for example November 2026')])
def test_a_message_without_one_value_stops_first(message, fault):
    assert fault in stopped(step(RCV).find_month, message)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(RCV).checked_read, read(client, READ % key(CASES[0])), key(CASES[1]))
    assert "The message names %s and the route cost month that was read is %s." % (key(CASES[1]), key(CASES[0])) in said


def test_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % key(CASES[0]))
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the transport manager, a cause to record first"
    assert "and its marks give" in stopped(step(RCV).checked_read, case, key(CASES[0]))
    case = read(client, READ % key(CASES[0]))
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the route cost review cannot be written from" in stopped(step(RCV).checked_read, case, key(CASES[0]))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(RCV)
    case, args, saved, _ = a_run(client, CASES[0])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the transport manager, a cause to record first"
    assert "does not hold the route cost review that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("asked_for", CASES[1:3])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, asked_for):
    s = step(RCV)
    message = MESSAGE % asked_for
    files = code_files_of(RCV)
    found = run(pasted(files["1"], "", {"trigger.month": asked_for}, as_json))
    assert found == s.find_month(asked_for)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_route_cost_review": case, "find_the_month": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, SAVES % found, args, "month")
    reply = run(pasted(files["3"], message, {"get_route_cost_review": case, "save_route_cost_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
