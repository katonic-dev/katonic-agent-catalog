"""The workflow of Leak and Loss Review: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the network system's
read of a month's water balance gives every district measured with its rule and standing, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

LL = "leak-and-loss-review"
if LL not in FORMS:
    pytest.skip("the workflow folder of Leak and Loss Review is not next to this copy of the utility", allow_module_level=True)

MONTHS = {"Jul 2026": "2026-07", "Aug 2026": "2026-08", "Sep 2026": "2026-09", "Oct 2026": "2026-10"}
MESSAGE = "Review the leakage and losses for %s."
DISTRICTS = ["DMA-2101", "DMA-2102", "DMA-2103", "DMA-2104", "DMA-2105"]


def ll_run(client, label: str, case=None):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(LL)
    asked = s.find_period(MESSAGE % label)
    case = s.checked_read(case or read(client, "/network/water-balances/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/network/water-balances/%s/loss-reviews" % asked, args, "period")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("label", list(MONTHS))
def test_ll_a_run_passes_the_checks_of_its_test(client, label):
    test = the_test(LL, MESSAGE % label)
    before = read(client, "/network/water-balances/%s" % MONTHS[label])
    case, args, saved, reply = ll_run(client, label)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/network/water-balances/%s/loss-reviews" % MONTHS[label]) == []
    after = read(client, "/network/water-balances/%s" % MONTHS[label])
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("label, marks", [
    ("Jul 2026", ["within allowance"] * 3 + ["cannot be told", "within allowance"]),
    ("Aug 2026", ["within allowance"] * 5),
    ("Sep 2026", ["within allowance", "unexplained loss"] + ["within allowance"] * 3),
    ("Oct 2026", ["meter to check"] + ["within allowance"] * 4)])
def test_ll_the_save_holds_one_row_for_each_district_in_order(client, label, marks):
    case, args, saved, reply = ll_run(client, label)
    rows = saved["draft"]["rows"]
    assert [r["district_id"] for r in rows] == DISTRICTS and [r["mark"] for r in rows] == marks
    assert saved["draft"]["drafted_by"] == "Leak and Loss Review (workflow form)"
    assert saved["draft"]["summary"] == args["summary"] and len(args["summary"].splitlines()) == 5


def test_ll_no_loss_is_given_where_the_system_works_out_none(client):
    *_, args, saved, reply = ll_run(client, "Jul 2026")
    assert "Unexplained loss" not in args["rows"][3]["what_the_records_show"]
    *_, args, saved, reply = ll_run(client, "Oct 2026")
    assert "Unexplained loss" not in args["rows"][0]["what_the_records_show"] and "2,858 m3 more than the inflow" in reply


@pytest.mark.parametrize("message", ["Oct 2026", "October 2026", "2026-10", "Review the losses of October 2026, please.",
                                     "period: Oct 2026", "period Oct 2026", '{"period": "Oct 2026"}', '{"period": "2026-10"}',
                                     "Review the leakage and losses for Oct 2026. 2026-10"])
def test_ll_the_first_step_reads_the_month_in_every_shape(message):
    assert step(LL).find_period(message) == "2026-10"


@pytest.mark.parametrize("message, fault", [("Review the leakage and losses.", "It names none."),
                                            ("Compare Sep 2026 with Oct 2026.", "It names 2026-09, 2026-10.")])
def test_ll_a_message_without_one_month_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(LL).find_period(message)
    assert fault in str(stop.value) and "Nothing was reviewed or saved." in str(stop.value)


def test_ll_a_month_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/network/water-balances/2026-03", headers=H)
    assert answer.status_code == 404 and "No water balance for Mar 2026" in answer.text and "nothing was saved" in answer.text


def test_ll_another_month_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(LL).checked_read(read(client, "/network/water-balances/2026-09"), "2026-10")
    assert "The message names 2026-10 and the balance that was read is of 2026-09." in str(stop.value)


def test_ll_a_read_that_lacks_a_district_stops(client):
    case = read(client, "/network/water-balances/2026-09")
    case["added_by_the_utility"]["district_measures"].pop(1)
    with pytest.raises(SystemExit) as stop:
        step(LL).checked_read(case, "2026-09")
    assert "one measure for each district" in str(stop.value)


def test_ll_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(LL)
    case, args, saved, _ = ll_run(client, "Sep 2026")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][1]["mark"] = "within allowance"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the loss review of Sep 2026 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("label", ["Sep 2026", "Jul 2026"])
def test_ll_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, label):
    s = step(LL)
    message = MESSAGE % label
    files = code_files_of(LL)
    found = run(pasted(files["1"], "", {"trigger.period": label}, as_json))
    assert found == MONTHS[label]
    assert run(pasted(files["1"], message, {}, as_json)) == MONTHS[label]
    case = read(client, "/network/water-balances/%s" % found)
    args = json.loads(run(pasted(files["2"], message, {"get_water_balance": case, "find_the_period": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, "/network/water-balances/%s/loss-reviews" % found, args, "period")
    reply = run(pasted(files["3"], message, {"get_water_balance": case, "save_loss_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
