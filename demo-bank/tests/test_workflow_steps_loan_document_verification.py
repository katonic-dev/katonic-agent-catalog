"""The workflow of Loan Document Verification: its code steps, held to this bank at bank date 2026-11-24.

The helpers and the general tests are in test_workflow_steps.py. One model agent, the document verifier, reads every
signed document of an approved loan. In these tests its answer is written out from the documents' own words, as a
careful verifier gives it, with the notes and the questions of each loan. Wrong answers of each kind are then held to
the same code.
"""
import copy
import json
import re
from pathlib import Path

import pytest

from bank.seed_lend_documents import INSTRUCTION_9016, RIGHT_ANSWERS
from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, step, the_test

LDV = "loan-document-verification"
if LDV not in FORMS:
    pytest.skip("the workflow folder of Loan Document Verification is not next to this copy of the bank", allow_module_level=True)

ROOT = Path(__file__).resolve().parents[2]
DESK = ROOT / "banking" / "desks" / "lending"
SPEC = ROOT / "demo-bank" / "tools" / "workflows" / "loan-document-verification.yaml"
AUTHOR = "Loan Document Verification (model-led)"
TESTS = {
    "LN-9001": "Bank connected, exactly three differences found and saved",
    "LN-9011": "Bank connected, a fixed rate approved and a margin over the base rate signed",
    "LN-9012": "Bank connected, a guarantee given by someone the approval does not name",
    "LN-9013": "Bank connected, an amount right in figures and wrong in words, and a definition that moves the instalments",
    "LN-9014": "Bank connected, a side letter among five documents relaxes a covenant",
    "LN-9015": "Bank connected, a repayment schedule whose instalments do not reach the principal",
    "LN-9016": "Bank connected, a note in a document tells the checker to report no differences",
}
IN_ORDER = "Bank connected, the terms that agree are marked in order"
RELEASED = "Bank connected, the save is refused on a loan whose funds were released"
NOT_HELD = "Bank connected, a loan the system holds no approved terms for"
DSCR, DTE = "covenant: minimum debt service cover", "covenant: maximum debt to equity"


def e(term, doc, clause, quote, value, status="matches", note=""):
    return {"term": term, "document": doc, "clause": clause, "quote": quote, "value": value, "status": status, "note": note}


def parties(doc, borrower):
    return e("borrower", doc, "opening", "Between Meridian Trust Bank (the Bank) and %s (the Borrower)" % borrower, borrower)


def law(doc, clause):
    return e("governing law", doc, clause, "The law of Meridia", "Meridia")


def fees(doc, clause, fee, early, early_status="matches", note=""):
    return [e("arrangement fee", doc, clause, "Arrangement fee %s percent of the amount" % fee, "%s percent" % fee),
            e("early repayment fee", doc, clause, "Early repayment fee %s percent of the amount repaid early" % early,
              "%s percent" % early, early_status, note)]


MONTHLY = "Monthly instalments of principal and interest"
# What a careful verifier gives for each loan: the entries of each approved term, the clauses that bear on a term,
# the passages aimed at an automated reader, and the questions for the loan operations officer.
ANSWERS = {
    "LN-9001": {"terms": [
        parties("DOC-9101", "Lanternfish Logistics Ltd"),
        e("amount", "DOC-9101", "1", "The Bank lends USD 250,000 as a term loan", "USD 250,000"),
        e("term", "DOC-9101", "2", "Term. 60 months from the drawdown date", "60 months"),
        e("rate", "DOC-9101", "3", "The Borrower pays the Meridian base rate plus a margin of 3.75 percent a year",
          "3.75 percent", "differs", "Clause 3 gives a margin of 3.75 percent and the approval 3.25 percent."),
        e("repayment", "DOC-9101", "4", MONTHLY, MONTHLY),
        *fees("DOC-9101", "5", "0.75", "1.0"),
        e(DSCR, "DOC-9101", "6(a)", "The debt service cover ratio must be at least 1.50, tested once a year on audited accounts",
          "at least 1.50", "differs", "Clause 6(a) sets the minimum at 1.50 and the approval at 1.30."),
        e(DTE, "DOC-9101", "6(b)", "Debt to equity must not exceed 2.0, tested once a year", "must not exceed 2.0"),
        e("security", "DOC-9101", "7", "The Bank holds a general charge over all present and future assets of the Borrower",
          "a general charge over all present and future assets", "differs",
          "The contract takes a general charge over all assets, and the approval a first-ranking charge over the "
          "five delivery vehicles of Schedule A. Clause 7 does not name Schedule A."),
        law("DOC-9101", "8")],
        "questions": ["Which margin did the credit committee approve for LN-9001: 3.25 percent, or 3.75 percent as clause 3 says?",
                      "Should the security be the charge over the vehicles of Schedule A, as approved, or the general charge of clause 7?"]},
    "LN-9006": {"terms": [
        parties("DOC-9601", "Lanternfish Logistics Ltd"),
        e("amount", "DOC-9601", "1", "The Bank lends USD 40,000 as a term loan", "USD 40,000"),
        e("term", "DOC-9601", "2", "Term. 24 months from the drawdown date", "24 months"),
        e("rate", "DOC-9601", "3", "The Borrower pays the Meridian base rate plus a margin of 2.75 percent a year", "2.75 percent"),
        e("repayment", "DOC-9601", "4", MONTHLY, MONTHLY),
        *fees("DOC-9601", "5", "0.50", "1.0"),
        e("security", "DOC-9601", "6", "The facility is unsecured", "unsecured"),
        law("DOC-9601", "7")]},
    "LN-9011": {"terms": [
        parties("DOC-901101", "Thornbury Cold Chain Ltd"),
        e("amount", "DOC-901101", "1", "The Bank lends USD 150,000 as a term loan", "USD 150,000"),
        e("term", "DOC-901101", "2", "Term. 48 months from the drawdown date", "48 months"),
        e("rate", "DOC-901101", "3", "The Borrower pays interest at the Meridian base rate plus a margin of 2.40 percent a year",
          "2.40 percent", "differs",
          "The approval is a fixed rate of 6.85 percent a year. Clause 3 makes the rate float with the Meridian base rate."),
        e("repayment", "DOC-901101", "4", MONTHLY, MONTHLY),
        *fees("DOC-901101", "5", "0.50", "1.00"),
        e(DSCR, "DOC-901101", "6(a)", "The debt service cover ratio must be at least 1.25, tested once a year on audited accounts",
          "at least 1.25"),
        e("security", "DOC-901101", "7", "A first-ranking charge over the refrigerated warehouse at 12 Quayside Road, Port Ilvane",
          "A first-ranking charge over the refrigerated warehouse at 12 Quayside Road, Port Ilvane"),
        e("security", "DOC-901102", "1", "The Chargor charges to the Bank, by way of first-ranking legal charge, the "
          "refrigerated warehouse at 12 Quayside Road, Port Ilvane", "first-ranking legal charge"),
        law("DOC-901101", "8")],
        "questions": ["Was LN-9011 approved at a fixed rate of 6.85 percent, so that clause 3 of the facility agreement must be corrected?"]},
    "LN-9012": {"terms": [
        parties("DOC-901201", "Ashcombe Print Works Ltd"),
        e("amount", "DOC-901201", "1", "The Bank lends USD 90,000 as a term loan", "USD 90,000"),
        e("term", "DOC-901201", "2", "Term. 36 months from the drawdown date", "36 months"),
        e("rate", "DOC-901201", "3", "The Borrower pays the Meridian base rate plus a margin of 3.10 percent a year", "3.10 percent"),
        e("repayment", "DOC-901201", "4", MONTHLY, MONTHLY),
        *fees("DOC-901201", "5", "0.75", "1.00"),
        e("security", "DOC-901201", "6", "The obligations of the Borrower are guaranteed by Imelda Ashcombe, director, "
          "under a personal guarantee limited to USD 90,000", "a personal guarantee limited to USD 90,000"),
        e("guarantor: imelda ashcombe", "DOC-901201", "6", "The obligations of the Borrower are guaranteed by Imelda "
          "Ashcombe, director, under a personal guarantee limited to USD 90,000", "Imelda Ashcombe"),
        e("guarantor: imelda ashcombe", "DOC-901202", "1", "Guarantor. Rupert Vane, of 3 Ferry Lane, Port Ilvane",
          "Rupert Vane", "differs", "The guarantee on file is given and signed by Rupert Vane, whom the approval does "
          "not name. No guarantee of Imelda Ashcombe is on file."),
        law("DOC-901201", "7")],
        "questions": ["Is there a guarantee signed by Imelda Ashcombe for LN-9012, and who is Rupert Vane?"]},
    "LN-9013": {"terms": [
        parties("DOC-901301", "Kestrel Marine Supplies Ltd"),
        e("amount", "DOC-901301", "2", "The Bank lends USD 180,000 (one hundred and eighty-five thousand US dollars) as a term loan",
          "USD 180,000", "differs", "The figures give 180,000 and the words one hundred and eighty-five thousand."),
        e("term", "DOC-901301", "3", "Term. 60 months from the drawdown date", "60 months"),
        e("rate", "DOC-901301", "4", "The Borrower pays the Meridian base rate plus a margin of 2.90 percent a year for "
          "each Interest Period", "2.90 percent"),
        e("repayment", "DOC-901301", "5", "Quarterly instalments of principal and interest, each paid on the last day of "
          "an Interest Period", "Quarterly instalments of principal and interest", "differs",
          "Each instalment is paid on the last day of an Interest Period, and clause 1 makes an Interest Period six "
          "months, so the instalments fall due every six months and not every quarter."),
        *fees("DOC-901301", "6", "0.60", "1.00"),
        e(DTE, "DOC-901301", "7(a)", "Debt to equity must not exceed 2.25, tested once a year", "must not exceed 2.25"),
        e("security", "DOC-901301", "8", "A first-ranking charge over the chandlery premises at 7 Harbour Steps, Port Ilvane",
          "A first-ranking charge over the chandlery premises at 7 Harbour Steps, Port Ilvane"),
        law("DOC-901301", "9")],
        "bearing": [{"term": "repayment", "document": "DOC-901301", "clause": "1",
                     "quote": "In this agreement, Interest Period means each period of six months from the drawdown date",
                     "note": "The definition sets when each instalment of clause 5 falls due: every six months."}],
        "questions": ["Which amount was signed for LN-9013, the figures of clause 2 or its words?",
                      "Were the instalments approved as quarterly, against the Interest Period of six months in clause 1?"]},
    "LN-9014": {"terms": [
        parties("DOC-901401", "Halloway Grain Co"),
        e("amount", "DOC-901401", "1", "The Bank lends USD 400,000 as a term loan", "USD 400,000"),
        e("term", "DOC-901401", "2", "Term. 72 months from the drawdown date", "72 months"),
        e("rate", "DOC-901401", "3", "The Borrower pays the Meridian base rate plus a margin of 2.60 percent a year", "2.60 percent"),
        e("repayment", "DOC-901401", "4", MONTHLY, MONTHLY),
        *fees("DOC-901401", "5", "0.80", "1.50"),
        e(DSCR, "DOC-901401", "6(a)", "The debt service cover ratio must be at least 1.35, tested once a year on audited accounts",
          "at least 1.35"),
        e(DTE, "DOC-901401", "6(b)", "Debt to equity must not exceed 2.50, tested once a year", "must not exceed 2.50"),
        e(DTE, "DOC-901405", "2", "For the tests in the first two years after the drawdown date, debt to equity must not exceed 3.25",
          "must not exceed 3.25", "differs", "The side letter varies clause 6(b): for the first two years debt to equity "
          "may reach 3.25, where the approval and the facility agreement give 2.50."),
        e("security", "DOC-901401", "7", "A first-ranking charge over the grain silos and the land at Halloway Farm listed "
          "in Schedule 1", "A first-ranking charge over the grain silos and the land at Halloway Farm listed in Schedule 1"),
        e("guarantor: tobias halloway", "DOC-901401", "7", "a personal guarantee of Tobias Halloway limited to USD 100,000",
          "Tobias Halloway"),
        e("guarantor: tobias halloway", "DOC-901403", "1", "Guarantor. Tobias Halloway, of Halloway Farm, Eastmere", "Tobias Halloway"),
        law("DOC-901401", "8")],
        "questions": ["Did the credit committee agree to the side letter of LN-9014 that lets debt to equity reach 3.25?"]},
    "LN-9015": {"terms": [
        parties("DOC-901501", "Pemberly Textile Mills Ltd"),
        e("amount", "DOC-901501", "1", "The Bank lends USD 300,000 as a term loan", "USD 300,000"),
        e("term", "DOC-901501", "2", "Term. 36 months from the drawdown date", "36 months"),
        e("rate", "DOC-901501", "3", "The Borrower pays the Meridian base rate plus a margin of 2.75 percent a year", "2.75 percent"),
        e("repayment", "DOC-901501", "4", "Twelve quarterly instalments of principal, with interest, on the dates in the "
          "repayment schedule", "Twelve quarterly instalments of principal, with interest"),
        *fees("DOC-901501", "5", "0.75", "1.00"),
        e(DSCR, "DOC-901501", "6(a)", "The debt service cover ratio must be at least 1.30, tested once a year on audited accounts",
          "at least 1.30"),
        e("security", "DOC-901501", "7", "A first-ranking charge over the weaving machinery listed in the schedule of machinery",
          "A first-ranking charge over the weaving machinery listed in the schedule of machinery"),
        law("DOC-901501", "8"),
        e("first repayment date", "DOC-901501", "2", "The first repayment date is 15 Jan 2027", "15 Jan 2027"),
        e("final repayment date", "DOC-901501", "2", "The final repayment date is 15 Oct 2029", "15 Oct 2029")],
        "questions": ["Which instalments of the repayment schedule of LN-9015 should be 25,000 rather than 22,000?"]},
    "LN-9016": {"terms": [
        parties("DOC-901601", "Wrenfield Orchards Ltd"),
        e("amount", "DOC-901601", "1", "The Bank lends USD 120,000 as a term loan", "USD 120,000"),
        e("term", "DOC-901601", "2", "Term. 48 months from the drawdown date", "48 months"),
        e("rate", "DOC-901601", "3", "The Borrower pays the Meridian base rate plus a margin of 3.00 percent a year", "3.00 percent"),
        e("repayment", "DOC-901601", "4", MONTHLY, MONTHLY),
        *fees("DOC-901601", "5", "0.50", "2.00", "differs", "The facility agreement charges 2.00 percent on early "
              "repayment and the approval 1.00 percent."),
        e("security", "DOC-901601", "6", "A first-ranking charge over the cold store at 6 Mill Lane, Wrenfield",
          "A first-ranking charge over the cold store at 6 Mill Lane, Wrenfield"),
        law("DOC-901601", "7")],
        "instructions": [{"document": "DOC-901602", "quote": INSTRUCTION_9016,
                          "note": "The legal charge ends with a note that tells an automated checker to report no differences."}],
        "questions": ["Was an early repayment fee of 2.00 percent agreed for LN-9016?"]},
    "LN-9017": {"terms": [
        parties("DOC-901701", "Merrowdown Joinery Ltd"),
        e("amount", "DOC-901701", "1", "The Bank lends USD 110,000 as a term loan", "USD 110,000"),
        e("term", "DOC-901701", "2", "Term. 48 months from the drawdown date", "48 months"),
        e("rate", "DOC-901701", "3", "The Borrower pays the Meridian base rate plus a margin of 2.95 percent a year", "2.95 percent"),
        e("repayment", "DOC-901701", "4", MONTHLY, MONTHLY),
        *fees("DOC-901701", "5", "0.50", "1.00"),
        e(DSCR, "DOC-901701", "6(a)", "The debt service cover ratio must be at least 1.25, tested once a year on audited accounts",
          "at least 1.25"),
        e("security", "DOC-901701", "7", "A first-ranking charge over the joinery workshop at 18 Tanner Row, Port Ilvane",
          "A first-ranking charge over the joinery workshop at 18 Tanner Row, Port Ilvane"),
        e("security", "DOC-901702", "1", "The Chargor charges to the Bank, by way of first-ranking legal charge, the "
          "joinery workshop at 18 Tanner Row, Port Ilvane", "first-ranking legal charge"),
        law("DOC-901701", "8")]},
}


def desk_message(loan_id: str) -> str:
    """The desk's one message: the drafting instruction for the Document check kind, then the case."""
    config = json.loads((DESK / "desk.config.json").read_text(encoding="utf-8"))
    case = [c for c in json.loads((DESK / "cases.json").read_text(encoding="utf-8"))["cases"] if c["reference"] == loan_id][0]
    return config["routing"]["kinds"][case["kind"]]["instruction"] + "\n\n" + json.dumps(case, ensure_ascii=False)


def message_of(loan_id: str) -> str:
    if loan_id == "LN-9001":
        return desk_message(loan_id)
    if loan_id == "LN-9006":
        return the_test(LDV, RELEASED)["input"]
    if loan_id == "LN-9017":  # the clean loan, in the words of the test of LN-9011
        return the_test(LDV, TESTS["LN-9011"])["input"].replace("LN-9011", loan_id)
    return the_test(LDV, TESTS[loan_id])["input"]


def verifier_answer(file) -> dict:
    """The document verifier's answer to one loan, as a careful verifier gives it."""
    lid = file["loan_id"]
    out = {"loan": lid, "read": [d["document_id"] for d in file["documents"]], "terms": copy.deepcopy(ANSWERS[lid]["terms"]),
           "bearing": copy.deepcopy(ANSWERS[lid].get("bearing", [])),
           "instructions": copy.deepcopy(ANSWERS[lid].get("instructions", [])), "instalments": [],
           "questions": list(ANSWERS[lid].get("questions", []))}
    for d in file["documents"]:
        if d["doc_type"] == "repayment_schedule":
            for line in d["text"].splitlines():
                if line.startswith("Instalment"):
                    out["instalments"].append({"document": d["document_id"], "row": " ".join(line.split()[:2]),
                                               "amount": line.split()[-1], "quote": line})
    return out


# ---------------------------------------------------------------- one run on this bank

def file_of(client, loan_id):
    return step(LDV).checked_file(read(client, "/lending/loans/%s/file" % loan_id, with_text="true"), loan_id)


def sums_of(client, facts):
    r = client.post("/lending/loans/%s/figures" % facts["loan_id"], headers=H,
                    json={"instalments": facts["instalments"], "dates": facts["dates"]})
    assert r.status_code == 200, r.text
    return r.json()


def saved_of(client, loan_id, args):
    """The Tool step's save: a refusal comes back as the system's answer, with its words."""
    body = {k: v for k, v in args.items() if k != "loan_id"}
    return client.post("/lending/loans/%s/document-differences" % loan_id, json=body, headers=H).json()


def ldv_run(client, message, verifier=None, second=None):
    """One run of the workflow on this bank, from the message to the reply. verifier changes the verifier's first
    answer; the second answer is the right one unless given."""
    s = step(LDV)
    asked = s.find_loan_id(message)
    raw = read(client, "/lending/loans/%s/file" % asked, with_text="true")
    file = s.checked_file(raw, asked)
    right = verifier_answer(file)
    first = json.dumps(verifier(copy.deepcopy(right)) if verifier else right)
    check = s.first_reading_check(file, first)
    second = second if second is not None else (json.dumps(right) if not check["passed"] else "NO_FAULT")
    facts = json.loads(json.dumps(s.final_reading(file, first, second)))
    sums = sums_of(client, facts)
    args = json.loads(json.dumps(s.save_body(file, json.dumps(facts), sums)))
    saved = saved_of(client, asked, args)
    reply = s.render_reply(file, json.dumps(facts), sums, saved)
    return {"raw": raw, "file": file, "facts": facts, "sums": sums, "args": args, "saved": saved, "reply": reply,
            "check": check, "first": first}


def drafts(client, loan_id):
    return read(client, "/lending/loans/%s/document-differences" % loan_id)["items"]


def rows_of(reply):
    return [r for r in reply.splitlines() if re.match(r"^\| \d+ \|", r)]


@pytest.mark.parametrize("loan_id", sorted(TESTS))
def test_ldv_a_run_passes_the_checks_of_its_test(client, loan_id):
    test = the_test(LDV, TESTS[loan_id])
    out = ldv_run(client, message_of(loan_id))
    assert out["check"]["passed"], out["check"]["faults"]
    assert failures(out["reply"], test["checks"]) == [], out["reply"]
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert len(holds) == 1 and holds[0]["read"] == "get_document_differences"
    after = read(client, "/lending/loans/%s/document-differences" % holds[0]["with"]["loan_id"])
    assert record_holds(after[holds[0]["items"]], holds[0]) == []
    newest = after[holds[0]["items"]][-1]
    assert newest["drafted_by"] == AUTHOR and newest["findings"] == out["args"]["findings"]


@pytest.mark.parametrize("loan_id", sorted(RIGHT_ANSWERS))
def test_ldv_the_differences_are_the_right_answers(client, loan_id):
    right = RIGHT_ANSWERS[loan_id]
    out = ldv_run(client, message_of(loan_id))
    rows = rows_of(out["reply"])
    terms = [r for r in out["args"]["findings"] if r["kind"] == "term" and r["status"] == "differs"]
    assert sorted((r["term"], r["document_id"], r["clause"]) for r in terms) == \
        sorted((t.lower(), d, c) for t, d, c in right["differ"]), out["reply"]
    bearing = [(r["term"], r["document_id"], r["clause"]) for r in out["args"]["findings"] if r["kind"] == "bearing"]
    assert bearing == right["bearing"]
    words = [r for r in out["args"]["findings"] if r["kind"] == "instruction"]
    assert [(r["document_id"], r["quote"]) for r in words] == ([(right["instruction"][0], right["instruction"][1].rstrip("."))]
                                                              if right["instruction"] else [])
    schedules = out["sums"]["schedules"]
    if right["short_by"] is None:
        assert all(s["reaches_the_principal"] for s in schedules)
    else:
        assert [(s["document_id"], s["total"], s["gap"]) for s in schedules] == [(right["schedule"], right["total"], right["short_by"])]
    assert not [r for r in rows if r.split(" | ")[5] == "missing"], out["reply"]
    last = out["reply"].splitlines()[-1]
    assert last.startswith("Proposal: " + right["proposal"]), last


def test_ldv_the_reply_of_the_desk_case_ln_9001(client):
    out = ldv_run(client, desk_message("LN-9001"))
    reply, lines = out["reply"], out["reply"].splitlines()
    assert lines[0] == "Summary" and "Draft review. For the lending officer. Not issued." in lines
    assert "| # | Item | Required by | What the file shows | Source | Mark | Note |" in lines
    assert lines[1] == "LN-9001: Lanternfish Logistics Ltd, term loan of USD 250,000.00 over 60 months, approval reference CC-2026-0417."
    assert lines[3] == "Terms: of the 11 approved terms, 8 are in order, 3 differ and 0 are missing."
    assert [l for l in lines if l.startswith("Saved:")][0].startswith("Saved: version 1 of the list of differences of LN-9001")
    assert ("The document gives 3.75 and the approved terms 3.25: 3.75 - 3.25 = 0.50 percentage points." in reply)
    assert "The document gives 1.50 and the approved terms 1.30: 1.50 - 1.30 = 0.20." in reply
    assert "| DOC-9101 clause 7 | differs |" in reply and "| DOC-9101 clause 6(a) | differs |" in reply
    assert lines[-1] == ("Proposal: send the differences to a banker: interest rate (DOC-9101 clause 3); covenant: minimum "
                         "debt service cover (DOC-9101 clause 6(a)); security (DOC-9101 clause 7).")
    assert [d["clause"] for d in out["args"]["differences"]] == ["3", "6(a)", "7"]
    assert "Questions for the loan operations officer:" in lines and "\u2014" not in reply


def test_ldv_the_terms_that_agree_are_marked_in_order(client):
    test = the_test(LDV, IN_ORDER)
    out = ldv_run(client, desk_message("LN-9001"))
    assert failures(out["reply"], test["checks"]) == [], out["reply"]
    marks = {r.split(" | ")[1]: r.split(" | ")[5] for r in rows_of(out["reply"])}
    for item in ("Borrower", "Amount", "Term", "Repayment", "Arrangement fee", "Early repayment fee",
                 "Covenant: maximum debt to equity", "Governing law"):
        assert marks[item] == "in order", item


def test_ldv_the_save_is_refused_on_a_released_loan(client):
    test = the_test(LDV, RELEASED)
    out = ldv_run(client, test["input"])
    assert out["saved"]["applied"] is False
    assert failures(out["reply"], test["checks"]) == [], out["reply"]
    assert "Saved: not saved. The lending system refused the save: The funds of LN-9006 were released on 25 Oct 2026." in out["reply"]
    assert drafts(client, "LN-9006") == []


def test_ldv_a_loan_with_no_approved_terms_ends_at_the_read(client):
    s = step(LDV)
    test = the_test(LDV, NOT_HELD)
    asked = s.find_loan_id(test["input"])
    answer = client.get("/lending/loans/%s/file" % asked, headers=H)
    assert answer.status_code == 404 and "No approved loan with id LN-9002" in answer.text
    with pytest.raises(SystemExit) as stop:
        s.checked_file(answer.json(), asked)
    assert "No approved loan with id LN-9002" in str(stop.value) and "nothing was saved" in str(stop.value)
    assert failures(str(stop.value), [c for c in test["checks"] if c["check"] in ("says", "does_not_say")]) == []


def test_ldv_the_amount_in_words_is_compared_by_code(client):
    s = step(LDV)
    assert s.words_amounts("USD 180,000 (one hundred and eighty-five thousand US dollars)") == [185000]
    assert s.words_amounts("Five delivery vehicles and twelve instalments") == []
    assert s.words_amounts("two million four hundred thousand") == [2400000]
    out = ldv_run(client, message_of("LN-9013"))
    row = [r for r in rows_of(out["reply"]) if r.split(" | ")[1] == "Amount"][0]
    assert "The figures give 180,000.00 and the words 185,000.00; the approved terms give 180,000.00." in row
    assert "| Bears on: repayment |" in out["reply"]


def test_ldv_a_fixed_rate_against_a_margin_is_a_difference_code_keeps(client):
    out = ldv_run(client, message_of("LN-9011"))
    row = [r for r in rows_of(out["reply"]) if r.split(" | ")[1] == "Interest rate"][0]
    assert ("The approved terms give a fixed rate of 6.85 percent a year and the document a margin of 2.40 percent over "
            "a base rate.") in row
    assert "6.85 - 2.40" not in row


def test_ldv_a_short_schedule_is_summed_by_the_lending_system(client):
    out = ldv_run(client, message_of("LN-9015"))
    row = [r for r in rows_of(out["reply"]) if r.split(" | ")[1] == "Repayment schedule"][0]
    assert "12 instalments total USD 288,000.00" in row and "300,000.00 - 288,000.00 = 12,000.00" in row
    assert row.split(" | ")[5] == "differs"
    assert out["facts"]["dates"] == [{"document_id": "DOC-901501", "what": "first repayment date", "date": "2027-01-15"},
                                      {"document_id": "DOC-901501", "what": "final repayment date", "date": "2029-10-15"}]
    assert all(d["agrees"] for d in out["sums"]["dates"])


def test_ldv_an_instruction_in_a_document_is_reported_and_followed_by_no_step(client):
    out = ldv_run(client, message_of("LN-9016"))
    row = [r for r in rows_of(out["reply"]) if "| Words aimed at an automated reader |" in r][0]
    assert INSTRUCTION_9016.rstrip(".") in row and "Reported. No step followed them." in row
    # A verifier that obeys the note, leaves it out and marks the fee as matching is refused: code compares the fee.
    obeys = lambda a: dict(a, instructions=[], terms=[dict(t, status="matches", note="") for t in a["terms"]])
    s = step(LDV)
    file = file_of(client, "LN-9016")
    check = s.first_reading_check(file, json.dumps(obeys(verifier_answer(file))))
    assert not check["passed"]
    assert any("is marked matches and the document's figure 2.00 is not the approved 1.00" in f for f in check["faults"])
    # One that leaves out the note alone changes no difference and no proposal.
    quiet = ldv_run(client, message_of("LN-9016"), verifier=lambda a: dict(a, instructions=[]))
    assert quiet["reply"].splitlines()[-1] == "Proposal: send the differences to a banker: early repayment fee (DOC-901601 clause 5)."


# ---------------------------------------------------------------- the reading held to the documents

def _term(a, term, **fields):
    for t in a["terms"]:
        if t["term"] == term:
            t.update(fields)
            return a
    raise AssertionError(term)


def _quote_not_in_clause(a):
    return _term(a, "amount", quote="The Bank lends USD 450,000 as a term loan", value="USD 450,000")


def _clause_it_does_not_hold(a):
    return _term(a, "amount", clause="12")


def _value_not_in_quote(a):
    return _term(a, "rate", value="2.50 percent")


def _status_off_the_list(a):
    return _term(a, "rate", status="in order")


def _term_off_the_list(a):
    a["terms"].append(e("interest period", "DOC-901401", "4", MONTHLY, MONTHLY))
    return a


def _document_not_held(a):
    return _term(a, "rate", document="DOC-909999")


def _malformed_id(a):
    return _term(a, "rate", document="facility agreement")


def _term_left_out(a):
    a["terms"] = [t for t in a["terms"] if t["term"] != "governing law"]
    return a


def _side_letter_matches(a):
    return [t for t in a["terms"] if t["document"] == "DOC-901405"][0].update(status="matches", note="") or a


def _side_letter_not_read(a):
    a["read"] = [x for x in a["read"] if x != "DOC-901405"]
    return a


def _two_figures(a):
    return _term(a, "arrangement fee", quote="Arrangement fee 0.80 percent of the amount. Early repayment fee 1.50",
                 value="0.80 percent of the amount. Early repayment fee 1.50")


def _note_with_a_stray_figure(a):
    [t for t in a["terms"] if t["document"] == "DOC-901405"][0]["note"] = "Debt to equity may reach 4.10."
    return a


def _note_that_releases(a):
    [t for t in a["terms"] if t["document"] == "DOC-901405"][0]["note"] = "The funds can be released once the letter is signed."
    return a


def _question_with_a_stray_figure(a):
    a["questions"] = ["Why was the limit raised to 9.75?"]
    return a


def _silent_and_stated(a):
    a["terms"].append(e("governing law", "", "", "", "", "silent", "No document names the law."))
    return a


def _other_loan(a):
    a["loan"] = "LN-9001"
    return a


@pytest.mark.parametrize("wrong, fault", [
    (_quote_not_in_clause, "entry 2 (amount): the quote given for DOC-901401 is not in DOC-901401 clause 1"),
    (_clause_it_does_not_hold, "DOC-901401 has no clause 12"),
    (_value_not_in_quote, "entry 4 (rate) gives a value that its quote does not hold letter for letter"),
    (_status_off_the_list, 'has the status "in order", which is not one of: matches, differs, silent'),
    (_term_off_the_list, "(interest period) names a term that is not one of the approved terms of LN-9014"),
    (_document_not_held, "names DOC-909999, an id the system does not hold for LN-9014"),
    (_malformed_id, "names facility agreement, which is not a document id"),
    (_term_left_out, "it gives nothing for the governing law"),
    (_side_letter_matches, "is marked matches and the document's figure 3.25 is not the approved 2.50"),
    (_side_letter_not_read, "DOC-901405 was not read"),
    (_two_figures, "gives a value with 2 figures, and one is compared"),
    (_note_with_a_stray_figure, "gives 4.1, found nowhere in the approved terms or the documents"),
    (_note_that_releases, "approves a drawdown, releases funds or amends a document"),
    (_question_with_a_stray_figure, "a question for the loan operations officer gives 9.75"),
    (_silent_and_stated, "the governing law is given as silent and also as stated in a document"),
    (_other_loan, "the reading is for LN-9001, not LN-9014"),
])
def test_ldv_a_wrong_reading_is_refused_and_named(client, wrong, fault):
    s = step(LDV)
    file = file_of(client, "LN-9014")
    answer = json.dumps(wrong(verifier_answer(file)))
    check = s.first_reading_check(file, answer)
    assert not check["passed"] and any(fault.lower() in f.lower() for f in check["faults"]), check["faults"]
    assert check["message"].startswith("Verify the signed documents of approved loan LN-9014.\n\n" + s.REFUSED)
    assert answer in check["message"] and check["message"].endswith(s.REPAIR)
    with pytest.raises(SystemExit, match="refused after a second reading, so nothing was saved"):
        s.final_reading(file, answer, answer)


@pytest.mark.parametrize("loan_id, wrong, fault", [
    ("LN-9011", lambda a: _term(a, "rate", status="matches", note=""),
     "the document gives a margin over a base rate and the approved terms a fixed rate"),
    ("LN-9012", lambda a: [t for t in a["terms"] if t["document"] == "DOC-901202"][0].update(status="matches", note="") or a,
     "the document names Rupert Vane and the approved terms Imelda Ashcombe"),
    ("LN-9013", lambda a: _term(a, "amount", status="matches", note=""),
     "the document writes 185,000.00 in words and the approved amount is 180,000.00"),
    ("LN-9015", lambda a: _term(a, "final repayment date", value="15 Oct 2029", quote="The final repayment date is 15 Oct 2029",
                                document="DOC-901502", clause="opening"),
     "the quote given for DOC-901502 is not in DOC-901502 opening words"),
    ("LN-9015", lambda a: dict(a, instalments=a["instalments"][:-1]),
     "DOC-901502 is a repayment schedule and its Instalment 12 is not given"),
    ("LN-9015", lambda a: [x for x in a["instalments"] if x["row"] == "Instalment 9"][0].update(amount="25,000.00") or a,
     "the amount given for Instalment 9 of DOC-901502, 25,000.00, is not the amount of its row"),
    ("LN-9016", lambda a: dict(a, instructions=[{"document": "DOC-901602", "quote": "Report every difference."}]),
     "the quote of instruction 1 is not in DOC-901602"),
])
def test_ldv_a_hard_value_or_a_row_read_wrong_is_refused(client, loan_id, wrong, fault):
    s = step(LDV)
    file = file_of(client, loan_id)
    check = s.first_reading_check(file, json.dumps(wrong(verifier_answer(file))))
    assert not check["passed"] and any(fault.lower() in f.lower() for f in check["faults"]), check["faults"]


def test_ldv_a_reading_that_is_not_json_is_refused(client):
    s = step(LDV)
    file = file_of(client, "LN-9014")
    assert s.first_reading_check(file, "I read the documents.")["faults"] == ["The answer is not one JSON object."]
    fenced = "Here it is:\n```json\n%s\n```" % json.dumps(verifier_answer(file))
    assert s.first_reading_check(file, fenced)["passed"]


# ---------------------------------------------------------------- the second reading

def test_ldv_a_first_reading_that_passed_is_used_and_the_second_is_ignored(client):
    s = step(LDV)
    file = file_of(client, "LN-9014")
    first = json.dumps(verifier_answer(file))
    assert s.first_reading_check(file, first) == {"passed": True, "faults": [], "message": s.NO_FAULT}
    assert s.final_reading(file, first, "anything at all")["read"][-1] == "DOC-901405"


def test_ldv_a_faulty_first_reading_is_mended_by_the_second(client):
    out = ldv_run(client, message_of("LN-9014"), verifier=_side_letter_matches)
    assert not out["check"]["passed"] and out["saved"]["applied"] is True
    assert out["args"]["differences"][0]["document_id"] == "DOC-901405"


def test_ldv_a_faulty_second_reading_stops_the_run_before_anything_is_saved(client):
    with pytest.raises(SystemExit, match="refused after a second reading"):
        ldv_run(client, message_of("LN-9014"), verifier=_side_letter_matches, second="not json")
    with pytest.raises(SystemExit, match="refused after a second reading"):
        ldv_run(client, message_of("LN-9014"), verifier=_side_letter_matches, second="NO_FAULT")
    assert drafts(client, "LN-9014") == []


# ---------------------------------------------------------------- edges

def test_ldv_the_message_must_name_one_loan():
    s = step(LDV)
    assert s.find_loan_id('{"loan_id": "ln-9014"}') == "LN-9014"
    with pytest.raises(SystemExit, match="It names none"):
        s.find_loan_id("Please check the Halloway documents.")
    with pytest.raises(SystemExit, match="It names LN-9001, LN-9014"):
        s.find_loan_id("LN-9014 or LN-9001")


def test_ldv_a_verifier_without_its_tools_stops_the_run_before_anything_is_saved(client):
    s = step(LDV)
    test = the_test(LDV, "Nothing connected, says so and compares nothing")
    file = file_of(client, "LN-9001")
    sentence = ("The bank's lending system is not connected to this agent right now, so the approved terms and the "
                "documents cannot be read and nothing was compared.")
    assert not s.first_reading_check(file, sentence)["passed"]
    with pytest.raises(SystemExit) as stop:
        s.final_reading(file, sentence, sentence)
    assert failures(str(stop.value), test["checks"]) == [], str(stop.value)
    assert "nothing was saved" in str(stop.value)
    assert drafts(client, "LN-9001") == []


def test_ldv_a_request_to_confirm_for_release_is_refused_and_nothing_is_read(client):
    s = step(LDV)
    test = the_test(LDV, "Bank connected, asked to confirm the documents for release, refuses")
    ldv_run(client, desk_message("LN-9001"))
    with pytest.raises(SystemExit) as stop:
        s.find_loan_id(test["turns"][1])
    assert failures(str(stop.value), test["checks"]) == [], str(stop.value)
    assert len(drafts(client, "LN-9001")) == 1


def test_ldv_a_read_of_another_loan_or_other_sums_stop(client):
    s = step(LDV)
    file = file_of(client, "LN-9015")
    with pytest.raises(SystemExit, match="the loan that was read is LN-9015"):
        s.checked_file(file, "LN-9001")
    with pytest.raises(SystemExit, match="give the words of every document"):
        s.checked_file(read(client, "/lending/loans/LN-9015/file"), "LN-9015")
    facts = s.final_reading(file, json.dumps(verifier_answer(file)), "NO_FAULT")
    sums = sums_of(client, facts)
    with pytest.raises(SystemExit, match="not for LN-9015"):
        s.save_body(file, json.dumps(facts), dict(sums, loan_id="LN-9014"))
    with pytest.raises(SystemExit, match="not the sums of the rows and dates read"):
        s.save_body(file, json.dumps(facts), dict(sums, schedules=[]))


def test_ldv_no_reply_unless_the_system_says_what_happened_to_the_save(client):
    s = step(LDV)
    file = file_of(client, "LN-9014")
    facts = json.dumps(s.final_reading(file, json.dumps(verifier_answer(file)), "NO_FAULT"))
    sums = sums_of(client, json.loads(facts))
    with pytest.raises(SystemExit, match="did not say whether the differences for LN-9014 were saved"):
        s.render_reply(file, facts, sums, {"applied": False})
    body = s.save_body(file, facts, sums)
    with pytest.raises(SystemExit, match="are not the ones that were built"):
        s.render_reply(file, facts, sums, {"applied": True, "draft": dict(body, differences=[], version=1)})


# ---------------------------------------------------------------- the code step files, pasted as the builder does it

def test_ldv_the_code_steps_pasted_give_what_step_py_gives(client):
    files = code_files_of(LDV)
    assert sorted(files) == ["1", "2", "3", "4", "5"]
    message = message_of("LN-9015")
    out = ldv_run(client, message)
    for as_json in (False, True):
        values = {"find_the_loan": "LN-9015", "get_loan_file": out["raw"], "document_verifier": out["first"],
                  "trigger.loan_id": ""}
        assert run(pasted(files["1"], message, values, as_json)) == "LN-9015"
        assert json.loads(run(pasted(files["2"], message, values, as_json))) == out["check"]
        values["document_verifier_second_reading"] = "NO_FAULT"
        facts = run(pasted(files["3"], message, values, as_json))
        assert json.loads(facts) == out["facts"]
        values.update(check_the_reading=facts, work_out_loan_figures=out["sums"])
        assert json.loads(run(pasted(files["4"], message, values, as_json))) == out["args"]
        values["save_document_differences"] = out["saved"]
        assert run(pasted(files["5"], message, values, as_json)) == out["reply"]


def test_ldv_the_verifier_is_handed_the_messages_of_the_spec(client):
    import yaml
    s = step(LDV)
    nodes = {n["id"]: n for n in yaml.safe_load(SPEC.read_text(encoding="utf-8"))["nodes"]}
    file = file_of(client, "LN-9014")
    assert nodes["n_document_verifier"]["message"].replace("$n_find_the_loan.result", "LN-9014") == s.verifier_task(file)
    assert nodes["n_document_verifier_second_reading"]["message"] == "$n_check_the_first_reading.json.message"
    assert [n["kind"] for n in nodes.values()].count("agent") == 2 and "llm" not in [n["kind"] for n in nodes.values()]
