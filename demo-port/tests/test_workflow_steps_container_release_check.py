"""The workflow of Container Release Check: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the terminal system's
read gives every measure, standing and sentence, and code writes the container release check.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CRC = "container-release-check"
if CRC not in FORMS:
    pytest.skip("the workflow folder of Container Release Check is not next to this copy of the operator", allow_module_level=True)

CASES = ['RRQ-5401', 'RRQ-5402', 'RRQ-5403', 'RRQ-5404', 'RRQ-5405', 'RRQ-5406']
MARKS = {'RRQ-5401': [('Delivery order CVL-DO-44101', 'clear'), ('Customs hold HLD-5401', 'clear'), ('Storage charge', 'clear'), ('Terminal handling charge', 'clear')], 'RRQ-5402': [('Delivery order CVL-DO-44102', 'clear'), ('Customs hold HLD-5402', 'clear'), ('Line hold HLD-5403', 'blocks release'), ('Terminal handling charge', 'clear')], 'RRQ-5403': [('Delivery order TSK-DO-20931', 'clear'), ('Storage charge', 'blocks release'), ('Terminal handling charge', 'clear'), ('Demurrage charge', 'clear')], 'RRQ-5404': [('Delivery order SRS-DO-77310', 'blocks release'), ('Terminal hold HLD-5404', 'clear'), ('Terminal handling charge', 'clear')], 'RRQ-5405': [('Delivery order CVL-DO-44105', 'clear'), ('Terminal handling charge', 'clear'), ('Reefer power charge', 'cannot tell')], 'RRQ-5406': [('Delivery order BSL-DO-61002', 'clear'), ('Port health hold HLD-5406', 'rules silent'), ('Terminal handling charge', 'clear')]}
MESSAGE = "Check container release request %s."
READ = "/terminal/release-requests/%s/check"
SAVES = "/terminal/release-requests/%s/release-checks"
RECORD = "/terminal/release-requests/%s"
ASKED = {}  # the record's id for a case whose message names it another way


def key(asked_for):
    return ASKED.get(asked_for, asked_for)


def a_run(client, asked_for: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(CRC)
    asked = s.find_request_id(MESSAGE % asked_for)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVES % asked, args, "request_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("asked_for", CASES)
def test_a_run_passes_the_checks_of_its_test(client, asked_for):
    test = the_test(CRC, MESSAGE % asked_for)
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
    assert saved["draft"]["drafted_by"] == "Container Release Check (workflow form)"


def test_a_record_the_system_does_not_hold_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    asked = step(CRC).find_request_id(MESSAGE % "RRQ-5499")
    answer = client.get(READ % asked, headers=H)
    assert answer.status_code == 404 and "RRQ-5499" in answer.text
    said = stopped(step(CRC).checked_read, answer.json(), asked)
    assert "RRQ-5499" in said and "Nothing was checked or saved." in said and "Proposal:" not in said
    test = the_test(CRC, MESSAGE % "RRQ-5499")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message", ['RRQ-5401', 'Check container release request RRQ-5401.', 'request_id: RRQ-5401', 'request_id RRQ-5401', '{"request_id": "RRQ-5401"}', '{"request_id": "RRQ-5401"} RRQ-5401', 'rrq-5401'], ids=['bare', 'sentence', 'field colon', 'field space', 'form JSON', 'form JSON and field', 'lower case'])
def test_the_first_step_reads_the_value_in_every_shape(message):
    assert step(CRC).find_request_id(message) == "RRQ-5401"


@pytest.mark.parametrize("message, fault", [('Check the one from this morning.', 'It names none.'), ('Compare RRQ-5401 with RRQ-5402.', 'It names RRQ-5401, RRQ-5402.'), ('', 'It names none.')])
def test_a_message_without_one_value_stops_first(message, fault):
    assert fault in stopped(step(CRC).find_request_id, message)


def test_another_record_than_the_one_asked_for_stops(client):
    said = stopped(step(CRC).checked_read, read(client, READ % key(CASES[0])), key(CASES[1]))
    assert "The message names %s and the release request that was read is %s." % (key(CASES[1]), key(CASES[0])) in said


def test_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % key(CASES[0]))
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the release desk officer, release blocked: items to clear first"
    assert "and its marks give" in stopped(step(CRC).checked_read, case, key(CASES[0]))
    case = read(client, READ % key(CASES[0]))
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the container release check cannot be written from" in stopped(step(CRC).checked_read, case, key(CASES[0]))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CRC)
    case, args, saved, _ = a_run(client, CASES[0])
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the release desk officer, release blocked: items to clear first"
    assert "does not hold the container release check that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("asked_for", CASES[1:3])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, asked_for):
    s = step(CRC)
    message = MESSAGE % asked_for
    files = code_files_of(CRC)
    found = run(pasted(files["1"], "", {"trigger.request_id": asked_for}, as_json))
    assert found == s.find_request_id(asked_for)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_container_release_check": case, "find_the_request": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, SAVES % found, args, "request_id")
    reply = run(pasted(files["3"], message, {"get_container_release_check": case, "save_container_release_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
