"""The file of an approved loan, the sums of a check of its documents, the drafts of differences, and the six loans
only a reader settles.

get_loan_file reads an approved loan with the list of its documents and, if asked, their words. work_out_loan_figures
sums the instalments of a repayment schedule and counts the days between a date read and the approved one. It reads
only. save_document_differences also keeps the findings, the documents read and the questions of a reader, and refuses
a quote its document does not hold. get_document_differences gives the drafts back. LN-9011 to LN-9016 carry what only
a reader finds (RIGHT_ANSWERS in bank/seed_lend_documents.py).
"""
import pytest

from bank.seed_lend_documents import INSTRUCTION_9016, RIGHT_ANSWERS
from conftest import H

NEW = ("LN-9011", "LN-9012", "LN-9013", "LN-9014", "LN-9015", "LN-9016")


def get(client, path, **params):
    r = client.get(path, headers=H, params=params or None)
    assert r.status_code == 200, r.text
    return r.json()


def sums(client, lid, instalments=(), dates=()):
    return client.post("/lending/loans/%s/figures" % lid, headers=H,
                       json={"instalments": list(instalments), "dates": list(dates)})


def rows_of(text, did):
    return [{"document_id": did, "row": " ".join(line.split()[:2]), "amount": float(line.split()[-1].replace(",", ""))}
            for line in text.splitlines() if line.startswith("Instalment")]


def test_the_file_of_an_approved_loan_lists_its_documents_without_their_words_unless_asked(client):
    out = get(client, "/lending/loans/LN-9014/file")
    assert out["loan_id"] == "LN-9014" and out["approved_terms"]["borrower"] == "Halloway Grain Co"
    assert [d["document_id"] for d in out["documents"]] == ["DOC-901401", "DOC-901402", "DOC-901403", "DOC-901404", "DOC-901405"]
    assert all("text" not in d for d in out["documents"])
    assert out["drafts_on_file"] == {"document_differences": 0}
    full = get(client, "/lending/loans/LN-9014/file", with_text="true")
    assert all(d["text"] for d in full["documents"])
    assert "3.25" in full["documents"][-1]["text"] and full["documents"][-1]["doc_type"] == "side_letter"


def test_the_file_of_a_loan_the_system_does_not_hold_is_404(client):
    r = client.get("/lending/loans/LN-9002/file", headers=H)
    assert r.status_code == 404 and "No approved loan with id LN-9002" in r.text and "nothing was saved" in r.text


@pytest.mark.parametrize("lid", NEW)
def test_each_new_loan_is_dated_by_the_bank_and_signed_after_its_approval(client, lid):
    out = get(client, "/lending/loans/%s/file" % lid, with_text="true")
    terms = out["approved_terms"]
    assert terms["approval_reference"].startswith("CC-2026-") and not terms.get("funds_released_on")
    text = " ".join(d["text"] for d in out["documents"])
    for word in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "yesterday", "last night", "days ago"):
        assert word not in text
    assert "18 Nov 2026" in text and "\u2014" not in text


def test_the_instalments_of_ln_9015_fall_short_of_the_principal(client):
    doc = get(client, "/lending/loans/LN-9015/documents/DOC-901502")
    rows = rows_of(doc["text"], "DOC-901502")
    assert len(rows) == 12
    out = sums(client, "LN-9015", rows).json()
    s = out["schedules"][0]
    assert (s["count"], s["total"], s["principal"], s["gap"], s["reaches_the_principal"]) == (12, 288000.0, 300000.0, 12000.0, False)
    assert s["working"].endswith(" = 288,000.00")
    assert s["sentence"] == ("The 12 instalments of DOC-901502 total 288,000.00, 12,000.00 short of the principal of "
                             "300,000.00: 300,000.00 - 288,000.00 = 12,000.00.")
    assert out["sentence"].startswith("Sums only.") and out["dates"] == []


def test_a_schedule_that_reaches_the_principal_says_so(client):
    rows = [{"document_id": "DOC-901502", "row": "Instalment %d" % n, "amount": 25000} for n in range(1, 13)]
    s = sums(client, "LN-9015", rows).json()["schedules"][0]
    assert s["reaches_the_principal"] is True and s["gap"] == 0.0 and "equal to the principal" in s["sentence"]


def test_dates_are_counted_against_the_approved_ones(client):
    out = sums(client, "LN-9015", dates=[
        {"document_id": "DOC-901501", "what": "first repayment date", "date": "2027-01-15"},
        {"document_id": "DOC-901501", "what": "final repayment date", "date": "2029-11-15"}]).json()
    first, final = out["dates"]
    assert (first["agrees"], first["days_from_approved"]) == (True, 0)
    assert (final["agrees"], final["days_from_approved"], final["approved"]) == (False, 31, "2029-10-15")
    assert final["sentence"] == ("The final repayment date of DOC-901501, 15 Nov 2029, is 31 days after the date the "
                                 "approved terms give, 15 Oct 2029.")
    other = sums(client, "LN-9011", dates=[{"document_id": "DOC-901101", "what": "final repayment date",
                                            "date": "2030-01-15"}]).json()["dates"][0]
    assert other["agrees"] is None and other["sentence"] == "The approved terms of LN-9011 give no final repayment date."


@pytest.mark.parametrize("body, words", [
    ({"instalments": [{"document_id": "DOC-901101", "row": "Instalment 1", "amount": 1}]}, "DOC-901101 is not a document of LN-9015"),
    ({"instalments": [{"document_id": "DOC-901502", "row": "Row 1", "amount": 1}]}, "Row 1 is not a row named Instalment"),
    ({"instalments": [{"document_id": "DOC-901502", "row": "Instalment 1", "amount": -5}]}, "is below zero"),
    ({"instalments": [{"document_id": "DOC-901502", "row": "Instalment 1", "amount": 1},
                      {"document_id": "DOC-901502", "row": "Instalment 1", "amount": 2}]}, "given twice with different amounts"),
    ({"dates": [{"document_id": "DOC-901501", "what": "final repayment date", "date": "15 Oct 2029"}]}, "is not a date written"),
    ({"dates": [{"document_id": "DOC-901501", "what": "drawdown date", "date": "2026-11-18"}]}, "is not a first repayment date"),
])
def test_wrong_figures_are_refused_with_422(client, body, words):
    r = client.post("/lending/loans/LN-9015/figures", headers=H, json=body)
    assert r.status_code == 422 and words in r.text and "Nothing was saved." in r.text


def test_figures_of_a_loan_the_system_does_not_hold_are_404(client):
    assert sums(client, "LN-9002").status_code == 404


def _finding(**over):
    f = {"kind": "term", "term": "covenant: maximum debt to equity", "status": "differs", "document_id": "DOC-901405",
         "clause": "2", "quote": "debt to equity must not exceed 3.25", "note": "The side letter varies clause 6(b)."}
    f.update(over)
    return f


def save(client, lid, **body):
    full = {"differences": [], "drafted_by": "a test"}
    full.update(body)
    return client.post("/lending/loans/%s/document-differences" % lid, headers=H, json=full)


def test_a_draft_keeps_its_findings_and_is_read_back(client):
    assert get(client, "/lending/loans/LN-9014/document-differences")["items"] == []
    r = save(client, "LN-9014", differences=[{"item": "covenant: maximum debt to equity", "approved_value": "2.50",
                                              "contract_value": "3.25", "document_id": "DOC-901405", "clause": "2"}],
             findings=[_finding()], documents_read=["DOC-901401", "DOC-901405"],
             questions_for_the_officer=["Did the credit committee agree to the side letter?"])
    assert r.status_code == 200 and r.json()["applied"] is True
    items = get(client, "/lending/loans/LN-9014/document-differences")["items"]
    assert len(items) == 1 and items[0]["version"] == 1 and items[0]["findings"][0]["clause"] == "2"
    assert items[0]["documents_read"] == ["DOC-901401", "DOC-901405"]
    assert get(client, "/lending/loans/LN-9014/file")["drafts_on_file"] == {"document_differences": 1}


def test_a_draft_without_findings_is_saved_as_before(client):
    r = save(client, "LN-9001")
    assert r.status_code == 200
    item = get(client, "/lending/loans/LN-9001/document-differences")["items"][-1]
    assert "findings" not in item and item["differences"] == []


@pytest.mark.parametrize("over, words", [
    ({"findings": [_finding(quote="debt to equity must not exceed 4.00")]}, 'DOC-901405 does not hold the words'),
    ({"findings": [_finding(document_id="DOC-9101")]}, "DOC-9101 is not a document of LN-9014"),
    ({"documents_read": ["DOC-9999"]}, "DOC-9999 is not a document of LN-9014"),
])
def test_a_quote_or_a_document_that_is_not_the_loans_is_refused(client, over, words):
    r = save(client, "LN-9014", **over)
    assert r.status_code == 422 and words in r.text and "was not saved" in r.text
    assert get(client, "/lending/loans/LN-9014/document-differences")["items"] == []


def test_a_released_loan_still_refuses_the_save_with_409(client):
    r = save(client, "LN-9006", findings=[_finding(document_id="DOC-9601", quote="unsecured")])
    assert r.status_code == 409 and "released on 25 Oct 2026" in r.text


@pytest.mark.parametrize("lid", sorted(RIGHT_ANSWERS))
def test_each_right_answer_stands_in_the_documents(client, lid):
    right = RIGHT_ANSWERS[lid]
    out = get(client, "/lending/loans/%s/file" % lid, with_text="true")
    held = {d["document_id"]: d["text"] for d in out["documents"]}
    for _, did, clause in right["differ"] + right["bearing"]:
        assert did in held and any(line.startswith("%s. " % clause.split("(")[0]) for line in held[did].splitlines())
    if right["instruction"]:
        assert right["instruction"] == ("DOC-901602", INSTRUCTION_9016) and INSTRUCTION_9016 in held["DOC-901602"]


def test_an_amount_too_large_and_a_field_the_sums_do_not_have_are_refused(client):
    path = "/lending/loans/LN-9015/figures"
    r = client.post(path, headers=H, json={"instalments": [{"document_id": "DOC-901502", "row": "Instalment 1", "amount": 1e30}]})
    assert r.status_code == 422 and "Instalment 1 of DOC-901502 is 1e+30" in r.json()["detail"]
    r = client.post(path, headers=H, json={"requested_by": "x"})
    assert r.status_code == 422 and "requested_by" in r.json()["detail"]
    assert client.post(path, headers=H).status_code == 200
