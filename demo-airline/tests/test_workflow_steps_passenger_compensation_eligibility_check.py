"""The workflow of Passenger Compensation Eligibility Check: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the passenger system's
read gives every row with its standing, sentence and source, and code writes the compensation assessment.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "passenger-compensation-eligibility-check"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Passenger Compensation Eligibility Check is not next to this copy of the company", allow_module_level=True)

CASES = ('CMC-5101', 'CMC-5102', 'CMC-5103', 'CMC-5104', 'CMC-5105', 'CMC-5106', 'CMC-5107')


def message(value: str) -> str:
    return "Check the eligibility of compensation claim %s." % value


def case_path(value: str) -> str:
    return "/passenger/compensation-claims/%s/eligibility" % value


def drafts_path(value: str) -> str:
    return "/passenger/compensation-claims/%s/assessments" % value


def compensation_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_claim(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["claim_id"]), args, "claim_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("value", CASES)
def test_compensation_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(AGENT, message(value))
    case, args, saved, reply = compensation_run(client, message(value))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["claim_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value", CASES)
def test_compensation_each_row_is_the_systems_sentence_and_standing(client, value):
    case, args, saved, reply = compensation_run(client, message(value))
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
    ("CMC-5101", "accepted", "for the claims officer, eligible as assessed"),
    ("CMC-5103", "declined", "for the claims officer, not eligible as assessed")])
def test_compensation_a_decided_claim_keeps_its_proposal_and_the_read_holds_the_decision(client, value, decided, proposal):
    """The proposal follows the marks, and a decision changes no mark: scenarios/passenger.md says so."""
    _, before, _, _ = compensation_run(client, message(value))
    body = {"draft_version": 1, "decision": decided, "reason": "As the records show.", "decided_by": "Hester Amblecote", "role": "claims officer"}
    path = "/passenger/compensation-claims/%s/decision" % value
    assert client.post(path, json=body, headers=H).status_code == 200
    case, args, _, reply = compensation_run(client, message(value))
    assert "The claims officer decides the claim and any payment." in reply
    assert args["proposal"] == before["proposal"] == proposal and args["rows"] == before["rows"]
    assert (case["decision"]["decision"], case["decision"]["by"], case["decision"]["on"]) == (decided, "Hester Amblecote", "2026-11-30")
    again = client.post(path, json={**body, "draft_version": 2}, headers=H)
    assert again.status_code == 409 and "PDA-1" in again.json()["detail"]


def test_compensation_a_claim_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message("CMC-5199"))
    assert step(AGENT).find_claim(message("CMC-5199")) == "CMC-5199"
    answer = client.get(case_path("CMC-5199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"].lower()


@pytest.mark.parametrize("sent", ['CMC-5101', 'Check the eligibility of compensation claim CMC-5101.', 'claim_id: CMC-5101', 'claim_id CMC-5101', '{"claim_id": "CMC-5101"}', 'Check the eligibility of compensation claim CMC-5101.\nclaim_id: cmc-5101', 'A compensation claim was received: CMC-5101, from Leocadia Brune on booking BKG-5114 for flight LEG-4102. Check its eligibility.'])
def test_compensation_the_claim_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_claim(sent) == "CMC-5101"


@pytest.mark.parametrize("sent, fault", [('Check the eligibility of the claim from Leocadia Brune.', 'names no claim'), ('Check CMC-5101 and CMC-5102.', 'must name one claim')])
def test_compensation_a_message_without_one_claim_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_claim, sent)


def test_compensation_another_claim_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path(CASES[0])), CASES[1])
    assert "The message names %s and the read is of %s." % (CASES[1], CASES[0]) in said


def test_compensation_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)
    case = read(client, case_path(CASES[0]))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_system"])
        return stopped(s.checked_read, changed, CASES[0])

    assert 'has the standing "approved"' in changed_with(lambda w: w["rows"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["rows"][0]["item"]: "does not apply" if w["rows"][0]["standing"] != "does not apply" else "met"}))
    assert "an item is given twice" in changed_with(lambda w: w["rows"].append(dict(w["rows"][0])))
    assert "it holds no row" in changed_with(lambda w: w.update(rows=[], standing_by_item={}))
    assert "lacks rows" in changed_with(lambda w: w.pop("rows"))
    def amount_changed(w):
        w["rows"][-1]["standing"] = "does not apply"
        w["standing_by_item"][w["rows"][-1]["item"]] = "does not apply"


    assert "the amount row (CE-6)" in changed_with(amount_changed)


def test_compensation_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = compensation_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the claims officer, not eligible as assessed" if args["proposal"] != "for the claims officer, not eligible as assessed" else "for the claims officer, eligible as assessed"
    assert "does not hold the compensation assessment that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the compensation assessment of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message(CASES[0]), message(CASES[1]), '{"claim_id": "%s"} %s' % (CASES[2], CASES[2])])
def test_compensation_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_claim(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_compensation_eligibility": case, "find_the_claim": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["claim_id"]), args, "claim_id")
    reply = run(pasted(files["3"], sent, {"get_compensation_eligibility": case, "save_compensation_assessment": saved}, as_json))
    assert reply == s.render_reply(case, saved)
