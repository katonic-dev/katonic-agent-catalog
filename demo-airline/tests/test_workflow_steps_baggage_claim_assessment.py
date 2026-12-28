"""The workflow of Baggage Claim Assessment: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the passenger system's
read gives every row with its standing, sentence and source, and code writes the baggage assessment.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "baggage-claim-assessment"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Baggage Claim Assessment is not next to this copy of the company", allow_module_level=True)

CASES = ('BGC-5201', 'BGC-5202', 'BGC-5203', 'BGC-5204', 'BGC-5205', 'BGC-5206')


def message(value: str) -> str:
    return "Assess baggage claim %s." % value


def case_path(value: str) -> str:
    return "/passenger/baggage-claims/%s/assessment" % value


def drafts_path(value: str) -> str:
    return "/passenger/baggage-claims/%s/assessments" % value


def baggage_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_baggage_claim(sent)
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
def test_baggage_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(AGENT, message(value))
    case, args, saved, reply = baggage_run(client, message(value))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["claim_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value", CASES)
def test_baggage_each_row_is_the_systems_sentence_and_standing(client, value):
    case, args, saved, reply = baggage_run(client, message(value))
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
    ("BGC-5201", "accepted", "for the baggage claims officer, supported as claimed"),
    ("BGC-5202", "declined", "for the baggage claims officer, the claim and the tracing record differ")])
def test_baggage_a_decided_claim_keeps_its_proposal_and_the_read_holds_the_decision(client, value, decided, proposal):
    """The proposal follows the marks, and a decision changes no mark: scenarios/passenger.md says so."""
    _, before, _, _ = baggage_run(client, message(value))
    body = {"draft_version": 1, "decision": decided, "reason": "As the records show.", "decided_by": "Hester Amblecote", "role": "baggage claims officer"}
    path = "/passenger/baggage-claims/%s/decision" % value
    assert client.post(path, json=body, headers=H).status_code == 200
    case, args, _, reply = baggage_run(client, message(value))
    assert "The baggage claims officer decides the claim and any payment." in reply
    assert args["proposal"] == before["proposal"] == proposal and args["rows"] == before["rows"]
    assert (case["decision"]["decision"], case["decision"]["by"], case["decision"]["on"]) == (decided, "Hester Amblecote", "2026-11-30")
    again = client.post(path, json={**body, "draft_version": 2}, headers=H)
    assert again.status_code == 409 and "PDA-1" in again.json()["detail"]


def test_baggage_a_baggage_claim_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message("BGC-5299"))
    assert step(AGENT).find_baggage_claim(message("BGC-5299")) == "BGC-5299"
    answer = client.get(case_path("BGC-5299"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"].lower()


@pytest.mark.parametrize("sent", ['BGC-5201', 'Assess baggage claim BGC-5201.', 'claim_id: BGC-5201', 'claim_id BGC-5201', '{"claim_id": "BGC-5201"}', 'Assess baggage claim BGC-5201.\nclaim_id: bgc-5201', 'A baggage claim was received: BGC-5201, a delayed bag claim from Henrik Vosper on booking BKG-5113 for flight LEG-4102. Assess it.'])
def test_baggage_the_baggage_claim_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_baggage_claim(sent) == "BGC-5201"


@pytest.mark.parametrize("sent, fault", [('Assess the baggage claim of Henrik Vosper.', 'names no baggage claim'), ('Assess BGC-5201 and BGC-5202.', 'must name one baggage claim')])
def test_baggage_a_message_without_one_baggage_claim_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_baggage_claim, sent)


def test_baggage_another_baggage_claim_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path(CASES[0])), CASES[1])
    assert "The message names %s and the read is of %s." % (CASES[1], CASES[0]) in said


def test_baggage_a_read_that_does_not_agree_with_itself_stops(client):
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
    assert "the total of the limit row" in changed_with(lambda w: w["rows"][-1]["facts"].update(total_usd=1))


def test_baggage_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = baggage_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the baggage claims officer, the records do not settle it" if args["proposal"] != "for the baggage claims officer, the records do not settle it" else "for the baggage claims officer, supported as claimed"
    assert "does not hold the baggage assessment that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the baggage assessment of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message(CASES[0]), message(CASES[1]), '{"claim_id": "%s"} %s' % (CASES[2], CASES[2])])
def test_baggage_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_baggage_claim(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_baggage_claim_assessment": case, "find_the_claim": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["claim_id"]), args, "claim_id")
    reply = run(pasted(files["3"], sent, {"get_baggage_claim_assessment": case, "save_baggage_assessment": saved}, as_json))
    assert reply == s.render_reply(case, saved)
