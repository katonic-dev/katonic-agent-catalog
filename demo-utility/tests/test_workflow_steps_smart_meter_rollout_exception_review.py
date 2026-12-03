"""The workflow of Smart Meter Rollout Exception Review: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the meter data system's
read of a rollout batch gives every failed installation with its rule, standing and what a revisit needs, and code
writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

SM = "smart-meter-rollout-exception-review"
if SM not in FORMS:
    pytest.skip("the workflow folder of Smart Meter Rollout Exception Review is not next to this copy of the utility", allow_module_level=True)

BATCHES = ("SMB-7101", "SMB-7102", "SMB-7103", "SMB-7104")
MESSAGE = "Review the smart meter rollout exceptions of batch %s."


def sm_run(client, batch_id: str, case=None):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(SM)
    asked = s.find_batch_id(MESSAGE % batch_id)
    case = s.checked_read(case or read(client, "/meter/rollout-batches/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/meter/rollout-batches/%s/exception-reviews" % asked, args, "batch_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("batch_id", BATCHES)
def test_sm_a_run_passes_the_checks_of_its_test(client, batch_id):
    test = the_test(SM, MESSAGE % batch_id)
    before = read(client, "/meter/rollout-batches/%s" % batch_id)
    case, args, saved, reply = sm_run(client, batch_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/meter/rollout-batches/%s/exception-reviews" % batch_id) == []
    after = read(client, "/meter/rollout-batches/%s" % batch_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("batch_id, rows", [
    ("SMB-7101", [("SMB-7101", "-", "no revisit")]),
    ("SMB-7102", [("SMJ-71021", "SM-1", "revisit"), ("SMJ-71022", "SM-1", "revisit"), ("SMJ-71023", "SM-3", "revisit")]),
    ("SMB-7103", [("SMJ-71031", "SM-2", "revisit"), ("SMJ-71032", "SM-4", "no revisit")]),
    ("SMB-7104", [("SMJ-71041", "SM-1", "revisit"), ("SMJ-71042", "SM-5", "cannot be told")])])
def test_sm_the_save_holds_one_row_for_each_failed_installation_by_cause(client, batch_id, rows):
    case, args, saved, reply = sm_run(client, batch_id)
    assert [(r["job_id"], r["rule"], r["mark"]) for r in saved["draft"]["rows"]] == rows
    assert saved["draft"]["drafted_by"] == "Smart Meter Rollout Exception Review (workflow form)"
    assert saved["draft"]["summary"] == args["summary"] and len(args["summary"].splitlines()) == 5


@pytest.mark.parametrize("message", ["SMB-7104", "Look at the failures in SMB-7104.", "batch_id: SMB-7104", "batch_id SMB-7104",
                                     '{"batch_id": "SMB-7104"}', "Review the smart meter rollout exceptions of batch SMB-7104. SMB-7104"])
def test_sm_the_first_step_reads_the_id_in_every_shape(message):
    assert step(SM).find_batch_id(message) == "SMB-7104"


@pytest.mark.parametrize("message, fault", [("Review this week's rollout.", "It names none."),
                                            ("Compare SMB-7102 with SMB-7103.", "It names SMB-7102, SMB-7103.")])
def test_sm_a_message_without_one_batch_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(SM).find_batch_id(message)
    assert fault in str(stop.value) and "Nothing was reviewed or saved." in str(stop.value)


def test_sm_a_batch_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/meter/rollout-batches/SMB-7199", headers=H)
    assert answer.status_code == 404 and "No rollout batch with id SMB-7199" in answer.text and "nothing was saved" in answer.text


def test_sm_another_batch_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(SM).checked_read(read(client, "/meter/rollout-batches/SMB-7101"), "SMB-7102")
    assert "The message names SMB-7102 and the batch that was read is SMB-7101." in str(stop.value)


def test_sm_a_read_that_lacks_an_installation_stops(client):
    case = read(client, "/meter/rollout-batches/SMB-7102")
    case["added_by_the_utility"]["installation_measures"].pop()
    with pytest.raises(SystemExit) as stop:
        step(SM).checked_read(case, "SMB-7102")
    assert "one measure for each failed installation" in str(stop.value)


def test_sm_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(SM)
    case, args, saved, _ = sm_run(client, "SMB-7103")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][1]["mark"] = "revisit"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the review of SMB-7103 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("batch_id", ["SMB-7101", "SMB-7104"])
def test_sm_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, batch_id):
    s = step(SM)
    message = MESSAGE % batch_id
    files = code_files_of(SM)
    found = run(pasted(files["1"], "", {"trigger.batch_id": batch_id}, as_json))
    assert found == batch_id
    assert run(pasted(files["1"], message, {}, as_json)) == batch_id
    case = read(client, "/meter/rollout-batches/%s" % batch_id)
    args = json.loads(run(pasted(files["2"], message, {"get_rollout_batch": case, "find_the_batch": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, batch_id))
    saved = save(client, "/meter/rollout-batches/%s/exception-reviews" % batch_id, args, "batch_id")
    reply = run(pasted(files["3"], message, {"get_rollout_batch": case, "save_rollout_exception_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
