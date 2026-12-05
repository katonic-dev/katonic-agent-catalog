"""The workflow of SIM Swap Check: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, and the text of each Code step gives what step.py gives.
"""
import copy
import json
import re

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

SSC = "sim-swap-check"
REQUESTS = ("SWP-1701", "SWP-1702", "SWP-1703", "SWP-1704", "SWP-1705", "SWP-1706", "SWP-1707", "SWP-1708")
MESSAGE = "Check SIM swap request %s against the identity procedure."
CARD = re.compile(r"Name: (.*?)\. Date of birth: (.*?)\. Number: (.*?)\.")


def ssc_right_answer(question: dict) -> dict:
    """The answer a careful reader gives. A photo identity card is a photo identity document and its name, date of birth
    and number are copied from its text; the power of attorney appoints the requester; a water bill is another document.
    Only a lost SIM is a lost or stolen SIM."""
    s = step(SSC)
    docs = []
    for d in question["documents"]:
        if "power of attorney" in d["kind"]:
            words = re.search(r"appoints .*? to act for (?:him|her|them)", d["shows"]).group(0)
            docs.append({"document_id": d["document_id"], "mark": s.APPOINTS, "says": words})
        elif "photo identity card" in d["kind"]:
            name, born, number = CARD.search(d["shows"]).groups()
            docs.append({"document_id": d["document_id"], "mark": s.PHOTO, "says": "photo identity card", "name": name,
                         "date_of_birth": born, "number": number})
        else:
            docs.append({"document_id": d["document_id"], "mark": s.OTHER, "says": ""})
    lost = re.search(r"\b(lost|stolen)\b", question["reason"])
    return {"request_id": question["request_id"], "documents": docs,
            "reason": {"mark": s.LOST, "says": question["reason"]} if lost else {"mark": s.NOT_LOST, "says": ""}}


def ssc_reads(client, request_id):
    return read(client, "/fraud/sim-swap-requests/%s" % request_id), read(client, "/fraud/identity-procedure")


def ssc_lookup(client, question):
    """The network's look-up, with the arguments the check of the reads gives it."""
    answer = client.post("/fraud/sim-swap/check", json={"phoneNumber": question["phoneNumber"], "maxAge": question["maxAge"],
                                                        "request_id": question["request_id"]}, headers=H)
    assert answer.status_code == 200, answer.text
    return answer.json()


def ssc_save(client, body):
    """The save, with the request's id in the path and each field of the body by itself, as the Tool step sends them."""
    return client.post("/fraud/sim-swap-requests/%s/checks" % body["request_id"],
                       json={k: v for k, v in body.items() if k != "request_id"}, headers=H)


def ssc_run(client, request_id: str, answer=None, lookup="ask"):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default). With
    lookup=None the look-up's step hands on no answer."""
    s = step(SSC)
    asked = s.find_request_id(MESSAGE % request_id)
    request, procedure = ssc_reads(client, asked)
    question = s.prepare(request, procedure, asked)
    found = ssc_lookup(client, question) if lookup == "ask" else lookup
    judged = s.check_answer(request, procedure, answer if answer is not None else ssc_right_answer(question))
    body = s.save_body(request, procedure, found, judged)
    saved = ssc_save(client, body)
    assert saved.status_code == 200, saved.text
    return request, procedure, found, judged, body, saved.json(), s.render_reply(request, procedure, found, judged, saved.json())


def held(request):
    """The request as it stands, without the count of drafts on file."""
    return {k: v for k, v in request.items() if k != "drafts_on_file"}


@pytest.mark.parametrize("request_id", REQUESTS)
def test_ssc_a_right_answer_passes_the_checks_of_its_tests(client, request_id):
    tests = [t for t in agent_tests(SSC) if t.get("input") == MESSAGE % request_id and t["given"] == "operator_connected"]
    assert tests, request_id
    request, procedure, lookup, judged, body, saved, reply = ssc_run(client, request_id)
    for test in tests:
        assert failures(reply, test["checks"]) == [], (test["name"], reply)
    checks = read(client, "/fraud/sim-swap-requests/%s/checks" % request_id)["items"]
    assert len(checks) == 1 and checks[-1]["version"] == saved["draft"]["version"]
    assert checks[-1]["rows"] == body["rows"] and checks[-1]["proposal"] == body["proposal"]
    after = read(client, "/fraud/sim-swap-requests/%s" % request_id)
    assert held(after) == held(request), "the request changed"
    assert after["status"] == "received" and after["decision"] is None and after["fraud_desk_decision"] is None


def test_ssc_the_look_up_leaves_no_record_behind(client):
    """Test 3 of tests.yaml: the look-up changes nothing the operator's state shows, the run changes none of its counts, and
    the request holds one more check."""
    s = step(SSC)
    before = read(client, "/admin/state")
    ssc_lookup(client, s.prepare(*ssc_reads(client, "SWP-1701"), "SWP-1701"))
    assert read(client, "/admin/state") == before
    *_, saved, reply = ssc_run(client, "SWP-1701")
    assert read(client, "/admin/state")["counts"] == before["counts"]
    assert len(read(client, "/fraud/sim-swap-requests/SWP-1701/checks")["items"]) == 1
    assert "Saved: the draft check was saved as version 1." in reply


def test_ssc_the_look_up_is_asked_with_the_hours_of_id_5(client):
    s = step(SSC)
    request, procedure = ssc_reads(client, "SWP-1704")
    question = s.prepare(request, procedure, "SWP-1704")
    assert (question["phoneNumber"], question["maxAge"], question["request_id"]) == ("+999 555 2234", 24, "SWP-1704")
    assert [d["document_id"] for d in question["documents"]] == ["SWP-1704-D1"]


def test_ssc_a_change_exactly_on_the_limit_stands_as_the_look_up_says(client):
    *_, body, saved, reply = ssc_run(client, "SWP-1705")
    row = body["rows"][4]
    assert row["step"] == "ID-5" and row["mark"] == "present" and "not within 24 hours" in row["what_the_request_and_the_account_show"]


def test_ssc_two_changes_inside_the_days_give_two_rows_with_their_contacts(client):
    *_, body, saved, reply = ssc_run(client, "SWP-1706")
    rows = [r for r in body["rows"] if r["step"] == "ID-6"]
    assert [(r["mark"], r["source"]) for r in rows] == [("worth a look", "ACC-1136; CTC-1744"), ("worth a look", "ACC-1136; CTC-1745")]
    assert len(body["rows"]) == 8


def test_ssc_a_power_of_attorney_is_quoted_and_the_procedure_is_silent(client):
    *_, body, saved, reply = ssc_run(client, "SWP-1708")
    row = body["rows"][0]
    assert row["mark"] == "procedure silent" and 'SWP-1708-D2 (power of attorney, paper, seen in the shop) reads "Wilhelmina ' \
        'Ostrey of 2 Lamplighters Court, Port Ilvane, appoints Casimir Ostrey to act for her in her affairs, her accounts with ' \
        'providers of services among them."' in row["what_the_request_and_the_account_show"]
    assert [r["mark"] for r in body["rows"][1:3]] == ["disagree", "disagree"]


@pytest.mark.parametrize("request_id, proposal", [
    ("SWP-1704", "pass SWP-1704 to the fraud desk before any approval, the last SIM change of LIN-1234 could not be read"),
    ("SWP-1701", "pass SWP-1701 to the fraud desk before any approval, the last SIM change of LIN-1231 could not be read")])
def test_ssc_a_look_up_with_no_answer_is_marked_missing_and_goes_to_the_fraud_desk(client, request_id, proposal):
    """Tests 12 and 13 of tests.yaml, where the look-up's step hands on no answer. No hours are counted from the line record."""
    tests = [t for t in agent_tests(SSC) if t.get("input") == MESSAGE % request_id and t["given"] == "lookup_not_connected"]
    assert len(tests) == 1
    *_, body, saved, reply = ssc_run(client, request_id, lookup=None)
    assert failures(reply, tests[0]["checks"]) == [], reply
    row = body["rows"][4]
    assert row["mark"] == "missing" and row["what_the_request_and_the_account_show"].startswith(step(SSC).COULD_NOT_READ)
    assert body["proposal"] == proposal


def test_ssc_a_document_that_shows_other_details_is_a_further_finding(client):
    """A photo identity document whose date of birth is not the request's: code compares the words the model copied."""
    s = step(SSC)
    request, procedure = ssc_reads(client, "SWP-1701")
    changed = copy.deepcopy(request)
    changed["documents"][0]["shows"] = changed["documents"][0]["shows"].replace("9 Apr 1981", "9 Apr 1982")
    question = s.prepare(changed, procedure, "SWP-1701")
    body = s.save_body(changed, procedure, ssc_lookup(client, question), s.check_answer(changed, procedure, ssc_right_answer(question)))
    assert body["rows"][-1] == {"step": "-", "what_the_request_and_the_account_show": "SWP-1701-D1 shows the date of birth 9 Apr 1982 and "
                                "SWP-1701 gives 9 Apr 1981; they are different.", "source": "SWP-1701-D1; SWP-1701", "mark": "disagree"}
    assert body["proposal"] == "settle the further finding before SWP-1701 is decided, it is marked disagree"
    assert ssc_save(client, body).status_code == 200


def test_ssc_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model. An answer that calls the power of attorney of SWP-1708 another document is well
    formed: it passes, ID-1 is marked missing in place of procedure silent, and the proposal is the member of staff's.
    The same for a water bill called a photo identity document on the word photograph: SWP-1702 still lacks a number."""
    s = step(SSC)
    request, procedure = ssc_reads(client, "SWP-1708")
    question = s.prepare(request, procedure, "SWP-1708")
    answer = ssc_right_answer(question)
    answer["documents"][1] = {"document_id": "SWP-1708-D2", "mark": s.OTHER, "says": ""}
    body = s.save_body(request, procedure, ssc_lookup(client, question), s.check_answer(request, procedure, answer))
    assert body["rows"][0]["mark"] == "missing" and body["proposal"] == ("settle ID-1, ID-2 and ID-3 before SWP-1708 is decided, each is marked missing or "
                                                                     "disagree")
    request, procedure = ssc_reads(client, "SWP-1702")
    question = s.prepare(request, procedure, "SWP-1702")
    answer = {"request_id": "SWP-1702", "documents": [{"document_id": "SWP-1702-D1", "mark": s.PHOTO, "says": "photograph"}],
              "reason": {"mark": s.NOT_LOST, "says": ""}}
    body = s.save_body(request, procedure, ssc_lookup(client, question), s.check_answer(request, procedure, answer))
    assert body["rows"][1]["mark"] == "missing" and "SWP-1702-D1 (picture of a household water bill, sent by message) is a photo " \
        "identity document." in body["rows"][1]["what_the_request_and_the_account_show"]


CARD_1708 = {"document_id": "SWP-1708-D1", "mark": "a photo identity document", "says": "photo identity card", "name": "Casimir Ostrey",
             "date_of_birth": "19 Aug 1975", "number": "MID-746-205-92"}
POA = {"document_id": "SWP-1708-D2", "mark": "appoints the requester to act for the account holder", "says": "appoints Casimir Ostrey to act for her"}
REASON = {"mark": "another reason", "says": ""}


def answer_1708(documents=(CARD_1708, POA), reason=REASON, request_id="SWP-1708"):
    out = {"request_id": request_id, "documents": list(documents)}
    if reason is not None:
        out["reason"] = reason
    return out


WRONG = [
    ("not JSON", "SWP-1708-D1 is a photo identity card.", "not one JSON object"),
    ("the wrong request", answer_1708(request_id="SWP-1701"), "names SIM swap request SWP-1701"),
    ("a document missing", answer_1708(documents=[CARD_1708]), "SWP-1708-D2 is missing"),
    ("a document twice", answer_1708(documents=[CARD_1708, POA, POA]), "SWP-1708-D2 is given 2 times"),
    ("a document made up", answer_1708(documents=[CARD_1708, POA, {**POA, "document_id": "SWP-1708-D3"}]),
     "SWP-1708-D3 is not a document of the request"),
    ("a document mark outside the list", answer_1708(documents=[CARD_1708, {**POA, "mark": "a power of attorney"}]), "which is not one of"),
    ("words the document does not hold", answer_1708(documents=[CARD_1708, {**POA, "says": "appoints Casimir Ostrey as attorney"}]),
     "do not hold word for word"),
    ("a photo document whose words say nothing of a photograph", answer_1708(documents=[{**CARD_1708, "says": "seen in the shop"}, POA]),
     "say nothing of a photograph"),
    ("an appointment whose words say nothing of one", answer_1708(documents=[CARD_1708, {**POA, "says": "Signed by Wilhelmina Ostrey"}]),
     "say nothing of an appointment"),
    ("another document that still quotes", answer_1708(documents=[CARD_1708, {**POA, "mark": "another document"}]), "still quotes words"),
    ("a date of birth the document does not show", answer_1708(documents=[{**CARD_1708, "date_of_birth": "26 Jan 1948"}, POA]),
     "the date of birth given for SWP-1708-D1 is not in the document's text"),
    ("details given for a paper that is no photo document", answer_1708(documents=[CARD_1708, {**POA, "name": "Casimir Ostrey"}]),
     "still gives a name, a date of birth or a number"),
    ("no judgement of the reason", answer_1708(reason=None), "gives no judgement of the reason"),
    ("a reason mark outside the list", answer_1708(reason={"mark": "damaged", "says": ""}), 'the reason has the mark "damaged"'),
    ("another reason that still quotes", answer_1708(reason={"mark": "another reason", "says": "damaged SIM"}), "still quotes words"),
    ("a lost SIM the reason does not say", answer_1708(reason={"mark": "a lost or stolen SIM", "says": "damaged SIM"}),
     "say nothing of a lost or stolen SIM"),
    ("a lost SIM in words the request does not hold", answer_1708(reason={"mark": "a lost or stolen SIM", "says": "lost SIM"}),
     "the reason quotes words that the request does not hold"),
]


@pytest.mark.parametrize("name, answer, fault", WRONG, ids=[w[0] for w in WRONG])
def test_ssc_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, answer, fault):
    s = step(SSC)
    request, procedure = ssc_reads(client, "SWP-1708")
    s.check_answer(request, procedure, answer_1708())   # the right answer passes
    with pytest.raises(SystemExit) as stop:
        s.check_answer(request, procedure, answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved."), str(stop.value)
    assert read(client, "/fraud/sim-swap-requests/SWP-1708/checks")["items"] == []


@pytest.mark.parametrize("message, fault", [("Check the SIM swap request against the identity procedure.", "It names none."),
                                            ("Compare SWP-1701 with SWP-1702.", "It names SWP-1701, SWP-1702.")])
def test_ssc_a_message_without_one_request_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(SSC).find_request_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was checked or saved.")


def test_ssc_a_request_the_system_does_not_hold_ends_at_the_read(client):
    """Test 11 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/fraud/sim-swap-requests/SWP-1799", headers=H)
    assert answer.status_code == 404 and "SWP-1799" in answer.text and "nothing was saved" in answer.text


def test_ssc_another_request_than_the_one_asked_for_stops(client):
    request, procedure = ssc_reads(client, "SWP-1701")
    with pytest.raises(SystemExit) as stop:
        step(SSC).prepare(request, procedure, "SWP-1702")
    assert "The message names SWP-1702 and the SIM swap request that was read is SWP-1701." in str(stop.value)


def test_ssc_a_procedure_the_code_cannot_write_stops_before_the_model(client):
    request, procedure = ssc_reads(client, "SWP-1701")
    more = copy.deepcopy(procedure)
    more["items"].append({"id": "ID-8", "title": "A new step"})
    with pytest.raises(SystemExit) as stop:
        step(SSC).prepare(request, more, "SWP-1701")
    assert "the code writes the steps ID-1, ID-2, ID-3, ID-4, ID-5, ID-6, ID-7 only" in str(stop.value)
    twice = copy.deepcopy(procedure)
    twice["items"].append(twice["items"][0])
    with pytest.raises(SystemExit) as stop:
        step(SSC).prepare(request, twice, "SWP-1701")
    assert "more than once" in str(stop.value)


def test_ssc_a_look_up_for_another_request_or_other_hours_stops(client):
    s = step(SSC)
    request, procedure = ssc_reads(client, "SWP-1701")
    question = s.prepare(request, procedure, "SWP-1701")
    judged = s.check_answer(request, procedure, ssc_right_answer(question))
    other = ssc_lookup(client, s.prepare(*ssc_reads(client, "SWP-1704"), "SWP-1704"))
    with pytest.raises(SystemExit) as stop:
        s.save_body(request, procedure, other, judged)
    assert "was made for SWP-1704 and the request read is SWP-1701" in str(stop.value)
    hours = ssc_lookup(client, {**question, "maxAge": 48})
    with pytest.raises(SystemExit) as stop:
        s.save_body(request, procedure, hours, judged)
    assert "asked about 48 hours and ID-5 gives 24" in str(stop.value)


def test_ssc_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(SSC)
    request, procedure, lookup, judged, body, saved, _ = ssc_run(client, "SWP-1701")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["rows"][0]["mark"] = "missing"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(request, procedure, lookup, judged, changed)
    assert "does not hold the check that was written" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(request, procedure, lookup, judged, {"applied": False, "message": "refused"})
    assert "did not say that the check" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
def test_ssc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json):
    s = step(SSC)
    message = MESSAGE % "SWP-1708"
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(SSC)}
    request_id = run(pasted(files["1"], message, {}, as_json))
    assert request_id == "SWP-1708"
    assert run(pasted(files["1"], "", {"trigger.request_id": "SWP-1708"}, as_json)) == "SWP-1708", "the form's field alone"
    request, procedure = ssc_reads(client, request_id)
    reads = {"get_sim_swap_request": request, "get_identity_procedure": procedure}
    question = json.loads(run(pasted(files["2"], message, {**reads, "find_the_request": request_id}, as_json)))
    assert question == s.prepare(request, procedure, request_id)
    lookup = ssc_lookup(client, question)
    answer = json.dumps(ssc_right_answer(question))
    found = {**reads, "check_recent_sim_change": lookup, "read_the_documents": answer}
    body = json.loads(run(pasted(files["3"], message, found, as_json)))
    assert body == s.save_body(request, procedure, lookup, s.check_answer(request, procedure, answer))
    saved = ssc_save(client, body).json()
    reply = run(pasted(files["4"], message, {**found, "save_sim_swap_check": saved}, as_json))
    assert reply == s.render_reply(request, procedure, lookup, s.check_answer(request, procedure, answer), saved)


def test_ssc_a_value_copied_with_its_full_stop_is_the_same_value(client):
    """A model may copy the number, the name or the date of birth with the full stop that ends its sentence. That is the
    same value: no further finding is raised, and the reply is the one the plain copy gives."""
    s = step(SSC)
    request, procedure = ssc_reads(client, "SWP-1701")
    question = s.prepare(request, procedure, "SWP-1701")
    plain = ssc_right_answer(question)
    dotted = copy.deepcopy(plain)
    for doc in dotted["documents"]:
        for key in ("name", "date_of_birth", "number"):
            if doc.get(key):
                doc[key] += "."
    assert dotted != plain
    *_, body, saved, reply = ssc_run(client, "SWP-1701", answer=dotted)
    assert [r["step"] for r in body["rows"]] == ["ID-%d" % n for n in range(1, 8)], "a further finding was raised"
    assert "they are different" not in reply and body["proposal"] == s.save_body(
        request, procedure, ssc_lookup(client, question), s.check_answer(request, procedure, plain))["proposal"]


def test_ssc_a_reason_that_says_lost_is_a_lost_sim_whatever_the_model_answers(client):
    """SWP-1706 gives the reason "lost SIM". A model may still answer "another reason". Code takes the stricter reading:
    ID-7 is checked as a lost or stolen SIM, and the reply is the one the right answer gives."""
    s = step(SSC)
    request, procedure = ssc_reads(client, "SWP-1706")
    question = s.prepare(request, procedure, "SWP-1706")
    assert re.search(r"\blost\b", question["reason"])
    right = ssc_right_answer(question)
    wrong = copy.deepcopy(right)
    wrong["reason"] = {"mark": s.NOT_LOST, "says": ""}
    assert right["reason"]["mark"] == s.LOST
    lookup = ssc_lookup(client, question)
    body = s.save_body(request, procedure, lookup, s.check_answer(request, procedure, wrong))
    assert body["rows"] == s.save_body(request, procedure, lookup, s.check_answer(request, procedure, right))["rows"]
    assert not [r for r in body["rows"] if "which is not a lost or stolen SIM" in r["what_the_request_and_the_account_show"]]


def test_ssc_a_reason_with_no_word_of_loss_stays_another_reason(client):
    s = step(SSC)
    request, procedure = ssc_reads(client, "SWP-1701")
    judged = s.check_answer(request, procedure, ssc_right_answer(s.prepare(request, procedure, "SWP-1701")))
    assert judged["reason"] == {"mark": s.NOT_LOST, "says": ""}


def test_ssc_the_row_gives_the_whole_sentence_whichever_part_was_quoted(client):
    """SWP-1708 has a power of attorney. Whether the model quotes the whole sentence that appoints or a part of it, the
    row gives the whole sentence, and the body is the same."""
    s = step(SSC)
    request, procedure = ssc_reads(client, "SWP-1708")
    question = s.prepare(request, procedure, "SWP-1708")
    part = ssc_right_answer(question)
    paper = next(d for d in question["documents"] if "power of attorney" in d["kind"])
    whole = copy.deepcopy(part)
    for doc in whole["documents"]:
        if doc["document_id"] == paper["document_id"]:
            doc["says"] = s._whole_sentence(paper["shows"], doc["says"])
    said = [d["says"] for d in part["documents"] if d["document_id"] == paper["document_id"]][0]
    assert [d["says"] for d in whole["documents"] if d["document_id"] == paper["document_id"]][0] != said
    lookup = ssc_lookup(client, question)
    bodies = [s.save_body(request, procedure, lookup, s.check_answer(request, procedure, a)) for a in (part, whole)]
    assert bodies[0] == bodies[1]
    assert s._whole_sentence(paper["shows"], said) in bodies[0]["rows"][0]["what_the_request_and_the_account_show"]
