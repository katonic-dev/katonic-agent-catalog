"""The workflow of Savings Tracker Check: its code steps, held to this company at company date 2026-11-30.

The helpers are in procurement_workflow_steps.py. The workflow has no model step: the procurement system's read gives
every row with its standing and sentence, and code writes the check.
"""
import copy
import json

import pytest

from procurement_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused,
                                        run, save, shapes, skip_unless, step, stopped, the_test)

SV = "savings-tracker-check"
skip_unless(SV)

GET = "/procurement/savings-check"
SAVE = "/procurement/savings-check"
LIST = "/procurement/savings-checks"
RIGHT = ("July 2026", "August 2026", "September 2026", "October 2026")
MESSAGE = "Check the savings claimed in %s."


def sv_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(SV)
    asked = s.find_month(message)
    case = s.checked_read(read(client, GET, {"month": asked}), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, SAVE, args, ())
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("month", RIGHT)
def test_sv_a_run_passes_the_checks_of_its_test(client, month):
    message = MESSAGE % month
    test = the_test(SV, message)
    case, args, saved, reply = sv_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], LIST, holds[0]["with"]) == []
    assert all(r["claim"] and not r["claim"].startswith("-") for r in args["rows"])
    assert "_" not in reply, "a field name in the reply"


def test_sv_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(SV)}
    assert sent == {MESSAGE % m for m in RIGHT + ("November 2026", "June 2026")}


def test_sv_a_month_not_ended_ends_at_the_read_and_a_month_with_no_claim_stops_at_the_check(client):
    status, said = refused(client, GET, {"month": "November 2026"})
    assert status == 409 and failures(said, the_test(SV, MESSAGE % "November 2026")["checks"]) == []
    empty = read(client, GET, {"month": "June 2026"})
    said = stopped(step(SV).checked_read, empty, "June 2026")
    assert said == "No savings claim is held for June 2026. Nothing was checked or saved."
    assert failures(said, the_test(SV, MESSAGE % "June 2026")["checks"]) == []
    assert read(client, LIST)["items"] == []


@pytest.mark.parametrize("message", shapes("month", "July 2026", MESSAGE % "July 2026") + ["2026-07", '{"month": "2026-07"}'])
def test_sv_the_first_step_reads_every_shape_of_the_input(message):
    assert step(SV).find_month(message) == "July 2026"


@pytest.mark.parametrize("message, fault", [("Check the savings.", "It names none."),
                                            ("Compare July 2026 with August 2026.", "It names August 2026, July 2026.")])
def test_sv_a_message_without_one_month_stops_first(message, fault):
    assert fault in stopped(step(SV).find_month, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(month="August 2026"), "The message names July 2026 and the month that was read is August 2026."),
    (lambda c: c["added_by_the_company"].pop("month_sentence"), "lacks month_sentence"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the procurement lead, savings to correct"), "and its rows give"),
    (lambda c: c["added_by_the_company"]["rule_measures"].pop(1), "not one for each claim"),
    (lambda c: c["added_by_the_company"]["rule_measures"].reverse(), "not one for each claim"),
])
def test_sv_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, GET, {"month": "July 2026"}))
    change(case)
    said = stopped(step(SV).checked_read, case, "July 2026")
    assert fault in said and said.endswith(step(SV).NOTHING)
    assert read(client, LIST)["items"] == []


def test_sv_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(SV)
    case, args, saved, _ = sv_run(client, MESSAGE % "September 2026")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the savings check of September 2026 was saved" in stopped(s.render_reply, case, {"applied": False})


def test_sv_code_cannot_tell_a_wrong_read_from_a_right_one(client):
    """The limit of the form, held here on purpose. A read that calls September's overstated claim supported, with the
    proposal changed to match, hangs together, so it passes. SCENARIOS.md says SAV-8622 is USD 714.29 over."""
    s = step(SV)
    wrong = copy.deepcopy(read(client, GET, {"month": "September 2026"}))
    for m in wrong["added_by_the_company"]["rule_measures"]:
        m["standing"] = "supported"
    wrong["added_by_the_company"]["proposal_the_rules_give"] = "for the procurement lead, every saving has its order"
    assert s.save_body(s.checked_read(wrong, "September 2026"))["proposal"] == "for the procurement lead, every saving has its order"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("month", ["July 2026", "October 2026"])
def test_sv_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, month):
    s = step(SV)
    message = MESSAGE % month
    files = code_files_of(SV)
    assert run(pasted(files["1"], "", {"trigger.month": month}, as_json)) == month
    found = run(pasted(files["1"], message, {"trigger.month": month}, as_json))
    assert found == month
    case = read(client, GET, {"month": month})
    args = json.loads(run(pasted(files["2"], message, {"get_savings_check": case, "find_the_month": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, month))
    saved = save(client, SAVE, args, ())
    reply = run(pasted(files["3"], message, {"get_savings_check": case, "save_savings_check": saved}, as_json))
    assert reply == s.render_reply(case, saved)
