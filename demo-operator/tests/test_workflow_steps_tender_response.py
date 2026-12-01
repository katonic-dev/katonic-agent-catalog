"""The workflow of Tender Response: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, and the text of each Code step gives what step.py gives.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

TR = "tender-response"
TENDERS = ("TND-4701", "TND-4702")


def tr_right_answer(tid: str) -> dict:
    """The answer a careful reader gives: which source answers each question, which is only close, which two disagree."""
    s = step(TR)
    judged = {"TND-4701": {1: (s.ANSWERS, ["ANS-01"]), 2: (s.ANSWERS, ["CRT-01"]), 3: (s.CLOSE, ["ANS-04"]), 4: (s.ANSWERS, ["ANS-05"]),
                           5: (s.ANSWERS, ["CRT-02"]), 6: (s.ANSWERS, ["ANS-07"]), 7: (s.NOTHING_ANSWERS, []),
                           8: (s.DISAGREE, ["ANS-10", "ANS-11"]), 9: (s.NOTHING_ANSWERS, [])},
              "TND-4702": {1: (s.ANSWERS, ["ANS-01"]), 2: (s.ANSWERS, ["CRT-01"]), 3: (s.ANSWERS, ["ANS-05"]), 4: (s.ANSWERS, ["ANS-09"])}}
    return {"tender_id": tid, "questions": [{"number": n, "judgement": j, "source_ids": ids} for n, (j, ids) in judged[tid].items()]}


def tr_reads(client, tid):
    return read(client, "/business/tenders/%s" % tid), read(client, "/business/approved-answers/search?tender_id=%s" % tid)


def tr_run(client, tid: str, answer=None):
    s = step(TR)
    asked = s.find_tender_id("Prepare the response to tender %s." % tid)
    tender, found = tr_reads(client, asked)
    s.prepare(tender, found, asked)
    judged = s.check_answer(tender, found, answer if answer is not None else tr_right_answer(tid))
    body = s.save_body(tender, found, judged)
    saved = client.post("/business/tenders/%s/responses" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return tender, found, judged, body, saved.json(), s.render_reply(tender, found, judged, saved.json())


def held(tender):
    return {k: v for k, v in tender.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("tid", TENDERS)
def test_tr_a_right_answer_passes_the_checks_of_its_test(client, tid):
    tests = [t for t in agent_tests(TR) if t.get("input") == "Prepare the response to tender %s." % tid and t["given"] == "operator_connected"]
    assert len(tests) == 1, tid
    tender, found, judged, body, saved, reply = tr_run(client, tid)
    assert failures(reply, tests[0]["checks"]) == [], reply
    drafts = read(client, "/business/drafts?record_id=%s" % tid)["items"]
    assert len(drafts) == 1 and drafts[-1]["version"] == saved["draft"]["version"] and drafts[-1]["proposal"] == body["proposal"]
    latest = [c for c in tests[0]["checks"] if c["check"] == "record_holds"][0]
    assert all(drafts[-1][k] == v for k, v in latest["latest"].items()) and all(drafts[-1][k] for k in latest["filled"])
    after = read(client, "/business/tenders/%s" % tid)
    assert held(after) == held(tender) and after["status"] == "open" and after["submitted"] == []


def test_tr_the_marks_and_answers_of_tnd_4701(client):
    *_, body, saved, reply = tr_run(client, "TND-4701")
    marks = {r["question"]: r["mark"] for r in body["rows"]}
    assert marks == {1: "answered", 2: "answered", 3: "close, not the same", 4: "answered", 5: "source expired",
                     6: "answered, source on its expiry day", 7: "no source", 8: "disagree", 9: "no source"}
    texts = {r["question"]: r["answer_text"] for r in body["rows"]}
    assert [n for n, t in texts.items() if t] == [1, 2, 4, 6]
    ans07 = read(client, "/business/approved-answers/ANS-07")["text"]
    assert texts[6] == ans07 and texts[2].endswith("It is in date until 30 Jun 2027.") and "MAB-IS-2207" in texts[2]
    assert "| 6 | Where is our data stored? | ANS-07 (Where customers' data is stored) | in date: its expiry day is the operator date, 28 Nov 2026 |" in reply
    assert body["rows"][4]["source_ids"] == ["CRT-02"] and "for its owner, the head of compliance, to renew" in body["rows"][4]["note"]
    assert "matched on a word only: ANS-05" in body["rows"][6]["note"]


def test_tr_a_source_the_model_says_answers_and_the_system_says_expired_gives_no_answer(client):
    """The dates are code's: question 5 is judged answered from CRT-02 in the right answer, and code writes no answer."""
    *_, body, saved, reply = tr_run(client, "TND-4701")
    assert body["rows"][4]["answer_text"] == "" and "Answer 5" not in reply


def test_tr_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. ANS-04 judged to answer question 3 is well formed: it passes, its text becomes the answer
    to question 3 and the row is marked answered. ANS-10 alone judged to answer question 8 passes too."""
    s = step(TR)
    tender, found = tr_reads(client, "TND-4701")
    answer = tr_right_answer("TND-4701")
    answer["questions"][2] = {"number": 3, "judgement": s.ANSWERS, "source_ids": ["ANS-04"]}
    answer["questions"][7] = {"number": 8, "judgement": s.ANSWERS, "source_ids": ["ANS-10"]}
    body = s.save_body(tender, found, s.check_answer(tender, found, answer))
    assert body["rows"][2]["mark"] == "answered" and "core network" in body["rows"][2]["answer_text"]
    assert body["rows"][7]["mark"] == "answered" and body["rows"][7]["source_ids"] == ["ANS-10"]


def _with(**changes):
    answer = tr_right_answer("TND-4701")
    for n, entry in changes.items():
        index = int(n[1:]) - 1
        if entry is None:
            answer["questions"].pop(index)
        else:
            answer["questions"][index] = {**answer["questions"][index], **entry}
    return answer


WRONG = [
    ("not JSON", "Question 1 is answered by ANS-01.", "not one JSON object"),
    ("the wrong tender", {**tr_right_answer("TND-4701"), "tender_id": "TND-4702"}, "names tender TND-4702"),
    ("a judgement outside the list", _with(q1={"judgement": "probably answers it"}), 'question 1 has the judgement "probably answers it"'),
    ("a question the tender does not hold", {**tr_right_answer("TND-4701"), "questions": tr_right_answer("TND-4701")["questions"]
                                            + [{"number": 10, "judgement": "nothing answers it", "source_ids": []}]},
     "question 10, which TND-4701 does not hold"),
    ("a question twice", {**tr_right_answer("TND-4701"), "questions": tr_right_answer("TND-4701")["questions"]
                          + [tr_right_answer("TND-4701")["questions"][0]]}, "question 1 is judged more than once"),
    ("a question not judged", _with(q9=None), "question 9 is not judged"),
    ("a source the search did not give", _with(q7={"judgement": "answers the question", "source_ids": ["ANS-12"]}),
     "question 7 names ANS-12, which the search did not give for it"),
    ("one source for a disagreement", _with(q8={"source_ids": ["ANS-10"]}), "names 1 source(s); that judgement names 2"),
    ("a source for nothing", _with(q7={"source_ids": ["ANS-05"]}), "names 1 source(s); that judgement names 0"),
]


@pytest.mark.parametrize("name, answer, fault", WRONG, ids=[w[0] for w in WRONG])
def test_tr_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, answer, fault):
    s = step(TR)
    tender, found = tr_reads(client, "TND-4701")
    with pytest.raises(SystemExit) as stop:
        s.check_answer(tender, found, answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was drafted or saved."), str(stop.value)
    assert read(client, "/business/drafts?record_id=TND-4701")["items"] == []


def test_tr_a_question_with_no_match_can_only_be_one_nothing_answers(client):
    s = step(TR)
    tender, found = tr_reads(client, "TND-4701")
    changed = copy.deepcopy(found)
    changed["questions"][8]["matches"] = []
    answer = _with(q9={"judgement": "close, not the same", "source_ids": []})
    with pytest.raises(SystemExit) as stop:
        s.check_answer(tender, changed, answer)
    assert "question 9" in str(stop.value)


@pytest.mark.parametrize("message, fault", [("Prepare the response to the council's tender.", "It names none."),
                                            ("Compare TND-4701 with TND-4702.", "It names TND-4701, TND-4702.")])
def test_tr_a_message_without_one_tender_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(TR).find_tender_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was drafted or saved.")


def test_tr_a_tender_the_system_does_not_hold_ends_at_the_read(client):
    answer = client.get("/business/tenders/TND-4799", headers=H)
    assert answer.status_code == 404 and "TND-4799" in answer.text and "nothing was saved" in answer.text


def test_tr_reads_that_are_not_the_ones_asked_for_stop_before_the_model(client):
    s = step(TR)
    tender, found = tr_reads(client, "TND-4701")
    with pytest.raises(SystemExit) as stop:
        s.prepare(tender, found, "TND-4702")
    assert "The message names TND-4702 and the tender that was read is TND-4701." in str(stop.value)
    _, other = tr_reads(client, "TND-4702")
    with pytest.raises(SystemExit) as stop:
        s.prepare(tender, other, "TND-4701")
    assert "was not made for TND-4701" in str(stop.value)
    short = copy.deepcopy(found)
    short["questions"] = short["questions"][:-1]
    with pytest.raises(SystemExit) as stop:
        s.prepare(tender, short, "TND-4701")
    assert "does not give one entry for each question" in str(stop.value)


def test_tr_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(TR)
    tender, found, judged, body, saved, _ = tr_run(client, "TND-4702")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["answer_text"] = "Something else."
    with pytest.raises(SystemExit) as stop:
        s.render_reply(tender, found, judged, changed)
    assert "does not hold the response that was checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(tender, found, judged, {"applied": False})
    assert "did not say that the response" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_tr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(TR)
    message = "Prepare the response to tender TND-4701."
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(TR)}
    tid = run(pasted(files["1"], message, {}, as_json))
    assert tid == "TND-4701"
    tender, found = tr_reads(client, tid)
    reads = {"get_tender": tender, "search_approved_answers": found}
    question = json.loads(run(pasted(files["2"], message, {**reads, "find_the_tender": tid}, as_json)))
    assert question == s.prepare(tender, found, tid)
    answer = json.dumps(tr_right_answer(tid))
    body = json.loads(run(pasted(files["3"], message, {**reads, "read_the_sources": answer}, as_json)))
    assert body == s.save_body(tender, found, s.check_answer(tender, found, answer))
    saved = client.post("/business/tenders/TND-4701/responses", json=body, headers=H).json()
    reply = run(pasted(files["4"], message, {**reads, "read_the_sources": answer, "save_tender_response": saved}, as_json))
    assert reply == s.render_reply(tender, found, s.check_answer(tender, found, answer), saved)
