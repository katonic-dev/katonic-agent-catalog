"""The workflow of Free Zone Stock Reconciliation: its code steps, held to this operator at operator date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the customs system's
read gives every measure, standing and sentence, and code writes the reconciliation. The month is named by its name and
year, so the first step reads a month in every shape the platform sends it.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

FZ = "free-zone-stock-reconciliation"
if FZ not in FORMS:
    pytest.skip("the workflow folder of Free Zone Stock Reconciliation is not next to this copy of the operator", allow_module_level=True)

MONTHS = ("November 2026", "October 2026", "September 2026")
MESSAGE = "Reconcile free zone stock for %s."
READ = "/customs/free-zone/reconciliations/%s"
SAVES = "/customs/free-zone/reconciliations/%s/saved"


def fz_run(client, message: str):
    """One run of the workflow on this operator: steps 2 to 6 of workflow/README.md."""
    s = step(FZ)
    asked = s.find_month(message)
    case = s.checked_read(read(client, READ % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, READ % asked, args, "month")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


@pytest.mark.parametrize("month", MONTHS)
def test_fz_a_run_passes_the_checks_of_its_test(client, month):
    test = the_test(FZ, MESSAGE % month)
    case, args, saved, reply = fz_run(client, MESSAGE % month)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], SAVES % args["month"]) == []
    after = read(client, READ % args["month"])
    assert after["added_by_the_operator"]["rule_measures"] == case["added_by_the_operator"]["rule_measures"]


def test_fz_every_row_is_a_stock_line_of_the_system_with_its_rule_and_difference(client):
    case, args, saved, reply = fz_run(client, MESSAGE % "November 2026")
    assert [tuple(r.values()) for r in args["rows"]] == [
        (m["item"], "%s (%s)" % (m["sentence"], m["rule"]), m["facts"]["difference"], m["standing"])
        for m in case["added_by_the_operator"]["rule_measures"]]
    assert saved["draft"]["drafted_by"] == "Free Zone Stock Reconciliation (workflow form)"
    assert "To settle first: L03 laptop computers, not proved; L05 olive oil in bottles, difference." in reply


def test_fz_a_clean_month_says_every_line_reconciles(client):
    *_, args, saved, reply = fz_run(client, MESSAGE % "October 2026")
    assert "Every line reconciles." in reply and args["proposal"] == "for the free zone compliance officer, the stock reconciles"


def test_fz_a_movement_the_rules_do_not_list_is_rules_silent(client):
    *_, args, saved, reply = fz_run(client, MESSAGE % "September 2026")
    assert [(r["stock_line"], r["difference"]) for r in args["rows"] if r["mark"] == "rules silent"] == [
        ("L02 knitted cotton shirts", "cannot be told")]


def test_fz_a_month_whose_count_is_not_taken_stops_before_the_save(client):
    """Test 5 of tests.yaml: the system's sentence and "Nothing was reconciled or saved.", and nothing is saved."""
    said = stopped(step(FZ).checked_read, read(client, READ % "2026-12"), "2026-12")
    test = the_test(FZ, MESSAGE % "December 2026")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == [], said
    assert read(client, SAVES % "2026-12")["items"] == []


def test_fz_a_month_the_calendar_does_not_hold_ends_at_the_read(client):
    """Test 6 of tests.yaml: the Tool step's read fails with the system's own words. Where a builder hands the answer on,
    the next Code step gives those words and that nothing was reconciled or saved."""
    answer = client.get(READ % "2026-08", headers=H)
    assert answer.status_code == 404
    said = stopped(step(FZ).checked_read, answer.json(), "2026-08")
    test = the_test(FZ, MESSAGE % "August 2026")
    assert failures(said, [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == [], said


@pytest.mark.parametrize("message, month", [
    ("November 2026", "2026-11"), (MESSAGE % "October 2026", "2026-10"), ("month: September 2026", "2026-09"),
    ("month September 2026", "2026-09"), (json.dumps({"month": "November 2026"}), "2026-11"),
    (json.dumps({"month": "November 2026"}) + " November 2026", "2026-11"), (MESSAGE % "November 2026" + " November 2026", "2026-11"),
    ("Nov 2026", "2026-11"), ("2026-11", "2026-11"), ("november 2026", "2026-11"), ("Reconcile 2026-11, November 2026.", "2026-11")],
    ids=["bare", "sentence", "field colon", "field space", "form JSON", "form JSON and field", "message and field",
         "short name", "ISO month", "lower case", "one month two ways"])
def test_fz_the_first_step_reads_the_month_in_every_shape(message, month):
    assert step(FZ).find_month(message) == month


@pytest.mark.parametrize("message, fault", [
    ("Reconcile free zone stock for .", "must name the month"), ("", "must name the month"),
    (json.dumps({"month": ""}), "must name the month"),
    ("Compare October 2026 with November 2026.", "must name one month"),
    ("Reconcile free zone stock for 2026-13.", "not one of the twelve"),
    ("Show free zone movement FZM-6399.", "names the stock movement FZM-6399 and no month"),
    ("Show free zone movement FZM-6305.", "a question on one movement is not its job")])
def test_fz_a_message_without_one_month_stops_first(message, fault):
    assert fault in stopped(step(FZ).find_month, message)


def test_fz_another_month_than_the_one_asked_for_stops(client):
    said = stopped(step(FZ).checked_read, read(client, READ % "2026-11"), "2026-10")
    assert "The message names 2026-10 and the month that was read is 2026-11." in said


def test_fz_a_read_that_disagrees_with_itself_stops(client):
    case = read(client, READ % "2026-10")
    case["added_by_the_operator"]["proposal_the_rules_give"] = "for the free zone compliance officer, differences to explain"
    assert "and its marks give" in stopped(step(FZ).checked_read, case, "2026-10")
    case = read(client, READ % "2026-10")
    case["added_by_the_operator"]["rule_measures"][0]["standing"] = "probably fine"
    assert "a measure the reconciliation cannot be written from" in stopped(step(FZ).checked_read, case, "2026-10")


def test_fz_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(FZ)
    case, args, saved, _ = fz_run(client, MESSAGE % "November 2026")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the free zone compliance officer, the stock reconciles"
    assert "does not hold the reconciliation that was built" in stopped(s.render_reply, case, changed)
    assert "was saved: refused." in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})
    assert s.render_reply(case, {"text": json.dumps(saved)}).startswith("Summary"), "an envelope round the answer"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("month", ["November 2026", "September 2026"])
def test_fz_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, month):
    s = step(FZ)
    message = MESSAGE % month
    files = code_files_of(FZ)
    found = run(pasted(files["1"], "", {"trigger.month": month}, as_json))
    assert found == s.find_month(month)
    assert run(pasted(files["1"], message, {}, as_json)) == found
    assert run(pasted(files["1"], json.dumps({"month": month}), {"trigger.month": month}, as_json)) == found
    case = read(client, READ % found)
    args = json.loads(run(pasted(files["2"], message, {"get_stock_reconciliation": case, "find_the_month": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, READ % found, args, "month")
    reply = run(pasted(files["3"], message, {"get_stock_reconciliation": case, "save_stock_reconciliation": saved}, as_json))
    assert reply == s.render_reply(case, saved)
