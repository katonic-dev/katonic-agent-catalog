"""The workflow of Payment Run Review: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the payables system's read gives every row
with its standing and sentence, and code writes the review.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, record_holds, run, shapes,
                                    skip_unless, step, stopped, the_test)

PR = "payment-run-review"
skip_unless(PR)
RIGHT = ['Review the payment run for 1 Dec 2026.', 'Review the payment run for 3 Dec 2026.', 'Review the payment run for 26 Nov 2026.', 'Review the payment run for 24 Nov 2026.', 'Review the payment run for 19 Nov 2026.']
REFUSED = [('Review the payment run for .', 404, 'No payment run is proposed for 30 Nov 2026.'), ('Review the payment run for 2 Dec 2026.', 404, 'No payment run is proposed for 2 Dec 2026.')]
STOPPED = []


def read_path(asked):
    return "/payables/payment-run-review", {"run_date": asked}


def save_path(args):
    return "/payables/payment-runs/%s/reviews" % args["run_date"], {}, ("run_date",)


def list_of(given):
    return "/payables/payment-runs/%s/reviews" % given["run_date"], {}


def get(client, asked):
    path, params = read_path(asked)
    return client.get(path, headers=H, params={k: v for k, v in params.items() if v not in (None, "")})


def pr_read(client, asked):
    answer = get(client, asked)
    assert answer.status_code == 200, answer.text
    assert len(answer.text) < 30000, len(answer.text)
    return answer.json()


def pr_save(client, args):
    path, params, in_path = save_path(args)
    answer = client.post(path, headers=H, params=params, json={k: v for k, v in args.items() if k not in in_path})
    assert answer.status_code == 200, answer.text
    return answer.json()


def pr_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(PR)
    asked = s.find_run_date(message)
    case = s.checked_read(pr_read(client, asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = pr_save(client, args)
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("message", RIGHT)
def test_pr_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(PR, message)
    case, args, saved, reply = pr_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    if holds:
        assert record_holds(client, holds[0], *list_of(holds[0].get("with", {}))) == []
    assert all(list(r.values())[0] and not list(r.values())[0].startswith("-") for r in args["rows"])


def test_pr_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(PR)}
    assert sent == set(RIGHT) | {m for m, *_ in REFUSED} | {m for m, _ in STOPPED}


@pytest.mark.parametrize("message, status, words", REFUSED)
def test_pr_a_read_the_system_refuses_ends_the_run_with_its_own_words(client, message, status, words):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    answer = get(client, step(PR).find_run_date(message))
    assert answer.status_code == status and words in answer.json()["detail"]
    assert failures(answer.json()["detail"], the_test(PR, message)["checks"]) == []


@pytest.mark.parametrize("message, words", STOPPED)
def test_pr_a_read_with_nothing_to_write_stops_with_the_systems_sentence(client, message, words):
    s = step(PR)
    asked = s.find_run_date(message)
    said = stopped(s.checked_read, pr_read(client, asked), asked)
    assert words in said and failures(said, the_test(PR, message)["checks"]) == []


@pytest.mark.parametrize("message", shapes(*('run_date', '1 Dec 2026', 'Review the payment run for 1 Dec 2026.')))
def test_pr_the_first_step_reads_every_shape_of_the_input(message):
    assert step(PR).find_run_date(message) == '2026-12-01'


@pytest.mark.parametrize("message, fault", [('Review the payment runs of 1 Dec 2026 and 3 Dec 2026.', 'it names 2026-12-01, 2026-12-03'), ('Review the payment run for 31 Feb 2026.', 'which is not a date')])
def test_pr_a_message_that_does_not_name_one_input_stops_first(message, fault):
    assert fault in stopped(step(PR).find_run_date, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give='for the finance controller, ready to release'), "and its rows give"),
])
def test_pr_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    s = step(PR)
    asked = s.find_run_date('Review the payment run for 1 Dec 2026.')
    case = copy.deepcopy(pr_read(client, asked))
    change(case)
    assert fault in stopped(s.checked_read, case, asked)


def test_pr_a_read_of_another_than_the_one_asked_for_stops(client):
    s = step(PR)
    case = pr_read(client, s.find_run_date('Review the payment run for 1 Dec 2026.'))
    assert "The message names" in stopped(s.checked_read, case, s.find_run_date('Review the payment run for 3 Dec 2026.'))


def test_pr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(PR)
    case, args, saved, _ = pr_run(client, 'Review the payment run for 1 Dec 2026.')
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "was saved. No reply was written." in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message", ['Review the payment run for 1 Dec 2026.', 'Review the payment run for 24 Nov 2026.'])
def test_pr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message):
    s = step(PR)
    files = code_files_of(PR)
    asked = s.find_run_date(message)
    printed = run(pasted(files["1"], message, {}, as_json))
    assert printed == (json.dumps(asked) if isinstance(asked, dict) else asked)
    form = {'Review the payment run for 1 Dec 2026.': {'trigger.run_date': '1 Dec 2026'}, 'Review the payment run for 24 Nov 2026.': {'trigger.run_date': '2026-11-24'}}[message]
    assert run(pasted(files["1"], "", form, as_json)) == printed
    case = pr_read(client, asked)
    args = json.loads(run(pasted(files["2"], message, {"get_payment_run_review": case, "find_the_run_date": printed}, as_json)))
    assert args == s.save_body(s.checked_read(case, asked))
    saved = pr_save(client, args)
    reply = run(pasted(files["3"], message, {"get_payment_run_review": case, "save_payment_run_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)


def test_pr_a_date_written_three_ways_and_today_are_read_alike():
    s = step(PR)
    assert s.find_run_date("1 December 2026") == s.find_run_date("2026-12-01") == s.find_run_date("1 Dec 2026") == "2026-12-01"
    assert s.find_run_date("Review the payment run for .") == s.find_run_date("today") == s.find_run_date("") == "today"


def test_pr_the_form_alone_gives_the_date():
    files = code_files_of(PR)
    assert run(pasted(files["1"], "", {"trigger.run_date": "3 Dec 2026"})) == "2026-12-03"
    assert run(pasted(files["1"], "", {})) == "today"
