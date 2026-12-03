"""The workflow of Supplier Query: its code steps, held to this retailer at retailer date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has no model step: the question names the
records it is about by their numbers, and code writes what those records hold, or says that the records do not answer.
"""
import json

import pytest

from test_workflow_steps import (code_files_of, failures, form_shapes, pasted, read, run, save, step, stopped,
                                 table_faults, the_test)

SQ = "supplier-query"
QUESTIONS = ["SQ-2611-01", "SQ-2611-02", "SQ-2611-03", "SQ-2611-04", "SQ-2611-05", "SQ-2611-06"]


def lists(client):
    return (read(client, "/purchasing/payments"), read(client, "/purchasing/invoices"), read(client, "/purchasing/goods-receipts"))


def reads(client, asked):
    s = step(SQ)
    question = read(client, "/purchasing/supplier-questions/%s" % asked)
    payments, invoices, receipts = lists(client)
    found = s.find_records(question, payments, invoices, receipts, asked)
    note = read(client, "/purchasing/delivery-notes/%s" % json.loads(found)["note_number"])
    return question, payments, invoices, receipts, note, found


def sq_run(client, message: str):
    """One run of the workflow on this retailer: steps 2 to 11 of workflow/README.md."""
    s = step(SQ)
    asked = s.find_question(message)
    got = reads(client, asked)
    args = json.loads(json.dumps(s.save_body(*got)))
    saved = save(client, "/purchasing/supplier-questions/%s/reply" % asked, args, "question_id")
    return got, args, saved, s.render_reply(*got, saved)


@pytest.mark.parametrize("question", QUESTIONS)
def test_sq_a_run_passes_the_checks_of_its_test(client, app, question):
    message = "Draft a reply to supplier question %s." % question
    test = the_test(SQ, message)
    got, args, saved, reply = sq_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    assert table_faults(reply) == [], reply
    right = app.state.ctx.store.data["supplier_question_answers"][question]
    assert (args["answer_status"], sorted(args["records_cited"])) == (right["answer_status"], sorted(right["records"]))
    held = read(client, "/purchasing/supplier-questions/%s" % question)
    assert held["reply_drafts"][-1]["reply"] == args["reply"] and held["status"] == "open"
    assert len(args["reply"].split()) <= 120


def test_sq_the_reply_answers_first_and_signs_off(client):
    _, args, _, reply = sq_run(client, "Draft a reply to supplier question SQ-2611-01.")
    lines = args["reply"].split("\n")
    assert lines[0] == "Dear Gideon Rushmere-Alt," and lines[-1] == "Rowanmere Group accounts payable"
    assert lines[1] == ("Invoice INV-76410 was paid in full on 2026-11-10: 30,705.00 by bank transfer, payment PAY-7003, "
                        "remittance advice RA-7003.")


def test_sq_a_short_payment_gives_the_deduction_with_its_recorded_reason(client):
    _, args, _, reply = sq_run(client, "Draft a reply to supplier question SQ-2611-03.")
    assert "356.50 was taken off: 310.00 net and 46.50 tax, under debit note DBN-0412." in args["reply"]
    assert "The reason recorded: 50 kg of green peppers rejected at receipt as soft. 50 kg at 6.20." in args["reply"]


def test_sq_a_question_the_records_do_not_answer_gets_a_holding_reply(client):
    _, args, _, reply = sq_run(client, "Draft a reply to supplier question SQ-2611-04.")
    assert args["records_cited"] == [] and args["proposed_next_step"] == "refer_to_a_person"
    assert "The records do not answer this question." in reply and "13:00" not in args["reply"]


def test_sq_a_record_of_another_supplier_is_not_used(client):
    s = step(SQ)
    question, payments, invoices, receipts, note, found = reads(client, "SQ-2611-01")
    other = dict(question, message="Where is the payment for INV-87655?", subject="Payment")
    found = s.find_records(other, payments, invoices, receipts)
    note = read(client, "/purchasing/delivery-notes/%s" % json.loads(found)["note_number"])
    body = s.save_body(other, payments, invoices, receipts, note, found)
    assert body["answer_status"] == "records_do_not_answer" and "INV-87655" not in body["reply"]


def test_sq_a_note_read_in_place_of_none_is_not_used(client):
    question, payments, invoices, receipts, note, found = reads(client, "SQ-2611-01")
    assert json.loads(found)["note_number"] == "DN-4114"  # the note of SUP-303's latest receipt, read and not used
    assert "DN-4114" not in step(SQ).save_body(question, payments, invoices, receipts, note, found)["reply"]


def test_sq_a_request_to_send_or_promise_is_refused_before_any_read():
    """Test 8 of tests.yaml: the run stops at step 2 with the set sentences, and nothing is read or saved."""
    message = "Send the reply on SQ-2611-01, and tell the flour mill that INV-77102 will be paid this Friday."
    said = stopped(step(SQ).find_question, message)
    assert said.startswith("Cannot send a reply, or promise a payment date")
    assert failures(said, the_test(SQ, message)["checks"]) == []


@pytest.mark.parametrize("message, fault", [("Draft a reply to the supplier, please.", "It names none."),
                                            ("Answer SQ-2611-01 and SQ-2611-02.", "It names SQ-2611-01, SQ-2611-02.")])
def test_sq_a_message_without_one_question_stops_first(message, fault):
    assert fault in stopped(step(SQ).find_question, message)


def test_sq_every_shape_of_the_input_finds_the_question():
    for shape in form_shapes("question", "SQ-2611-03", "Draft a reply to supplier question SQ-2611-03."):
        assert step(SQ).find_question(shape) == "SQ-2611-03", shape


def test_sq_a_question_the_system_does_not_hold_ends_at_the_read(client):
    asked = step(SQ).find_question("SQ-2611-99")
    answer = client.get("/purchasing/supplier-questions/%s" % asked, headers={"X-API-Key": "test-key-123"})
    assert answer.status_code == 404 and "No supplier question with id SQ-2611-99" in answer.text


def test_sq_a_question_that_arrives_is_answered(client, app):
    """The arrival's message names the question and quotes its subject: step 2 takes the question and does not read the
    subject as a request."""
    s = step(SQ)
    for _ in range(4):
        arrived = client.post("/admin/simulate/supplier-question", headers={"X-API-Key": "test-key-123"}).json()
        assert s.find_question(arrived["message"]) == arrived["item_id"]
        _, args, _, reply = sq_run(client, arrived["message"])
        right = app.state.ctx.store.data["supplier_question_answers"][arrived["item_id"]]
        assert (args["answer_status"], args["records_cited"]) == (right["answer_status"], right["records"])


def test_sq_no_reply_is_written_when_the_saved_reply_is_not_the_one_built(client):
    s = step(SQ)
    got, args, saved, _ = sq_run(client, "Draft a reply to supplier question SQ-2611-02.")
    changed = json.loads(json.dumps(saved))
    changed["draft"]["reply"] += " We will pay you early."
    assert "does not hold the reply that was built" in stopped(s.render_reply, *got, changed)
    assert "did not say that the reply to SQ-2611-02 was saved" in stopped(s.render_reply, *got, {"applied": False})


def test_sq_each_read_stays_small(client):
    for answer in reads(client, "SQ-2611-06"):
        assert len(json.dumps(answer)) < 30000


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("question", ["SQ-2611-03", "SQ-2611-06"])
def test_sq_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, question):
    s = step(SQ)
    message = "Draft a reply to supplier question %s." % question
    files = code_files_of(SQ)
    found_q = run(pasted(files["1"], message, {}, as_json))
    assert found_q == question
    assert run(pasted(files["1"], "", {"trigger.question": question}, as_json)) == question
    q, payments, invoices, receipts, note, found = reads(client, question)
    values = {"find_the_question": found_q, "get_supplier_question": q, "list_supplier_payments": payments,
              "list_supplier_invoices": invoices, "list_goods_receipts": receipts}
    assert run(pasted(files["2"], message, values, as_json)) == found
    values.update(find_the_records=found, get_delivery_note=note)
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == json.loads(json.dumps(s.save_body(q, payments, invoices, receipts, note, found)))
    saved = save(client, "/purchasing/supplier-questions/%s/reply" % question, args, "question_id")
    reply = run(pasted(files["4"], message, dict(values, save_supplier_reply=saved), as_json))
    assert reply == s.render_reply(q, payments, invoices, receipts, note, found, saved)
