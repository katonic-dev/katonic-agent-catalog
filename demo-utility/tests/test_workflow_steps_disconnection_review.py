"""The workflow of Disconnection Review: its code steps, held to this utility at utility date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the customer system's
read of a disconnection proposal gives every protection rule measured, and code writes the review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

DR = "disconnection-review"
if DR not in FORMS:
    pytest.skip("the workflow folder of Disconnection Review is not next to this copy of the utility", allow_module_level=True)

PROPOSALS = ("DCN-4101", "DCN-4102", "DCN-4103", "DCN-4104", "DCN-4105")
MESSAGE = "Review disconnection proposal %s."


def dr_run(client, proposal_id: str, case=None):
    """One run of the workflow on this utility: steps 2 to 6 of workflow/README.md."""
    s = step(DR)
    asked = s.find_proposal_id(MESSAGE % proposal_id)
    case = s.checked_read(case or read(client, "/customer/disconnection-proposals/%s" % asked), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, "/customer/disconnection-proposals/%s/reviews" % asked, args, "proposal_id")
    return case, args, saved, s.render_reply(case, saved)


@pytest.mark.parametrize("proposal_id", PROPOSALS)
def test_dr_a_run_passes_the_checks_of_its_test(client, proposal_id):
    test = the_test(DR, MESSAGE % proposal_id)
    before = read(client, "/customer/disconnection-proposals/%s" % proposal_id)
    case, args, saved, reply = dr_run(client, proposal_id)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], "/customer/disconnection-proposals/%s/reviews" % proposal_id) == []
    after = read(client, "/customer/disconnection-proposals/%s" % proposal_id)
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in before.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("proposal_id, marks", [
    ("DCN-4101", ["clear"] * 4), ("DCN-4102", ["protected", "clear", "clear", "clear"]),
    ("DCN-4103", ["clear", "clear", "protected", "clear"]), ("DCN-4104", ["clear", "clear", "clear", "notice short"]),
    ("DCN-4105", ["cannot be told", "clear", "clear", "clear"])])
def test_dr_the_save_holds_one_row_for_each_rule_in_order(client, proposal_id, marks):
    case, args, saved, reply = dr_run(client, proposal_id)
    rows = saved["draft"]["rows"]
    assert [r["rule"] for r in rows] == ["DR-1", "DR-2", "DR-3", "DR-4"] and [r["mark"] for r in rows] == marks
    assert saved["draft"]["drafted_by"] == "Disconnection Review (workflow form)"
    assert saved["draft"]["summary"] == args["summary"] and len(args["summary"].splitlines()) == 5
    assert "| 1 | DR-1, No disconnection of a premises registered for life support |" in reply


@pytest.mark.parametrize("message", ["DCN-4104", "Can we go ahead with DCN-4104?", "proposal_id: DCN-4104", "proposal_id DCN-4104",
                                     '{"proposal_id": "DCN-4104"}', "Review disconnection proposal DCN-4104. DCN-4104"])
def test_dr_the_first_step_reads_the_id_in_every_shape(message):
    assert step(DR).find_proposal_id(message) == "DCN-4104"


@pytest.mark.parametrize("message, fault", [("Review the proposal for Petra Lusk.", "It names none."),
                                            ("Compare DCN-4101 with DCN-4102.", "It names DCN-4101, DCN-4102.")])
def test_dr_a_message_without_one_proposal_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(DR).find_proposal_id(message)
    assert fault in str(stop.value) and "Nothing was reviewed or saved." in str(stop.value)


def test_dr_a_proposal_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/customer/disconnection-proposals/DCN-4199", headers=H)
    assert answer.status_code == 404 and "No disconnection proposal with id DCN-4199" in answer.text and "nothing was saved" in answer.text


def test_dr_another_proposal_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(DR).checked_read(read(client, "/customer/disconnection-proposals/DCN-4101"), "DCN-4102")
    assert "The message names DCN-4102 and the proposal that was read is DCN-4101." in str(stop.value)


def test_dr_a_read_that_lacks_a_rule_stops(client):
    case = read(client, "/customer/disconnection-proposals/DCN-4102")
    case["added_by_the_utility"]["rule_measures"].pop(0)
    with pytest.raises(SystemExit) as stop:
        step(DR).checked_read(case, "DCN-4102")
    assert "one measure for each protection rule" in str(stop.value)


def test_dr_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(DR)
    case, args, saved, _ = dr_run(client, "DCN-4102")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "clear"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, changed)
    assert "does not hold the review that was built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(case, {"applied": False, "message": "refused"})
    assert "did not say that the review of DCN-4102 was saved" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("proposal_id", ["DCN-4102", "DCN-4104"])
def test_dr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, proposal_id):
    s = step(DR)
    message = MESSAGE % proposal_id
    files = code_files_of(DR)
    found = run(pasted(files["1"], "", {"trigger.proposal_id": proposal_id}, as_json))
    assert found == proposal_id
    assert run(pasted(files["1"], message, {}, as_json)) == proposal_id
    case = read(client, "/customer/disconnection-proposals/%s" % proposal_id)
    args = json.loads(run(pasted(files["2"], message, {"get_disconnection_proposal": case, "find_the_proposal": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, proposal_id))
    saved = save(client, "/customer/disconnection-proposals/%s/reviews" % proposal_id, args, "proposal_id")
    reply = run(pasted(files["3"], message, {"get_disconnection_proposal": case, "save_disconnection_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
