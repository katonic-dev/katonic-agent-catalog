"""The workflow of Slot and Schedule Change Review: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the operations system's
read gives every row with its standing, sentence and source, and code writes the schedule change review.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "slot-and-schedule-change-review"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Slot and Schedule Change Review is not next to this copy of the company", allow_module_level=True)

CASES = ('SCH-6101', 'SCH-6102', 'SCH-6103', 'SCH-6104', 'SCH-6105')


def message(value: str) -> str:
    return "Review schedule change %s." % value


def case_path(value: str) -> str:
    return "/operations/schedule-changes/%s/review" % value


def drafts_path(value: str) -> str:
    return "/operations/schedule-changes/%s/reviews" % value


def schedule_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_change(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["change_id"]), args, "change_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("value", CASES)
def test_schedule_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(AGENT, message(value))
    case, args, saved, reply = schedule_run(client, message(value))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["change_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value", CASES)
def test_schedule_each_row_is_the_systems_sentence_and_standing(client, value):
    case, args, saved, reply = schedule_run(client, message(value))
    rows = case["added_by_the_system"]["rows"]
    assert [r["item"] for r in args["rows"]] == [r["item"] for r in rows]
    assert [r["mark"] for r in args["rows"]] == [r["standing"] for r in rows]
    assert [r["what_the_records_show"] for r in args["rows"]] == [r["sentence"] for r in rows]
    table = rows_of(reply)
    assert len(table) == len(rows) and all(len(r) == 5 and not r[1].startswith("-") for r in table)
    assert [r[0] for r in table] == [str(n) for n in range(1, len(rows) + 1)]
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


@pytest.mark.parametrize("value, decided, proposal", [
    ("SCH-6101", "approved", "for the network planning manager, every constraint kept"),
    ("SCH-6102", "rejected", "for the network planning manager, a change that breaks a constraint")])
def test_schedule_a_decided_request_keeps_its_proposal_and_the_read_holds_the_decision(client, value, decided, proposal):
    """The proposal follows the marks, and a decision changes no mark: scenarios/operations.md says so."""
    _, before, _, _ = schedule_run(client, message(value))
    body = {"draft_version": 1, "decision": decided, "reason": "As the records show.", "decided_by": "Oswin Tarrant"}
    path = "/operations/schedule-changes/%s/decision" % value
    assert client.post(path, json=body, headers=H).status_code == 200
    case, args, _, reply = schedule_run(client, message(value))
    assert "The network planning manager decides whether the change goes ahead" in reply
    assert args["proposal"] == before["proposal"] == proposal and args["rows"] == before["rows"]
    assert (case["decision"]["decision"], case["decision"]["by"], case["decision"]["on"]) == (decided, "Oswin Tarrant", "2026-11-30")
    again = client.post(path, json={**body, "draft_version": 2}, headers=H)
    assert again.status_code == 409 and "SCR-2" in again.json()["detail"]


def test_schedule_a_schedule_change_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message("SCH-6199"))
    assert step(AGENT).find_change(message("SCH-6199")) == "SCH-6199"
    answer = client.get(case_path("SCH-6199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"].lower()


@pytest.mark.parametrize("sent", ['SCH-6101', 'Review schedule change SCH-6101.', 'change_id: SCH-6101', 'change_id SCH-6101', '{"change_id": "SCH-6101"}', 'Review schedule change SCH-6101.\nchange_id: sch-6101'])
def test_schedule_the_schedule_change_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_change(sent) == "SCH-6101"


@pytest.mark.parametrize("sent, fault", [('Review the schedule change for Wrenmoor 121.', 'names no schedule change'), ('Review SCH-6101 and SCH-6102.', 'must name one schedule change')])
def test_schedule_a_message_without_one_schedule_change_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_change, sent)


def test_schedule_another_schedule_change_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path(CASES[0])), CASES[1])
    assert "The message names %s and the read is of %s." % (CASES[1], CASES[0]) in said


def test_schedule_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)
    case = read(client, case_path(CASES[0]))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_system"])
        return stopped(s.checked_read, changed, CASES[0])

    assert 'has the standing "approved"' in changed_with(lambda w: w["rows"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["rows"][0]["item"]: "does not apply" if w["rows"][0]["standing"] != "does not apply" else "kept"}))
    assert "an item is given twice" in changed_with(lambda w: w["rows"].append(dict(w["rows"][0])))
    assert "it holds no row" in changed_with(lambda w: w.update(rows=[], standing_by_item={}))
    assert "lacks rows" in changed_with(lambda w: w.pop("rows"))
    assert "rotation row does not agree" in changed_with(lambda w: w["rows"][5]["facts"].pop("turnaround_minutes"))


def test_schedule_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = schedule_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the network planning manager, a change that breaks a constraint" if args["proposal"] != "for the network planning manager, a change that breaks a constraint" else "for the network planning manager, every constraint kept"
    assert "does not hold the schedule change review that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the schedule change review of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message(CASES[0]), message(CASES[1]), '{"change_id": "%s"} %s' % (CASES[2], CASES[2])])
def test_schedule_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_change(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_schedule_change_review": case, "find_the_change": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["change_id"]), args, "change_id")
    reply = run(pasted(files["3"], sent, {"get_schedule_change_review": case, "save_schedule_change_review": saved}, as_json))
    assert reply == s.render_reply(case, saved)
