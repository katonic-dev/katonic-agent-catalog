"""The workflow of Safety Report Triage: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the engineering system's
read gives every row with its standing, sentence and source, and code writes the safety report triage.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "safety-report-triage"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Safety Report Triage is not next to this copy of the company", allow_module_level=True)

CASES = ('ASR-8101', 'ASR-8102', 'ASR-8103', 'ASR-8104', 'ASR-8105', 'ASR-8106')


def message(value: str) -> str:
    return "Triage safety report %s." % value


def case_path(value: str) -> str:
    return "/engineering/safety-reports/%s/triage" % value


def drafts_path(value: str) -> str:
    return "/engineering/safety-reports/%s/triages" % value


def safety_run(client, sent: str):
    """One run of the workflow on this company: steps 2 to 6 of workflow/README.md."""
    s = step(AGENT)
    asked = s.find_report(sent)
    case = s.checked_read(read(client, case_path(asked)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["report_id"]), args, "report_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("value", CASES)
def test_safety_a_run_passes_the_checks_of_its_test(client, value):
    test = the_test(AGENT, message(value))
    case, args, saved, reply = safety_run(client, message(value))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"]["report_id"])) == []
    after = read(client, case_path(value))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("value", CASES)
def test_safety_each_row_is_the_systems_sentence_and_standing(client, value):
    case, args, saved, reply = safety_run(client, message(value))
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


def test_safety_a_safety_report_the_system_does_not_hold_ends_at_the_read(client):
    test = the_test(AGENT, message("ASR-8199"))
    assert step(AGENT).find_report(message("ASR-8199")) == "ASR-8199"
    answer = client.get(case_path("ASR-8199"), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"].lower()


@pytest.mark.parametrize("sent", ['ASR-8101', 'Triage safety report ASR-8101.', 'report_id: ASR-8101', 'report_id ASR-8101', '{"report_id": "ASR-8101"}', 'Triage safety report ASR-8101.\nreport_id: asr-8101', 'A safety report was received: ASR-8101, a cabin equipment defect on Wrenmoor 301 reported by the cabin crew. Triage it.'])
def test_safety_the_safety_report_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AGENT).find_report(sent) == "ASR-8101"


@pytest.mark.parametrize("sent, fault", [('Triage the bird strike report from the captain.', 'names no safety report'), ('Triage ASR-8101 and ASR-8102.', 'must name one safety report')])
def test_safety_a_message_without_one_safety_report_stops_first(sent, fault):
    assert fault in stopped(step(AGENT).find_report, sent)


def test_safety_another_safety_report_than_the_one_asked_for_stops(client):
    said = stopped(step(AGENT).checked_read, read(client, case_path(CASES[0])), CASES[1])
    assert "The message names %s and the read is of %s." % (CASES[1], CASES[0]) in said


@pytest.mark.parametrize("value, proposal", [
    ("ASR-8102", "for the safety manager, a mandatory report to file"),
    ("ASR-8103", "for the safety manager, a serious incident to notify"),
    ("ASR-8104", "for the safety manager, an accident to notify")])
def test_safety_a_report_filed_before_keeps_its_proposal_and_the_reply_says_it_was_filed(client, value, proposal):
    """The proposal follows the marks, and a filing changes no mark: scenarios/engineering.md says so."""
    _, before, _, _ = safety_run(client, message(value))
    filing = {"draft_version": 1, "filed_by": "Ilse Marrant", "role": "safety manager"}
    path = "/engineering/safety-reports/%s/authority-report" % value
    assert client.post(path, json=filing, headers=H).status_code == 200
    _, args, _, reply = safety_run(client, message(value))
    assert args["proposal"] == before["proposal"] == proposal
    assert [r["mark"] for r in args["rows"]] == [r["mark"] for r in before["rows"]]
    said = "was filed with the authority on 30 Nov 2026 as AOF-8201"
    assert said in reply.split("\n\n")[0] and said in rows_of(reply)[2][2]
    again = client.post(path, json={**filing, "draft_version": 2}, headers=H)
    assert again.status_code == 409 and "AOR-2" in again.json()["detail"]


def test_safety_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)
    case = read(client, case_path(CASES[0]))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_system"])
        return stopped(s.checked_read, changed, CASES[0])

    assert 'has the standing "approved"' in changed_with(lambda w: w["rows"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["rows"][0]["item"]: "cannot tell" if w["rows"][0]["standing"] != "cannot tell" else "applies"}))
    assert "an item is given twice" in changed_with(lambda w: w["rows"].append(dict(w["rows"][0])))
    assert "it holds no row" in changed_with(lambda w: w.update(rows=[], standing_by_item={}))
    assert "lacks rows" in changed_with(lambda w: w.pop("rows"))
    assert "does not agree with the days left" in changed_with(lambda w: w["rows"][2]["facts"].update(days_left=1))


def test_safety_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = safety_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the safety manager, an accident to notify" if args["proposal"] != "for the safety manager, an accident to notify" else "for the safety manager, a voluntary report to review"
    assert "does not hold the safety report triage that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the safety report triage of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "detail": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("sent", [message(CASES[0]), message(CASES[1]), '{"report_id": "%s"} %s' % (CASES[2], CASES[2])])
def test_safety_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, sent):
    s = step(AGENT)
    files = code_files_of(AGENT)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.find_report(sent)
    case = read(client, case_path(found))
    args = json.loads(run(pasted(files["2"], sent, {"get_safety_report_triage": case, "find_the_report": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args["report_id"]), args, "report_id")
    reply = run(pasted(files["3"], sent, {"get_safety_report_triage": case, "save_safety_report_triage": saved}, as_json))
    assert reply == s.render_reply(case, saved)
