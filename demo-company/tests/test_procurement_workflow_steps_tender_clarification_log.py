"""The workflow of Tender Clarification Log: its code steps, held to this company at company date 2026-11-30.

The helpers are in procurement_workflow_steps.py. This workflow has one model step: it names, for each question to answer,
the section and words of the sentence of the tender's documents that answers it. Here the model's part is played with
the right answers of SCENARIOS.md, with answers code must refuse, and with an answer that is well formed and wrong.
"""
import copy
import json

import pytest

from procurement_workflow_steps import (code_files_of, failures, one_message_tests, pasted, read, record_holds, refused,
                                        run, save, shapes, skip_unless, step, stopped, the_test)

TC = "tender-clarification-log"
skip_unless(TC)

P = "/procurement/tender-clarifications/%s"
MESSAGE = "Draft the clarification log for tender %s."
# The model's right answer for each tender: question, section, words of the sentence that answers it ("none": no sentence)
RIGHT = {
    "TND-9101": [("TCQ-9101-1", "TDS-9101-2", "The quantities are estimates and no quantity is guaranteed"),
                 ("TCQ-9101-2", "TDS-9101-3", "Deliveries are made between 07:00 and 15:00 on working days."),
                 ("TCQ-9101-3", "TDS-9101-4", "Payment is made 30 calendar days after a correct invoice"),
                 ("TCQ-9101-4", "TDS-9101-4", "Prices are fixed for the first 12 months of the contract")],
    "TND-9102": [("TCQ-9102-1", "TDS-9102-3", "Each order is delivered within 3 working days of the order date"),
                 ("TCQ-9102-2", "none", ""),
                 ("TCQ-9102-3", "TDS-9102-5", "A bid received after the closing time is not evaluated")],
    "TND-9103": [("TCQ-9103-1", "TDS-9103-2", "no quantity is guaranteed"),
                 ("TCQ-9103-3", "TDS-9103-6", "Bids are scored on price at 50%, quality at 30% and delivery at 20%")],
    "TND-9104": [("TCQ-9104-1", "TDS-9104-3", "Each order is delivered within 2 working days of the order date")],
    "TND-9105": [("TCQ-9105-1", "TDS-9105-4", "Payment is made 30 calendar days after a correct invoice")],
}


def answer_for(tender: str) -> dict:
    return {"tender_id": tender, "answers": [{"question_id": q, "section_id": s, "quote": w} for q, s, w in RIGHT[tender]]}


def tc_run(client, message: str, answer=None):
    """One run of the workflow on this company: steps 2 to 8 of workflow/README.md, the model's part played by answer."""
    s = step(TC)
    asked = s.find_tender_id(message)
    case = s.checked_read(read(client, P % asked), asked)
    question = json.loads(s.question_for_the_model(case))
    answer = answer if answer is not None else answer_for(asked)
    args = json.loads(json.dumps(s.save_body(case, answer)))
    saved = save(client, P % asked + "/logs", args, ("tender_id",))
    return case, question, args, saved, s.render_reply(case, answer, saved)


@pytest.mark.parametrize("ident", sorted(RIGHT))
def test_tc_a_run_passes_the_checks_of_its_test(client, ident):
    message = MESSAGE % ident
    test = the_test(TC, message)
    case, question, args, saved, reply = tc_run(client, message)
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], P % ident + "/logs") == []
    sentences = {x for s in case["documents"] for x in s["sentences"]}
    for row in args["rows"]:
        if row["mark"] == "answered":
            whole = row["drafted_answer"].rsplit(" (", 1)[0]
            assert whole in sentences, "an answer that is not a whole sentence of the documents: %s" % whole
    assert "_" not in reply, "a field name in the reply"


def test_tc_the_model_is_given_only_the_questions_to_answer_and_no_bidder(client):
    case = read(client, P % "TND-9104")
    question = json.loads(step(TC).question_for_the_model(case))
    assert [q["question_id"] for q in question["questions"]] == ["TCQ-9104-1"]
    assert set(question) == {"tender_id", "sections", "questions"} and "VEN-" not in json.dumps(question)
    assert [s["section_id"] for s in question["sections"]] == ["TDS-9104-%d" % n for n in range(1, 7)]


def test_tc_every_test_a_workflow_can_run_is_run_here():
    sent = {t["input"] for t in one_message_tests(TC)}
    assert sent == {MESSAGE % i for i in list(RIGHT) + ["TND-9199"]}


def test_tc_an_id_the_system_does_not_hold_ends_at_the_read(client):
    status, said = refused(client, P % "TND-9199")
    assert status == 404 and "TND-9199" in said
    assert failures(said, the_test(TC, MESSAGE % "TND-9199")["checks"]) == []


@pytest.mark.parametrize("message", shapes("tender_id", "TND-9101", MESSAGE % "TND-9101"))
def test_tc_the_first_step_reads_every_shape_of_the_input(message):
    assert step(TC).find_tender_id(message) == "TND-9101"


@pytest.mark.parametrize("message, fault", [("Draft the log for the cartons tender.", "It names none."),
                                            ("Compare TND-9101 with TND-9102.", "It names TND-9101, TND-9102.")])
def test_tc_a_message_without_one_id_stops_first(message, fault):
    assert fault in stopped(step(TC).find_tender_id, message)


def test_tc_an_answer_with_an_end_mark_copied_or_dropped_is_the_same_answer(client):
    """Rule 6: a full stop copied with the words, or left off, does not make the words different."""
    s = step(TC)
    case = read(client, P % "TND-9101")
    with_marks = answer_for("TND-9101")
    for a in with_marks["answers"]:
        a["quote"] = " " + a["quote"].rstrip(".") + ". "
        a["section_id"] = a["section_id"] + "."
    with_marks["tender_id"] = "TND-9101."
    assert s.save_body(case, with_marks) == s.save_body(case, answer_for("TND-9101"))


def test_tc_the_answer_is_taken_as_text_or_under_one_key_with_words_round_it(client):
    s = step(TC)
    case = read(client, P % "TND-9105")
    right = s.save_body(case, answer_for("TND-9105"))
    text = "Here it is: " + json.dumps(answer_for("TND-9105")) + " Done."
    assert s.save_body(case, text) == right and s.save_body(case, {"output": text}) == right


@pytest.mark.parametrize("change, fault", [
    (lambda a: a.update(tender_id="TND-9102"), "it is for TND-9102, not TND-9101"),
    (lambda a: a["answers"].pop(), "it answers TCQ-9101-1, TCQ-9101-2, TCQ-9101-3"),
    (lambda a: a["answers"].reverse(), "and the questions to answer are"),
    (lambda a: a["answers"][0].update(section_id="TDS-9101-9"), "TCQ-9101-1 names the section TDS-9101-9, which the documents do not hold"),
    (lambda a: a["answers"][0].update(section_id="TDS-9101-3"), "TCQ-9101-1 quotes words that stand in 0 of the sentences of TDS-9101-3"),
    (lambda a: a["answers"][0].update(quote="Quantities are guaranteed in full each year"), "quotes words that stand in 0 of the sentences"),
    (lambda a: a["answers"][0].update(quote="no"), "TCQ-9101-1 gives no words of TDS-9101-2"),
    (lambda a: a["answers"][3].update(quote="contract"), "TCQ-9101-4 gives no words of TDS-9101-4"),
    (lambda a: a["answers"][3].update(quote="Prices are fixed for the whole contract"), "TCQ-9101-4 quotes words that stand in 0 of the sentences"),
])
def test_tc_an_answer_the_documents_do_not_hold_is_refused_and_nothing_is_saved(client, change, fault):
    s = step(TC)
    case = read(client, P % "TND-9101")
    answer = copy.deepcopy(answer_for("TND-9101"))
    change(answer)
    said = stopped(s.save_body, case, answer)
    assert said.startswith("The model's answer was not accepted: ") and fault in said and said.endswith(s.NOTHING), said
    assert read(client, P % "TND-9101" + "/logs")["items"] == []


def test_tc_words_that_stand_in_two_sentences_are_refused(client):
    s = step(TC)
    case = read(client, P % "TND-9101")
    answer = answer_for("TND-9101")
    answer["answers"][1]["quote"] = "Deliveries are made"   # one sentence of TDS-9101-3 holds it
    assert s.save_body(case, answer)["rows"][1]["drafted_answer"].startswith("Deliveries are made between 07:00")
    answer["answers"][1]["quote"] = "working days"           # both sentences of TDS-9101-3 hold it
    assert "quotes words that stand in 2 of the sentences of TDS-9101-3" in stopped(s.save_body, case, answer)


@pytest.mark.parametrize("bad", ["I could not find them.", {"text": "no json here"}, {"answers": "TDS-9101-2"}])
def test_tc_an_answer_that_is_not_one_json_object_is_refused(client, bad):
    said = stopped(step(TC).save_body, read(client, P % "TND-9101"), bad)
    assert "is not one JSON object with a list named answers" in said


def test_tc_the_model_cannot_be_told_from_a_right_one_when_it_points_at_a_wrong_sentence(client):
    """The limit of the form, held here on purpose. An answer that points the question on the yearly quantity at the
    delivery hours is well formed: the words stand in the documents, so it passes, and the log gives a sentence that does
    not answer the bidder. The category manager reads the log before anything is sent."""
    s = step(TC)
    wrong = answer_for("TND-9101")
    wrong["answers"][0].update(section_id="TDS-9101-3", quote="Deliveries are made between 07:00 and 15:00")
    rows = s.save_body(read(client, P % "TND-9101"), wrong)["rows"]
    first = next(r for r in rows if r["question"].startswith("TCQ-9101-1"))
    assert first["mark"] == "answered" and first["drafted_answer"].startswith("Deliveries are made between 07:00")


def test_tc_the_rows_are_grouped_by_section_then_the_rest_in_question_order(client):
    s = step(TC)
    rows = s.save_body(read(client, P % "TND-9101"), answer_for("TND-9101"))["rows"]
    assert [r["question"][:10] for r in rows] == ["TCQ-9101-1", "TCQ-9101-2", "TCQ-9101-3", "TCQ-9101-4"]
    assert [r["group"] for r in rows] == ["TDS-9101-2 Quantities", "TDS-9101-3 Delivery", "TDS-9101-4 Price and payment",
                                         "TDS-9101-4 Price and payment"]
    rows = s.save_body(read(client, P % "TND-9102"), answer_for("TND-9102"))["rows"]
    assert [(r["question"][:10], r["mark"]) for r in rows] == [("TCQ-9102-1", "answered"), ("TCQ-9102-3", "answered"),
                                                                ("TCQ-9102-2", "not in the documents")]


def test_tc_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(TC)
    case, _, args, saved, _ = tc_run(client, MESSAGE % "TND-9102")
    changed = copy.deepcopy(saved)
    changed["draft"]["rows"] = changed["draft"]["rows"][:-1]
    assert "does not hold the log that was built" in stopped(s.render_reply, case, answer_for("TND-9102"), changed)
    assert "did not say that the log of TND-9102 was saved" in stopped(s.render_reply, case, answer_for("TND-9102"),
                                                                       {"applied": False, "message": "refused"})


@pytest.mark.parametrize("change, fault", [
    (lambda c: c.update(id="TND-9102"), "The message names TND-9101 and the tender that was read is TND-9102."),
    (lambda c: c["added_by_the_company"].pop("rule_measures"), "lacks rule_measures"),
    (lambda c: c["added_by_the_company"]["rule_measures"][0].update(standing="fine"), "without a standing in the system's words"),
    (lambda c: c["added_by_the_company"]["rule_measures"].pop(), "one measure for each question"),
    (lambda c: c["added_by_the_company"].update(questions_to_answer=["TCQ-9101-1"]), "lists the questions to answer"),
    (lambda c: c["documents"][0].update(sentences=[]), "a section of the documents with no id, title or sentences"),
])
def test_tc_a_read_that_does_not_hang_together_stops_before_the_model(client, change, fault):
    case = copy.deepcopy(read(client, P % "TND-9101"))
    change(case)
    said = stopped(step(TC).checked_read, case, "TND-9101")
    assert fault in said and said.endswith(step(TC).NOTHING)


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", ["TND-9101", "TND-9104"])
def test_tc_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(TC)
    message = MESSAGE % ident
    files = code_files_of(TC)
    assert run(pasted(files["1"], "", {"trigger.tender_id": ident}, as_json)) == ident
    found = run(pasted(files["1"], message, {"trigger.tender_id": ident}, as_json))
    assert found == ident
    case = read(client, P % ident)
    question = run(pasted(files["2"], message, {"get_tender_clarifications": case, "find_the_tender": found}, as_json))
    assert question == s.question_for_the_model(case)
    answer = answer_for(ident)
    values = {"get_tender_clarifications": case, "find_the_tender": found, "name_the_answering_sentences": answer}
    args = json.loads(run(pasted(files["3"], message, values, as_json)))
    assert args == s.save_body(case, answer)
    saved = save(client, P % ident + "/logs", args, ("tender_id",))
    reply = run(pasted(files["4"], message, dict(values, save_tender_clarification_log=saved), as_json))
    assert reply == s.render_reply(case, answer, saved)
