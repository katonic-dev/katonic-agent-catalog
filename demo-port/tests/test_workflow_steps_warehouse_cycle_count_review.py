"""The workflow of Warehouse Cycle Count Review: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the freight system's
read gives every measure, standing and sentence, and code writes the cycle count review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

WCC = "warehouse-cycle-count-review"
if WCC not in FORMS:
    pytest.skip("the workflow folder of Warehouse Cycle Count Review is not next to this copy of the operator", allow_module_level=True)

CASES = ['CYC-7601', 'CYC-7602', 'CYC-7603', 'CYC-7604', 'CYC-7605']
MARKS = {'CYC-7601': [('SKU-30411 garden hose reels (bin B-01-2)', 'within tolerance'), ('SKU-30412 patio heaters (bin B-02-1)', 'within tolerance'), ('SKU-30415 outdoor lanterns (bin B-03-4)', 'within tolerance'), ('SKU-30418 plant pots, large (bin B-04-1)', 'within tolerance')], 'CYC-7602': [('SKU-30520 bathroom tiles (bin C-01-1)', 'short over tolerance'), ('SKU-30521 tile adhesive (bin C-01-3)', 'within tolerance')], 'CYC-7603': [('SKU-30610 desk lamps (bin D-02-2)', 'surplus over tolerance'), ('SKU-30611 office chairs (bin D-03-1)', 'within tolerance')], 'CYC-7604': [('SKU-30705 cordless drills (bin E-01-1)', 'within tolerance'), ('SKU-30799 drill bit sets (bin E-01-5)', 'not on the book')], 'CYC-7605': [('SKU-30810 kitchen scales (bin F-02-1)', 'within tolerance'), ('SKU-30812 toasters (bin F-02-3)', 'cannot tell')]}
MESSAGE = "Review cycle count %s."
READ = "/freight/cycle-counts/%s/review"
SAVES = "/freight/cycle-counts/%s/count-reviews"
RECORD = "/freight/cycle-counts/%s"
ASKED = {}  # the record's id for a case whose message names it another way


def key(asked_for):
    return ASKED.get(asked_for, asked_for)


def a_run(client, asked_for: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(WCC)
    asked = s.find_count_id(MESSAGE % asked_for)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "count_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("asked_for", CASES)
def test_a_run_passes_the_checks_of_its_test(client, asked_for):
    test = the_test(WCC, MESSAGE % asked_for)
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
    assert saved["draft"]["drafted_by"] == "Warehouse Cycle Count Review (workflow form)"


def test_a_record_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    asked = step(WCC).find_count_id(MESSAGE % "CYC-7699")
    answer = client.get(READ % asked, headers=H)
    assert answer.status_code == 404 and "CYC-7699" in answer.text
    said = stopped(step(WCC).checked_read, answer.json(), asked)
    assert "CYC-7699" in said and "Nothing was reviewed or saved." in said and "Proposal:" not in said
    test = the_test(WCC, MESSAGE % "CYC-7699")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message", ['CYC-7601', 'Review cycle count CYC-7601.', 'count_id: CYC-7601', 'count_id CYC-7601', '{"count_id": "CYC-7601"}', '{"count_id": "CYC-7601"} CYC-7601', 'cyc-7601'], ids=['bare', 'sentence', 'field colon', 'field space', 'form JSON', 'form JSON and field', 'lower case'])
def test_the_first_step_reads_the_value_in_every_shape(message):
    assert step(WCC).find_count_id(message) == "CYC-7601"


@pytest.mark.parametrize("message, fault", [('Check the one from this morning.', 'It names none.'), ('Compare CYC-7601 with CYC-7602.', 'It names CYC-7601, CYC-7602.'), ('', 'It names none.')])
def test_a_message_without_one_value_stops_first(message, fault):
    assert fault in stopped(step(WCC).find_count_id, message)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(WCC).checked_read, read(client, READ % key(CASES[0])), key(CASES[1]))
    assert "The message names %s and the cycle count that was read is %s." % (key(CASES[1]), key(CASES[0])) in said


def test_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % key(CASES[0]))
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the warehouse manager, variances to investigate"
    assert "and its marks give" in stopped(step(WCC).checked_read, case, key(CASES[0]))
    case = read(client, READ % key(CASES[0]))
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the cycle count review cannot be written from" in stopped(step(WCC).checked_read, case, key(CASES[0]))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(WCC)
    case, args, saved, _ = a_run(client, CASES[0])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the warehouse manager, variances to investigate"
    assert "does not hold the cycle count review that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("asked_for", CASES[1:3])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, asked_for):
    s = step(WCC)
    message = MESSAGE % asked_for
    files = code_files_of(WCC)
    found = run(pasted(files["1"], "", {"trigger.count_id": asked_for}, as_json))
    assert found == s.find_count_id(asked_for)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_cycle_count_review": case, "find_the_count": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, SAVES % found, args, "count_id")
    reply = run(pasted(files["3"], message, {"get_cycle_count_review": case, "save_cycle_count_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
