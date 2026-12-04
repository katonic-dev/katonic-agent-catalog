"""The workflow of Equipment Failure Cause Draft: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step. No model runs here:
the test plays the model's part with the right answer of each case and with wrong ones, and the integrity system
measures every pick in its second read.
"""
import json
import urllib.parse

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "equipment-failure-cause-draft"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Equipment Failure Cause Draft is not next to this copy of the company", allow_module_level=True)

CASES = ('EFR-2501', 'EFR-2502', 'EFR-2503', 'EFR-2504')
NOT_HELD = "EFR-2599"
FIND = "find_failure"
RIGHT = {'EFR-2501': [('dry running', 'R1', 'Suction pressure fell to 0.4 bar for 25 minutes'), ('seal face wear', 'R2', 'light wear tracks noted on the rotating face'), ('misalignment', 'none', '')], 'EFR-2502': [('seat damage', 'R2', 'debris lodged on the seat'), ('set pressure drift', 'R3', 'lifted at 7% under its set pressure'), ('operating margin', 'R4', "Separator pressure held at 88% of the valve's set pressure")], 'EFR-2503': [('water ingress', 'R1', 'Water found in the junction box of LT-110'), ('power supply', 'none', '')], 'EFR-2504': []}


def message(ident: str) -> str:
    return "Draft the cause map of failure %s." % ident


def question_path(ident: str) -> str:
    return "/integrity/failures/%s/cause-question" % ident


def case_path(ident: str, answer: str) -> str:
    return "/integrity/failures/%s/cause-map" % ident + "?answer=" + urllib.parse.quote(answer)


def drafts_path(ident: str) -> str:
    return "/integrity/failures/%s/cause-map/drafts" % ident


def reply_of(picks) -> str:
    """The model step's reply, as the model gives it: one JSON object of picks."""
    return json.dumps({"picks": [{"item": i, "choice": c, "quote": q} for i, c, q in picks]})


def one_run(client, sent: str, reply: str | None = None):
    """One run of the workflow on this company: steps 2 to 10 of workflow/README.md, the model's part played."""
    s = step(AGENT)
    asked = getattr(s, FIND)(sent)
    question = s.checked_question(read(client, question_path(asked)), asked)
    assert json.loads(s.question_text(question)) == question["added_by_the_company"]["question"]
    answer = s.answer_of(reply_of(RIGHT[asked]) if reply is None else reply, question)
    case = s.checked_read(read(client, case_path(asked, answer)), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args["failure_id"]), args, "failure_id")
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("ident", CASES)
def test_a_run_passes_the_checks_of_its_test(client, ident):
    test = the_test(AGENT, message(ident))
    case, args, saved, reply = one_run(client, message(ident))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(ident)) == []
    answer = json.dumps({"picks": [{"item": i, "choice": c, "quote": q} for i, c, q in RIGHT[ident]]})
    after = read(client, case_path(ident, answer))
    assert {k: v for k, v in after.items() if k != "drafts_on_file"} == {k: v for k, v in case.items() if k != "drafts_on_file"}
    assert list(after["drafts_on_file"].values())[0] == list(case["drafts_on_file"].values())[0] + 1


@pytest.mark.parametrize("ident", CASES)
def test_each_row_is_the_systems_item_sentence_and_standing(client, ident):
    case, args, saved, reply = one_run(client, message(ident))
    measures = case["added_by_the_company"]["rule_measures"]
    assert [(r["rule"], r["mark"], r["check"], r["what_the_records_show"]) for r in args["rows"]] == \
        [(m["rule"], m["standing"], m["item"], m["sentence"]) for m in measures]
    assert len(rows_of(reply)) == len(measures) and all(len(r) == 6 and not r[2].startswith("-") for r in rows_of(reply))


@pytest.mark.parametrize("ident", CASES)
def test_the_summary_is_short_and_the_last_line_names_who_decides(client, ident):
    case, args, saved, reply = one_run(client, message(ident))
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 4 and lines[-1].startswith("Saved: version ")
    assert lines[1] == case["added_by_the_company"]["headline"]
    assert "Saved:" not in args["summary"]
    assert reply.splitlines()[-1] == "Proposal: " + args["proposal"] and "the reliability engineer" in args["proposal"]


@pytest.mark.parametrize("ident", CASES)
def test_the_question_names_no_person_and_lists_every_record(client, ident):
    question = read(client, question_path(ident))
    text = step(AGENT).question_text(question)
    assert "PER-" not in text
    if question["added_by_the_company"]["question"]["items"]:
        for record in question["records"]:
            assert record["record"] in text
    else:
        assert question["added_by_the_company"]["question"]["note"] in text


def test_a_failure_the_system_does_not_hold_ends_at_the_question(client):
    test = the_test(AGENT, message(NOT_HELD))
    assert getattr(step(AGENT), FIND)(message(NOT_HELD)) == NOT_HELD
    answer = client.get(question_path(NOT_HELD), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ['EFR-2501', 'Draft the cause map of failure EFR-2501.', 'failure_id: EFR-2501', 'failure_id: EFR-2501 EFR-2501', 'failure_id EFR-2501', '{"failure_id": "EFR-2501"}', '{"failure_id": "EFR-2501"} EFR-2501', 'Draft the cause map of failure efr-2501.', 'Draft the cause map of failure EFR-2501.\nfailure_id: EFR-2501'])
def test_the_input_is_found_in_every_shape_the_platform_sends(sent):
    assert getattr(step(AGENT), FIND)(sent) == "EFR-2501"


@pytest.mark.parametrize("sent, fault", [
    ("Draft the cause map of failure EFR-2501 and EFR-2502.", "it names EFR-2501 and EFR-2502."),
    ("Draft the cause map of the failure.", "The message names no failure."),
    ('{"failure_id": ""}', "The message names no failure."),
    ("", "The message names no failure."),
])
def test_a_message_without_one_failure_stops_first(sent, fault):
    assert fault in stopped(getattr(step(AGENT), FIND), sent)


@pytest.mark.parametrize("reply, fault", [
    ("The cause is clear from the records.", "is not one JSON object"),
    ('{"answer": "R1"}', "holds no list of picks"),
    ("{\"picks\": [{\"item\": \"dry running\", \"choice\": \"R1\", \"quote\": \"Suction pressure fell to 0.4 bar for 25 minutes\"}, {\"item\": \"dry running\", \"choice\": \"R1\", \"quote\": \"Suction pressure fell to 0.4 bar for 25 minutes\"}]}", "more than once"),
    ("{\"picks\": [{\"item\": \"a cause of its own\", \"choice\": \"R1\", \"quote\": \"\"}]}", "which the question does not ask for"),
])
def test_a_model_answer_that_is_not_one_object_of_picks_stops_before_the_second_read(client, reply, fault):
    s = step(AGENT)
    question = s.checked_question(read(client, question_path(CASES[0])), CASES[0])
    assert fault in stopped(s.answer_of, reply, question)


def test_an_answer_in_a_code_fence_or_under_text_is_read(client):
    s = step(AGENT)
    question = read(client, question_path(CASES[0]))
    plain = s.answer_of(reply_of(RIGHT[CASES[0]]), question)
    assert s.answer_of("```json\n" + reply_of(RIGHT[CASES[0]]) + "\n```", question) == plain
    assert s.answer_of({"text": reply_of(RIGHT[CASES[0]])}, question) == plain


@pytest.mark.parametrize("picks, standing, proposal", [([('dry running', 'R9', 'Suction pressure fell'), ('seal face wear', 'R2', 'light wear tracks'), ('misalignment', 'none', '')], 'not a choice', 'for the reliability engineer, a pick is missing or not one of the records: write the cause map by hand'), ([('dry running', 'R1', 'the pump ran dry for an hour'), ('seal face wear', 'R2', 'light wear tracks'), ('misalignment', 'none', '')], 'check the words', 'for the reliability engineer, check the words a cause rests on, then the cause map'), ([('dry running', 'R1', 'Suction pressure fell to 0.4 bar')], 'not a choice', 'for the reliability engineer, a pick is missing or not one of the records: write the cause map by hand')])
def test_a_wrong_pick_is_shown_by_the_system_and_sent_to_a_person(client, picks, standing, proposal):
    case, args, saved, reply = one_run(client, message(CASES[0]), reply_of(picks))
    assert standing in [r["mark"] for r in args["rows"]]
    assert args["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal


def test_another_record_than_the_one_asked_for_stops(client):
    s = step(AGENT)
    said = stopped(s.checked_question, read(client, question_path(CASES[0])), CASES[1])
    assert "The message names %s and the failure that was read is %s." % (CASES[1], CASES[0]) in said
    case = read(client, case_path(CASES[0], reply_of(RIGHT[CASES[0]])))
    said = stopped(s.checked_read, case, CASES[1])
    assert "The message names %s and the failure that was read is %s." % (CASES[1], CASES[0]) in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)
    case = read(client, case_path(CASES[0], reply_of(RIGHT[CASES[0]])))
    changed = json.loads(json.dumps(case))
    changed["added_by_the_company"]["proposal_the_rules_give"] = "for the reliability engineer, a pick is missing or not one of the records: write the cause map by hand" if case["added_by_the_company"]["proposal_the_rules_give"] != "for the reliability engineer, a pick is missing or not one of the records: write the cause map by hand" else "for the reliability engineer, check the cause map and accept or reject it"
    assert "the marks give the proposal" in stopped(s.checked_read, changed, CASES[0])
    changed = json.loads(json.dumps(case))
    changed["added_by_the_company"]["rule_measures"][0]["standing"] = "approved"
    assert 'has the standing "approved"' in stopped(s.checked_read, changed, CASES[0])
    changed = json.loads(json.dumps(case))
    changed["added_by_the_company"]["rule_measures"][0]["rule"] = "XX-9"
    assert 'has the rule "XX-9"' in stopped(s.checked_read, changed, CASES[0])
    changed = json.loads(json.dumps(case))
    del changed["added_by_the_company"]["rule_measures"]
    assert "lacks rule_measures" in stopped(s.checked_read, changed, CASES[0])
    question = read(client, question_path(CASES[0]))
    changed = json.loads(json.dumps(question))
    changed["added_by_the_company"]["question"]["items"][0]["choices"] = []
    assert "without what is asked or without its choices" in stopped(s.checked_question, changed, CASES[0])


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the cause map that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the cause map of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", CASES[:2])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AGENT)
    files = code_files_of(AGENT)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == getattr(s, FIND)(sent)
    question = read(client, question_path(found))
    text = run(pasted(files["2"], sent, {"get_cause_map_question": question, "find_the_failure": found}, as_json))
    assert text == s.question_text(s.checked_question(question, found))
    reply = reply_of(RIGHT[found])
    answer = run(pasted(files["3"], sent, {"pick_the_records": reply, "get_cause_map_question": question}, as_json))
    assert answer == s.answer_of(reply, question)
    case = read(client, case_path(found, answer))
    args = json.loads(run(pasted(files["4"], sent, {"get_cause_map_case": case, "find_the_failure": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(found), args, "failure_id")
    out = run(pasted(files["5"], sent, {"get_cause_map_case": case, "save_cause_map": saved}, as_json))
    assert out == s.render_reply(case, saved)
