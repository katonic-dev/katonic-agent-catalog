"""The workflow of Cash Forecast Preparation: its code steps, held to this company at company date 2026-11-30.

The helpers are in finance_workflow_steps.py. The workflow has no model step: the ledger's read gives every row with its
standing and sentence, and code writes the forecast.
"""
import copy
import json

import pytest

from conftest import H
from finance_workflow_steps import (code_files_of, failures, one_message_tests, pasted, record_holds, run, shapes,
                                    skip_unless, step, stopped, the_test)

CF = "cash-forecast-preparation"
skip_unless(CF)
M = "Prepare the cash forecast for the week starting %s."
RIGHT = [M % "30 Nov 2026", M % "", M % "23 Nov 2026", M % "16 Nov 2026", M % "9 Nov 2026"]
REFUSED = [(M % "7 Dec 2026", 404, "No cash forecast input is held for the week starting 7 Dec 2026.")]
READ, DRAFTS = "/ledger/cash-forecasts/forecast", "/ledger/cash-forecasts/drafts"


def get(client, asked):
    return client.get(READ, headers=H, params={"week_starting": asked} if asked else {})


def cf_read(client, asked):
    answer = get(client, asked)
    assert answer.status_code == 200, answer.text
    assert len(answer.text) < 30000, len(answer.text)
    return answer.json()


def cf_save(client, args):
    answer = client.post(DRAFTS, headers=H, params={"week_starting": args["week_starting"]},
                         json={k: v for k, v in args.items() if k != "week_starting"})
    assert answer.status_code == 200, answer.text
    return answer.json()


def cf_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(CF)
    asked = s.find_week(message)
    case = s.checked_read(cf_read(client, asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = cf_save(client, args)
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("message", RIGHT)
def test_cf_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(CF, message)
    before = cf_read(client, step(CF).find_week(message))
    case, args, saved, reply = cf_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], DRAFTS, dict(holds[0]["with"])) == []
    after = cf_read(client, step(CF).find_week(message))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}
    assert [r["week_or_item"] for r in args["rows"][:13]] == ["Week %d" % n + r["week_or_item"][len("Week %d" % n):] for n, r in enumerate(args["rows"][:13], start=1)]


def test_cf_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(CF)}
    assert sent == set(RIGHT) | {m for m, *_ in REFUSED}


@pytest.mark.parametrize("message, status, words", REFUSED)
def test_cf_a_week_the_ledger_does_not_hold_ends_the_run_with_its_own_words(client, message, status, words):
    answer = get(client, step(CF).find_week(message))
    assert answer.status_code == status and words in answer.json()["detail"]
    assert failures(answer.json()["detail"], the_test(CF, message)["checks"]) == []


@pytest.mark.parametrize("message", shapes("week_starting", "30 Nov 2026", M % "30 Nov 2026"))
def test_cf_the_first_step_reads_every_shape_of_the_input(message):
    assert step(CF).find_week(message) == "2026-11-30"


@pytest.mark.parametrize("message", ["2026-11-30", "30 November 2026", "week_starting: 30 Nov. 2026"])
def test_cf_the_first_step_reads_each_way_a_date_is_written(message):
    assert step(CF).find_week(message) == "2026-11-30"


def test_cf_a_message_with_no_date_asks_for_the_company_week(client):
    assert step(CF).find_week(M % "") == ""
    assert cf_read(client, "")["week_starting"] == "2026-11-30"


@pytest.mark.parametrize("message, fault", [("Compare 23 Nov 2026 with 30 Nov 2026.", "it names 2026-11-23, 2026-11-30"),
                                            ("Prepare the forecast for 31 Nov 2026.", "which is not a date")])
def test_cf_a_message_that_does_not_name_one_date_stops_first(message, fault):
    assert fault in stopped(step(CF).find_week, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(week_starting="2026-11-23"), "The message names 2026-11-30 and the record that was read is 2026-11-23."),
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the treasury analyst, weeks below the minimum first"), "and its rows give"),
])
def test_cf_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(cf_read(client, "2026-11-30"))
    change(case)
    assert fault in stopped(step(CF).checked_read, case, "2026-11-30")


def test_cf_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(CF)
    case, args, saved, _ = cf_run(client, M % "30 Nov 2026")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the forecast that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the forecast of CFW-2026-11-30 was saved" in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("message, field", [(M % "23 Nov 2026", "2026-11-23"), (M % "16 Nov 2026", "16 November 2026")])
def test_cf_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, message, field):
    s = step(CF)
    files = code_files_of(CF)
    asked = s.find_week(message)
    assert run(pasted(files["1"], message, {}, as_json)) == asked
    assert run(pasted(files["1"], "", {"trigger.week_starting": field}, as_json)) == asked
    case = cf_read(client, asked)
    args = json.loads(run(pasted(files["2"], message, {"get_cash_forecast": case, "find_the_week": asked}, as_json)))
    assert args == s.save_body(s.checked_read(case, asked))
    saved = cf_save(client, args)
    reply = run(pasted(files["3"], message, {"get_cash_forecast": case, "save_cash_forecast": saved}, as_json))
    assert reply == s.render_reply(case, saved)
