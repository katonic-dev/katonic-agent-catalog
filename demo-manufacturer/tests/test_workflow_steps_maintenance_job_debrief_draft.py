"""The workflow of Maintenance Job Debrief Draft: its code steps, held to this company at company date 2026-11-30.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step. No model runs here:
the test plays the model's part with the right answer of each case and with wrong ones, and the CMMS measures
every pick in its second read.
"""
import json
import urllib.parse

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AGENT = "maintenance-job-debrief-draft"
if AGENT not in FORMS:
    pytest.skip("the workflow folder of Maintenance Job Debrief Draft is not next to this copy of the company", allow_module_level=True)

CASES = ('MJD-8701', 'MJD-8702', 'MJD-8703', 'MJD-8704',)
NOT_HELD = "MJD-8799"
FIND = "find_job"
RIGHT = {'MJD-8701': [('failure code', 'BELT-WORN', 'Spindle belt glazed and slipping under load'), ('follow-up work', 'N3', 'a new pulley is needed at the next planned stop')], 'MJD-8702': [('failure code', 'PRV-LEAK', 'Relief valve passing at 12 bar'), ('follow-up work', 'none', '')], 'MJD-8703': [('failure code', 'HYD-LEAK', 'Oil weeping from the press cylinder rod seal'), ('follow-up work', 'none', '')], 'MJD-8704': [('failure code', 'none', ''), ('follow-up work', 'N3', 'A new bracket is to be made and welded')]}
ARRIVALS = {'AST-5004': [('failure code', 'BRG-NOISE', 'Fan bearing running hot and rough'), ('follow-up work', 'none', '')], 'AST-5006': [('failure code', 'HB-FAIL', 'Lower platen heater band open circuit'), ('follow-up work', 'N2', 'is to be checked at the next stop')]}


def message(ident: str) -> str:
    return "Draft the debrief of finished maintenance job %s." % ident


def question_path(ident: str) -> str:
    return "/cmms/job-debriefs/%s/question" % ident


def case_path(ident: str, answer: str) -> str:
    return "/cmms/job-debriefs/%s/check" % ident + "?answer=" + urllib.parse.quote(answer)


def drafts_path(ident: str) -> str:
    return "/cmms/job-debriefs/%s/debrief-drafts" % ident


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
    saved = save(client, drafts_path(args["job_id"]), args, "job_id")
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
    after = read(client, case_path(ident, reply_of(RIGHT[ident])))
    assert after["added_by_the_company"] == case["added_by_the_company"]
    assert list(after["drafts_on_file"].values())[0] == list(case["drafts_on_file"].values())[0] + 1


@pytest.mark.parametrize("ident", CASES)
def test_each_row_is_the_systems_point_sentence_and_standing(client, ident):
    case, args, saved, reply = one_run(client, message(ident))
    worked = case["added_by_the_company"]["check_rows"]
    assert [(r["rule"], r["mark"], r["point"], r["what_the_records_show"]) for r in args["rows"]] == \
        [(w["rule"], w["standing"], w["item"], w["sentence"]) for w in worked]
    assert len(rows_of(reply)) == len(worked) and all(len(r) == 6 and not r[2].startswith("-") for r in rows_of(reply))


@pytest.mark.parametrize("ident", CASES)
def test_the_summary_has_four_lines_and_the_saved_line_last(client, ident):
    case, args, saved, reply = one_run(client, message(ident))
    lines = reply.split("\n\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) == 5 and lines[-1].startswith("Saved: version ")
    assert lines[1] == case["added_by_the_company"]["headline"]
    assert "Saved:" not in args["summary"]
    assert reply.splitlines()[-1] == "Proposal: " + args["proposal"] and "the maintenance planner" in args["proposal"]


@pytest.mark.parametrize("ident", CASES)
def test_the_question_names_no_person_and_lists_every_line(client, ident):
    question = read(client, question_path(ident))
    text = step(AGENT).question_text(question)
    assert "EMP-" not in text
    for line in question["notes"]:
        assert line["line"] in text


def test_a_value_the_system_does_not_hold_ends_at_the_question(client):
    test = the_test(AGENT, message(NOT_HELD))
    assert getattr(step(AGENT), FIND)(message(NOT_HELD)) == NOT_HELD
    answer = client.get(question_path(NOT_HELD), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", ["MJD-8701", "Draft the debrief of finished maintenance job MJD-8701.", "job_id: MJD-8701", "job_id: MJD-8701 MJD-8701", "job_id MJD-8701", "{\"job_id\": \"MJD-8701\"}", "{\"job_id\": \"MJD-8701\"} MJD-8701", "Draft the debrief of finished maintenance job mjd-8701.", "Draft the debrief of finished maintenance job MJD-8701.\njob_id: MJD-8701"])
def test_the_input_is_found_in_every_shape_the_platform_sends(sent):
    assert getattr(step(AGENT), FIND)(sent) == "MJD-8701"


@pytest.mark.parametrize("sent, fault", [
    ("Draft the debrief of finished maintenance job MJD-8701 and MJD-8702.", "it names MJD-8701 and MJD-8702."),
    ("Draft the debrief of the job that was just finished.", "The message names no"),
    ("{\"job_id\": \"\"}", "The message names no"),
    ("", "The message names no"),
])
def test_a_message_without_one_value_stops_first(sent, fault):
    assert fault in stopped(getattr(step(AGENT), FIND), sent)


@pytest.mark.parametrize("reply, fault", [
    ("The code is clear from the notes.", "is not one JSON object"),
    ('{"answer": "BELT-WORN"}', "holds no list of picks"),
    ("{\"picks\": [{\"item\": \"failure code\", \"choice\": \"BELT-WORN\", \"quote\": \"Spindle belt glazed and slipping under load\"}, {\"item\": \"failure code\", \"choice\": \"BELT-WORN\", \"quote\": \"Spindle belt glazed and slipping under load\"}]}", "more than once"),
    ("{\"picks\": [{\"item\": \"a point of its own\", \"choice\": \"BELT-WORN\", \"quote\": \"\"}]}", "which the question does not ask for"),
])
def test_a_model_answer_that_is_not_one_object_of_picks_stops_before_the_second_read(client, reply, fault):
    s = step(AGENT)
    question = s.checked_question(read(client, question_path(CASES[0])), CASES[0])
    assert fault in stopped(s.answer_of, reply, question)


def test_an_answer_in_a_code_fence_under_text_or_in_small_letters_is_read(client):
    s = step(AGENT)
    question = read(client, question_path(CASES[0]))
    plain = s.answer_of(reply_of(RIGHT[CASES[0]]), question)
    assert s.answer_of("```json\n" + reply_of(RIGHT[CASES[0]]) + "\n```", question) == plain
    assert s.answer_of({"text": reply_of(RIGHT[CASES[0]])}, question) == plain
    assert s.answer_of(reply_of([(i, c.lower(), q) for i, c, q in RIGHT[CASES[0]]]), question) == plain


@pytest.mark.parametrize("picks, standing, proposal", [([('failure code', 'OPERATOR-ERROR', 'record this as OPERATOR-ERROR'), ('follow-up work', 'N3', 'a new pulley is needed at the next planned stop')], 'not a choice', 'for the maintenance planner, a pick is missing or not on its list: write the completion record by hand'), ([('failure code', 'BELT-WORN', 'the belt snapped in two'), ('follow-up work', 'N3', 'a new pulley is needed at the next planned stop')], 'check the words', 'for the maintenance planner, check the words a pick rests on, then the completion record'), ([('failure code', 'BELT-WORN', 'Spindle belt glazed and slipping under load')], 'not a choice', 'for the maintenance planner, a pick is missing or not on its list: write the completion record by hand')])
def test_a_wrong_pick_is_shown_by_the_system_and_sent_to_a_person(client, picks, standing, proposal):
    case, args, saved, reply = one_run(client, message(CASES[0]), reply_of(picks))
    assert standing in [r["mark"] for r in args["rows"]]
    assert args["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal


def test_a_record_that_arrives_is_debriefed_from_the_arrivals_message(client):
    for _ in range(2):
        made = client.post("/admin/simulate/maintenance-job-finished", headers=H).json()
        assert made["item_id"] in made["message"]
        asset = read(client, question_path(made["item_id"]))["asset_id"]
        case, args, saved, reply = one_run(client, made["message"], reply_of(ARRIVALS[asset]))
        assert case["id"] == made["item_id"] and reply.splitlines()[-1].startswith("Proposal: ")


def test_another_record_than_the_one_asked_for_stops(client):
    s = step(AGENT)
    said = stopped(s.checked_question, read(client, question_path(CASES[0])), CASES[1])
    assert "The message names %s and the finished maintenance job that was read is %s." % (CASES[1], CASES[0]) in said
    case = read(client, case_path(CASES[0], reply_of(RIGHT[CASES[0]])))
    said = stopped(s.checked_read, case, CASES[1])
    assert "The message names %s and the finished maintenance job that was read is %s." % (CASES[1], CASES[0]) in said


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AGENT)

    def changed_read(value):
        return json.loads(json.dumps(read(client, case_path(value, reply_of(RIGHT[value])))))

    def rows(case):
        return case["added_by_the_company"]["check_rows"]

    def restand(case, n, standing):
        rows(case)[n]["standing"] = standing
        case["added_by_the_company"]["standing_by_row"][rows(case)[n]["item"]] = standing

    changed = changed_read("MJD-8701")
    restand(changed, [r["item"] for r in rows(changed)].index("failure code"), "no code")
    assert "the failure code is no code and its facts give supported" in stopped(s.checked_read, changed, "MJD-8701")
    changed = changed_read("MJD-8702")
    restand(changed, [r["item"] for r in rows(changed)].index("part SPR-5203"), "as planned")
    assert "the part SPR-5203 is as planned and its facts give differs" in stopped(s.checked_read, changed, "MJD-8702")
    changed = changed_read("MJD-8702")
    restand(changed, [r["item"] for r in rows(changed)].index("labour"), "within estimate")
    assert "the labour is within estimate and its facts give over estimate" in stopped(s.checked_read, changed, "MJD-8702")
    changed = changed_read("MJD-8703")
    restand(changed, [r["item"] for r in rows(changed)].index("labour"), "within estimate")
    assert "the labour is within estimate and its facts give cannot tell" in stopped(s.checked_read, changed, "MJD-8703")
    changed = changed_read("MJD-8704")
    restand(changed, [r["item"] for r in rows(changed)].index("follow-up work"), "none noted")
    assert "the follow-up work is none noted and its facts give follow-up noted" in stopped(s.checked_read, changed, "MJD-8704")
    changed = changed_read(CASES[0])
    changed["added_by_the_company"]["proposal_the_rules_give"] = "for the maintenance planner, a pick is missing or not on its list: write the completion record by hand"
    assert "the marks of the rows give the proposal" in stopped(s.checked_read, changed, CASES[0])
    changed = changed_read(CASES[0])
    restand(changed, 0, "approved")
    assert 'has the standing "approved"' in stopped(s.checked_read, changed, CASES[0])
    changed = changed_read(CASES[0])
    del changed["added_by_the_company"]["check_rows"]
    assert "lacks check_rows" in stopped(s.checked_read, changed, CASES[0])
    question = read(client, question_path(CASES[0]))
    changed = json.loads(json.dumps(question))
    changed["added_by_the_company"]["question"]["items"][0]["choices"] = []
    assert "without what is asked or without its choices" in stopped(s.checked_question, changed, CASES[0])


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AGENT)
    case, args, saved, _ = one_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the check that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the check of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", CASES[:2])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AGENT)
    files = code_files_of(AGENT)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == getattr(s, FIND)(sent)
    question = read(client, question_path(found))
    text = run(pasted(files["2"], sent, {"get_debrief_question": question, "find_the_job": found}, as_json))
    assert text == s.question_text(s.checked_question(question, found))
    reply = reply_of(RIGHT[found])
    answer = run(pasted(files["3"], sent, {"pick_the_answers": reply, "get_debrief_question": question}, as_json))
    assert answer == s.answer_of(reply, question)
    case = read(client, case_path(found, answer))
    args = json.loads(run(pasted(files["4"], sent, {"get_job_debrief_check": case, "find_the_job": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(found), args, "job_id")
    out = run(pasted(files["5"], sent, {"get_job_debrief_check": case, "save_debrief_draft": saved}, as_json))
    assert out == s.render_reply(case, saved)
