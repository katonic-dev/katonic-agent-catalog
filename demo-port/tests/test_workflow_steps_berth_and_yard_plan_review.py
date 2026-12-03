"""The workflow of Berth and Yard Plan Review: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the terminal system's
read gives every measure, standing and sentence, and code writes the review. The plan is named by its date, so the first
step reads a date in every shape the platform sends it, and a message with no date asks for today's plan.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

BYP = "berth-and-yard-plan-review"
if BYP not in FORMS:
    pytest.skip("the workflow folder of Berth and Yard Plan Review is not next to this copy of the operator", allow_module_level=True)

DAYS = ("30 Nov 2026", "29 Nov 2026", "28 Nov 2026", "27 Nov 2026", "26 Nov 2026")
MESSAGE = "Review the berth and yard plan for %s."
EMPTY = "Review the berth and yard plan for ."
READ = "/terminal/plans/%s"
SAVES = "/terminal/plans/%s/reviews"


def byp_run(client, message: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(BYP)
    asked = s.find_plan_date(message)
    plan = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(plan)))
    saved = save(client, SAVES % args["plan_date"], args, "plan_date")
    return plan, args, saved, s.render_reply(plan, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("message", [MESSAGE % d for d in DAYS] + [EMPTY])
def test_byp_a_run_passes_the_checks_of_its_test(client, message):
    test = the_test(BYP, message)
    plan, args, saved, reply = byp_run(client, message)
    before = {k: v for k, v in plan.items() if k not in ("drafts_on_file", "added_by_the_operator")}
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    if holds:
        assert record_holds(client, holds[0], SAVES % args["plan_date"]) == []
    after = read(client, READ % args["plan_date"])
    assert {k: v for k, v in after.items() if k not in ("drafts_on_file", "added_by_the_operator")} == before


def test_byp_every_row_is_a_measure_of_the_system_word_for_word(client):
    plan, args, saved, reply = byp_run(client, MESSAGE % "30 Nov 2026")
    assert [tuple(r.values()) for r in args["rows"]] == [(m["item"], m["sentence"], m["rule"], m["standing"])
                                                        for m in plan["added_by_the_operator"]["rule_measures"]]
    assert len(args["rows"]) == 13 and saved["draft"]["drafted_by"] == "Berth and Yard Plan Review (workflow form)"
    assert args["rows"][5] == {"item": "BER-36", "what_the_plan_shows": "BER-36 Lay-by Quay: no call in the 48 hours.",
                               "rule": "-", "mark": "clear"}


def test_byp_the_dangerous_goods_pairs_and_the_records_to_settle_are_in_the_summary(client):
    *_, args, saved, reply = byp_run(client, MESSAGE % "30 Nov 2026")
    assert "Dangerous goods: BLK-D1, clear: ILVU 400311 1 (K1) and ILVU 400322 0 (K5), 12.0 m apart" in reply
    assert "To settle first: reefer plugs, disagree; BLK-D2, rules silent." in reply


def test_byp_a_plan_with_berths_and_cranes_clear_says_so(client):
    *_, args, saved, reply = byp_run(client, MESSAGE % "27 Nov 2026")
    assert "Every berth and the crane split are clear." in reply
    assert args["proposal"] == "for the terminal planning manager, yard findings to act on"


def test_byp_today_reads_the_plan_of_the_operators_day_and_saves_on_it(client):
    *_, args, saved, reply = byp_run(client, EMPTY)
    assert args["plan_date"] == "2026-11-30" and saved["plan_id"] == "PLAN-2026-11-30"


def test_byp_a_date_with_no_plan_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words and the run ends before any save. Where a builder hands
    the answer on, the next Code step stops with the same words."""
    s = step(BYP)
    asked = s.find_plan_date(MESSAGE % "1 Dec 2026")
    answer = client.get(READ % asked, headers=H)
    assert asked == "2026-12-01" and answer.status_code == 404
    said = stopped(s.checked_read, answer.json(), asked)
    test = the_test(BYP, MESSAGE % "1 Dec 2026")
    assert "PLAN-2026-12-01" in said and failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


@pytest.mark.parametrize("message, day", [
    ("30 Nov 2026", "2026-11-30"), (MESSAGE % "29 Nov 2026", "2026-11-29"), ("plan_date: 28 Nov 2026", "2026-11-28"),
    ("plan_date 28 Nov 2026", "2026-11-28"), (json.dumps({"plan_date": "27 Nov 2026"}), "2026-11-27"),
    (json.dumps({"plan_date": "27 Nov 2026"}) + " 27 Nov 2026", "2026-11-27"), (MESSAGE % "26 Nov 2026" + " 26 Nov 2026", "2026-11-26"),
    ("2026-11-30", "2026-11-30"), ("PLAN-2026-11-29", "2026-11-29"), ("30 November 2026", "2026-11-30"),
    ("Review the plan for 30 Nov 2026 (2026-11-30).", "2026-11-30"),
    (EMPTY, "today"), ("", "today"), ("plan_date: ", "today"), (json.dumps({"plan_date": ""}), "today"),
    (EMPTY + " ", "today"), ("today", "today"), ("Review today's berth and yard plan.", "today"),
    (MESSAGE % "null", "today")],
    ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field", "ISO",
         "plan id", "month in full", "one date two ways", "empty in the sentence", "empty", "empty field colon",
         "empty form JSON", "empty field after", "the word today", "today in a sentence", "null for an empty field"])
def test_byp_the_first_step_reads_the_date_in_every_shape(message, day):
    assert step(BYP).find_plan_date(message) == day


@pytest.mark.parametrize("message, fault", [
    ("Compare 30 Nov 2026 with 29 Nov 2026.", "must name one plan date"),
    ("Review the berth and yard plan for 31 Feb 2026.", "no day of the calendar"),
    ("Review the berth and yard plan for tomorrow.", "cannot be read"),
    ("Review the berth and yard plan for 30/11/2026.", "cannot be read")])
def test_byp_a_message_without_one_readable_date_stops_first(message, fault):
    assert fault in stopped(step(BYP).find_plan_date, message)


def test_byp_another_plan_than_the_one_asked_for_stops(client):
    said = stopped(step(BYP).checked_read, read(client, READ % "2026-11-30"), "2026-11-29")
    assert "The message names the plan of 2026-11-29 and the plan that was read is PLAN-2026-11-30." in said


def test_byp_a_read_that_disagrees_with_itself_stops(client):
    plan = read(client, READ % "2026-11-26")
    plan["added_by_the_operator"]["proposal_the_rules_give"] = "for the terminal planning manager, yard findings to act on"
    assert "and its marks give" in stopped(step(BYP).checked_read, plan, "2026-11-26")
    plan = read(client, READ % "2026-11-26")
    plan["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the review cannot be written from" in stopped(step(BYP).checked_read, plan, "2026-11-26")


def test_byp_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(BYP)
    plan, args, saved, _ = byp_run(client, MESSAGE % "28 Nov 2026")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "clear" if changed["draft"]["rows"][0]["mark"] != "clear" else "conflict"
    assert "does not hold the review that was built" in stopped(s.render_reply, plan, changed)
    assert "was saved: refused." in stopped(s.render_reply, plan, {"applied": False, "detail": "refused"})
    assert s.render_reply(plan, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("day", ["30 Nov 2026", ""])
def test_byp_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, day):
    s = step(BYP)
    message = MESSAGE % day
    files = code_files_of(BYP)
    found = run(pasted(files["1"], "", {"trigger.plan_date": day}, as_json))
    assert found == s.find_plan_date(day)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    assert run(pasted(files["1"], json.dumps({"plan_date": day}), {"trigger.plan_date": day}, as_json)) == found
    plan = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_berth_and_yard_plan": plan, "find_the_plan": found}, as_json)))
    assert args == s.save_body(s.checked_read(plan, found))
    saved = save(client, SAVES % args["plan_date"], args, "plan_date")
    reply = run(pasted(files["3"], message, {"get_berth_and_yard_plan": plan, "save_berth_and_yard_plan_review": saved}, as_json))
    assert reply == s.render_reply(plan, saved)
