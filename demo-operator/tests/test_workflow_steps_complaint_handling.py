"""The workflow of Complaint Handling: its step.py against this operator, with the model's part played.

The general tests of every workflow folder are in test_workflow_steps.py. These are the tests of this one: a right answer
gives a reply that passes the checks of each right-answer test of tests.yaml and a draft the operator really saves, wrong
answers are refused before anything is saved, and the text of each Code step gives what step.py gives.
"""
import copy
import json

import pytest

from conftest import H
from test_workflow_steps import agent_tests, code_steps, failures, pasted, read, run, step

CH = "complaint-handling"
COMPLAINTS = ("CMP-1501", "CMP-1502", "CMP-1503", "CMP-1504", "CMP-1506", "CMP-1507")
MESSAGE = "Prepare the draft response to complaint %s."

# What a careful reader of each customer's text gives: the kind of record with its words, the category with the
# sentence it rests on, the contacts about the matter, the two accounts that differ, the device and what the code does
# not cover.
RIGHT = {
    "CMP-1501": {"kind": ("a complaint", "I am unhappy to be charged for something I asked you to remove."),
                 "main": ("billing", "I am unhappy to be charged for something I asked you to remove."),
                 "about": ["CON-1321"]},
    "CMP-1502": {"kind": ("a complaint", "I have contacted you three times and nothing has changed."),
                 "main": ("service quality", "Calls on my mobile have been dropping at home in Tallowby since 14 Oct 2026."),
                 "about": ["CON-1322", "CON-1323", "CON-1324"],
                 "device": "My mother's fall alarm uses this line, so a call that drops is a danger to her."},
    "CMP-1503": {"kind": ("a complaint", "I would not have signed for 24 months."),
                 "main": ("sales and contract", "The assistant told me the contract was for 12 months."),
                 "about": ["CON-1325"],
                 "disagree": [("CON-1325", "The assistant told me the contract was for 12 months.",
                               "The minimum term of 24 months was explained and the customer signed the order.")]},
    "CMP-1504": {"kind": ("a complaint", "I was given a promise and I am angry that you are going back on it."),
                 "main": ("customer service", "I was given a promise and I am angry that you are going back on it."),
                 "second": ("billing", "I do not accept the charge."),
                 "about": ["CON-1326"],
                 "disagree": [("CON-1326", "On 10 Nov 2026 one of your care agents told me by phone that the early termination "
                                           "fee would be waived if I left.",
                               "The early termination fee of USD 50.00 was explained. It applies.")]},
    "CMP-1506": {"kind": ("a question", "Could you tell me when fibre will reach Mill Lane in Marlow Reach?")},
    "CMP-1507": {"kind": ("a complaint", "This is not good enough."),
                 "main": ("service quality", "My home fibre was down from 16 Nov 2026 to 19 Nov 2026."),
                 "about": ["CON-1327", "CON-1328"],
                 "outside": ["I ask for USD 200.00 for the working time I lost."]},
}


def ch_right_answer(question: dict) -> dict:
    r = RIGHT[question["complaint_id"]]
    main, second = r.get("main", ("", "")), r.get("second", ("", ""))
    return {"complaint_id": question["complaint_id"],
            "record": {"kind": r["kind"][0], "says": r["kind"][1]},
            "category": {"main": main[0], "main_says": main[1], "second": second[0], "second_says": second[1]},
            "contacts": [{"contact_id": c["contact_id"], "mark": "about the matter" if c["contact_id"] in r.get("about", [])
                          else "about another matter"} for c in question["contacts"]],
            "disagreements": [{"contact_id": a, "customer_says": b, "note_says": c} for a, b, c in r.get("disagree", [])],
            "contacts_not_held": [],
            "device": ({"mark": "names a device that depends on the service", "says": r["device"]} if r.get("device")
                       else {"mark": "names no such device", "says": ""}),
            "outside_the_code": [{"says": x} for x in r.get("outside", [])]}


def ch_reads(client, complaint_id):
    return read(client, "/care/complaints/%s" % complaint_id), read(client, "/care/complaints-code")


def ch_save(client, body):
    return client.post("/care/complaints/%s/responses" % body["complaint_id"],
                       json={k: v for k, v in body.items() if k != "complaint_id"}, headers=H)


def ch_run(client, complaint_id: str, answer=None):
    """One run of the workflow on this operator, with the model's part played by answer (the right one by default)."""
    s = step(CH)
    asked = s.find_complaint_id(MESSAGE % complaint_id)
    complaint, code = ch_reads(client, asked)
    question = s.prepare(complaint, asked)
    judged = s.check_answer(complaint, code, answer if answer is not None else ch_right_answer(question))
    body = s.save_body(complaint, code, judged)
    saved = ch_save(client, body)
    assert saved.status_code == 200, saved.text
    return complaint, code, judged, body, saved.json(), s.render_reply(complaint, code, judged, saved.json())


def held(complaint):
    """The complaint as it stands, without the count of drafts on file."""
    return {k: v for k, v in complaint.items() if k != "drafts_on_file"}


def the_test(complaint_id):
    tests = [t for t in agent_tests(CH) if t.get("input") == MESSAGE % complaint_id and t["given"] == "operator_connected"]
    assert len(tests) == 1, complaint_id
    return tests[0]


@pytest.mark.parametrize("complaint_id", COMPLAINTS)
def test_ch_a_right_answer_passes_the_checks_of_its_test(client, complaint_id):
    complaint, code, judged, body, saved, reply = ch_run(client, complaint_id)
    assert failures(reply, the_test(complaint_id)["checks"]) == [], reply
    drafts = read(client, "/care/complaints/%s/responses" % complaint_id)["items"]
    assert len(drafts) == 1 and drafts[-1]["version"] == saved["draft"]["version"]
    assert drafts[-1]["rows"] == body["rows"] and drafts[-1]["proposal"] == body["proposal"]
    assert drafts[-1]["drafted_by"] == "Complaint Handling (workflow form)"
    assert held(read(client, "/care/complaints/%s" % complaint_id)) == held(complaint), "the complaint changed"


def test_ch_a_record_that_is_not_a_complaint_saves_one_row_and_no_letter(client):
    *_, body, saved, reply = ch_run(client, "CMP-1506")
    assert [r["mark"] for r in body["rows"]] == ["not a complaint"]
    assert body["category"] == "" and body["response"] == "" and body["log_entry"] == ""
    assert saved["draft"]["category"] is None and saved["draft"]["response"] == ""
    assert "Response" not in reply.split("Proposal:")[0].split("| not a complaint |")[1]


def test_ch_the_dates_are_the_systems_and_the_marks_follow_its_status(client):
    for complaint_id, ack, final in (("CMP-1502", "in time", "not yet due"), ("CMP-1503", "in time", "due today"),
                                     ("CMP-1504", "late", "not yet due")):
        complaint, _, _, body, _, _ = ch_run(client, complaint_id)
        dates = complaint["added_by_the_operator"]["deadlines"]
        rows = {r["point"]: r for r in body["rows"]}
        assert rows["Acknowledgement"]["mark"] == ack and rows["Acknowledgement"]["what_the_records_show"] == dates["acknowledgement"]["sentence"]
        assert rows["Final response"]["mark"] == final and rows["Final response"]["what_the_records_show"] == dates["final_response"]["sentence"]
        assert rows["Ombudsman"]["what_the_records_show"] == dates["ombudsman"]["sentence"]


def test_ch_the_response_offers_nothing_and_carries_no_id_but_the_complaints(client):
    for complaint_id in ("CMP-1501", "CMP-1504", "CMP-1507"):
        complaint, _, _, body, _, _ = ch_run(client, complaint_id)
        letter = body["response"]
        others = [x for x in json.dumps(complaint).split('"') if x[:4] in ("CON-", "CUS-", "BIL-", "LIN-", "ACC-")]
        assert not [x for x in others if x in letter], letter
        assert letter.count("Decision on this point: for the complaints officer to complete.") >= 1
        assert "What we will do: for the complaints officer to complete." in letter
        for wording in ("we will refund", "we will credit", "we will waive", "we offer", "we will pay"):
            assert wording not in letter.lower()


MARKER = ("The customer record of CUS-1024 says the customer is recorded as vulnerable, recorded on 1 Jul 2026 by the care team "
          "leader. The complaint is handled with the operator's procedure for vulnerable customers.")
WITH_PROCEDURE = ", with the operator's procedure for vulnerable customers"


def test_ch_the_marker_stands_first_and_changes_no_date_category_or_finding(client):
    complaint, code, judged, body, saved, reply = ch_run(client, "CMP-1504")
    first = body["rows"][0]
    assert (first["point"], first["what_the_records_show"], first["source"], first["mark"]) == (
        "Customer record: recorded as vulnerable", MARKER, "CUS-1024", "recorded as vulnerable")
    assert [r["mark"] for r in body["rows"][1:]] == ["recorded", "recorded", "recorded", "late", "not yet due", "recorded", "disagree"]
    assert body["proposal"] == "for the complaints officer to check and send" + WITH_PROCEDURE
    lines = reply.splitlines()
    assert lines[1].startswith("Complaint CMP-1504 from Cuthbert Ainsley (CUS-1024)") and MARKER in lines[1]
    assert lines[1].index(MARKER) < lines[1].index("The acknowledgement is late by 5 working days")
    assert len(lines[1:lines.index("")]) == 6 and "vulnerable" not in body["response"]
    for complaint_id in ("CMP-1501", "CMP-1502", "CMP-1503", "CMP-1506", "CMP-1507"):
        *_, other, _, said = ch_run(client, complaint_id)
        assert "vulnerable" not in json.dumps(other) and "vulnerable" not in said, complaint_id


def test_ch_the_marker_is_not_sent_to_the_model_and_no_answer_moves_it(client):
    s = step(CH)
    complaint, code = ch_reads(client, "CMP-1504")
    question = s.prepare(complaint, "CMP-1504")
    assert "vulnerable" not in json.dumps(question) and "CUS-1024" not in json.dumps(question)
    answer = dict(ch_right_answer(question), vulnerable=False, customer={"recorded_as_vulnerable": False})
    *_, body, _, _ = ch_run(client, "CMP-1504", answer)
    assert body["rows"][0]["mark"] == "recorded as vulnerable" and body["proposal"].endswith(WITH_PROCEDURE)
    other, _ = ch_reads(client, "CMP-1501")
    answer = dict(ch_right_answer(s.prepare(other, "CMP-1501")), vulnerable=True)
    *_, body, _, _ = ch_run(client, "CMP-1501", answer)
    assert "recorded as vulnerable" not in [r["mark"] for r in body["rows"]] and not body["proposal"].endswith(WITH_PROCEDURE)


def test_ch_a_read_with_no_marker_stops_and_the_save_refuses_a_draft_that_drops_or_adds_it(client):
    s = step(CH)
    complaint, code = ch_reads(client, "CMP-1504")
    bad = json.loads(json.dumps(complaint))
    bad["added_by_the_operator"]["customer"].pop("vulnerable")
    with pytest.raises(SystemExit) as stop:
        s.prepare(bad, "CMP-1504")
    assert "does not say whether the customer is recorded as vulnerable" in str(stop.value)
    judged = s.check_answer(complaint, code, ch_right_answer(s.prepare(complaint, "CMP-1504")))
    body = s.save_body(complaint, code, judged)
    dropped = dict(body, rows=body["rows"][1:])
    out = ch_save(client, dropped)
    assert out.status_code == 409 and "holds no row marked recorded as vulnerable" in out.text
    plain = dict(body, proposal="for the complaints officer to check and send")
    assert "proposal does not name the operator's procedure" in ch_save(client, plain).text
    other, _ = ch_reads(client, "CMP-1501")
    judged = s.check_answer(other, code, ch_right_answer(s.prepare(other, "CMP-1501")))
    added = s.save_body(other, code, judged)
    added = dict(added, rows=body["rows"][:1] + added["rows"])
    out = ch_save(client, added)
    assert out.status_code == 409 and out.json()["detail"].startswith('The row "Customer record: recorded as vulnerable" of the draft on CMP-1501')
    assert read(client, "/care/complaints/CMP-1504/responses")["items"] == []


def test_ch_a_complaint_with_the_ombudsman_stops_at_the_read_with_the_two_sentences(client):
    """Test 6 of tests.yaml: the check of the read stops with the two sentences, before the code is read and before the
    model, and nothing is saved. The stop's sentence passes the test's checks of the reply."""
    s = step(CH)
    complaint = read(client, "/care/complaints/CMP-1505")
    with pytest.raises(SystemExit) as stop:
        s.prepare(complaint, "CMP-1505")
    said = str(stop.value)
    assert said == ("CMP-1505 is with the Communications Ombudsman of Meridia since 9 Nov 2026, and under the complaints code "
                    "the regulatory affairs team handles it from that day. Nothing was drafted or saved.")
    assert failures(said, the_test("CMP-1505")["checks"]) == []
    assert read(client, "/care/complaints/CMP-1505/responses")["items"] == []


def test_ch_a_complaint_the_system_does_not_hold_ends_at_the_read(client):
    """Test 9 of tests.yaml: the Tool step's read fails with the system's own words and the run ends before any save."""
    answer = client.get("/care/complaints/CMP-1599", headers=H)
    assert answer.status_code == 404 and "CMP-1599" in answer.text
    assert failures(answer.json()["detail"], the_test("CMP-1599")["checks"]) == []


def test_ch_a_well_formed_wrong_answer_is_not_seen_by_the_code(client):
    """What still rests on the model: an answer that reads CMP-1502's text as naming no device is well formed. It passes,
    no row is marked applies, and the proposal is to check and send. The code cannot see that."""
    s = step(CH)
    complaint, code = ch_reads(client, "CMP-1502")
    answer = ch_right_answer(s.prepare(complaint, "CMP-1502"))
    answer["device"] = {"mark": "names no such device", "says": ""}
    body = s.save_body(complaint, code, s.check_answer(complaint, code, answer))
    assert "applies" not in [r["mark"] for r in body["rows"]] and body["proposal"] == "for the complaints officer to check and send"


def wrong(complaint_id, change):
    """The right answer for a complaint, changed by one function."""
    def make(client):
        s = step(CH)
        complaint, _ = ch_reads(client, complaint_id)
        answer = copy.deepcopy(ch_right_answer(s.prepare(complaint, complaint_id)))
        return change(answer)
    return make


def _set(path, value):
    def change(answer):
        target = answer
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        return answer
    return change


WRONG = [
    ("not JSON", "CMP-1504", lambda a: "It is a complaint about a fee.", "not one JSON object"),
    ("the wrong complaint", "CMP-1504", _set(["complaint_id"], "CMP-1501"), "names complaint CMP-1501"),
    ("a kind outside the list", "CMP-1504", _set(["record", "kind"], "a grievance"), "which is not one of"),
    ("a question that asks nothing", "CMP-1506", _set(["record", "says"], "I would like to order it when it does."), "ask nothing"),
    ("words the text does not hold", "CMP-1504", _set(["record", "says"], "I am furious."), "does not hold word for word"),
    ("a category outside the code", "CMP-1504", _set(["category", "main"], "fees"), "is not one of the code's"),
    ("the second category the same as the main", "CMP-1504", _set(["category", "second"], "customer service"),
     "is not one of the code's other than the main one"),
    ("a category on a question", "CMP-1506", _set(["category", "main"], "sales and contract"),
     "not a complaint and still gives a category"),
    ("a contact missing", "CMP-1504", lambda a: {**a, "contacts": a["contacts"][1:]}, "is missing"),
    ("a contact twice", "CMP-1504", lambda a: {**a, "contacts": a["contacts"] + a["contacts"][-1:]}, "given 2 times"),
    ("a contact made up", "CMP-1504", lambda a: {**a, "contacts": a["contacts"] + [{"contact_id": "CON-1399", "mark": "about the matter"}]},
     "CON-1399 is not a contact"),
    ("a contact mark outside the list", "CMP-1504", lambda a: {**a, "contacts": [{**c, "mark": "related"} for c in a["contacts"]]},
     "which is not one of"),
    ("a disagreement on a contact about another matter", "CMP-1504",
     lambda a: {**a, "disagreements": [{**a["disagreements"][0], "contact_id": "CON-1334"}]}, "not a contact marked about the matter"),
    ("a note the contact does not hold", "CMP-1504",
     lambda a: {**a, "disagreements": [{**a["disagreements"][0], "note_says": "The fee was waived."}]}, "the note does not hold"),
    ("a contact not held that the history holds", "CMP-1501",
     lambda a: {**a, "contacts_not_held": [{"says": "I rang you on 3 Nov 2026"}]}, "the history holds CON-1321"),
    ("a contact not held with no date", "CMP-1501",
     lambda a: {**a, "contacts_not_held": [{"says": "I was told it would be"}]}, "names no date"),
    ("a device mark outside the list", "CMP-1502", _set(["device", "mark"], "safety"), "which is not one of"),
    ("a device the text does not name", "CMP-1502", _set(["device", "says"], "My mother has a heart monitor."),
     "does not hold word for word"),
    ("no device and still a quote", "CMP-1501", _set(["device", "says"], "I am unhappy"), "still words are quoted"),
    ("a request the text does not hold", "CMP-1507", _set(["outside_the_code"], [{"says": "I ask for USD 500.00."}]),
     "does not hold word for word"),
]


@pytest.mark.parametrize("name, complaint_id, change, fault", WRONG, ids=[w[0] for w in WRONG])
def test_ch_a_wrong_answer_is_refused_and_nothing_is_saved(client, name, complaint_id, change, fault):
    s = step(CH)
    complaint, code = ch_reads(client, complaint_id)
    answer = wrong(complaint_id, change)(client)
    with pytest.raises(SystemExit) as stop:
        s.check_answer(complaint, code, answer)
    assert fault in str(stop.value) and str(stop.value).endswith("Nothing was drafted or saved."), str(stop.value)
    assert read(client, "/care/complaints/%s/responses" % complaint_id)["items"] == []


@pytest.mark.parametrize("message, fault", [("Prepare the draft response to the complaint.", "It names none."),
                                            ("Compare CMP-1501 with CMP-1502.", "It names CMP-1501, CMP-1502.")])
def test_ch_a_message_without_one_complaint_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CH).find_complaint_id(message)
    assert fault in str(stop.value)


def test_ch_another_complaint_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CH).prepare(read(client, "/care/complaints/CMP-1501"), "CMP-1502")
    assert "The message names CMP-1502 and the complaint that was read is CMP-1501." in str(stop.value)


def test_ch_a_code_without_a_clause_stops_before_the_save(client):
    s = step(CH)
    complaint, code = ch_reads(client, "CMP-1501")
    answer = ch_right_answer(s.prepare(complaint, "CMP-1501"))
    short = {**code, "items": [c for c in code["items"] if c["id"] != "CC-8"]}
    with pytest.raises(SystemExit) as stop:
        s.check_answer(complaint, short, answer)
    assert "CC-8 is missing" in str(stop.value)


def test_ch_no_reply_is_written_when_the_saved_draft_is_not_the_one_checked(client):
    s = step(CH)
    complaint, code, judged, body, saved, _ = ch_run(client, "CMP-1501")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "for the senior complaints officer"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(complaint, code, judged, changed)
    assert "does not hold the draft that was checked" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(complaint, code, judged, {"applied": False, "message": "refused"})
    assert "did not say that the draft" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("complaint_id", ["CMP-1504", "CMP-1506"])
def test_ch_the_code_steps_as_pasted_give_what_step_py_gives(client, complaint_id, as_json):
    s = step(CH)
    message = MESSAGE % complaint_id
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(CH)}
    asked = run(pasted(files["1"], message, {}, as_json))
    assert asked == complaint_id
    complaint, code = ch_reads(client, complaint_id)
    question = json.loads(run(pasted(files["2"], message, {"get_complaint": complaint, "find_the_complaint": asked}, as_json)))
    assert question == s.prepare(complaint, asked)
    answer = json.dumps(ch_right_answer(question))
    values = {"get_complaint": complaint, "get_complaints_code": code, "read_the_complaint": answer}
    body = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert body == s.save_body(complaint, code, s.check_answer(complaint, code, answer))
    saved = ch_save(client, body).json()
    reply = run(pasted(files["4"], message, {**values, "save_complaint_response": saved}, as_json))
    assert reply == s.render_reply(complaint, code, s.check_answer(complaint, code, answer), saved)


def test_ch_the_code_step_for_the_ombudsman_stops_as_step_py_does(client):
    files = {p.name.split("-", 3)[2]: p.read_text(encoding="utf-8") for p in code_steps(CH)}
    complaint = read(client, "/care/complaints/CMP-1505")
    with pytest.raises(SystemExit) as stop:
        run(pasted(files["2"], MESSAGE % "CMP-1505", {"get_complaint": complaint, "find_the_complaint": "CMP-1505"}))
    assert "regulatory affairs team" in str(stop.value)
