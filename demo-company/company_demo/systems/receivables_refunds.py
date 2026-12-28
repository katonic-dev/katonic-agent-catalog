"""Receivables, part 4: the customer refund requests, the receipts and credit notes they name, and the refund rules RV-1
to RV-6 (Customer Refund Review), registered on the receivables app.

For a refund request the system works out the credit note's customer and amount against the request, the receipt's
customer and the cash left on it against the request, the account the receipt came from against the account the refund
is to be paid to, and the approval recorded against the approver's refund limit. A receipt or credit note not named
cannot be told. The review is saved as a draft. Nothing here pays, approves or changes a refund.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_receivables_refunds import RV_RULES
from ..seed_registry import employee_of, named
from .ledger_shared import c, clean_proposal, long_date, long_time, money_c, plural
from .payables_shared import Author, NeededText

MARK = Literal["matched", "mismatch", "missing approval", "cannot tell"]
READY = "for the credit controller, matched and approved"
MISMATCH = "for the credit controller, a mismatch first"
APPROVAL = "for the credit controller, an approval within the limit first"
CANNOT_TELL = "for the credit controller, the missing record first"
PROPOSAL = Literal["for the credit controller, matched and approved", "for the credit controller, a mismatch first",
                   "for the credit controller, an approval within the limit first",
                   "for the credit controller, the missing record first"]
CREDIT_CONTROLLER_LIMIT = 500000  # cents
DRAFTS = "review_drafts"


class RefundRow(ForgivingModel):
    check: NeededText = Field(..., min_length=1, description="The check: credit note, receipt, bank account or approval. Never a "
                                                      "hyphen.")
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with the amounts, accounts and dates as the system gave them."))
    rule: str = Field("-", description="The refund rules, RV-1 to RV-6. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: matched, mismatch, missing approval, cannot tell.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class RefundReview(ForgivingModel):
    rows: list[RefundRow] = Field(..., min_length=1, description="One row per check: credit note, receipt, bank account, "
                                                                 "approval.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the credit controller, the missing record first; a mismatch first; an approval within "
        "the limit first; matched and approved (each after 'for the credit controller, '). Send the words without the word "
        "Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the credit controller. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def _row(item, rule, standing, sentence, **facts) -> dict:
    return {"item": item, "rule": rule, "standing": standing, "sentence": sentence, "source": "the refund request",
            "facts": facts}


def review_of(d: dict, x: dict) -> dict:
    amount = c(x["amount"])
    note = d.get("ar_refund_credit_notes", {}).get(x.get("credit_note_id") or "")
    receipt = d.get("ar_refund_receipts", {}).get(x.get("receipt_id") or "")
    rows = []
    if note is None:
        rows.append(_row("Credit note", "RV-1; RV-6", "cannot tell",
                         f"{x['id']} names no credit note, so the refund of {money_c(amount)} cannot be checked against one "
                         "(RV-6)."))
    else:
        same = note["customer_id"] == x["customer_id"]
        equal = c(note["amount"]) == amount
        text = (f"{note['id']}, issued to {named(d, note['customer_id'])} on {long_date(note['issued_on'])}, "
                f"{money_c(c(note['amount']))}; the refund asked is {money_c(amount)}")
        if same and equal:
            rows.append(_row("Credit note", "RV-1; RV-5", "matched", text + ": the same customer and the same amount (RV-1)."))
        else:
            parts = []
            if not same:
                parts.append(f"the credit note is {named(d, note['customer_id'])}'s, not the request's customer")
            if not equal:
                parts.append(f"the refund is {money_c(abs(amount - c(note['amount'])))} "
                             f"{'more' if amount > c(note['amount']) else 'less'} than the credit note")
            rows.append(_row("Credit note", "RV-1; RV-5", "mismatch", text + ": " + "; ".join(parts) + " (RV-1)."))
    if receipt is None:
        rows.append(_row("Receipt", "RV-2; RV-6", "cannot tell",
                         f"{x['id']} names no receipt, so the cash received cannot be checked (RV-6)."))
        rows.append(_row("Bank account", "RV-3; RV-6", "cannot tell",
                         f"The refund is to be paid to the account ending {x['pay_to_account_ending']}; with no receipt "
                         "named, the account the money came from cannot be told (RV-6)."))
    else:
        left = c(receipt["amount"]) - c(receipt["already_refunded"])
        same = receipt["customer_id"] == x["customer_id"]
        text = (f"{receipt['id']}, received from {named(d, receipt['customer_id'])} on {long_date(receipt['received_on'])}, "
                f"{money_c(c(receipt['amount']))}, {money_c(c(receipt['already_refunded']))} already refunded, "
                f"{money_c(left)} left; the refund asked is {money_c(amount)}")
        if same and amount <= left:
            rows.append(_row("Receipt", "RV-2; RV-5", "matched", text + ": within the cash left (RV-2)."))
        else:
            why = ("the receipt is another customer's" if not same else
                   f"{money_c(amount - left)} more than the cash left")
            rows.append(_row("Receipt", "RV-2; RV-5", "mismatch", text + f": {why} (RV-2)."))
        if receipt["from_account_ending"] == x["pay_to_account_ending"]:
            rows.append(_row("Bank account", "RV-3", "matched",
                             f"The refund is to be paid to the account ending {x['pay_to_account_ending']}, the account "
                             f"{receipt['id']} came from (RV-3)."))
        else:
            rows.append(_row("Bank account", "RV-3", "mismatch",
                             f"The refund is to be paid to the account ending {x['pay_to_account_ending']}; {receipt['id']} "
                             f"came from the account ending {receipt['from_account_ending']} (RV-3). The row names the "
                             "records only."))
    by = x.get("approved_by")
    if not by:
        rows.append(_row("Approval", "RV-4", "missing approval",
                         f"No approval is recorded on {x['id']}; a refund of {money_c(amount)} needs "
                         + ("the credit controller or the finance controller" if amount <= CREDIT_CONTROLLER_LIMIT
                            else "the finance controller") + " (RV-4)."))
    else:
        title = (employee_of(d, by) or {}).get("title", "")
        when = f"{named(d, by)}, {title}, on {long_time(x['approved_at'])}"
        if title == "finance controller":
            rows.append(_row("Approval", "RV-4", "matched", f"Approved by {when}; the finance controller approves any refund (RV-4)."))
        elif title == "credit controller" and amount <= CREDIT_CONTROLLER_LIMIT:
            exact = " exactly at the limit, which is within it" if amount == CREDIT_CONTROLLER_LIMIT else " within it"
            rows.append(_row("Approval", "RV-4", "matched",
                             f"Approved by {when}; the credit controller approves up to and including USD 5,000.00, and "
                             f"{money_c(amount)} is{exact} (RV-4)."))
        else:
            limit = ("up to and including USD 5,000.00" if title == "credit controller" else "no refund")
            rows.append(_row("Approval", "RV-4", "missing approval",
                             f"Approved by {when}, who approves {limit}; {money_c(amount)} is above it, so an approval by "
                             "the finance controller is missing (RV-4)."))
    marks = [r["standing"] for r in rows]
    if "cannot tell" in marks:
        proposal = CANNOT_TELL
    elif "mismatch" in marks:
        proposal = MISMATCH
    elif "missing approval" in marks:
        proposal = APPROVAL
    else:
        proposal = READY
    return {"rows": rows, "proposal": proposal, "credit_note": note, "receipt": receipt}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    req_p = Path(..., description="The refund request's id, for example RFR-6701.")

    def request_or_404(request_id: str) -> dict:
        x = d().get("ar_refund_requests", {}).get(request_id.strip().upper())
        if x is None:
            raise not_found("refund request", request_id.strip().upper(),
                            "The receivables system holds no refund request with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return x

    @reg(app, "get", "/refund-requests/{request_id}/review", "get_refund_review",
         "Get one customer refund request with every refund rule worked out",
         "Read one customer refund request whole, in one call: the customer, the entity, the amount, the day asked, the "
         "last four digits of the account the refund is to be paid to, the receipt and the credit note it names (either "
         "may be none) and the approval recorded (who and when, or none). Then under added_by_the_company: the customer "
         "and the dates written out, the receipt (customer, day received, amount, the account it came from by its last "
         "four digits, already refunded) and the credit note (customer, day issued, amount) as held, a head sentence and "
         "rule_measures, one row per check: the credit note against the request's customer and amount; the receipt's "
         "customer and the cash left on it; the account the receipt came from against the account to be paid; the "
         "approval against the approver's refund limit (the credit controller up to and including USD 5,000.00, the "
         "finance controller any). A record not named cannot be told. Each row has a standing in the words of the marks "
         "(matched, mismatch, missing approval, cannot tell), a rule, a sentence and a source; then "
         "proposal_the_rules_give. An id the system does not hold answers 404 with the id written out. It pays and "
         "approves nothing.")
    def get_refund_review(request_id: str = req_p):
        x = request_or_404(request_id)
        r = review_of(d(), x)
        return {**{k: v for k, v in x.items() if k != DRAFTS}, "drafts_on_file": {"refund_reviews": len(x.get(DRAFTS, []))},
                "added_by_the_company": {
                    "customer": named(d(), x["customer_id"]), "requested_on_written_out": long_date(x["requested_on"]),
                    "receipt": r["receipt"], "credit_note": r["credit_note"],
                    "head_sentence": f"{x['id']} from {named(d(), x['customer_id'])} to {named(d(), x['entity_id'])}, asked "
                                     f"on {long_date(x['requested_on'])}: a refund of {money_c(c(x['amount']))} to the "
                                     f"account ending {x['pay_to_account_ending']}, naming the receipt "
                                     f"{x.get('receipt_id') or 'none'} and the credit note {x.get('credit_note_id') or 'none'}.",
                    "rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"],
                    "note": "The system pays nothing and approves nothing. The credit controller decides whether the refund "
                            "goes to payment."}}

    @reg(app, "get", "/refund-requests/{request_id}/reviews", "list_refund_reviews",
         "List the refund reviews saved on a refund request",
         "Read every refund review saved on one refund request, oldest first, each with its version number, who wrote it "
         "and when, its rows, its proposal and its summary. A saved review pays nothing. With none saved the list is empty "
         "and a sentence says so. An id the system does not hold answers 404.")
    def list_refund_reviews(request_id: str = req_p):
        x = request_or_404(request_id)
        items = x.get(DRAFTS, [])
        return {"count": len(items), "items": items, "request_id": x["id"],
                "sentence": f"{plural(len(items), 'review')} saved on {x['id']}." if items else f"No review is saved on {x['id']}."}

    @reg(app, "post", "/refund-requests/{request_id}/reviews", "save_refund_review",
         "Save a refund review for the credit controller (draft)",
         "Save the review of one refund request: one row per check, each with the check, what the records show, the rule "
         "and a mark (matched, mismatch, missing approval, cannot tell), then the proposal (for the credit controller, "
         "matched and approved; a mismatch first; an approval within the limit first; the missing record first) and an "
         "optional summary. This is a draft, kept on the request with who wrote it, a time and a version number, earlier "
         "versions kept. It pays and approves nothing. Refused with 422, and nothing saved, when a mark or the proposal is "
         "not one of the words above, no row is sent or "
         "a text a row needs is blank or a hyphen; 404 for an id the system does not hold.")
    def save_refund_review(body: RefundReview, request_id: str = req_p):
        x = request_or_404(request_id)
        v = st.add_draft(x, DRAFTS, {"request_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                     "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": x["id"], "draft": v,
                "message": f"Refund review version {v['version']} is saved on {x['id']}. Nothing was paid or approved."}


__all__ = ["register", "review_of", "RV_RULES"]
