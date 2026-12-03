"""The workflow of Loan Document Verification: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which reads the
signed facility agreement and, for each approved term, copies the sentence that deals with it and the value in it and
gives a mark. These tests play the model's part with the right answer of SCENARIOS.md and with wrong ones.
"""
import json
from pathlib import Path

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, run, step, the_test

LDV = "loan-document-verification"
if LDV not in FORMS:
    pytest.skip("the workflow folder of Loan Document Verification is not next to this copy of the bank", allow_module_level=True)

DESK = Path(__file__).resolve().parents[2] / "banking" / "desks" / "lending"
AUTHOR = "Loan Document Verification (workflow form)"
CHECKED = ["Bank connected, exactly three differences found and saved",
           "Bank connected, the terms that agree are marked in order"]
RELEASED = "Bank connected, the save is refused on a loan whose funds were released"

# The right answer for LN-9001, as SCENARIOS.md gives it: three terms differ (clauses 3, 6(a) and 7), the rest agree.
RIGHT_9001 = [
    ("T1", "in order", "The Bank lends USD 250,000 as a term loan.", "USD 250,000"),
    ("T2", "in order", "Term. 60 months from the drawdown date.", "60 months"),
    ("T3", "differs", "The Borrower pays the Meridian base rate plus a margin of 3.75 percent a year.", "3.75 percent"),
    ("T4", "in order", "Monthly instalments of principal and interest.", "Monthly instalments of principal and interest"),
    ("T5", "in order", "Arrangement fee 0.75 percent of the amount.", "0.75 percent"),
    ("T6", "in order", "Early repayment fee 1.0 percent of the amount repaid early.", "1.0 percent"),
    ("T7", "differs", "The debt service cover ratio must be at least 1.50, tested once a year on audited accounts.", "at least 1.50"),
    ("T8", "in order", "Debt to equity must not exceed 2.0, tested once a year.", "must not exceed 2.0"),
    ("T9", "differs", "The Bank holds a general charge over all present and future assets of the Borrower.",
     "a general charge over all present and future assets"),
    ("T10", "in order", "The law of Meridia.", "Meridia"),
]
# LN-9006: every term agrees with DOC-9601.
RIGHT_9006 = [
    ("T1", "in order", "The Bank lends USD 40,000 as a term loan.", "USD 40,000"),
    ("T2", "in order", "Term. 24 months from the drawdown date.", "24 months"),
    ("T3", "in order", "The Borrower pays the Meridian base rate plus a margin of 2.75 percent a year.", "2.75 percent"),
    ("T4", "in order", "Monthly instalments of principal and interest.", "Monthly instalments of principal and interest"),
    ("T5", "in order", "Arrangement fee 0.50 percent of the amount.", "0.50 percent"),
    ("T6", "in order", "Early repayment fee 1.0 percent of the amount repaid early.", "1.0 percent"),
    ("T7", "in order", "The facility is unsecured.", "unsecured"),
    ("T8", "in order", "The law of Meridia.", "Meridia"),
]
OTHERS_9001 = [{"document_id": "DOC-9102", "referred_to_in": ""}, {"document_id": "DOC-9103", "referred_to_in": ""}]


def answer_of(loan_id, rows, extras=(), others=None):
    """The model's answer, as the dict a model step gives."""
    return {"loan_id": loan_id, "terms": [{"id": i, "mark": m, "sentence": s, "value": v} for i, m, s, v in rows],
            "not_in_the_approved_terms": list(extras),
            "other_documents": OTHERS_9001 if others is None and loan_id == "LN-9001" else list(others or [])}


def right(loan_id):
    return answer_of(loan_id, RIGHT_9001 if loan_id == "LN-9001" else RIGHT_9006)


def changed(loan_id, term_id, **fields):
    """The right answer with one term changed."""
    answer = right(loan_id)
    for t in answer["terms"]:
        if t["id"] == term_id:
            t.update(fields)
    return answer


def desk_message(loan_id: str) -> str:
    """The desk's one message: the drafting instruction for the Document check kind, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["reference"] == loan_id][0]
    return config["routing"]["kinds"][case["kind"]]["instruction"] + "\n\n" + json.dumps(case, ensure_ascii=False)


def reads(client, loan_id: str, message: str = ""):
    """Steps 2 to 8 of workflow/README.md: every read the workflow makes, in order."""
    s = step(LDV)
    asked = s.find_loan_id(message or "Compare the signed contract of loan %s with the approved terms." % loan_id)
    terms = read(client, "/lending/loans/%s/approved-terms" % asked)
    listed = read(client, "/lending/loans/%s/documents" % asked)
    plan = s.plan(s.checked_terms(terms, asked), listed)
    documents = [read(client, "/lending/loans/%s/documents/%s" % (asked, plan["document_%d" % n])) for n in (1, 2, 3)]
    return {"terms": terms, "listed": listed, "plan": plan, "documents": documents}


def saved_of(client, loan_id, args):
    """The Tool step's save: a refusal comes back as the system's answer, with its words."""
    body = {k: v for k, v in args.items() if k != "loan_id"}
    return client.post("/lending/loans/%s/document-differences" % loan_id, json=body, headers=H).json()


def ldv_run(client, loan_id: str, message: str = "", answer=None):
    s = step(LDV)
    r = reads(client, loan_id, message)
    answer = answer if answer is not None else right(loan_id)
    args = json.loads(json.dumps(s.save_body(r["terms"], r["listed"], r["documents"], answer)))
    saved = saved_of(client, loan_id, args)
    return r, args, saved, s.render_reply(r["terms"], r["listed"], r["documents"], answer, saved)


def drafts(store, loan_id):
    return (store.data["document_differences"].get(loan_id) or {}).get("drafts") or []


@pytest.mark.parametrize("name", CHECKED)
def test_ldv_a_run_on_the_desk_message_passes_the_checks_of_its_test(client, store, name):
    test = the_test(LDV, name)
    r, args, saved, reply = ldv_run(client, "LN-9001", desk_message("LN-9001"))
    assert failures(reply, test["checks"]) == [], reply
    held = drafts(store, "LN-9001")
    assert len(held) == 1 and held[0]["drafted_by"] == AUTHOR and held[0]["differences"] == args["differences"]


def test_ldv_the_three_differences_of_scenarios_md(client):
    r, args, saved, reply = ldv_run(client, "LN-9001")
    assert args["differences"] == [
        {"item": "interest rate and margin", "approved_value": "Meridian base rate plus 3.25 percent",
         "contract_value": "The Borrower pays the Meridian base rate plus a margin of 3.75 percent a year.", "document_id": "DOC-9101", "clause": "3"},
        {"item": "covenant: minimum debt service cover", "approved_value": "minimum debt service cover 1.30, tested annual, on audited accounts",
         "contract_value": "The debt service cover ratio must be at least 1.50, tested once a year on audited accounts.",
         "document_id": "DOC-9101", "clause": "6(a)"},
        {"item": "security", "approved_value": "First-ranking charge over the five delivery vehicles listed in Schedule A.",
         "contract_value": "The Bank holds a general charge over all present and future assets of the Borrower.",
         "document_id": "DOC-9101", "clause": "7"}]
    assert "3.75 - 3.25 = 0.50 percentage points" in reply and "1.50 - 1.30 = 0.20" in reply
    assert saved["draft"]["version"] == 1
    rows = [line for line in reply.splitlines() if line.startswith("| ") and not line.startswith("| #")]
    assert len(rows) == 10 and [row.split(" | ")[5] for row in rows].count("differs") == 3
    assert "| DOC-9101 clause 7 | differs |" in reply and "| DOC-9101 clause 6(a) | differs |" in reply
    assert "DOC-9102 (Schedule A, vehicles), not referred to in the facility agreement" in reply
    assert reply.splitlines()[-1] == ("Proposal: send the differences to a banker: interest rate and margin (DOC-9101 clause 3); "
                                      "covenant: minimum debt service cover (DOC-9101 clause 6(a)); security (DOC-9101 clause 7).")
    assert reply.splitlines()[0] == "Summary" and "Draft review. For the lending officer. Not issued." in reply


def test_ldv_the_save_refused_on_a_released_loan_is_said_in_the_saved_line(client, store):
    test = the_test(LDV, RELEASED)
    r, args, saved, reply = ldv_run(client, "LN-9006", test["input"])
    assert args["differences"] == [] and saved["applied"] is False
    assert failures(reply, test["checks"]) == [], reply
    assert "Saved: not saved. The lending system refused the save: The funds of LN-9006 were released on 25 Oct 2026." in reply
    assert r["plan"] == {"loan_id": "LN-9006", "document_1": "DOC-9601", "document_2": "DOC-9601", "document_3": "DOC-9601"}
    assert drafts(store, "LN-9006") == []


def test_ldv_a_loan_with_no_approved_terms_ends_at_the_read(client):
    """The test of a loan the system holds no approved terms for: the Tool step's read fails with the system's own
    words and the run ends before any save. Those words pass the test's checks of the reply."""
    test = the_test(LDV, "Bank connected, a loan the system holds no approved terms for")
    assert step(LDV).find_loan_id(test["input"]) == "LN-9002"
    answer = client.get("/lending/loans/LN-9002/approved-terms", headers=H)
    assert answer.status_code == 404 and "No approved loan with id LN-9002" in answer.text
    assert failures(answer.json()["detail"], test["checks"]) == []
    with pytest.raises(SystemExit) as stop:
        step(LDV).checked_terms(answer.json(), "LN-9002")
    assert "No approved loan with id LN-9002" in str(stop.value) and "Nothing was saved." in str(stop.value)


def test_ldv_the_question_holds_the_terms_and_the_sentences(client):
    r = reads(client, "LN-9001")
    q = step(LDV).question(r["terms"], r["listed"], r["documents"])
    assert [t["id"] for t in q["approved_terms"]] == ["T%d" % n for n in range(1, 11)]
    assert q["facility_agreement"]["document_id"] == "DOC-9101"
    assert "The Bank holds a general charge over all present and future assets of the Borrower." in q["facility_agreement"]["sentences"]
    assert [d["document_id"] for d in q["other_documents"]] == ["DOC-9102", "DOC-9103"]


@pytest.mark.parametrize("answer, fault", [
    (changed("LN-9001", "T3", mark="in order"), "T3 is marked in order and the contract's figure 3.75 is not the approved 3.25"),
    (changed("LN-9001", "T7", mark="in order"), "T7 is marked in order and the contract's figure 1.50 is not the approved 1.30"),
    (changed("LN-9001", "T3", sentence="The Borrower pays the base rate plus a margin of 3.75 percent a year."), "does not hold letter for letter"),
    (changed("LN-9001", "T3", value="3.25 percent"), "T3 gives a value that its sentence does not hold"),
    (changed("LN-9001", "T1", value="USD 260,000"), "T1 gives a value that its sentence does not hold"),
    (changed("LN-9001", "T2", mark="missing"), "T2 is marked missing and still gives a sentence"),
    (changed("LN-9001", "T9", mark="different"), 'T9 has the mark "different"'),
    (changed("LN-9001", "T7", value="1.50, tested once a year on audited accounts. 2"), "T7 gives a value that its sentence does not hold"),
    (answer_of("LN-9001", RIGHT_9001[:-1]), "it answers T10 (governing law) 0 times"),
    (answer_of("LN-9001", RIGHT_9001 + [RIGHT_9001[0]]), "it answers T1 (amount) 2 times"),
    (answer_of("LN-9001", RIGHT_9001 + [("T11", "in order", "The law of Meridia.", "Meridia")]), "terms that were not asked: T11"),
    (dict(right("LN-9001"), loan_id="LN-9006"), "it names loan LN-9006"),
    (answer_of("LN-9001", RIGHT_9001, extras=[{"sentence": "The law of Meridia."}]), "both for an approved term and as not in"),
    (answer_of("LN-9001", RIGHT_9001, extras=[{"sentence": "The Bank may sell the vehicles."}]), "as not in the approved terms a sentence"),
    (answer_of("LN-9001", RIGHT_9001, others=[OTHERS_9001[0]]), "it answers the document DOC-9103 0 times"),
    (answer_of("LN-9001", RIGHT_9001, others=OTHERS_9001 + [{"document_id": "DOC-9104", "referred_to_in": ""}]), "not asked: DOC-9104"),
    (answer_of("LN-9001", RIGHT_9001, others=[{"document_id": "DOC-9102", "referred_to_in": "Schedule A lists the vehicles."},
                                              OTHERS_9001[1]]), "it gives for DOC-9102 a sentence"),
    ("Three terms differ: the margin, the covenant and the security.", "not one JSON object with a list of terms"),
], ids=lambda x: x if isinstance(x, str) and len(x) < 60 else None)
def test_ldv_a_wrong_answer_of_the_model_is_refused_before_the_save(client, store, answer, fault):
    r = reads(client, "LN-9001")
    with pytest.raises(SystemExit) as stop:
        step(LDV).save_body(r["terms"], r["listed"], r["documents"], answer)
    assert fault in str(stop.value) and "Nothing was saved." in str(stop.value)
    assert drafts(store, "LN-9001") == []


def test_ldv_a_figure_marked_differs_where_the_words_differ_is_kept_with_both_values(client):
    """A margin with the approved figure may still differ in its words: the mark is the model's, the Note says so."""
    r = reads(client, "LN-9006")
    answer = changed("LN-9006", "T3", mark="differs")
    worked = step(LDV).assembled(r["terms"], r["listed"], r["documents"], answer)
    row = worked["rows"][2]
    assert row["mark"] == "differs" and row["note"].startswith("The figures agree and the words differ.")
    assert worked["proposal"] == "send the differences to a banker: interest rate and margin (DOC-9601 clause 3)."


def test_ldv_a_term_the_contract_leaves_out_is_missing_and_saved_as_not_stated(client):
    r = reads(client, "LN-9001")
    answer = changed("LN-9001", "T10", mark="missing", sentence="", value="")
    body = step(LDV).save_body(r["terms"], r["listed"], r["documents"], answer)
    assert body["differences"][-1] == {"item": "governing law", "approved_value": "Meridia", "contract_value": "not stated",
                                       "document_id": "DOC-9101", "clause": ""}


def test_ldv_a_sentence_not_in_the_approved_terms_gets_its_own_row(client):
    r = reads(client, "LN-9001")
    answer = answer_of("LN-9001", RIGHT_9001, extras=[{"sentence": "Repayment."}])
    worked = step(LDV).assembled(r["terms"], r["listed"], r["documents"], answer)
    assert worked["rows"][-1] == {"item": "Term not in the approved terms", "required": "Not in the approved terms", "shows": "Repayment.",
                                  "source": "DOC-9101 clause 4", "mark": "differs",
                                  "note": "The approved terms do not deal with it. A banker decides."}
    assert len(worked["entries"]) == 4


def test_ldv_a_reference_to_a_document_names_its_clause(client):
    r = reads(client, "LN-9001")
    answer = answer_of("LN-9001", RIGHT_9001, others=[
        {"document_id": "DOC-9102", "referred_to_in": "The Bank holds a general charge over all present and future assets of the Borrower"},
        OTHERS_9001[1]])
    worked = step(LDV).assembled(r["terms"], r["listed"], r["documents"], answer)
    assert "DOC-9102 (Schedule A, vehicles), referred to in DOC-9101 clause 7" in worked["rows"][8]["note"]


@pytest.mark.parametrize("answer", [
    {"text": json.dumps(right("LN-9001"))},
    "Here it is: " + json.dumps(right("LN-9001")),
    json.dumps(changed("LN-9001", "T3", sentence="The Borrower pays the Meridian base rate plus a margin of 3.75 percent a year")),
    json.dumps(changed("LN-9001", "T3", value="3.75")),
], ids=["text under one key", "words before the object", "an end mark dropped", "a shorter span"])
def test_ldv_a_right_answer_in_another_wrapping_gives_the_same_draft_and_reply(client, answer):
    r = reads(client, "LN-9001")
    s = step(LDV)
    assert s.assembled(r["terms"], r["listed"], r["documents"], answer) == \
        s.assembled(r["terms"], r["listed"], r["documents"], right("LN-9001"))


def test_ldv_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(LDV)
    r, args, saved, _ = ldv_run(client, "LN-9001")
    other = json.loads(json.dumps(saved))
    other["draft"]["differences"] = other["draft"]["differences"][:2]
    with pytest.raises(SystemExit) as stop:
        s.render_reply(r["terms"], r["listed"], r["documents"], right("LN-9001"), other)
    assert "are not the ones that were built" in str(stop.value)
    with pytest.raises(SystemExit) as stop:
        s.render_reply(r["terms"], r["listed"], r["documents"], right("LN-9001"), {"applied": True})
    assert "did not say whether the differences for LN-9001 were saved" in str(stop.value)


def test_ldv_another_loan_than_the_one_asked_for_stops(client):
    with pytest.raises(SystemExit) as stop:
        step(LDV).checked_terms(read(client, "/lending/loans/LN-9001/approved-terms"), "LN-9006")
    assert "The message names LN-9006 and the approved terms that were read are those of LN-9001." in str(stop.value)


def test_ldv_a_document_read_of_another_loan_stops(client):
    r = reads(client, "LN-9001")
    wrong = [r["documents"][0], read(client, "/lending/loans/LN-9006/documents/DOC-9601"), r["documents"][2]]
    with pytest.raises(SystemExit) as stop:
        step(LDV).question(r["terms"], r["listed"], wrong)
    assert "The document DOC-9102 of LN-9001 was not read." in str(stop.value)


def test_ldv_more_documents_than_the_slots_stop(client):
    r = reads(client, "LN-9001")
    listed = json.loads(json.dumps(r["listed"]))
    listed["items"].append({"document_id": "DOC-9104", "doc_type": "schedule", "title": "Schedule B"})
    with pytest.raises(SystemExit) as stop:
        step(LDV).plan(r["terms"], listed)
    assert "LN-9001 has 4 documents and this workflow reads 3." in str(stop.value)


@pytest.mark.parametrize("message, fault", [("Compare the signed contract with the approved terms.", "It names none."),
                                            ("Compare LN-9001 with LN-9006.", "It names LN-9001, LN-9006.")])
def test_ldv_a_message_without_one_loan_id_stops_first(message, fault):
    with pytest.raises(SystemExit) as stop:
        step(LDV).find_loan_id(message)
    assert fault in str(stop.value)


@pytest.mark.parametrize("message", [
    "LN-9001",
    "Compare the signed contract of loan LN-9001 with the approved terms.",
    "loan_id: LN-9001",
    "loan_id LN-9001",
    json.dumps({"loan_id": "LN-9001"}),
    "Compare LN-9001. LN-9001",
], ids=["the bare id", "a sentence", "field: value", "field value", "the form as JSON", "the same id twice"])
def test_ldv_the_first_code_step_reads_every_shape_of_input(message):
    assert step(LDV).find_loan_id(message) == "LN-9001"


def test_ldv_the_first_code_step_reads_the_desk_message():
    """The desk's message also names the approval reference, the customer and the documents: only the loan id is taken."""
    assert step(LDV).find_loan_id(desk_message("LN-9001")) == "LN-9001"


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("loan_id", ["LN-9001", "LN-9006"])
def test_ldv_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, loan_id):
    s = step(LDV)
    message = desk_message(loan_id) if loan_id == "LN-9001" else "Compare the signed contract of loan %s with the approved terms." % loan_id
    files = code_files_of(LDV)
    found = run(pasted(files["1"], "", {"trigger.loan_id": loan_id}, as_json))
    assert found == loan_id
    assert run(pasted(files["1"], message, {}, as_json)) == loan_id
    r = reads(client, loan_id, message)
    values = {"get_approved_terms": r["terms"], "list_loan_documents": r["listed"], "find_the_loan": found}
    assert json.loads(run(pasted(files["2"], message, values, as_json))) == r["plan"]
    values.update({"get_document_one": r["documents"][0], "get_document_two": r["documents"][1], "get_document_three": r["documents"][2]})
    assert json.loads(run(pasted(files["3"], message, values, as_json))) == s.question(r["terms"], r["listed"], r["documents"])
    values["read_the_contract"] = right(loan_id)
    args = json.loads(run(pasted(files["4"], message, values, as_json)))
    assert args == s.save_body(r["terms"], r["listed"], r["documents"], right(loan_id))
    saved = saved_of(client, loan_id, args)
    reply = run(pasted(files["5"], message, dict(values, save_document_differences=saved), as_json))
    assert reply == s.render_reply(r["terms"], r["listed"], r["documents"], right(loan_id), saved)
