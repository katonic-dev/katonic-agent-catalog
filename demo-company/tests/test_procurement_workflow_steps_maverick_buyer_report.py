"""The workflow of Maverick Buyer Report: its code steps, held to this company at company date 2026-11-30.

The helpers are in procurement_workflow_steps.py. The workflow has no model step: the procurement system's read gives
every row with its standing and sentence, and code writes the report.
"""
import copy
import json

import pytest

from procurement_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused,
                                        run, save, shapes, skip_unless, step, stopped, the_test)

MV = "maverick-buyer-report"
skip_unless(MV)

GET = "/procurement/maverick-report"
SAVE = "/procurement/maverick-report"
LIST = "/procurement/maverick-reports"
RIGHT = ("June 2026", "July 2026", "August 2026", "October 2026")
MESSAGE = "Report repeat buying outside the agreed routes for %s."


def mv_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(MV)
    asked = s.find_month(message)
    case = s.checked_read(read(client, GET, {"month": asked}), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVE, args, ())
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("month", RIGHT)
def test_mv_a_run_passes_the_checks_of_its_test(client, month):
    message = MESSAGE % month
    test = the_test(MV, message)
    case, args, saved, reply = mv_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], LIST, holds[0]["with"]) == []
    assert all(r["group"] and not r["group"].startswith("-") for r in args["rows"])
    assert "_" not in reply, "a field name in the reply"


def test_mv_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(MV)}
    assert sent == {MESSAGE % m for m in RIGHT + ("November 2026", "May 2026")}


def test_mv_a_month_not_ended_ends_at_the_read_and_a_month_with_no_line_stops_at_the_check(client):
    status, said = refused(client, GET, {"month": "November 2026"})
    assert status == 409 and failures(said, the_test(MV, MESSAGE % "November 2026")["checks"]) == []
    empty = read(client, GET, {"month": "May 2026"})
    said = stopped(step(MV).checked_read, empty, "May 2026")
    assert said == "No spend line outside a purchase order is held for May 2026. Nothing was reported or saved."
    assert failures(said, the_test(MV, MESSAGE % "May 2026")["checks"]) == []
    assert read(client, LIST)["items"] == []


@pytest.mark.parametrize("message", shapes("month", "July 2026", MESSAGE % "July 2026") + ["2026-07", '{"month": "2026-07"}'])
def test_mv_the_first_step_reads_every_shape_of_the_input(message):
    assert step(MV).find_month(message) == "July 2026"


@pytest.mark.parametrize("message, fault", [("Report the repeat buying.", "It names none."),
                                            ("Compare July 2026 with August 2026.", "It names August 2026, July 2026.")])
def test_mv_a_message_without_one_month_stops_first(message, fault):
    assert fault in stopped(step(MV).find_month, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(month="August 2026"), "The message names July 2026 and the month that was read is August 2026."),
    (lambda c: c["added_by_the_company"].pop("month_sentence"), "lacks month_sentence"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the procurement lead, repeat buying off contract to follow up"), "and its rows give"),
    (lambda c: c["added_by_the_company"]["rule_measures"].pop(), "not one for each group in order"),
    (lambda c: c["added_by_the_company"]["rule_measures"].reverse(), "not one for each group in order"),
    (lambda c: c["added_by_the_company"]["rule_measures"][-1].update(standing="within"), "marks the company's month within"),
])
def test_mv_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, GET, {"month": "July 2026"}))
    change(case)
    said = stopped(step(MV).checked_read, case, "July 2026")
    assert fault in said and said.endswith(step(MV).NOTHING)
    assert read(client, LIST)["items"] == []


def test_mv_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(MV)
    case, args, saved, _ = mv_run(client, MESSAGE % "June 2026")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the report that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the maverick buyer report of June 2026 was saved" in stopped(s.render_reply, case, {"applied": False})


def test_mv_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. A read that calls June's repeat group once or twice, with the month
    and the proposal changed to match, hangs together, so it passes. SCENARIOS.md says the group is repeat buying."""
    s = step(MV)
    wrong = copy.deepcopy(read(client, GET, {"month": "June 2026"}))
    rows = wrong["added_by_the_company"]["rule_measures"]
    rows[0]["standing"], rows[-1]["standing"] = "once or twice", "within"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the procurement lead, no repeat buying outside the agreed routes"
    assert s.save_body(s.checked_read(wrong, "June 2026"))["proposal"] == "for the procurement lead, no repeat buying outside the agreed routes"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("month", ["June 2026", "October 2026"])
def test_mv_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, month):
    s = step(MV)
    message = MESSAGE % month
    files = code_files_of(MV)
    assert run(pasted(files["1"], "", {"trigger.month": month}, as_json)) == month
    found = run(pasted(files["1"], message, {"trigger.month": month}, as_json))
    assert found == month
    case = read(client, GET, {"month": month})
    args = json.loads(run(pasted(files["2"], message, {"get_maverick_report": case, "find_the_month": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, month))
    saved = save(client, SAVE, args, ())
    reply = run(pasted(files["3"], message, {"get_maverick_report": case, "save_maverick_report": saved}, as_json))
    assert reply == s.render_reply(case, saved)
