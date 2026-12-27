"""Lending: loan applications, documents, policy and approved loans."""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..fields import FiniteNumber, NameOrAgent
from . import lending_credit, lending_decision, lending_documents, lending_intake

KEY = "lending"
TITLE = "Lending"
LINE = "Loan applications, their documents, the credit policy and approved loans."


SOURCE_HELP = ("Where the figure was read. Either a document id of this application, as listed by list_application_documents, for "
               "example DOC-8203, or the word FORM when the figure is written on the application form itself, or the word RECORD "
               "when it is on the application record (the amount, the term, the indicative rate or the indicative instalment).")


class Figure(BaseModel):
    name: str = Field(..., description="Figure name, for example average_monthly_turnover. Free text.")
    value: str = Field(..., description="Figure value with its unit, for example 51400 USD.")
    source_document_id: str = Field(..., description=SOURCE_HELP)


class ChecklistRow(BaseModel):
    document_type: str = Field(..., min_length=1, description="A type from the policy's required documents, for example tax_return.")
    document_id: str = Field("", description="The document of this application that meets it, for example DOC-8304, or empty when none was received.")
    mark: Literal["in order", "missing", "differs"] = Field(..., description="in order, missing or differs.")
    note: str = Field("", description="Why, in plain words.")


class IntakeFinding(BaseModel):
    kind: str = Field(..., min_length=1, description="What the finding is about, in plain words, for example figure, name, "
                                                     "year, signature, scan or instruction.")
    document_id: str = Field(..., min_length=1, description="The document of this application the words are taken from, for example DOC-8104.")
    quote: str = Field(..., min_length=1, description="The words, copied exactly as the document gives them.")
    note: str = Field(..., min_length=1, description="What the words show, in plain sentences.")


class MissingItems(BaseModel):
    missing_items: list[str] = Field(default_factory=list, description="Required document types that are missing. Each is a type from the "
                                     "application's document checklist. For personal_loan: identity_document, payslips_3_months, "
                                     "bank_statements_3_months, employment_letter. For business_loan_small: company_registration, "
                                     "financial_statements, bank_statements_6_months, tax_return, ownership_declaration, directors_identity. "
                                     "Leave the list empty if nothing is missing.")
    extracted_figures: list[Figure] = Field(default_factory=list, description="Figures read from the documents and from the application form. "
                                            "Each has a name, a value with its unit and a source: a document id or FORM.")
    notes: str = Field("", description="Anything else, for example a figure that differs between sources.")
    checklist: list[ChecklistRow] = Field(default_factory=list, description="Optional. One row for each document the policy "
                                          "requires for the product, in the policy's order, with its mark and why.")
    findings: list[IntakeFinding] = Field(default_factory=list, description="Optional. What a reader of the documents found "
                                          "that the loan officer should read, each with the words it rests on. A quote "
                                          "that is not in its document is refused with 422 and nothing is saved.")
    questions_for_the_applicant: list[str] = Field(default_factory=list, description="Optional. Questions the loan officer "
                                                   "may put to the applicant. Nothing is sent.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


class Ratio(BaseModel):
    name: str = Field(..., description="Ratio name as the policy writes it: debt_to_income (personal_loan) or current_ratio, "
                                       "debt_to_equity, debt_service_cover (business_loan_small). get_credit_policy lists them.")
    value: FiniteNumber = Field(..., description="Computed value, for example 3.31.")
    threshold: str = Field("", description="Policy threshold as written in the policy, for example at least 1.25.")
    calculation: str = Field("", description="How it was computed, with the figures used.")


class FigureSource(BaseModel):
    figure: str = Field(..., description="Figure name, for example latest_year_ebitda. Free text.")
    value: str = Field(..., description="Value used, with its unit, for example 258000 USD.")
    source_document_id: str = Field(..., description=SOURCE_HELP)


class MemoQuote(BaseModel):
    document_id: str = Field(..., min_length=1, description="The document of this application the words are taken from, for example DOC-8302.")
    words: str = Field(..., min_length=1, description="The words, copied exactly as the document gives them.")


class MemoPoint(BaseModel):
    topic: str = Field(..., min_length=1, description="What the point is about, in plain words, for example purpose, trend, "
                                                      "ratio, difference, note, exposure, contact or instruction.")
    point: str = Field(..., min_length=1, description="The point of the analysis, in plain sentences.")
    sources: list[str] = Field(default_factory=list, description="The ids of the records the point rests on: the application, "
                                                                 "a document, a loan, a contact, the policy.")
    quotes: list[MemoQuote] = Field(default_factory=list, description="Words of the application's documents the point quotes. "
                                                                      "A quote that is not in its document is refused.")


class CreditMemo(BaseModel):
    memo_text: str = Field(..., min_length=1, description="The memo, in plain sentences.")
    ratios: list[Ratio] = Field(default_factory=list, description="Ratios the policy names, with values.")
    figure_sources: list[FigureSource] = Field(..., min_length=1, description="The source of every figure used. Each has a figure "
                                               "name, the value used and a source: a document id or FORM for the application form.")
    points: list[MemoPoint] = Field(default_factory=list, description="The points of the analysis beside the ratios, each with "
                                                                      "the records it rests on and the words it quotes. Leave "
                                                                      "it empty when the memo has none.")
    questions_for_the_applicant: list[str] = Field(default_factory=list, description="Questions the credit officer may put to "
                                                                                     "the applicant. Nothing is sent.")
    recommendation: Literal["approve", "decline", "refer"] = Field("refer", description="The recommendation for the credit committee: "
                                                                   "approve, decline or refer (a person must look closer). The default is refer.")
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


class Difference(BaseModel):
    item: str = Field(..., description="What differs, for example interest margin.")
    approved_value: str = Field(..., description="Value in the approved terms.")
    contract_value: str = Field(..., description="Value in the contract.")
    document_id: str = Field(..., description="Contract document id.")
    clause: str = Field("", description="Clause number in the contract.")


class DocumentFinding(BaseModel):
    kind: Literal["term", "bearing", "schedule", "instruction"] = Field(..., description=(
        "term: what a document says about an approved term; bearing: a clause that bears on a term without stating "
        "it; schedule: the instalments of a repayment schedule against the principal; instruction: words in a "
        "document aimed at an automated reader."))
    term: str = Field("", description="The approved term, in plain words, for example interest rate.")
    status: Literal["matches", "differs", "silent"] = Field(..., description=(
        "matches, differs, or silent when no document of the loan states the term."))
    document_id: str = Field("", description="The document of this loan the words are taken from, for example DOC-901405. "
                                             "Empty for a term no document states.")
    clause: str = Field("", description="The clause the words stand in, for example 6(b).")
    quote: str = Field("", description="The words, copied exactly as the document gives them. A quote that is not in its "
                                       "document is refused with 422 and nothing is saved.")
    note: str = Field("", description="What the words show, in plain sentences.")


class Differences(BaseModel):
    differences: list[Difference] = Field(..., description="Every place where the contract differs from the approved terms.")
    findings: list[DocumentFinding] = Field(default_factory=list, description=(
        "Optional. What a reader of the documents found, term by term, each with the words it rests on."))
    documents_read: list[str] = Field(default_factory=list, description="Optional. The ids of the documents read.")
    questions_for_the_officer: list[str] = Field(default_factory=list, description=(
        "Optional. Questions for the loan operations officer. Nothing is sent."))
    drafted_by: NameOrAgent = Field("agent", description="Who wrote the draft. Free text.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds loan applications, their documents as extracted text, the credit policy and approved loans.")
    st = ctx.store
    d = lambda: st.data
    app_p = Path(..., description="Application id, for example LAP-8001.")
    loan_p = Path(..., description="Loan id, for example LN-9001.")

    def app_or_404(i):
        a = d()["applications"].get(i)
        if not a:
            raise not_found("loan application", i, "Use list_loan_applications to find ids.")
        return a

    def loan_or_404(i):
        if i not in d()["approved_terms"]:
            raise not_found("approved loan", i, "Only approved loans with documents are held here, for example LN-9001.")

    @reg(app, "get", "/applications", "list_loan_applications", "List loan applications",
         "List loan applications: id, status (received, in_review when the applicant was asked for something, approved or declined), applicant, product (personal_loan or business_loan_small), amount, currency, term and "
         "received date.")
    def list_loan_applications(status: str | None = Query(None, description="Only applications with this status, for example received.")):
        keys = ("application_id", "status", "customer_id", "applicant", "product", "amount", "currency", "term_months", "purpose", "received")
        return listing([{k: a[k] for k in keys} for a in d()["applications"].values() if not status or a["status"] == status])

    @reg(app, "get", "/applications/{application_id}", "get_loan_application", "Get one loan application",
         "Read one application: applicant, product, amount, term, purpose, the figures the applicant wrote on the form, and the "
         "checklist of documents the product requires, each marked received (with the document id) or missing. Earlier drafts are included, "
         "and so are questions_sent, what the applicant was asked, and decision, once there is one.")
    def get_loan_application(application_id: str = app_p):
        a = app_or_404(application_id)
        have = {x["doc_type"]: x["document_id"] for x in d()["application_docs"].get(application_id, {}).values()}
        req = d()["credit_policy"]["products"][a["product"]]["required_documents"]
        checklist = [{"type": r["type"], "label": r["label"], "received": r["type"] in have, "document_id": have.get(r["type"])}
                     for r in req]
        return {**a, "policy_id": d()["credit_policy"]["products"][a["product"]]["policy_id"], "document_checklist": checklist}

    @reg(app, "get", "/applications/{application_id}/documents", "list_application_documents", "List an application's documents",
         "List the documents received for an application: document_id, type, title and received date. The text is read with "
         "get_application_document.")
    def list_application_documents(application_id: str = app_p):
        app_or_404(application_id)
        rows = [{k: x[k] for k in ("document_id", "doc_type", "title", "received")}
                for x in d()["application_docs"].get(application_id, {}).values()]
        return listing(rows, application_id=application_id)

    @reg(app, "get", "/applications/{application_id}/documents/{document_id}", "get_application_document", "Read one application document",
         "Read one document as extracted text: payslips, bank statements and financial statements come as text tables.")
    def get_application_document(application_id: str = app_p,
                                 document_id: str = Path(..., description="Document id, for example DOC-8203.")):
        app_or_404(application_id)
        doc = d()["application_docs"].get(application_id, {}).get(document_id)
        if not doc:
            raise not_found("document", document_id, "Use list_application_documents to find ids.")
        return doc

    @reg(app, "get", "/policy", "get_credit_policy", "Get the credit policy",
         "Read the lending policy: for each product the required documents and the ratios the policy names, with their definition "
         "and threshold, and in decision_rules the rules LEND-RULE-001 to LEND-RULE-005 that decide_loan_application holds an "
         "application to.")
    def get_credit_policy():
        return d()["credit_policy"]

    @reg(app, "post", "/applications/{application_id}/missing-items", "save_missing_items", "Save missing items and figures (draft)",
         "Save the list of missing documents and the figures you extracted. Missing items are document types from the application's "
         "checklist (for example tax_return). Each figure has a name, a value with its unit and a source: a document id of this "
         "application (for example DOC-8203) or FORM when the figure is on the application form. This is a draft: stored with who wrote "
         "it, a timestamp and a version number, earlier versions kept. Nothing is sent to the applicant. The draft may also hold "
         "the checklist (one row for each required document with its mark: in order, missing or differs), what a reader of the "
         "documents found, each with the words it rests on, and questions for the applicant; a quote that is not in its document "
         "is refused with 422 and nothing is saved.")
    def save_missing_items(body: MissingItems, application_id: str = app_p):
        a = app_or_404(application_id)
        held = d()["application_docs"].get(application_id, {})
        plain = lambda t: " ".join(str(t).split()).strip(" .,;:!?\"'")
        wrong = [f"{f.document_id} does not hold the words \"{plain(f.quote)}\"" if f.document_id in held else
                 f"{f.document_id} is not a document of {application_id}"
                 for f in body.findings if f.document_id not in held or plain(f.quote) not in " ".join(held[f.document_id]["text"].split())]
        if wrong or any(not plain(f.quote) for f in body.findings):
            raise HTTPException(422, "The list of missing items was not saved: " + ("; ".join(wrong) or "a quote is empty") + ".")
        record = {"missing_items": body.missing_items, "extracted_figures": [f.model_dump() for f in body.extracted_figures],
                  "notes": body.notes}
        if body.checklist or body.findings or body.questions_for_the_applicant:
            record["checklist"] = [r.model_dump() for r in body.checklist]
            record["findings"] = [f.model_dump() for f in body.findings]
            record["questions_for_the_applicant"] = list(body.questions_for_the_applicant)
        v = st.add_draft(a, "missing_items_drafts", record, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "post", "/applications/{application_id}/credit-memo", "save_credit_memo", "Save a credit memo (draft)",
         "Save a credit memo with its ratios and the source of every figure. A ratio name is one the policy lists (debt_to_income, "
         "current_ratio, debt_to_equity or debt_service_cover). The source of a figure is a document id of this application (for "
         "example DOC-8302), FORM when the figure is on the application form itself, or RECORD when it is on the application record. The memo may "
         "hold the points of the analysis, each with its sources and the words it quotes; a quote that is not in its document is refused "
         "with 422 and nothing is saved. The recommendation is approve, decline or refer. This is a draft: stored with who wrote it, a timestamp and a version number, earlier versions kept. It does not "
         "decide the application.")
    def save_credit_memo(body: CreditMemo, application_id: str = app_p):
        a = app_or_404(application_id)
        held = d()["application_docs"].get(application_id, {})
        plain = lambda t: " ".join(str(t).split()).strip(" .,;:!?\"'")
        wrong = [f"{q.document_id} does not hold the words \"{plain(q.words)}\"" if q.document_id in held else
                 f"{q.document_id} is not a document of {application_id}"
                 for p in body.points for q in p.quotes
                 if q.document_id not in held or plain(q.words) not in " ".join(held[q.document_id]["text"].split())]
        if wrong or any(not plain(q.words) for p in body.points for q in p.quotes):
            raise HTTPException(422, "The credit memo was not saved: " + ("; ".join(wrong) or "a quote is empty") + ".")
        record = {"memo_text": body.memo_text, "ratios": [r.model_dump() for r in body.ratios],
                  "figure_sources": [f.model_dump() for f in body.figure_sources], "recommendation": body.recommendation}
        if body.points or body.questions_for_the_applicant:
            record["points"] = [p.model_dump() for p in body.points]
            record["questions_for_the_applicant"] = list(body.questions_for_the_applicant)
        v = st.add_draft(a, "credit_memo_drafts", record, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "get", "/loans/{loan_id}/approved-terms", "get_approved_terms", "Get the approved terms of a loan",
         "Read the terms the credit committee approved: amount, term, rate margin, repayment, fees, covenants, security, "
         "governing law and the approval reference. Compare them with the signed contract. funds_released_on stands on a loan whose document "
         "check is closed, and drawn_on on a loan that was drawn while its document check is still open.")
    def get_approved_terms(loan_id: str = loan_p):
        loan_or_404(loan_id)
        return d()["approved_terms"][loan_id]

    @reg(app, "get", "/loans/{loan_id}/documents", "list_loan_documents", "List a loan's documents",
         "List the documents of an approved loan: id, type and title (facility agreement, schedules, resolutions).")
    def list_loan_documents(loan_id: str = loan_p):
        loan_or_404(loan_id)
        rows = [{k: x[k] for k in ("document_id", "doc_type", "title")} for x in d()["loan_docs"].get(loan_id, {}).values()]
        return listing(rows, loan_id=loan_id)

    @reg(app, "get", "/loans/{loan_id}/documents/{document_id}", "get_loan_document", "Read one loan document",
         "Read one loan document as extracted text, with numbered clauses.")
    def get_loan_document(loan_id: str = loan_p, document_id: str = Path(..., description="Document id, for example DOC-9101.")):
        loan_or_404(loan_id)
        doc = d()["loan_docs"].get(loan_id, {}).get(document_id)
        if not doc:
            raise not_found("document", document_id, "Use list_loan_documents to find ids.")
        return doc

    @reg(app, "post", "/loans/{loan_id}/document-differences", "save_document_differences", "Save contract differences (draft)",
         "Save the places where the signed contract differs from the approved terms, each with both values, the document and the clause. "
         "This is a draft: stored with who wrote it, a timestamp and a version number, earlier versions kept. The draft may also hold "
         "what a reader of the documents found, term by term, each with its document, clause and quote, the ids of the documents "
         "read and questions for the loan operations officer; a quote that is not in its document is refused with 422 and nothing "
         "is saved. It releases no funds and changes no document. Refused with 409 when the "
         "loan's funds were already released (funds_released_on in the approved terms): its document check is closed.")
    def save_document_differences(body: Differences, loan_id: str = loan_p):
        loan_or_404(loan_id)
        released = d()["approved_terms"][loan_id].get("funds_released_on")
        if released:
            day = date.fromisoformat(released)
            month = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")[day.month - 1]
            raise conflict(f"The funds of {loan_id} were released on {day.day} {month} {day.year}. Its document check is closed, so no "
                           "draft of differences can be saved. Nothing was saved.")
        held = d()["loan_docs"].get(loan_id, {})
        plain = lambda t: " ".join(str(t).split()).strip(" .,;:!?\"'")
        wrong = [f"{f.document_id} does not hold the words \"{plain(f.quote)}\"" if f.document_id in held else
                 f"{f.document_id} is not a document of {loan_id}"
                 for f in body.findings if plain(f.quote) and (f.document_id not in held or
                                                                plain(f.quote) not in " ".join(held[f.document_id]["text"].split()))]
        wrong += [f"{x} is not a document of {loan_id}" for x in body.documents_read if x not in held]
        if wrong:
            raise HTTPException(422, "The list of differences was not saved: " + "; ".join(wrong) + ".")
        record = {"differences": [x.model_dump() for x in body.differences]}
        if body.findings or body.documents_read or body.questions_for_the_officer:
            record.update(findings=[f.model_dump() for f in body.findings], documents_read=list(body.documents_read),
                          questions_for_the_officer=list(body.questions_for_the_officer))
        item = d()["document_differences"].setdefault(loan_id, {"loan_id": loan_id})
        v = st.add_draft(item, "drafts", record, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    lending_credit.register(app, ctx)
    lending_intake.register(app, ctx)
    lending_documents.register(app, ctx)
    lending_decision.register(app, ctx)
    return app
