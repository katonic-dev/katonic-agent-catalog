"""The workflow of Data Subject Request: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, and the text of each Code step gives what step.py gives.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

DSR = "data-subject-request"
REQUESTS = tuple("DSR-560%d" % n for n in range(1, 8))
ASKS = {"DSR-5601": "Please send me a copy of all the personal data Larkstone holds about me.",
        "DSR-5602": "I ask you to delete all the personal data you hold about me.",
        "DSR-5603": "Please send me everything you hold on her account.",
        "DSR-5604": "I would like to see all the information you keep about me and my account.",
        "DSR-5605": "I would like to see the data you hold on his account.",
        "DSR-5606": "Please erase my personal data.",
        "DSR-5607": "I want everything you hold about me deleted."}


def message(rid):
    return "Prepare the data subject request %s for the privacy officer." % rid


def dsr_right_answer(question: dict) -> dict:
    """The answer a careful reader gives: DSR-5607's words ask for erasure; the request for a father who has died is one
    the procedure does not cover; the first note of DSR-5604's complaint names a neighbour."""
    s = step(DSR)
    rid = question["request_id"]
    asks = s.ERASE if rid in ("DSR-5602", "DSR-5606", "DSR-5607") else s.SEE
    proc, reason = None, ""
    if question["identity"]["status"] != "confirmed":
        if "a death certificate of the account holder" in question["identity"]["documents_on_file"]:
            proc, reason = s.NOT_COVERED, "My father, Aldous Oxley, has died."
        else:
            proc, reason = s.COVERED, "no written authority from Tamsin Asplund is on file"
    texts = [{"ref": t["ref"], "reading": s.NAMES if "Edric Vane" in t["text"] else s.NAMES_NONE,
              "name": "Edric Vane" if "Edric Vane" in t["text"] else ""} for t in question["texts"]]
    return {"request_id": rid, "request_asks": asks, "request_says": ASKS[rid], "procedure": proc, "procedure_reason": reason,
            "texts": texts}


def dsr_reads(client, rid):
    return (read(client, "/compliance/data-subject-requests/%s" % rid), read(client, "/compliance/privacy-procedure"),
            read(client, "/compliance/data-map"))


def dsr_run(client, rid, answer=None):
    s = step(DSR)
    asked = s.find_request_id(message(rid))
    request, procedure, data_map = dsr_reads(client, asked)
    question = s.prepare(request, procedure, data_map, asked)
    judged = s.check_answer(request, procedure, data_map, answer if answer is not None else dsr_right_answer(question), asked)
    body = s.save_body(request, procedure, data_map, judged, asked)
    saved = client.post("/compliance/data-subject-requests/%s/assemblies" % asked, json=body, headers=H)
    assert saved.status_code == 200, saved.text
    return request, procedure, data_map, judged, body, saved.json(), s.render_reply(request, procedure, data_map, judged, saved.json(), asked)


@pytest.mark.parametrize("rid", REQUESTS)
def test_dsr_a_right_answer_passes_the_checks_of_its_test(client, rid):
    tests = [t for t in agent_tests(DSR) if t.get("input") == message(rid) and t["given"] == "operator_connected"]
    assert len(tests) == 1, rid
    *_, body, saved, reply = dsr_run(client, rid)
    assert failures(reply, tests[0]["checks"]) == [], reply
    held = read(client, "/compliance/data-subject-requests/%s/assemblies" % rid)["items"]
    assert held[-1]["version"] == saved["draft"]["version"] and held[-1]["rows"] == body["rows"]
    assert read(client, "/compliance/data-subject-requests/%s" % rid)["status"] == "open"
    for check in tests[0]["checks"]:
        if check["check"] == "record_holds":
            assert all(held[-1][k] == v for k, v in check.get("latest", {}).items()) and all(held[-1][k] for k in check.get("filled", []))


def test_dsr_no_name_a_note_gives_and_no_other_persons_number_is_written(client):
    *_, body, saved, reply = dsr_run(client, "DSR-5604")
    assert "Edric" not in json.dumps(body) and "Edric" not in reply
    assert "+999 555 0142" not in reply and "+999 555 0143" not in reply
    marks = [(r["entry"], r["mark"]) for r in body["rows"]]
    assert marks.count(("DM-3", "concerns other people")) == 2 and ("DM-4", "concerns other people") in marks
    assert ("DM-1", "concerns other people") in marks


def test_dsr_a_record_on_the_last_day_of_its_period_is_kept(client):
    *_, body, saved, reply = dsr_run(client, "DSR-5606")
    dm2 = [r for r in body["rows"] if r["entry"] == "DM-2"]
    assert [(r["proposed"], r["mark"]) for r in dm2] == [("erase the 11 past retention", "in scope"), ("keep", "kept by law")]
    assert dm2[1]["what_it_holds"] == "29 bills kept: 1 on the last day of retention, still kept (PP-8); 28 inside retention"
    assert body["left_out"] and body["left_out"][0].startswith("DM-2 billing: 29 bills kept")


def test_dsr_nothing_is_assembled_while_identity_is_not_confirmed(client):
    for rid, mark in (("DSR-5603", "identity not confirmed"), ("DSR-5605", "procedure silent")):
        *_, body, saved, reply = dsr_run(client, rid)
        assert [r["mark"] for r in body["rows"]] == [mark] and "DM-" not in reply


def test_dsr_a_request_the_system_does_not_hold_ends_the_run_at_the_read(client):
    s = step(DSR)
    asked = s.find_request_id(message("DSR-5699"))
    r = client.get("/compliance/data-subject-requests/%s" % asked, headers=H)
    assert r.status_code == 404 and "No data subject request with id DSR-5699" in r.json()["detail"] and "nothing was saved" in r.json()["detail"]


@pytest.mark.parametrize("text,stop", [("Prepare the data subject request.", "It names none"),
                                       ("Prepare DSR-5601 and DSR-5602.", "It names DSR-5601, DSR-5602")])
def test_dsr_a_message_with_no_request_or_two_stops_before_any_read(text, stop):
    with pytest.raises(SystemExit) as stopped:
        step(DSR).find_request_id(text)
    assert stop in str(stopped.value)


def test_dsr_a_read_of_another_request_stops_before_the_model(client):
    reads = dsr_reads(client, "DSR-5601")
    with pytest.raises(SystemExit) as stopped:
        step(DSR).prepare(*reads, "DSR-5602")
    assert "names DSR-5602 and the request that was read is DSR-5601" in str(stopped.value)


def wrong(question, change):
    answer = dsr_right_answer(question)
    change(answer)
    return answer


WRONG = [
    ("DSR-5604", "not JSON", lambda q: "She wants her data.", "not JSON"),
    ("DSR-5604", "the wrong request", lambda q: wrong(q, lambda a: a.update(request_id="DSR-5601")), "not about DSR-5604"),
    ("DSR-5604", "an answer outside the list", lambda q: wrong(q, lambda a: a.update(request_asks="a copy")), "not one of the list"),
    ("DSR-5604", "words the request does not hold", lambda q: wrong(q, lambda a: a.update(request_says="Send me my data.")),
     "not its own text"),
    ("DSR-5604", "the procedure judged where identity is confirmed",
     lambda q: wrong(q, lambda a: a.update(procedure="the procedure does not cover it")), "the procedure is still judged"),
    ("DSR-5605", "the procedure not judged where identity is not confirmed", lambda q: wrong(q, lambda a: a.update(procedure=None)),
     "the procedure is judged None"),
    ("DSR-5605", "a reason found nowhere", lambda q: wrong(q, lambda a: a.update(procedure_reason="The holder has passed away.")),
     "the reason given for the procedure is not words"),
    ("DSR-5604", "a text missing", lambda q: wrong(q, lambda a: a["texts"].pop()), "not answered:"),
    ("DSR-5604", "a text twice", lambda q: wrong(q, lambda a: a["texts"].append(dict(a["texts"][0]))), "is answered twice"),
    ("DSR-5604", "a text made up", lambda q: wrong(q, lambda a: a["texts"].append({"ref": "note 9", "reading": "names no other person", "name": ""})),
     "'note 9' was not given"),
    ("DSR-5604", "a name the note does not hold", lambda q: wrong(q, lambda a: a["texts"][0].update(name="Edwin Vane")),
     "is not given as the text writes it"),
    ("DSR-5604", "the customer given as the other person", lambda q: wrong(q, lambda a: a["texts"][0].update(name="Ysolde Farrant")),
     "or is the customer or the requester"),
    ("DSR-5604", "a name for a note that names nobody", lambda q: wrong(q, lambda a: a["texts"][1].update(name="Edric Vane")),
     "a name is given"),
]


@pytest.mark.parametrize("rid,name,make,fault", WRONG, ids=[w[1] for w in WRONG])
def test_dsr_a_wrong_answer_is_refused_and_nothing_is_saved(client, rid, name, make, fault):
    s = step(DSR)
    reads = dsr_reads(client, rid)
    answer = make(s.prepare(*reads, rid))
    with pytest.raises(SystemExit) as stopped:
        s.check_answer(*reads, answer if isinstance(answer, str) else json.dumps(answer), rid)
    assert fault in str(stopped.value) and "Nothing was saved." in str(stopped.value)
    assert read(client, "/compliance/data-subject-requests/%s/assemblies" % rid)["count"] == 0


def test_dsr_well_formed_wrong_answers_are_not_seen_by_the_code(client):
    """What still rests on the model. The note that names a neighbour read as naming nobody; the request for a father who
    has died read as covered by the steps on identity; the words that ask for deletion read as asking to see. Each is well
    formed and passes."""
    s = step(DSR)
    q = s.prepare(*dsr_reads(client, "DSR-5604"), "DSR-5604")
    blind = dsr_right_answer(q)
    blind["texts"][0].update(reading=s.NAMES_NONE, name="")
    *_, body, saved, reply = dsr_run(client, "DSR-5604", blind)
    assert ("DM-4", "concerns other people") not in [(r["entry"], r["mark"]) for r in body["rows"]] and saved["applied"] is True
    q = s.prepare(*dsr_reads(client, "DSR-5605"), "DSR-5605")
    covered = dsr_right_answer(q)
    covered.update(procedure=s.COVERED, procedure_reason="a death certificate of the account holder")
    *_, body, saved, reply = dsr_run(client, "DSR-5605", covered)
    assert body["proposal"] == "for the privacy officer, identity not confirmed"
    q = s.prepare(*dsr_reads(client, "DSR-5607"), "DSR-5607")
    see = dsr_right_answer(q)
    see.update(request_asks=s.SEE)
    *_, body, saved, reply = dsr_run(client, "DSR-5607", see)
    assert body["proposal"] == "for the privacy officer to approve the release"


def test_dsr_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(DSR)
    request, procedure, data_map, judged, body, saved, _ = dsr_run(client, "DSR-5601")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "kept by law"
    with pytest.raises(SystemExit) as stopped:
        s.render_reply(request, procedure, data_map, judged, changed, "DSR-5601")
    assert "does not hold the assembly that was checked" in str(stopped.value)
    with pytest.raises(SystemExit) as stopped:
        s.render_reply(request, procedure, data_map, judged, {"applied": False}, "DSR-5601")
    assert "did not say that the assembly of DSR-5601 was saved" in str(stopped.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_dsr_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(DSR)
    msg = message("DSR-5604")
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(DSR)}
    rid = run(pasted(files["1"], msg, {}, as_json))
    assert rid == "DSR-5604"
    request, procedure, data_map = dsr_reads(client, rid)
    reads = {"get_data_subject_request": request, "get_privacy_procedure": procedure, "get_data_map": data_map, "find_the_request": rid}
    question = json.loads(run(pasted(files["2"], msg, reads, as_json)))
    assert question == s.prepare(request, procedure, data_map, rid)
    answer = json.dumps(dsr_right_answer(question))
    body = json.loads(run(pasted(files["3"], msg, {**reads, "read_the_words": answer}, as_json)))
    assert body == s.save_body(request, procedure, data_map, s.check_answer(request, procedure, data_map, answer, rid))
    saved = client.post("/compliance/data-subject-requests/DSR-5604/assemblies", json=body, headers=H).json()
    reply = run(pasted(files["4"], msg, {**reads, "read_the_words": answer, "save_data_subject_assembly": saved}, as_json))
    assert reply == s.render_reply(request, procedure, data_map, s.check_answer(request, procedure, data_map, answer, rid), saved)
