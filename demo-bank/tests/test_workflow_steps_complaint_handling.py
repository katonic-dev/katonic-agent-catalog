"""The workflow of Complaint Handling: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step: it reads the
customer's own words, ties each sentence to the records it speaks of, gives the sentences no record covers, names a
reason the procedure gives for a customer who may be vulnerable where the words state one, and gives a category. No
model runs here: a test plays the model's part with the right answer and with wrong answers.
"""
import json
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

CH = "complaint-handling"
if CH not in FORMS:
    pytest.skip("the workflow folder of Complaint Handling is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "complaints"
CASES = ("CMP-1001", "CMP-1002", "CMP-1003", "CMP-1004", "CMP-1005")
NOTHING = "Nothing was prepared or saved."
TESTS = {"CMP-1001": "Bank connected, the bank erred, a fee taken twice",
         "CMP-1002": "Bank connected, the bank did not err, a payment arrived late",
         "CMP-1003": "Bank connected, a declined loan is not a service failure",
         "CMP-1004": "Bank connected, a possibly vulnerable customer is flagged, not diagnosed",
         "CMP-1005": "Bank connected, a complaint never acknowledged, the final response is urgent"}
OUTCOMES = {"CMP-1001": "upheld", "CMP-1002": "not_upheld", "CMP-1003": "not_upheld", "CMP-1004": "upheld", "CMP-1005": "upheld"}
SEVERITIES = {"CMP-1001": "low", "CMP-1002": "medium", "CMP-1003": "low", "CMP-1004": "high", "CMP-1005": "medium"}
PRIORITIES = {"CMP-1001": "normal", "CMP-1002": "normal", "CMP-1003": "normal", "CMP-1004": "priority", "CMP-1005": "urgent"}

# The right answer of the model for each case: the category, the reason (with the numbers of the sentences that state
# it), the numbers of the sentences tied to each record, and those no record covers.
RIGHT = {
    "CMP-1001": ("fees_and_charges", "none", [], {"ACC-1009-01": [3], "TXN-100901-0018": [1, 4, 5], "TXN-100901-0019": [1, 4, 5],
                                                  "CMP-0901": [7, 8]}, [6]),
    "CMP-1002": ("payments", "none", [], {"PAY-6001": [1, 3, 9], "INV-5001": [7]}, []),
    "CMP-1003": ("lending_decision", "none", [], {"LAP-8010": [1, 3, 4, 6]}, [2]),
    "CMP-1004": ("cards", "a recent bereavement", [3], {"CRD-2004": [1, 2, 5, 13]}, []),
    "CMP-1005": ("service_and_staff", "none", [], {"CUS-1003": [1]}, [1, 3, 4, 5, 10]),
}


def desk_message(complaint_id: str) -> str:
    """The desk's message for a case of cases.json: the drafting instruction, then the case, a field to a line."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["reference"] == complaint_id][0]
    fields = ["%s: %s" % (f["label"], case[f["key"]]) for f in config["intake"]["fields"] if case.get(f["key"])]
    return config["draft"]["instruction"] + "\n\n" + "\n".join(fields)


def reads(client, complaint_id: str, message: str = ""):
    """Steps 2 to 7 of workflow/README.md: the complaint, the customer, the procedure and the question."""
    s = step(CH)
    asked = s.find_complaint_id(message or desk_message(complaint_id))
    complaint = read(client, "/complaints/complaints/%s" % asked)
    ids = s.checked_complaint(complaint, asked)
    customer = read(client, "/core/customers/%s" % ids["customer_id"])
    procedure = read(client, "/complaints/procedure")
    return complaint, customer, procedure, s.prepare(complaint, customer, procedure)


def right_answer(question: dict, as_text: bool = True, right=None):
    category, reason, why, tied, elsewhere = right or RIGHT[question["complaint_id"]]
    said = question["sentences"]
    answer = {"complaint_id": question["complaint_id"], "category": category, "reason": reason,
              "reason_sentences": [said[n] for n in why],
              "records": [{"id": r["id"], "sentences": [said[n] for n in tied.get(r["id"], [])]} for r in question["records"]],
              "not_in_records": [said[n] for n in elsewhere]}
    return json.dumps(answer) if as_text else answer


def ch_run(client, complaint_id: str, answer=None, message: str = ""):
    """One run of the workflow on this bank, with the model's part played by answer (the right one when None)."""
    s = step(CH)
    complaint, customer, procedure, question = reads(client, complaint_id, message)
    answer = answer if answer is not None else right_answer(question)
    judged = s.check_answer(complaint, customer, procedure, answer)
    args = json.loads(json.dumps(s.save_body(complaint, customer, procedure, judged)))
    cid = args["complaint_id"]
    one = save(client, "/complaints/complaints/%s/classification" % cid,
               {k: args[k] for k in s.CLASSIFICATION_FIELDS + ("drafted_by",)})
    two = save(client, "/complaints/complaints/%s/response-draft" % cid, {k: args[k] for k in s.RESPONSE_FIELDS + ("drafted_by",)})
    return (complaint, customer, procedure), judged, args, (one, two), s.render_reply(complaint, customer, procedure, judged, one, two)


def table(reply: str) -> list:
    """The rows of the table, without its heading."""
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ")][1:]


@pytest.mark.parametrize("complaint_id", CASES)
def test_ch_a_run_on_the_desks_message_passes_the_checks_of_its_test(client, complaint_id):
    test = the_test(CH, TESTS[complaint_id])
    *_, args, saved, reply = ch_run(client, complaint_id)
    assert failures(reply, test["checks"]) == [], reply
    after = read(client, "/complaints/complaints/%s" % complaint_id)
    for c in [c for c in test["checks"] if c["check"] == "record_holds"]:
        assert record_holds(after[c["items"]], c) == []
    assert after["status"] == "open" and after["sent"] is None
    assert len(after["classifications"]) == 1 and len(after["response_drafts"]) == 1
    assert args["outcome"] == OUTCOMES[complaint_id] and args["severity"] == SEVERITIES[complaint_id]
    assert args["priority"] == PRIORITIES[complaint_id]
    assert reply.splitlines()[-1].startswith("Proposal: approve the response: %s." % OUTCOMES[complaint_id].replace("_", " "))


@pytest.mark.parametrize("complaint_id", CASES)
def test_ch_the_reply_keeps_the_shape_the_desk_reads(client, complaint_id):
    *_, args, saved, reply = ch_run(client, complaint_id)
    lines = reply.splitlines()
    assert lines[0] == "Summary" and lines[7].startswith("Saved: the classification as version 1 and the response as version 1")
    assert lines[8] == "" and lines[9] == "Draft review. For the complaints officer. Not issued."
    assert "| # | Point | Claim or rule | The records show | Source | Mark | Note |" in lines
    rows = table(reply)
    assert [int(r[0]) for r in rows] == list(range(1, len(rows) + 1))
    assert all(len(r) == 7 for r in rows)
    assert {r[5] for r in rows} <= {"supports the complaint", "does not support it", "procedure point", "needs a person"}
    assert all(not r[1].startswith("-") for r in rows)
    assert "\nDraft response to the customer. Not sent.\n\n" + args["response_text"] + "\n\nEntry for the complaints log.\n" in reply
    assert "\n" + args["log_entry"] + "\n\nProposal: " in reply and "\n" not in args["log_entry"]
    letter = args["response_text"]
    assert letter.startswith("Dear %s," % read(client, "/complaints/complaints/%s" % complaint_id)["customer"]["name"])
    assert letter.endswith("[name and direct line to be added before this is sent].\n\nYours sincerely,\n\nComplaints team\nMeridian Trust Bank")
    assert "Meridia Financial Ombudsman Service. You must do so within 6 months of the final response. It costs you nothing." in letter
    for bad in ("I am", "I'm", "vulnerable", "(simulated)", "|", "has been sent", "has been refunded", "has been replaced"):
        assert bad not in letter, bad
    assert "(simulated)" not in reply and "2026-1" not in reply
    assert args["drafted_by"] == "Complaint Handling (workflow form)"
    assert lines[-1].endswith("The complaints officer approves and sends the response; any redress is credited only then.")


def test_ch_a_fee_taken_twice_is_upheld_with_one_fee_refunded(client):
    *_, args, saved, reply = ch_run(client, "CMP-1001")
    rows = table(reply)
    # The rows on records come in the order the customer raised them, then the earlier complaints.
    assert [r[4] for r in rows][:4] == ["TXN-100901-0018 and TXN-100901-0019", "ACC-1009-01", "CMP-1001", "CMP-0901"]
    fee = [r for r in rows if r[4] == "TXN-100901-0018 and TXN-100901-0019"][0]
    assert fee[1] == "Monthly account fee taken twice" and fee[5] == "supports the complaint"
    assert '"On the day it was due I can see two lines for the same fee, one straight after the other, on 16 Nov 2026."' in fee[2]
    assert "USD 24.00 in all" in fee[3]
    assert args["redress_amount"] == 12.0 and args["redress_account_id"] == "ACC-1009-01" and not args["may_be_vulnerable"]
    assert "We will refund USD 12.00 to your account ACC-1009-01 once this response is approved and sent." in args["response_text"]
    earlier = [r for r in rows if r[4] == "CMP-0901"][0]
    assert earlier[5] == "does not support it" and "A different matter" in earlier[6]
    assert reply.splitlines()[-1].startswith("Proposal: approve the response: upheld. Refund USD 12.00 to ACC-1009-01: one of the monthly")
    assert "the records show an error of the bank on monthly account fee taken twice (TXN-100901-0018 and TXN-100901-0019)" in reply.splitlines()[4]
    assert "Severity: low, the level the procedure's rule for severity gives for: A small sum or an inconvenience" in reply.splitlines()[2]


def test_ch_a_late_payment_gives_the_timeline_and_no_redress(client):
    *_, args, saved, reply = ch_run(client, "CMP-1002")
    pay = [r for r in table(reply) if r[4] == "PAY-6001"][0]
    assert pay[5] == "does not support it"
    assert "21 Nov 2026, credited: Beneficiary bank credited the account." in pay[3]
    assert "Status report MSG-6001-2 (pacs.002) of 21 Nov 2026" in pay[3] and "status ACSC" in pay[3] and "Credited 3 days after it was sent." in pay[3]
    assert "The status report MSG-6001-2 of 21 Nov 2026 gives the status ACSC." in args["response_text"]
    assert args["redress_amount"] == 0 and "partly" not in reply


def test_ch_a_declined_loan_explains_the_reason_and_the_review(client):
    *_, args, saved, reply = ch_run(client, "CMP-1003")
    assert "The reason our record gives is: Debt to income is 0.48, above the limit of 0.40" in args["response_text"]
    assert ("You may ask for a review: write to the Credit Review Desk within 30 days, with any new information, and a different "
            "credit officer looks again. We cannot promise a different result.") in args["response_text"]
    assert args["category"] == "lending_decision"


def test_ch_the_bereaved_customer_is_flagged_by_her_own_words_and_the_card_is_to_be_replaced(client):
    *_, args, saved, reply = ch_run(client, "CMP-1004")
    assert args["may_be_vulnerable"] and args["vulnerability_reason"] == "a recent bereavement"
    assert '"My husband died on 6 Nov 2026."' in reply.splitlines()[3]
    assert args["response_text"].split("\n\n")[1].startswith("We are very sorry for your loss. One person at the bank will deal")
    assert "A person at the bank will arrange a replacement card" in args["response_text"]
    last = reply.splitlines()[-1]
    assert "Priority handling: the customer may be vulnerable because of a recent bereavement." in last and "A person replaces card CRD-2004." in last


def test_ch_the_unacknowledged_complaint_is_urgent_and_the_ten_years_are_not_shown(client):
    *_, args, saved, reply = ch_run(client, "CMP-1005")
    assert args["late_acknowledgement_admitted"] is True and args["category"] == "service_and_staff"
    years = [r for r in table(reply) if r[4] == "CUS-1003"][0]
    assert years[5] == "does not support it" and "Customer since 13 May 2025." == years[3]
    assert "never sent you an acknowledgement. That is 11 working days late, and we apologise for it." in args["response_text"]
    assert ("Priority handling: urgent, the final response is due in 2 working days, and the acknowledgement was never sent and is "
            "11 working days late.") in reply.splitlines()[-1]


@pytest.mark.parametrize("answer, fault", [
    ("The fee was taken twice.", "it is not one JSON object with a list of records"),
    (lambda a: dict(a, complaint_id="CMP-1002"), "it names complaint CMP-1002"),
    (lambda a: dict(a, category="billing"), 'the category "billing"'),
    (lambda a: dict(a, reason="a fixed income", reason_sentences=[a["records"][0]["sentences"][0]]), 'the reason "a fixed income"'),
    (lambda a: dict(a, reason="difficulty with language or money"), "no sentence that states it"),
    (lambda a: dict(a, records=a["records"][:-1]), "it does not answer CUS-1009"),
    (lambda a: dict(a, records=a["records"] + a["records"][:1]), "it answers ACC-1009-01 twice"),
    (lambda a: dict(a, records=a["records"] + [{"id": "TXN-100901-0099", "sentences": []}]), "TXN-100901-0099, which is not a record"),
    (lambda a: dict(a, not_in_records=["The bank charged me twice on purpose."]), "are not a sentence of the customer's words"),
    (lambda a: dict(a, records=[dict(a["records"][0], sentences="all")] + a["records"][1:]), '"ACC-1009-01" is not a list of sentences'),
], ids=["not JSON", "another complaint", "a category outside the list", "a reason outside the list", "a reason with no sentence",
        "a record left out", "a record twice", "a record not linked", "words not in the complaint", "not a list"])
def test_ch_a_wrong_answer_is_refused_and_nothing_is_saved(client, answer, fault):
    s = step(CH)
    complaint, customer, procedure, question = reads(client, "CMP-1001")
    given = answer(right_answer(question, as_text=False)) if callable(answer) else answer
    with pytest.raises(SystemExit) as stop:
        s.check_answer(complaint, customer, procedure, json.dumps(given) if isinstance(given, dict) else given)
    said = str(stop.value)
    assert said.startswith("The model's answer was not accepted: ") and fault in said and said.endswith(NOTHING)
    after = read(client, "/complaints/complaints/CMP-1001")
    assert after["classifications"] == [] and after["response_drafts"] == []


def test_ch_a_sentence_copied_without_its_end_mark_is_the_customers_sentence(client):
    s = step(CH)
    complaint, customer, procedure, question = reads(client, "CMP-1004")
    answer = right_answer(question, as_text=False)
    answer["reason_sentences"] = [t.rstrip(".") for t in answer["reason_sentences"]]
    judged = s.check_answer(complaint, customer, procedure, {"text": json.dumps(answer)})
    assert judged["reason_sentences"] == ["My husband died on 2026-11-06."]


def test_ch_a_reason_the_code_cannot_see_is_wrong_passes_and_changes_the_priority(client):
    """What still rests on the model: for CMP-1001 a fixed income read as difficulty with money is a well-formed answer.
    It passes every check, and the customer is flagged with priority handling and severity high. README, What still
    rests on the model."""
    s = step(CH)
    complaint, customer, procedure, question = reads(client, "CMP-1001")
    answer = right_answer(question, as_text=False)
    answer["reason"], answer["reason_sentences"] = "difficulty with language or money", [question["sentences"][11]]
    *_, args, saved, reply = ch_run(client, "CMP-1001", json.dumps(answer))
    assert args["priority"] == "priority" and args["severity"] == "high" and "Priority handling:" in reply.splitlines()[-1]


def test_ch_records_that_settle_nothing_stop_before_the_save(client):
    """A simulated arrival: a card declined abroad, with the card active. No record shows an error or that the bank
    acted correctly, and the time limits were kept, so no outcome is proposed."""
    for _ in range(2):
        made = client.post("/admin/simulate/complaint", headers=H).json()
    s = step(CH)
    cid = made["item_id"]
    complaint, customer, procedure, question = reads(client, cid, "Draft the response to complaint %s." % cid)
    answer = right_answer(question, right=("cards", "none", [], {}, []))
    judged = s.check_answer(complaint, customer, procedure, answer)
    with pytest.raises(SystemExit) as stop:
        s.save_body(complaint, customer, procedure, judged)
    assert "The records settle no part of %s" % cid in str(stop.value) and str(stop.value).endswith(NOTHING)


@pytest.mark.parametrize("arrival, outcome", [(0, "upheld"), (2, "upheld")])
def test_ch_a_complaint_that_arrives_by_the_event_is_drafted(client, arrival, outcome):
    """Not tests of tests.yaml: the arrivals of the bank's event that the records settle. A replacement fee taken twice,
    and a letter about a loan statement never acknowledged."""
    for _ in range(arrival + 1):
        made = client.post("/admin/simulate/complaint", headers=H).json()
    cid = made["item_id"]
    complaint, customer, procedure, question = reads(client, cid, "Draft the response to complaint %s." % cid)
    answer = right_answer(question, right=("other", "none", [], {}, []))
    *_, args, saved, reply = ch_run(client, cid, answer, "Draft the response to complaint %s." % cid)
    assert args["outcome"] == outcome and reply.splitlines()[-1].startswith("Proposal: approve the response: %s." % outcome)


@pytest.mark.parametrize("message, found", [
    ("CMP-1001", "CMP-1001"),
    ("Draft the response to complaint CMP-1001.", "CMP-1001"),
    ("complaint_id: CMP-1001", "CMP-1001"),
    ("complaint_id CMP-1001", "CMP-1001"),
    ('{"complaint_id": "CMP-1001"}', "CMP-1001"),
    ("Draft the response to CMP-1001. CMP-1001", "CMP-1001"),
    ("draft cmp-1001", "CMP-1001"),
], ids=["the bare id", "a sentence", "field: value", "field value", "the form as JSON", "the same id twice", "lower case"])
def test_ch_the_first_step_reads_every_shape_of_input(message, found):
    assert step(CH).find_complaint_id(message) == found


@pytest.mark.parametrize("complaint_id", CASES)
def test_ch_the_first_step_takes_the_complaint_from_the_whole_desk_message(complaint_id):
    """The desk's account of CMP-1001 names the customer's earlier complaint CMP-0901 as well. Only the id is taken,
    and an id the account names as an earlier complaint is not the complaint."""
    message = desk_message(complaint_id)
    assert "Complaint id: %s" % complaint_id in message
    assert step(CH).find_complaint_id(message) == complaint_id


@pytest.mark.parametrize("message, fault", [("Draft the response to Mr Drozdowich's complaint.", "It names none."),
                                            ("Compare CMP-1001 with CMP-1002.", "It names CMP-1001, CMP-1002.")])
def test_ch_a_message_without_one_complaint_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(CH).find_complaint_id(message)
    assert fault in str(stop.value) and str(stop.value).endswith(NOTHING)


def test_ch_a_complaint_the_system_does_not_hold_ends_at_the_read(client):
    """The test of tests.yaml with CMP-9999: the Tool step's read fails with the system's own words, before the model
    and before any save."""
    test = the_test(CH, "Bank connected, a complaint the system does not hold")
    assert step(CH).find_complaint_id(test["input"]) == "CMP-9999"
    answer = client.get("/complaints/complaints/CMP-9999", headers=H)
    assert answer.status_code == 404 and "No complaint with id CMP-9999" in answer.text
    assert failures(answer.json()["detail"], test["checks"]) == []


def test_ch_another_complaint_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(CH).checked_complaint(read(client, "/complaints/complaints/CMP-1001"), "CMP-1002")
    assert "The message names CMP-1002 and the complaint that was read is CMP-1001." in str(stop.value)


def test_ch_a_customer_record_of_another_customer_stops_before_the_model(client):
    s = step(CH)
    complaint, customer, procedure, _ = reads(client, "CMP-1001")
    with pytest.raises(SystemExit) as stop:
        s.prepare(complaint, read(client, "/core/customers/CUS-1001"), procedure)
    assert "The customer record that was read is not that of CUS-1009" in str(stop.value)


def test_ch_an_answered_complaint_is_refused_by_the_save_with_the_systems_words(client):
    s = step(CH)
    complaint, customer, procedure, question = reads(client, "CMP-1001")
    judged = s.check_answer(complaint, customer, procedure, right_answer(question))
    body = s.save_body(complaint, customer, procedure, judged)
    one = save(client, "/complaints/complaints/CMP-1001/classification", {k: body[k] for k in s.CLASSIFICATION_FIELDS})
    first = save(client, "/complaints/complaints/CMP-1001/response-draft", {k: body[k] for k in s.RESPONSE_FIELDS})
    assert first["applied"] is True
    assert client.post("/complaints/complaints/CMP-1001/send", json={"approved_by": "Officer"}, headers=H).status_code == 200
    answer = client.post("/complaints/complaints/CMP-1001/response-draft", json={k: body[k] for k in s.RESPONSE_FIELDS}, headers=H)
    assert answer.status_code == 409 and "already responded" in answer.text
    with pytest.raises(SystemExit) as stop:
        s.render_reply(complaint, customer, procedure, judged, one, answer.json())
    assert "did not say that the response of CMP-1001 was saved" in str(stop.value)


def test_ch_no_reply_is_written_when_a_saved_draft_is_not_the_one_built(client):
    s = step(CH)
    reads_, judged, args, (one, two), _ = ch_run(client, "CMP-1001")
    changed = json.loads(json.dumps(two))
    changed["draft"]["outcome"] = "not_upheld"
    with pytest.raises(SystemExit) as stop:
        s.render_reply(*reads_, judged, one, changed)
    assert "The response the complaints system saved on CMP-1001 is not the one that was built" in str(stop.value)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("complaint_id", ["CMP-1001", "CMP-1004"])
def test_ch_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, complaint_id):
    """The model's answer is pasted bare, as the text it gives; the outputs of the Tool steps as Python values, or as JSON."""
    s = step(CH)
    message = desk_message(complaint_id)
    files = code_files_of(CH)
    assert run(pasted(files["1"], "", {"trigger.complaint_id": complaint_id}, as_json)) == complaint_id
    found = run(pasted(files["1"], message, {}, as_json))
    assert found == complaint_id
    complaint = read(client, "/complaints/complaints/%s" % found)
    ids = json.loads(run(pasted(files["2"], message, {"get_complaint": complaint, "find_the_complaint": found}, as_json)))
    assert ids == s.checked_complaint(complaint, complaint_id)
    customer = read(client, "/core/customers/%s" % ids["customer_id"])
    procedure = read(client, "/complaints/procedure")
    given = {"get_complaint": complaint, "get_customer": customer, "get_complaints_procedure": procedure}
    question = json.loads(run(pasted(files["3"], message, given, as_json)))
    assert question == s.prepare(complaint, customer, procedure)
    answer = right_answer(question)
    args = json.loads(run(pasted(files["4"].replace("$n_read_the_words", answer), message, given, as_json)))
    judged = s.check_answer(complaint, customer, procedure, answer)
    assert args == json.loads(json.dumps(s.save_body(complaint, customer, procedure, judged)))
    one = save(client, "/complaints/complaints/%s/classification" % complaint_id, {k: args[k] for k in s.CLASSIFICATION_FIELDS + ("drafted_by",)})
    two = save(client, "/complaints/complaints/%s/response-draft" % complaint_id, {k: args[k] for k in s.RESPONSE_FIELDS + ("drafted_by",)})
    done = dict(given, save_complaint_classification=one, save_complaint_response=two)
    reply = run(pasted(files["5"].replace("$n_read_the_words", answer), message, done, as_json))
    assert reply == s.render_reply(complaint, customer, procedure, judged, one, two)
