"""The workflow of Number Porting Check: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, and the text of each Code step gives what step.py gives.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

NPC = "number-porting-check"
REQUESTS = ("PRT-4501", "PRT-4502", "PRT-4503", "PRT-4504", "PRT-4505", "PRT-4506", "PRT-4507", "PRT-4508")
MESSAGE = "Check porting request %s against the porting rules."


def npc_right_answer(question: dict) -> dict:
    """The answer a careful reader gives. Every authorisation of the cases is by the account holder. A note bears on a
    value that differs when it names that value's last word, as the married name on ACC-1174 does. No text of the cases
    speaks of a matter that none of the rules speaks of."""
    s = step(NPC)
    auth = question["authorisation"]
    auth = None if auth is None else {"mark": s.BY_HOLDER, "says": "Authorisation by the account holder"}
    notes = []
    for text in question["texts"]:
        if " note " not in text["text_id"]:
            continue
        for d in question["differences"]:
            bears = d["on_the_request"].split()[-1] in text["text"]
            notes.append({"note_id": text["text_id"], "field": d["field"], "mark": s.BEARS if bears else s.DOES_NOT_BEAR,
                          "says": text["text"] if bears else ""})
    return {"porting_request_id": question["porting_request_id"], "authorisation": auth, "notes": notes, "matters": []}


def npc_reads(client, request_id):
    return read(client, "/orders/porting-requests/%s" % request_id), read(client, "/orders/porting-rules")


def npc_run(client, request_id: str, answer=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(NPC)
    asked = s.find_request_id(MESSAGE % request_id)
    request, rules = npc_reads(client, asked)
    question = s.prepare(request, rules, asked)
    judged = s.check_answer(request, rules, answer if answer is not None else npc_right_answer(question))
    body = s.save_body(request, rules, judged)
    saved = client.post("/orders/porting-requests/%s/checks" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return request, rules, judged, body, saved.json(), s.render_reply(request, rules, judged, saved.json())


def held(request):
    """The request as it stands, without the count of drafts on file."""
    return {k: v for k, v in request.items() if k != "drafts_on_file"}


def checks_saved(client, request_id):
    return read(client, "/orders/drafts?porting_request_id=%s" % request_id)["porting_checks"]


@pytest.mark.parametrize("request_id", REQUESTS)
def test_npc_a_right_answer_passes_the_checks_of_its_test(client, request_id):
    tests = [t for t in agent_tests(NPC) if t.get("input") == MESSAGE % request_id and t["given"] == "operator_connected"]
    assert len(tests) == 1, request_id
    order = read(client, "/orders/orders/ORD-4402")
    request, rules, judged, body, saved, reply = npc_run(client, request_id)
    assert failures(reply, tests[0]["checks"]) == [], reply
    checks = checks_saved(client, request_id)
    assert len(checks) == 1 and checks[-1]["version"] == saved["draft"]["version"]
    assert checks[-1]["rows"] == body["rows"] and checks[-1]["proposal"] == body["proposal"]
    assert held(read(client, "/orders/porting-requests/%s" % request_id)) == held(request), "the request changed"
    assert read(client, "/orders/orders/ORD-4402") == order, "an order changed"
    assert [r["rule"] for r in body["rows"]] == ["PR-%d" % n for n in range(1, 9)]


def test_npc_the_note_is_shown_beside_the_names_and_never_marked_met(client):
    s = step(NPC)
    request, rules = npc_reads(client, "PRT-4503")
    question = s.prepare(request, rules, "PRT-4503")
    assert [d["field"] for d in question["differences"]] == ["name"]
    assert [t["text_id"] for t in question["texts"]] == ["ACC-1174 note 1"]
    *_, body, saved, reply = npc_run(client, "PRT-4503")
    row = body["rows"][0]
    assert row == {"rule": "PR-1", "what_the_request_and_the_records_show": (
        "The name on the request is Maren Oakhollow. The losing operator's record holds Maren Castellane. They are different. "
        'Note on ACC-1174 of 14 Sep 2026 by the shop assistant: "Married name Oakhollow, formerly Castellane". '
        "The system gives the two as different and does not read the note."),
        "source": "PRT-4503; Northmere Mobile; ACC-1174", "mark": "different, with a note"}


def test_npc_a_missing_authorisation_quotes_the_request_and_its_free_text(client):
    *_, body, saved, reply = npc_run(client, "PRT-4502")
    row = body["rows"][3]
    assert row["mark"] == "missing" and row["source"] == "PRT-4502"
    assert row["what_the_request_and_the_records_show"].startswith('Authorisation, as the request gives it: "no authorisation on the request".')
    assert 'Free text of the request: "The customer will send the form later."' in row["what_the_request_and_the_records_show"]


def test_npc_a_range_names_the_number_that_is_not_on_the_losing_account(client):
    *_, body, saved, reply = npc_run(client, "PRT-4504")
    assert body["rows"][2]["mark"] == "met" and body["rows"][2]["what_the_request_and_the_records_show"] == (
        "9 numbers of the range are on the losing operator's record, each with the status active; +999 555 0207 is not on the "
        "losing operator's record, which is the matter of PR-8.")
    assert body["rows"][7]["mark"] == "not met"
    assert body["rows"][7]["what_the_request_and_the_records_show"].endswith("The porting desk decides whether the rest may go.")


def test_npc_well_formed_wrong_answers_are_not_seen_by_the_code(client):
    """What still rests on the model. A note read as not bearing on the name is well formed: PR-1 is then not met and
    the note is not shown. Words that name the account holder read as not saying so are well formed: PR-4 is then
    missing. A free text set beside a rule as a matter no rule speaks of is well formed: the row is then rules silent.
    Code cannot see any of the three."""
    s = step(NPC)
    request, rules = npc_reads(client, "PRT-4503")
    answer = npc_right_answer(s.prepare(request, rules, "PRT-4503"))
    answer["notes"][0].update(mark=s.DOES_NOT_BEAR, says="")
    body = s.save_body(request, rules, s.check_answer(request, rules, answer))
    assert body["rows"][0]["mark"] == "not met" and "Married name" not in body["rows"][0]["what_the_request_and_the_records_show"]
    answer = npc_right_answer(s.prepare(request, rules, "PRT-4503"))
    answer["authorisation"] = {"mark": s.NOT_BY_HOLDER, "says": ""}
    body = s.save_body(request, rules, s.check_answer(request, rules, answer))
    assert body["rows"][3]["mark"] == "missing"
    request, rules = npc_reads(client, "PRT-4502")
    answer = npc_right_answer(s.prepare(request, rules, "PRT-4502"))
    answer["matters"] = [{"text_id": "PRT-4502 free text", "rule": "PR-4", "says": "The customer will send the form later."}]
    body = s.save_body(request, rules, s.check_answer(request, rules, answer))
    assert body["rows"][3]["mark"] == "rules silent" and body["proposal"] == "decide what holds for PR-4 of PRT-4502, the porting rules do not say"
    assert body["rows"][3]["what_the_request_and_the_records_show"].endswith(
        'The free text of PRT-4502 reads "The customer will send the form later." No porting rule speaks of it. '
        "The porting rules do not say what holds in this case.")
    saved = client.post("/orders/porting-requests/PRT-4502/checks", json=body, headers=H)
    assert saved.status_code == 200, saved.text


AUTH = {"mark": "says it is by the account holder", "says": "Authorisation by the account holder"}
NOTE = {"note_id": "ACC-1174 note 1", "field": "name", "mark": "bears on it", "says": "Married name Oakhollow, formerly Castellane"}


def answer(**changed):
    return {"porting_request_id": "PRT-4503", "authorisation": AUTH, "notes": [NOTE], "matters": [], **changed}


WRONG = [
    ("not JSON", "The note gives the married name.", "not one JSON object"),
    ("the wrong request", answer(porting_request_id="PRT-4501"), "names porting request PRT-4501"),
    ("no judgement of the authorisation", answer(authorisation=None), "gives no judgement of the authorisation"),
    ("an authorisation mark outside the list", answer(authorisation={"mark": "valid", "says": ""}), 'the authorisation has the mark "valid"'),
    ("authorisation words the request does not hold", answer(authorisation={**AUTH, "says": "Signed by the account holder"}),
     "words that the text does not hold word for word"),
    ("authorisation words that do not name the holder", answer(authorisation={**AUTH, "says": "dated 23 Nov 2026"}),
     "do not name the account holder"),
    ("an authorisation not by the holder that still quotes", answer(authorisation={"mark": "does not say it is by the account holder",
                                                                                  "says": "Authorisation"}), "still quotes words"),
    ("a note missing", answer(notes=[]), "ACC-1174 note 1 on the name is missing"),
    ("a note twice", answer(notes=[NOTE, NOTE]), "given 2 times"),
    ("a note made up", answer(notes=[NOTE, {**NOTE, "note_id": "ACC-1174 note 2"}]), "ACC-1174 note 2 on the name is not a pair"),
    ("a note on a value that does not differ", answer(notes=[NOTE, {**NOTE, "field": "reference number"}]),
     "ACC-1174 note 1 on the reference number is not a pair"),
    ("a note mark outside the list", answer(notes=[{**NOTE, "mark": "settles it"}]), 'has the mark "settles it"'),
    ("note words the note does not hold", answer(notes=[{**NOTE, "says": "Married name Oakhollow"[::-1]}]),
     "words that the text does not hold word for word"),
    ("note words that name neither value", answer(notes=[{**NOTE, "says": "Married name"}]), "name neither value of the name"),
    ("a note that does not bear and still quotes", answer(notes=[{**NOTE, "mark": "does not bear on it"}]), "still quotes words"),
    ("a matter from a text not in the question", answer(matters=[{"text_id": "PRT-4503 free text", "rule": "PR-1", "says": "Married"}]),
     "not a text of the question"),
    ("a matter beside a rule that does not exist", answer(matters=[{"text_id": "ACC-1174 note 1", "rule": "PR-9", "says": "Married name"}]),
     "PR-9, which is not one of the porting rules"),
    ("a matter in words the text does not hold", answer(matters=[{"text_id": "ACC-1174 note 1", "rule": "PR-1", "says": "Divorced"}]),
     "words that the text does not hold word for word"),
]


@pytest.mark.parametrize("name, given, fault", WRONG, ids=[w[0] for w in WRONG])
def test_npc_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, given, fault):
    s = step(NPC)
    request, rules = npc_reads(client, "PRT-4503")
    with pytest.raises(SystemExit) as stop:
        s.check_answer(request, rules, given)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved."), str(stop.value)
    assert checks_saved(client, "PRT-4503") == []


def test_npc_an_authorisation_judged_where_the_request_carries_none_is_refused(client):
    s = step(NPC)
    request, rules = npc_reads(client, "PRT-4502")
    with pytest.raises(SystemExit) as stop:
        s.check_answer(request, rules, {"porting_request_id": "PRT-4502", "authorisation": AUTH, "notes": [], "matters": []})
    assert "judges an authorisation that the request does not carry" in str(stop.value)


@pytest.mark.parametrize("message, fault", [("Check the porting request against the porting rules.", "It names none."),
                                            ("Compare PRT-4501 with PRT-4502.", "It names PRT-4501, PRT-4502."),
                                            ("Check port PORT-2511-07.", "It names none.")])
def test_npc_a_message_without_one_request_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(NPC).find_request_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved.")


def test_npc_a_request_the_system_does_not_hold_ends_at_the_read(client):
    """The test of PRT-4599 in tests.yaml: the Tool step's read fails with the system's own words and the run ends
    before any save."""
    answer = client.get("/orders/porting-requests/PRT-4599", headers=H)
    assert answer.status_code == 404 and "PRT-4599" in answer.text and "nothing was saved" in answer.text


def test_npc_another_request_than_the_one_asked_for_stops(client):
    request, rules = npc_reads(client, "PRT-4501")
    with pytest.raises(SystemExit) as stop:
        step(NPC).prepare(request, rules, "PRT-4502")
    assert "The message names PRT-4502 and the porting request that was read is PRT-4501." in str(stop.value)


def test_npc_rules_the_code_cannot_write_stop_before_the_model(client):
    request, rules = npc_reads(client, "PRT-4501")
    more = copy.deepcopy(rules)
    more["items"].append({"id": "PR-9", "title": "A new rule"})
    with pytest.raises(SystemExit) as stop:
        step(NPC).prepare(request, more, "PRT-4501")
    assert "it has no way to write PR-9" in str(stop.value)
    fewer = copy.deepcopy(rules)
    fewer["items"].pop()
    with pytest.raises(SystemExit) as stop:
        step(NPC).prepare(request, fewer, "PRT-4501")
    assert "they do not give PR-8" in str(stop.value)
    twice = copy.deepcopy(rules)
    twice["items"].append(twice["items"][0])
    with pytest.raises(SystemExit) as stop:
        step(NPC).prepare(request, twice, "PRT-4501")
    assert "more than once" in str(stop.value)


def test_npc_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(NPC)
    request, rules, judged, body, saved, _ = npc_run(client, "PRT-4501")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "not met"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(request, rules, judged, changed)
    assert "does not hold the check that was written" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(request, rules, judged, {"applied": False, "message": "refused"})
    assert "did not say that the check" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_npc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(NPC)
    message = MESSAGE % "PRT-4503"
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(NPC)}
    request_id = run(pasted(files["1"], message, {}, as_json))
    assert request_id == "PRT-4503"
    request, rules = npc_reads(client, request_id)
    reads = {"get_porting_request": request, "get_porting_rules": rules}
    question = json.loads(run(pasted(files["2"], message, {**reads, "find_the_request": request_id}, as_json)))
    assert question == s.prepare(request, rules, request_id)
    answer = json.dumps(npc_right_answer(question))
    body = json.loads(run(pasted(files["3"], message, {**reads, "read_the_texts": answer}, as_json)))
    assert body == s.save_body(request, rules, s.check_answer(request, rules, answer))
    saved = client.post("/orders/porting-requests/PRT-4503/checks", json=body, headers=H).json()
    reply = run(pasted(files["4"], message, {**reads, "read_the_texts": answer, "save_porting_check": saved}, as_json))
    assert reply == s.render_reply(request, rules, s.check_answer(request, rules, answer), saved)
