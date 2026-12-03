"""The workflow of Service Level Breach Review: its code steps, held to this company at company date 2026-11-30.

The helpers are in service_workflow_steps.py. The workflow has no model step: the system's read gives every row with its
standing and sentence, and code writes the draft.
"""
import copy
import json

import pytest

from service_workflow_steps import (check_every_code_step_holds_the_step_file, check_the_workflow_readme, code_files_of,
                                    failures, one_message_tests, pasted, read, record_holds, refused, run, save, shapes,
                                    skip_unless, step, stopped, the_test)

SB = "service-level-breach-review"
skip_unless(SB)

P = "/support/service-levels/breach-review"
RIGHT = {"23 Nov 2026": "2026-11-23", "24 Nov 2026": "2026-11-24", "25 Nov 2026": "2026-11-25",
         "26 Nov 2026": "2026-11-26", "27 Nov 2026": "2026-11-27"}
MESSAGE = "Review the service levels at the close of %s."


def sb_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(SB)
    day = s.find_day(message)
    case = s.checked_read(read(client, P, {"day": day}), day)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, P + "/drafts", args, ())
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("written", list(RIGHT))
def test_sb_a_run_passes_the_checks_of_its_test(client, written):
    message = MESSAGE % written
    test = the_test(SB, message)
    before = read(client, P, {"day": RIGHT[written]})
    case, args, saved, reply = sb_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], P + "/drafts", holds[0]["with"]) == []
    after = read(client, P, {"day": RIGHT[written]})
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert all(r["ticket"] and not r["what_the_records_show"].startswith("-") for r in args["rows"])


def test_sb_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(SB)}
    assert sent == {MESSAGE % d for d in list(RIGHT) + ["20 Nov 2026"]}


def test_sb_a_day_the_system_holds_no_queue_for_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    status, said = refused(client, P, {"day": step(SB).find_day(MESSAGE % "20 Nov 2026")})
    assert status == 404 and "20 Nov 2026" in said
    assert failures(said, the_test(SB, MESSAGE % "20 Nov 2026")["checks"]) == []


@pytest.mark.parametrize("message", shapes("day", "25 Nov 2026", MESSAGE % "25 Nov 2026")
                         + shapes("day", "2026-11-25", MESSAGE % "2026-11-25") + ["day: 25 November 2026"])
def test_sb_the_first_step_reads_every_shape_of_the_input(message):
    assert step(SB).find_day(message) == "2026-11-25"


@pytest.mark.parametrize("message, fault", [("Review the queue.", "It names none."),
                                            ("Compare 24 Nov 2026 with 2026-11-25.", "It names 2026-11-24, 2026-11-25.")])
def test_sb_a_message_without_one_day_stops_first(message, fault):
    assert fault in stopped(step(SB).find_day, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="2026-11-24"), "The message names 2026-11-25 and the record that was read is 2026-11-24."),
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="late"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="something else"), "and its rows give"),
])
def test_sb_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, P, {"day": "2026-11-25"}))
    change(case)
    assert fault in stopped(step(SB).checked_read, case, "2026-11-25")


def test_sb_a_well_formed_wrong_read_is_not_caught():
    """The limit of a form with no model step and no second opinion: a read whose marks are wrong and agree with each
    other and with its proposal hangs together, and code passes it."""
    s = step(SB)
    case = {"id": "2026-11-25", "read": "25 Nov 2026", "added_by_the_company": {
        "head_sentence": "A queue.", "proposal_the_rules_give": "for the team leader, every ticket within its targets",
        "rule_measures": [{"item": "QTK-4721", "rule": "SLB-3", "standing": "within", "sentence": "Within."}]}}
    assert s.save_body(s.checked_read(case, "2026-11-25"))["proposal"] == "for the team leader, every ticket within its targets"


def test_sb_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(SB)
    case, args, saved, _ = sb_run(client, MESSAGE % "25 Nov 2026")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the" in stopped(s.render_reply, case, changed)
    assert "was saved. No reply was written." in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


def test_sb_the_code_files_hold_the_step_file_and_the_readme_names_them():
    check_every_code_step_holds_the_step_file(SB)
    check_the_workflow_readme(SB)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("written", ["24 Nov 2026", "27 Nov 2026"])
def test_sb_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, written):
    s = step(SB)
    message = MESSAGE % written
    day = RIGHT[written]
    files = code_files_of(SB)
    assert run(pasted(files["1"], "", {"trigger.day": written}, as_json)) == day
    found = run(pasted(files["1"], message, {"trigger.day": written}, as_json))
    assert found == day
    case = read(client, P, {"day": day})
    args = json.loads(run(pasted(files["2"], message, {"get_service_level_breach_review": case, "find_the_day": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, day))
    saved = save(client, P + "/drafts", args, ())
    reply = run(pasted(files["3"], message, {"get_service_level_breach_review": case,
                                              "save_service_level_breach_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
