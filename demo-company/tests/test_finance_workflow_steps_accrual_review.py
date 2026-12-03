"""The workflow of Accrual Review: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the ledger's read gives every row with its
standing and sentence, and code writes the review.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, record_holds, run, shapes,
                                    skip_unless, step, stopped, the_test)

AR = "accrual-review"
skip_unless(AR)
RIGHT = ["Review the accruals for October 2026.", "Review the accruals for .", "Review the accruals for September 2026.",
         "Review the accruals for August 2026.", "Review the accruals for July 2026."]
REFUSED = [("Review the accruals for June 2026.", 404, "No accrual worksheet is held for June 2026.")]
READ, DRAFTS = "/ledger/accruals/review", "/ledger/accruals/reviews"


def get(client, asked):
    return client.get(READ, headers=H, params={"month": asked} if asked else {})


def ar_read(client, asked):
    answer = get(client, asked)
    assert answer.status_code == 200, answer.text
    assert len(answer.text) < 30000, len(answer.text)
    return answer.json()


def ar_save(client, args):
    answer = client.post(DRAFTS, headers=H, params={"month": args["month"]},
                         json={k: v for k, v in args.items() if k != "month"})
    assert answer.status_code == 200, answer.text
    return answer.json()


def ar_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AR)
    asked = s.find_month(message)
    case = s.checked_read(ar_read(client, asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = ar_save(client, args)
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("message", RIGHT)
def test_ar_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(AR, message)
    before = ar_read(client, step(AR).find_month(message))
    case, args, saved, reply = ar_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], DRAFTS, dict(holds[0]["with"])) == []
    after = ar_read(client, step(AR).find_month(message))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert all(r["order_line"] and not r["order_line"].startswith("-") for r in args["rows"])


def test_ar_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(AR)}
    assert sent == set(RIGHT) | {m for m, *_ in REFUSED}


@pytest.mark.parametrize("message, status, words", REFUSED)
def test_ar_a_month_the_ledger_does_not_hold_ends_the_run_with_its_own_words(client, message, status, words):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    answer = get(client, step(AR).find_month(message))
    assert answer.status_code == status and words in answer.json()["detail"]
    assert failures(answer.json()["detail"], the_test(AR, message)["checks"]) == []


@pytest.mark.parametrize("message", shapes("month", "October 2026", "Review the accruals for October 2026."))
def test_ar_the_first_step_reads_every_shape_of_the_input(message):
    assert step(AR).find_month(message) == "2026-10"


@pytest.mark.parametrize("message", ["Oct 2026", "2026-10", "month: Oct. 2026"])
def test_ar_the_first_step_reads_each_way_a_month_is_written(message):
    assert step(AR).find_month(message) == "2026-10"


def test_ar_a_message_with_no_month_asks_for_the_last_month_ended(client):
    assert step(AR).find_month("Review the accruals for .") == ""
    assert ar_read(client, "")["period"] == "2026-10"


@pytest.mark.parametrize("message, fault", [("Review the accruals for September 2026 and October 2026.", "it names 2026-09, 2026-10"),
                                            ("Review the accruals for 2026-13.", "which is not a month")])
def test_ar_a_message_that_does_not_name_one_month_stops_first(message, fault):
    assert fault in stopped(step(AR).find_month, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(period="2026-09"), "The message names 2026-10 and the record that was read is 2026-09."),
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the management accountant, lines with no support first"), "and its rows give"),
])
def test_ar_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(ar_read(client, "2026-10"))
    change(case)
    assert fault in stopped(step(AR).checked_read, case, "2026-10")


def test_ar_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AR)
    case, args, saved, _ = ar_run(client, "Review the accruals for October 2026.")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the review of ACW-2026-10 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message, field", [("Review the accruals for September 2026.", "Sep 2026"),
                                            ("Review the accruals for July 2026.", "2026-07")])
def test_ar_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message, field):
    s = step(AR)
    files = code_files_of(AR)
    asked = s.find_month(message)
    assert run(pasted(files["1"], message, {}, as_json)) == asked
    assert run(pasted(files["1"], "", {"trigger.month": field}, as_json)) == asked
    case = ar_read(client, asked)
    args = json.loads(run(pasted(files["2"], message, {"get_accrual_review": case, "find_the_month": asked}, as_json)))
    assert args == s.save_body(s.checked_read(case, asked))
    saved = ar_save(client, args)
    reply = run(pasted(files["3"], message, {"get_accrual_review": case, "save_accrual_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
