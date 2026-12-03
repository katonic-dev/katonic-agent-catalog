"""The workflow of Budget Variance Commentary: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the receivables system's read gives every row
with its standing and sentence, and code writes the commentary.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, record_holds, run, shapes,
                                    skip_unless, step, stopped, the_test)

BV = "budget-variance-commentary"
skip_unless(BV)
RIGHT = ['Write the variance commentary for cost centre CC-115 for October 2026.', 'Write the variance commentary for cost centre CC-117 for October 2026.', 'Write the variance commentary for cost centre CC-109 for October 2026.', 'Write the variance commentary for cost centre CC-123 for October 2026.', 'Write the variance commentary for cost centre CC-105 for October 2026.', 'Write the variance commentary for cost centre CC-115 for .']
REFUSED = [('Write the variance commentary for cost centre CC-199 for October 2026.', 404, 'No budget line BUD-CC-199-2026-10 is held.')]
STOPPED = [('Write the variance commentary for cost centre CC-115 for November 2026.', 'is written once the month closes')]


def read_path(asked):
    return "/receivables/budget-lines/variance", dict(asked)


def save_path(args):
    return "/receivables/budget-lines/commentaries", {"cost_centre_id": args["cost_centre_id"], "month": args["month"]}, ("cost_centre_id", "month")


def list_of(given):
    return "/receivables/budget-lines/commentaries", dict(given)


def get(client, asked):
    path, params = read_path(asked)
    return client.get(path, headers=H, params={k: v for k, v in params.items() if v not in (None, "")})


def bv_read(client, asked):
    answer = get(client, asked)
    assert answer.status_code == 200, answer.text
    assert len(answer.text) < 30000, len(answer.text)
    return answer.json()


def bv_save(client, args):
    path, params, in_path = save_path(args)
    answer = client.post(path, headers=H, params=params, json={k: v for k, v in args.items() if k not in in_path})
    assert answer.status_code == 200, answer.text
    return answer.json()


def bv_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(BV)
    asked = s.find_cost_centre_and_month(message)
    case = s.checked_read(bv_read(client, asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = bv_save(client, args)
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("message", RIGHT)
def test_bv_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(BV, message)
    case, args, saved, reply = bv_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    if holds:
        assert record_holds(client, holds[0], *list_of(holds[0].get("with", {}))) == []
    assert all(list(r.values())[0] and not list(r.values())[0].startswith("-") for r in args["rows"])


def test_bv_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(BV)}
    assert sent == set(RIGHT) | {m for m, *_ in REFUSED} | {m for m, _ in STOPPED}


@pytest.mark.parametrize("message, status, words", REFUSED)
def test_bv_a_read_the_system_refuses_ends_the_run_with_its_own_words(client, message, status, words):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    answer = get(client, step(BV).find_cost_centre_and_month(message))
    assert answer.status_code == status and words in answer.json()["detail"]
    assert failures(answer.json()["detail"], the_test(BV, message)["checks"]) == []


@pytest.mark.parametrize("message, words", STOPPED)
def test_bv_a_read_with_nothing_to_write_stops_with_the_systems_sentence(client, message, words):
    s = step(BV)
    asked = s.find_cost_centre_and_month(message)
    said = stopped(s.checked_read, bv_read(client, asked), asked)
    assert words in said and failures(said, the_test(BV, message)["checks"]) == []


@pytest.mark.parametrize("message", shapes(*('cost_centre_id', 'CC-115', 'Write the variance commentary for cost centre CC-115 for .')))
def test_bv_the_first_step_reads_every_shape_of_the_input(message):
    assert step(BV).find_cost_centre_and_month(message) == {'cost_centre_id': 'CC-115', 'month': 'today'}


@pytest.mark.parametrize("message, fault", [('Write the variance commentary for October 2026.', 'It names none.'), ('Compare CC-115 with CC-117 for October 2026.', 'It names CC-115, CC-117.'), ('Write the commentary for CC-115 for October 2026 and September 2026.', 'it names 2026-09, 2026-10')])
def test_bv_a_message_that_does_not_name_one_input_stops_first(message, fault):
    assert fault in stopped(step(BV).find_cost_centre_and_month, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give='for the finance business partner, fully explained'), "and its rows give"),
])
def test_bv_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    s = step(BV)
    asked = s.find_cost_centre_and_month('Write the variance commentary for cost centre CC-115 for October 2026.')
    case = copy.deepcopy(bv_read(client, asked))
    change(case)
    assert fault in stopped(s.checked_read, case, asked)


def test_bv_a_read_of_another_than_the_one_asked_for_stops(client):
    s = step(BV)
    case = bv_read(client, s.find_cost_centre_and_month('Write the variance commentary for cost centre CC-115 for October 2026.'))
    assert "The message names" in stopped(s.checked_read, case, s.find_cost_centre_and_month('Write the variance commentary for cost centre CC-117 for October 2026.'))


def test_bv_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(BV)
    case, args, saved, _ = bv_run(client, 'Write the variance commentary for cost centre CC-115 for October 2026.')
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the commentary that was built" in stopped(s.render_reply, case, changed)
    assert "was saved. No reply was written." in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", ['Write the variance commentary for cost centre CC-115 for October 2026.', 'Write the variance commentary for cost centre CC-123 for October 2026.'])
def test_bv_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(BV)
    files = code_files_of(BV)
    asked = s.find_cost_centre_and_month(message)
    printed = run(pasted(files["1"], message, {}, as_json))
    assert printed == (json.dumps(asked) if isinstance(asked, dict) else asked)
    form = {'Write the variance commentary for cost centre CC-115 for October 2026.': {'trigger.cost_centre_id': 'CC-115', 'trigger.month': 'October 2026'}, 'Write the variance commentary for cost centre CC-123 for October 2026.': {'trigger.cost_centre_id': 'CC-123', 'trigger.month': '2026-10'}}[message]
    assert run(pasted(files["1"], "", form, as_json)) == printed
    case = bv_read(client, asked)
    args = json.loads(run(pasted(files["2"], message, {"get_variance_commentary": case, "find_the_cost_centre_and_month": printed}, as_json)))
    assert args == s.save_body(s.checked_read(case, asked))
    saved = bv_save(client, args)
    reply = run(pasted(files["3"], message, {"get_variance_commentary": case, "save_variance_commentary": saved}, as_json))
    assert reply == s.render_reply(case, saved)


M = "Write the variance commentary for cost centre %s for %s."


def test_bv_the_commentary_quotes_each_part_whole_beside_its_record_and_adds_no_reason(client):
    *_, args, saved, reply = bv_run(client, M % ("CC-115", "October 2026"))
    assert '"160 extra agency hours at USD 30.00 for a rush order" (agency hours report AH-1031)' in args["commentary"]
    assert "USD 3,060.00 under budget, -17.0%" in args["commentary"] and "nothing is unexplained" in args["commentary"]
    assert [line.split(":")[0] for line in args["commentary"].splitlines()] == ["6150 temporary staff", "6450 road freight and carriage"]


def test_bv_a_month_with_no_commented_line_says_so(client):
    *_, args, saved, reply = bv_run(client, M % ("CC-123", "October 2026"))
    assert args["commentary"] == "The system names no line to comment on for this month."
