"""The workflow of Bank Reconciliation Exceptions: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the ledger's read gives every row
with its standing and sentence, and code writes the review.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, record_holds, run, shapes,
                                    skip_unless, step, stopped, the_test)

BR = "bank-reconciliation-exceptions"
skip_unless(BR)
RIGHT = ['Review bank reconciliation exceptions for account 1010 on 27 Nov 2026.', 'Review bank reconciliation exceptions for account 1010 on 30 Oct 2026.', 'Review bank reconciliation exceptions for account 1030 on 26 Nov 2026.', 'Review bank reconciliation exceptions for account 1035 on 27 Nov 2026.', 'Review bank reconciliation exceptions for account 1015 on 27 Nov 2026.', 'Review bank reconciliation exceptions for account 1040 on 27 Nov 2026.', 'Review bank reconciliation exceptions for account 1030 on 27 Nov 2026.', 'Review bank reconciliation exceptions for account 1010 on .']
REFUSED = [('Review bank reconciliation exceptions for account 1099 on 27 Nov 2026.', 404, 'The chart holds no bank account 1099.'), ('Review bank reconciliation exceptions for account 1010 on 28 Nov 2026.', 404, 'No statement is held for account 1010 on 28 Nov 2026.')]
STOPPED = []


def read_path(asked):
    return "/ledger/bank-accounts/%s/reconciliation" % asked["account_id"], {"statement_date": asked["statement_date"]}


def save_path(args):
    return "/ledger/bank-accounts/%s/reviews" % args["account_id"], {}, ("account_id",)


def list_of(given):
    return "/ledger/bank-accounts/%s/reviews" % given["account_id"], {}


def get(client, asked):
    path, params = read_path(asked)
    return client.get(path, headers=H, params={k: v for k, v in params.items() if v not in (None, "")})


def br_read(client, asked):
    answer = get(client, asked)
    assert answer.status_code == 200, answer.text
    assert len(answer.text) < 30000, len(answer.text)
    return answer.json()


def br_save(client, args):
    path, params, in_path = save_path(args)
    answer = client.post(path, headers=H, params=params, json={k: v for k, v in args.items() if k not in in_path})
    assert answer.status_code == 200, answer.text
    return answer.json()


def br_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(BR)
    asked = s.find_account_and_date(message)
    case = s.checked_read(br_read(client, asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = br_save(client, args)
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("message", RIGHT)
def test_br_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(BR, message)
    case, args, saved, reply = br_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    if holds:
        assert record_holds(client, holds[0], *list_of(holds[0].get("with", {}))) == []
    assert all(list(r.values())[0] and not list(r.values())[0].startswith("-") for r in args["rows"])


def test_br_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(BR)}
    assert sent == set(RIGHT) | {m for m, *_ in REFUSED} | {m for m, _ in STOPPED}


@pytest.mark.parametrize("message, status, words", REFUSED)
def test_br_a_read_the_system_refuses_ends_the_run_with_its_own_words(client, message, status, words):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    answer = get(client, step(BR).find_account_and_date(message))
    assert answer.status_code == status and words in answer.json()["detail"]
    assert failures(answer.json()["detail"], the_test(BR, message)["checks"]) == []


@pytest.mark.parametrize("message, words", STOPPED)
def test_br_a_read_with_nothing_to_write_stops_with_the_systems_sentence(client, message, words):
    s = step(BR)
    asked = s.find_account_and_date(message)
    said = stopped(s.checked_read, br_read(client, asked), asked)
    assert words in said and failures(said, the_test(BR, message)["checks"]) == []


@pytest.mark.parametrize("message", shapes(*('account_id', '1010', 'Review bank reconciliation exceptions for account 1010 on .')))
def test_br_the_first_step_reads_every_shape_of_the_input(message):
    assert step(BR).find_account_and_date(message) == {'account_id': '1010', 'statement_date': 'today'}


@pytest.mark.parametrize("message, fault", [('Review the bank reconciliation exceptions on 27 Nov 2026.', 'It names none.'), ('Review accounts 1010 and 1015 on 27 Nov 2026.', 'It names 1010, 1015.'), ('Review account 1010 on 27 Nov 2026 and on 30 Oct 2026.', 'it names 2026-10-30, 2026-11-27')])
def test_br_a_message_that_does_not_name_one_input_stops_first(message, fault):
    assert fault in stopped(step(BR).find_account_and_date, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give='for the treasury accountant, reconciled'), "and its rows give"),
])
def test_br_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    s = step(BR)
    asked = s.find_account_and_date('Review bank reconciliation exceptions for account 1010 on 27 Nov 2026.')
    case = copy.deepcopy(br_read(client, asked))
    change(case)
    assert fault in stopped(s.checked_read, case, asked)


def test_br_a_read_of_another_than_the_one_asked_for_stops(client):
    s = step(BR)
    case = br_read(client, s.find_account_and_date('Review bank reconciliation exceptions for account 1010 on 27 Nov 2026.'))
    assert "The message names" in stopped(s.checked_read, case, s.find_account_and_date('Review bank reconciliation exceptions for account 1015 on 27 Nov 2026.'))


def test_br_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(BR)
    case, args, saved, _ = br_run(client, 'Review bank reconciliation exceptions for account 1010 on 27 Nov 2026.')
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "was saved. No reply was written." in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", ['Review bank reconciliation exceptions for account 1010 on 27 Nov 2026.', 'Review bank reconciliation exceptions for account 1040 on 27 Nov 2026.'])
def test_br_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(BR)
    files = code_files_of(BR)
    asked = s.find_account_and_date(message)
    printed = run(pasted(files["1"], message, {}, as_json))
    assert printed == (json.dumps(asked) if isinstance(asked, dict) else asked)
    form = {'Review bank reconciliation exceptions for account 1010 on 27 Nov 2026.': {'trigger.account_id': '1010', 'trigger.statement_date': '27 Nov 2026'}, 'Review bank reconciliation exceptions for account 1040 on 27 Nov 2026.': {'trigger.account_id': '1040', 'trigger.statement_date': '2026-11-27'}}[message]
    assert run(pasted(files["1"], "", form, as_json)) == printed
    case = br_read(client, asked)
    args = json.loads(run(pasted(files["2"], message, {"get_bank_reconciliation": case, "find_the_account_and_date": printed}, as_json)))
    assert args == s.save_body(s.checked_read(case, asked))
    saved = br_save(client, args)
    reply = run(pasted(files["3"], message, {"get_bank_reconciliation": case, "save_bank_reconciliation_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_br_the_form_as_json_gives_both_fields():
    s = step(BR)
    form = json.dumps({"account_id": "1035", "statement_date": "27 Nov 2026"})
    assert s.find_account_and_date(form) == s.find_account_and_date(form + " 1035 27 Nov 2026") == {"account_id": "1035", "statement_date": "2026-11-27"}
    assert s.find_account_and_date("account_id: 1035 statement_date: 2026-11-27") == {"account_id": "1035", "statement_date": "2026-11-27"}
