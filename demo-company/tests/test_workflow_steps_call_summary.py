"""The workflow of Call Summary: its code steps, held to this company's support system at company date 2026-11-30.

The helpers are in service_workflow_steps.py. The workflow is model-led: the call reader, a published chat agent, reads
the transcript, goes back for the records the call names and answers with one JSON object. No model runs here: each test
plays the call reader's part with a canned answer. The right answer of every seeded call is built from the right answers
kept with the support seed (seed_support_intake.call_answers), and one wrong answer of each kind the checks must refuse
is refused before anything is saved.
"""
import json
from datetime import date

import pytest
import yaml
from fastapi.testclient import TestClient

from company_demo import events
from company_demo.app import create_app
from company_demo.seed_support_intake import call_answers
from conftest import H, TODAY, make_env
from service_workflow_steps import (AGENTS, TOOL_ROW, check_every_code_step_holds_the_step_file, code_files_of, failures,
                                    pasted, read, record_holds, refused, run, save, shapes, skip_unless, step, the_test)

CS = "call-summary"
skip_unless(CS)

ANSWERS = call_answers(date.fromisoformat(TODAY))
CALLS = sorted(ANSWERS)
P = "/support"
TESTED = {t["input"] for t in yaml.safe_load((AGENTS / CS / "tests.yaml").read_text(encoding="utf-8"))["tests"]
          if "input" in t and t["given"] != "nothing_connected"}


@pytest.fixture(scope="module")
def company():
    return TestClient(create_app(make_env()))


def canned(cid: str, a: dict = None) -> dict:
    """The call reader's right answer for one seeded call, built from the right answer kept with the seed."""
    a = a or ANSWERS[cid]
    code, lines, quote = a["reason"]
    findings = [{"mark": "reason", "finding": "Why the customer called.", "lines": lines, "quote": quote, "source": code}]
    for rid, says, rlines in a["records"]:
        findings.append({"mark": "record named", "finding": says, "lines": rlines, "quote": "", "source": rid})
    for line, recorded, words in a["commitments"]:
        findings.append({"mark": "commitment, follow-up recorded" if recorded == "recorded" else "commitment, no follow-up recorded",
                         "finding": "The adviser committed to this.", "lines": [line], "quote": words, "source": "-"})
    for line, words in a["money"]:
        findings.append({"mark": "money or goods promised", "finding": "Money or goods were promised.", "lines": [line],
                         "quote": words, "source": "-"})
    for olines, words in a["open"]:
        findings.append({"mark": "open question", "finding": "Left open on the call.", "lines": olines, "quote": words,
                         "source": "-"})
    findings.append({"mark": "outcome", "finding": "How the call ended.", "lines": [], "quote": "", "source": a["outcome"]})
    note = " ".join(["The call was about this: %s." % quote]
                    + ["Committed: %s." % w for _, _, w in a["commitments"]]
                    + ["Left open: %s." % w for _, w in a["open"]])
    return {"call": cid, "reason": code, "outcome": a["outcome"], "note": note, "findings": findings}


def as_text(answer) -> str:
    return "Here is the note.\n```json\n%s\n```" % json.dumps(answer)


def cs_run(company, cid: str, answer=None):
    """One run of the workflow on this company: steps 2 to 10 of workflow/README.md, the agent step played by answer."""
    s = step(CS)
    asked = s.find_call_id("Summarise call %s." % cid)
    call_read = read(company, P + "/calls/%s/transcript" % asked)
    codes = read(company, P + "/call-codes")
    text = as_text(canned(cid) if answer is None else answer)
    question = json.loads(json.dumps(s.check_question(s.check_answer(text, call_read, codes, asked))))
    answer = company.post(P + "/calls/%s/checks" % asked, headers=H, json={k: v for k, v in question.items() if k != "call_id"})
    assert answer.status_code == 200, answer.text
    checks = answer.json()
    body = json.loads(json.dumps(s.draft_body(s.check_answer(text, call_read, codes, asked), call_read, checks)))
    saved = save(company, P + "/calls/%s/notes" % asked, body, ("call_id",))
    return call_read, body, saved, s.render_reply(call_read, body, saved)


def stops(company, cid: str, answer) -> str:
    before = read(company, P + "/calls/%s/notes" % cid)["count"]
    with pytest.raises(SystemExit) as stopped:
        cs_run(company, cid, answer)
    assert read(company, P + "/calls/%s/notes" % cid)["count"] == before, "a draft was saved"
    return str(stopped.value)


# ---------------------------------------------------------------- the right answers
@pytest.mark.parametrize("cid", CALLS)
def test_a_right_answer_gives_the_proposal_of_the_scenario(company, cid):
    call_read, body, saved, reply = cs_run(company, cid)
    assert body["proposal"] == ANSWERS[cid]["proposal"], reply
    assert reply.splitlines()[-1] == "Proposal: " + ANSWERS[cid]["proposal"]
    message = "Summarise call %s." % cid
    if message in TESTED:
        test = the_test(CS, message)
        assert failures(reply, test["checks"]) == [], reply
        holds = [c for c in test["checks"] if c["check"] == "record_holds"]
        assert holds and record_holds(company, holds[0], P + "/calls/%s/notes" % cid) == []


def test_every_test_of_the_folder_names_a_seeded_call_or_one_the_read_refuses(company):
    assert TESTED - {"Summarise call %s." % c for c in CALLS} == {"Summarise call CALL-4399."}
    status, words = refused(company, P + "/calls/CALL-4399/transcript")
    assert status == 404 and "CALL-4399" in words


def test_each_commitment_is_held_to_the_follow_up_recorded_and_a_promise_to_its_record(company):
    *_, body, saved, reply = cs_run(company, "CALL-4306")
    marks = [(r["mark"], r["lines"]) for r in body["rows"]]
    assert ("commitment, follow-up recorded", "7") in marks
    assert [m for m, line in marks if m == "commitment, no follow-up recorded"] == ["commitment, no follow-up recorded"] * 3
    assert ("no refund or credit record", "8") in marks
    assert body["reason_code"] == "RSN-2" and body["outcome_code"] == "OUT-5"
    assert saved["draft"]["drafted_by"] == "Call Summary (model-led)" and "Nothing is recorded on the ticket" in reply


def test_the_identity_check_is_the_systems_row(company):
    *_, body, _, _ = cs_run(company, "CALL-4303")
    assert body["rows"][len(canned("CALL-4303")["findings"])]["mark"] == "identity checked after an account detail"


def test_a_call_that_arrives_by_the_event_is_summarised(company):
    s = step(CS)
    out = events.simulate(company.app.state.ctx.store, "call-ended")
    cid = s.find_call_id(out["message"])
    assert cid == out["item_id"]
    answer = {"call": cid, "reason": "RSN-4", "outcome": "OUT-1", "note": "The customer asked when the next delivery is.",
              "findings": [{"mark": "reason", "finding": "A delivery date question.", "lines": [2],
                            "quote": "When is our next delivery?", "source": "RSN-4"},
                           {"mark": "outcome", "finding": "Answered on the call.", "lines": [3], "quote": "", "source": "OUT-1"}]}
    *_, body, saved, reply = cs_run(company, cid, answer)
    assert reply.splitlines()[-1] == "Proposal: for the adviser: note ready to check"


def test_nothing_connected_stops_at_the_check_and_saves_nothing(company):
    s = step(CS)
    sentence = ("The company's support system is not connected to this agent right now, so the call cannot be read and no "
                "note was written or saved.")
    with pytest.raises(SystemExit) as stopped:
        s.check_answer(sentence, read(company, P + "/calls/CALL-4301/transcript"), read(company, P + "/call-codes"), "CALL-4301")
    assert "not answer with one JSON object" in str(stopped.value)


# ---------------------------------------------------------------- one wrong answer of each kind
def wrong(cid="CALL-4306"):
    return json.loads(json.dumps(canned(cid)))


def test_a_quote_not_in_the_lines_it_cites_is_refused(company):
    a = wrong()
    a["findings"][0]["lines"] = [5]
    assert "the quote of finding 1 is not in the lines it cites" in stops(company, "CALL-4306", a)
    a = wrong()
    a["findings"][0]["quote"] = "all 16 valves are cracked"
    assert "not in the lines it cites" in stops(company, "CALL-4306", a)


def test_a_figure_found_neither_in_the_call_nor_the_records_is_refused(company):
    a = wrong()
    a["note"] += " A credit of USD 305.00 is due."
    assert "the note gives the figure 305.00" in stops(company, "CALL-4306", a)
    a = wrong()
    a["findings"][1]["finding"] = "16 gate valves at USD 64.00 each."
    assert "the figure 64.00" in stops(company, "CALL-4306", a)


def test_a_commitment_marked_against_the_follow_up_recorded_is_refused(company):
    a = wrong()
    for f in a["findings"]:
        if f["lines"] == [10]:
            f["mark"] = "commitment, follow-up recorded"
    assert "line 10: Line 10: no follow-up is recorded" in stops(company, "CALL-4306", a)


def test_a_commitment_on_a_callers_line_or_a_line_not_held_is_refused(company):
    a = wrong()
    a["findings"].append({"mark": "commitment, no follow-up recorded", "finding": "A commitment.", "lines": [9],
                          "quote": "And what about the invoice?", "source": "-"})
    assert "on line 9, which the adviser did not speak" in stops(company, "CALL-4306", a)
    a = wrong()
    a["findings"][0]["lines"] = [42]
    assert "line 42, which is not in the transcript" in stops(company, "CALL-4306", a)


def test_a_code_off_the_list_or_an_id_not_held_is_refused(company):
    a = wrong()
    a["reason"] = "RSN-9"
    assert "'RSN-9' is not one of the reason codes" in stops(company, "CALL-4306", a)
    a = wrong()
    a["outcome"] = "RSN-2"
    assert "is not one of the outcome codes" in stops(company, "CALL-4306", a)
    a = wrong()
    a["findings"][1]["source"] = "ORD-4599"
    assert "does not hold ORD-4599" in stops(company, "CALL-4306", a)


def test_an_adviser_named_or_a_mood_read_is_refused(company):
    a = wrong()
    a["note"] += " Taken by EMP-3387."
    assert "names an employee" in stops(company, "CALL-4306", a)
    a = wrong()
    a["findings"][0]["finding"] = "The caller was frustrated about the valves."
    assert "reads the caller's mood (frustrated)" in stops(company, "CALL-4306", a)


def test_a_missing_part_is_refused(company):
    a = wrong()
    a["findings"] = [f for f in a["findings"] if f["mark"] != "outcome"]
    assert "one finding marked outcome" in stops(company, "CALL-4306", a)
    a = wrong()
    a["note"] = ""
    assert "the answer has no note" in stops(company, "CALL-4306", a)


# ---------------------------------------------------------------- the message, the answer and the reply
def test_step_2_finds_the_id_in_every_shape_and_stops_without_one():
    s = step(CS)
    for message in shapes("call_id", "CALL-4301", "Summarise call CALL-4301."):
        assert s.find_call_id(message) == "CALL-4301", message
    for message in ("Summarise the last call.", "Summarise CALL-4301 and CALL-4302."):
        with pytest.raises(SystemExit):
            s.find_call_id(message)


def test_the_answer_is_read_bare_in_a_fence_or_under_one_key():
    s = step(CS)
    a = canned("CALL-4301")
    assert s.read_answer(json.dumps(a)) == a
    assert s.read_answer(as_text(a)) == a
    assert s.read_answer(json.dumps({"note": a})) == a
    for text in ("No object here.", "{not json}"):
        with pytest.raises(SystemExit):
            s.read_answer(text)


def test_no_reply_is_written_when_the_system_does_not_say_the_draft_was_saved(company):
    s = step(CS)
    call_read, body, saved, _ = cs_run(company, "CALL-4301")
    with pytest.raises(SystemExit):
        s.render_reply(call_read, body, {"applied": False, "message": "refused"})
    other = json.loads(json.dumps(saved))
    other["draft"]["outcome_code"] = "OUT-4"
    with pytest.raises(SystemExit):
        s.render_reply(call_read, body, other)


def test_the_code_steps_pasted_as_text_give_what_step_py_gives(company):
    s = step(CS)
    files = code_files_of(CS)
    cid = "CALL-4306"
    call_read, body, saved, reply = cs_run(company, cid)
    codes = read(company, P + "/call-codes")
    text = as_text(canned(cid))
    question = s.check_question(s.check_answer(text, call_read, codes, cid))
    checks = company.post(P + "/calls/%s/checks" % cid, headers=H,
                          json={k: v for k, v in question.items() if k != "call_id"}).json()
    values = {"find_the_call": cid, "get_call_transcript": call_read, "list_call_codes": codes, "call_reader": text,
              "work_out_call_checks": checks, "build_the_draft": json.dumps(body), "save_call_note": saved,
              "trigger.call_id": ""}
    for as_json in (False, True):
        assert run(pasted(files["1"], "Summarise call %s." % cid, values, as_json)) == cid
        assert json.loads(run(pasted(files["2"], "", values, as_json))) == json.loads(json.dumps(question))
        assert json.loads(run(pasted(files["3"], "", values, as_json))) == body
        assert run(pasted(files["4"], "", values, as_json)) == reply


def test_each_code_step_holds_step_py_and_the_table_names_the_tools():
    check_every_code_step_holds_the_step_file(CS)
    readme = (AGENTS / CS / "workflow" / "README.md").read_text(encoding="utf-8")
    assert set(TOOL_ROW.findall(readme)) == {"get_call_transcript", "list_call_codes", "work_out_call_checks", "save_call_note"}
