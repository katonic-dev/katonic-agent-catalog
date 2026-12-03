"""The workflow of Intercompany Reconciliation: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the ledger's read gives every row
with its standing and sentence, and code writes the reconciliation.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, record_holds, run, shapes,
                                    skip_unless, step, stopped, the_test)

IC = "intercompany-reconciliation"
skip_unless(IC)
RIGHT = ['Reconcile intercompany balances for October 2026.', 'Reconcile intercompany balances for September 2026.', 'Reconcile intercompany balances for August 2026.', 'Reconcile intercompany balances for July 2026.', 'Reconcile intercompany balances for June 2026.', 'Reconcile intercompany balances for May 2026.', 'Reconcile intercompany balances for .']
REFUSED = [('Reconcile intercompany balances for April 2026.', 404, 'The intercompany records start with May 2026.')]
STOPPED = [('Reconcile intercompany balances for November 2026.', 'are reconciled once the month has ended')]


def read_path(asked):
    return "/ledger/intercompany/reconciliation", {"month": asked}


def save_path(args):
    return "/ledger/intercompany/reconciliations", {}, ()


def list_of(given):
    return "/ledger/intercompany/reconciliations", dict(given)


def get(client, asked):
    path, params = read_path(asked)
    return client.get(path, headers=H, params={k: v for k, v in params.items() if v not in (None, "")})


def ic_read(client, asked):
    answer = get(client, asked)
    assert answer.status_code == 200, answer.text
    assert len(answer.text) < 30000, len(answer.text)
    return answer.json()


def ic_save(client, args):
    path, params, in_path = save_path(args)
    answer = client.post(path, headers=H, params=params, json={k: v for k, v in args.items() if k not in in_path})
    assert answer.status_code == 200, answer.text
    return answer.json()


def ic_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(IC)
    asked = s.find_month(message)
    case = s.checked_read(ic_read(client, asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = ic_save(client, args)
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("message", RIGHT)
def test_ic_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(IC, message)
    case, args, saved, reply = ic_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    if holds:
        assert record_holds(client, holds[0], *list_of(holds[0].get("with", {}))) == []
    assert all(list(r.values())[0] and not list(r.values())[0].startswith("-") for r in args["rows"])


def test_ic_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(IC)}
    assert sent == set(RIGHT) | {m for m, *_ in REFUSED} | {m for m, _ in STOPPED}


@pytest.mark.parametrize("message, status, words", REFUSED)
def test_ic_a_read_the_system_refuses_ends_the_run_with_its_own_words(client, message, status, words):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    answer = get(client, step(IC).find_month(message))
    assert answer.status_code == status and words in answer.json()["detail"]
    assert failures(answer.json()["detail"], the_test(IC, message)["checks"]) == []


@pytest.mark.parametrize("message, words", STOPPED)
def test_ic_a_read_with_nothing_to_write_stops_with_the_systems_sentence(client, message, words):
    s = step(IC)
    asked = s.find_month(message)
    said = stopped(s.checked_read, ic_read(client, asked), asked)
    assert words in said and failures(said, the_test(IC, message)["checks"]) == []


@pytest.mark.parametrize("message", shapes(*('month', 'October 2026', 'Reconcile intercompany balances for October 2026.')))
def test_ic_the_first_step_reads_every_shape_of_the_input(message):
    assert step(IC).find_month(message) == '2026-10'


@pytest.mark.parametrize("message, fault", [('Reconcile intercompany balances for October 2026 and September 2026.', 'it names 2026-09, 2026-10'), ('Reconcile intercompany balances for 2026-00.', 'which is not a month')])
def test_ic_a_message_that_does_not_name_one_input_stops_first(message, fault):
    assert fault in stopped(step(IC).find_month, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give='for the group reporting accountant, the balances agree'), "and its rows give"),
])
def test_ic_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    s = step(IC)
    asked = s.find_month('Reconcile intercompany balances for October 2026.')
    case = copy.deepcopy(ic_read(client, asked))
    change(case)
    assert fault in stopped(s.checked_read, case, asked)


def test_ic_a_read_of_another_than_the_one_asked_for_stops(client):
    s = step(IC)
    case = ic_read(client, s.find_month('Reconcile intercompany balances for October 2026.'))
    assert "The message names" in stopped(s.checked_read, case, s.find_month('Reconcile intercompany balances for September 2026.'))


def test_ic_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(IC)
    case, args, saved, _ = ic_run(client, 'Reconcile intercompany balances for October 2026.')
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the reconciliation that was built" in stopped(s.render_reply, case, changed)
    assert "was saved. No reply was written." in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", ['Reconcile intercompany balances for October 2026.', 'Reconcile intercompany balances for May 2026.'])
def test_ic_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(IC)
    files = code_files_of(IC)
    asked = s.find_month(message)
    printed = run(pasted(files["1"], message, {}, as_json))
    assert printed == (json.dumps(asked) if isinstance(asked, dict) else asked)
    form = {'Reconcile intercompany balances for October 2026.': {'trigger.month': 'October 2026'}, 'Reconcile intercompany balances for May 2026.': {'trigger.month': '2026-05'}}[message]
    assert run(pasted(files["1"], "", form, as_json)) == printed
    case = ic_read(client, asked)
    args = json.loads(run(pasted(files["2"], message, {"get_intercompany_reconciliation": case, "find_the_month": printed}, as_json)))
    assert args == s.save_body(s.checked_read(case, asked))
    saved = ic_save(client, args)
    reply = run(pasted(files["3"], message, {"get_intercompany_reconciliation": case, "save_intercompany_reconciliation": saved}, as_json))
    assert reply == s.render_reply(case, saved)
