"""The workflow of Repeat Contact Analysis: its code steps, held to this company at company date 2026-11-30.

The helpers are in service_workflow_steps.py. The workflow has no model step: the system's read gives every row with its
standing and sentence, and code writes the draft.
"""
import copy
import json

import pytest

from service_workflow_steps import (check_every_code_step_holds_the_step_file, check_the_workflow_readme, code_files_of,
                                    failures, one_message_tests, pasted, read, record_holds, refused, run, save, shapes,
                                    skip_unless, step, stopped, the_test)

RC = "repeat-contact-analysis"
skip_unless(RC)

P = "/support/contacts/repeat-analysis"
RIGHT = {"July 2026": "2026-07", "August 2026": "2026-08", "September 2026": "2026-09", "October 2026": "2026-10"}
MESSAGE = "Analyse the repeat contacts of %s."


def rc_run(client, message: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(RC)
    month = s.find_month(message)
    case = s.checked_read(read(client, P, {"month": month}), month)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, P + "/drafts", args, ())
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("written", list(RIGHT))
def test_rc_a_run_passes_the_checks_of_its_test(client, written):
    message = MESSAGE % written
    test = the_test(RC, message)
    before = read(client, P, {"month": RIGHT[written]})
    case, args, saved, reply = rc_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], P + "/drafts", holds[0]["with"]) == []
    after = read(client, P, {"month": RIGHT[written]})
    assert after["added_by_the_company"] == before["added_by_the_company"]
    assert all(r["item"] and not r["what_the_records_show"].startswith("-") for r in args["rows"])


def test_rc_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(RC)}
    assert sent == {MESSAGE % m for m in list(RIGHT) + ["June 2026"]}


def test_rc_a_month_the_system_holds_no_log_for_ends_at_the_read(client):
    """The Tool step's read fails with the system's own words, and the run ends before any save."""
    status, said = refused(client, P, {"month": step(RC).find_month(MESSAGE % "June 2026")})
    assert status == 404 and "June 2026" in said
    assert failures(said, the_test(RC, MESSAGE % "June 2026")["checks"]) == []


def test_rc_a_month_not_ended_ends_at_the_read(client):
    status, said = refused(client, P, {"month": step(RC).find_month(MESSAGE % "November 2026")})
    assert status == 409 and "November 2026 has not ended" in said


@pytest.mark.parametrize("message", shapes("month", "October 2026", MESSAGE % "October 2026")
                         + shapes("month", "2026-10", MESSAGE % "2026-10") + ["month: Oct 2026"])
def test_rc_the_first_step_reads_every_shape_of_the_input(message):
    assert step(RC).find_month(message) == "2026-10"


@pytest.mark.parametrize("message, fault", [("Analyse last month.", "It names none."),
                                            ("Compare 2026-09 with October 2026.", "It names 2026-09, 2026-10.")])
def test_rc_a_message_without_one_month_stops_first(message, fault):
    assert fault in stopped(step(RC).find_month, message)


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="2026-08"), "The message names 2026-09 and the record that was read is 2026-08."),
    (lambda c: c["added_by_the_company"].pop("head_sentence"), "lacks head_sentence"),
    (lambda c: c["added_by_the_company"]["rule_measures"][1].update(standing="came back"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"].update(proposal_the_rules_give="for the service quality lead, the repeat contacts to review"), "and its rows give"),
])
def test_rc_a_read_that_does_not_hang_together_stops_before_the_save(client, change, fault):
    case = copy.deepcopy(read(client, P, {"month": "2026-09"}))
    change(case)
    assert fault in stopped(step(RC).checked_read, case, "2026-09")


def test_rc_a_well_formed_wrong_read_is_not_caught():
    """The limit of a form with no second opinion: a read whose marks are wrong and agree with each other and with its
    proposal hangs together, and code passes it."""
    s = step(RC)
    case = {"id": "2026-09", "read": "September 2026", "added_by_the_company": {
        "head_sentence": "Contacts.", "proposal_the_rules_give": "for the service quality lead, no repeat contact in the month",
        "rule_measures": [{"item": "Repeat rate", "rule": "RPC-4", "standing": "within target", "sentence": "0.0%."}]}}
    assert s.save_body(s.checked_read(case, "2026-09"))["proposal"] == "for the service quality lead, no repeat contact in the month"


def test_rc_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(RC)
    case, args, saved, _ = rc_run(client, MESSAGE % "September 2026")
    changed = copy.deepcopy(saved)
    changed["draft"]["proposal"] = "for the service quality lead, no repeat contact in the month"
    assert "does not hold the" in stopped(s.render_reply, case, changed)
    assert "was saved. No reply was written." in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


def test_rc_the_code_files_hold_the_step_file_and_the_readme_names_them():
    check_every_code_step_holds_the_step_file(RC)
    check_the_workflow_readme(RC)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("written", ["August 2026", "October 2026"])
def test_rc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, written):
    s = step(RC)
    message = MESSAGE % written
    month = RIGHT[written]
    files = code_files_of(RC)
    assert run(pasted(files["1"], "", {"trigger.month": written}, as_json)) == month
    found = run(pasted(files["1"], message, {"trigger.month": written}, as_json))
    assert found == month
    case = read(client, P, {"month": month})
    args = json.loads(run(pasted(files["2"], message, {"get_repeat_contact_analysis": case, "find_the_month": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, month))
    saved = save(client, P + "/drafts", args, ())
    reply = run(pasted(files["3"], message, {"get_repeat_contact_analysis": case,
                                              "save_repeat_contact_analysis": saved}, as_json))
    assert reply == s.render_reply(case, saved)
