"""The workflow of Cold Chain Excursion Review: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the freight system's
read gives every measure, standing and sentence, and code writes the cold chain excursion review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CCE = "cold-chain-excursion-review"
if CCE not in FORMS:
    pytest.skip("the workflow folder of Cold Chain Excursion Review is not next to this copy of the operator", allow_module_level=True)

CASES = ['RFS-7701', 'RFS-7702', 'RFS-7703', 'RFS-7704', 'RFS-7705']
MARKS = {'RFS-7701': [('Temperature log', 'within the limit')], 'RFS-7702': [('Temperature log', 'recorded'), ('Excursion above the limit from 28 Nov 2026 23:00', 'excursion')], 'RFS-7703': [('Temperature log', 'recorded'), ('Excursion above the limit from 28 Nov 2026 21:30', 'brief excursion'), ('Excursion below the limit from 29 Nov 2026 03:00', 'excursion')], 'RFS-7704': [('Temperature log', 'within the limit'), ('Gap in the log from 28 Nov 2026 22:45', 'cannot tell')], 'RFS-7705': [('Temperature log', 'rules silent')]}
MESSAGE = "Review the temperature log of reefer shipment %s."
READ = "/freight/reefer-shipments/%s/excursion-review"
SAVES = "/freight/reefer-shipments/%s/excursion-reviews"
RECORD = "/freight/reefer-shipments/%s"
ASKED = {}  # the record's id for a case whose message names it another way


def key(asked_for):
    return ASKED.get(asked_for, asked_for)


def a_run(client, asked_for: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(CCE)
    asked = s.find_shipment_id(MESSAGE % asked_for)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "shipment_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("asked_for", CASES)
def test_a_run_passes_the_checks_of_its_test(client, asked_for):
    test = the_test(CCE, MESSAGE % asked_for)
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
    assert saved["draft"]["drafted_by"] == "Cold Chain Excursion Review (workflow form)"


def test_a_record_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    asked = step(CCE).find_shipment_id(MESSAGE % "RFS-7799")
    answer = client.get(READ % asked, headers=H)
    assert answer.status_code == 404 and "RFS-7799" in answer.text
    said = stopped(step(CCE).checked_read, answer.json(), asked)
    assert "RFS-7799" in said and "Nothing was reviewed or saved." in said and "Proposal:" not in said
    test = the_test(CCE, MESSAGE % "RFS-7799")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message", ['RFS-7701', 'Review the temperature log of reefer shipment RFS-7701.', 'shipment_id: RFS-7701', 'shipment_id RFS-7701', '{"shipment_id": "RFS-7701"}', '{"shipment_id": "RFS-7701"} RFS-7701', 'rfs-7701'], ids=['bare', 'sentence', 'field colon', 'field space', 'form JSON', 'form JSON and field', 'lower case'])
def test_the_first_step_reads_the_value_in_every_shape(message):
    assert step(CCE).find_shipment_id(message) == "RFS-7701"


@pytest.mark.parametrize("message, fault", [('Check the one from this morning.', 'It names none.'), ('Compare RFS-7701 with RFS-7702.', 'It names RFS-7701, RFS-7702.'), ('', 'It names none.')])
def test_a_message_without_one_value_stops_first(message, fault):
    assert fault in stopped(step(CCE).find_shipment_id, message)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(CCE).checked_read, read(client, READ % key(CASES[0])), key(CASES[1]))
    assert "The message names %s and the reefer shipment that was read is %s." % (key(CASES[1]), key(CASES[0])) in said


def test_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % key(CASES[0]))
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the quality manager, excursions to assess"
    assert "and its marks give" in stopped(step(CCE).checked_read, case, key(CASES[0]))
    case = read(client, READ % key(CASES[0]))
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the cold chain excursion review cannot be written from" in stopped(step(CCE).checked_read, case, key(CASES[0]))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CCE)
    case, args, saved, _ = a_run(client, CASES[0])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the quality manager, excursions to assess"
    assert "does not hold the cold chain excursion review that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("asked_for", CASES[1:3])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, asked_for):
    s = step(CCE)
    message = MESSAGE % asked_for
    files = code_files_of(CCE)
    found = run(pasted(files["1"], "", {"trigger.shipment_id": asked_for}, as_json))
    assert found == s.find_shipment_id(asked_for)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_cold_chain_excursion_review": case, "find_the_shipment": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, SAVES % found, args, "shipment_id")
    reply = run(pasted(files["3"], message, {"get_cold_chain_excursion_review": case, "save_cold_chain_excursion_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
