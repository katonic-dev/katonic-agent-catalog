"""Billing and collections: the billing rules, billing accounts with their invoices and payments, delinquencies and refunds."""

from __future__ import annotations

from ..company import C

from datetime import date
from typing import Literal

from fastapi import Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, conflict, make_subapp, not_found, paged, reg
from ..lifecycle import (amount_due, apply_money, cancel_policy, days_word, invoice_view, invoices_of, measure_delinquency,
                         open_delinquency, position, reinstatement_position, return_payment, settle_if_paid, told_to, usd)
from ..seed_billing import NOTICE_PERIOD_DAYS, REFUND_CLERK_LIMIT, WRITE_OFF_CLERK_LIMIT
from ..seed_policy import long_date

KEY = "billing"
TITLE = "Billing and collections"
LINE = ("The billing rules, billing accounts with their invoices and payments, payments the bank returned, money held "
        "unapplied, delinquencies with their notices, and refunds.")

DRAFTED_BY = Field("agent", description="Who wrote the draft. Free text.")
ROLE = Literal["billing clerk", "billing supervisor"]
LIMIT = Query(50, ge=1, le=200, description="How many rows to return in one page, from 1 to 200. The default is 50.")
OFFSET = Query(0, ge=0, description="How many rows to skip. 0 starts at the first row. Use next_offset of the last answer to "
                                    "read the next page.")
PAGED = (" The list is paged: the answer gives count (rows in this page), total (rows in all), limit, offset and next_offset, "
         "which is empty on the last page. Read every page before you say that something is not there.")


class ReviewQuote(ForgivingModel):
    source: str = Field(..., description="The id of the record the words or the figure are from: an invoice, a payment, a "
                                         "delinquency or the account, for example INV-9108-04.")
    words: str = Field(..., min_length=1, description="The words or the figure, copied exactly as the record gives them.")


class BillingReview(ForgivingModel):
    finding: str = Field(..., min_length=1, description="What the account shows, in plain sentences, with the figures and the "
                                                        "dates the system gave and the ids of the records they are from.")
    rule_id: Literal["BR-1", "BR-2", "BR-3", "BR-4", "BR-5", "BR-6", "BR-7", "BR-8", "BR-9", "BR-10"] | None = Field(
        None, description="The billing rule the proposal rests on. Leave empty only when the proposal is no_action or "
                          "refer_to_a_person.")
    proposal: Literal["no_action", "wait", "send_reminder", "send_notice_of_cancellation", "cancel_for_non_payment",
                      "apply_the_unapplied_payment", "refund", "write_off", "reinstate", "refer_to_the_broker_accounts_team",
                      "refer_to_a_person"] = Field(
        ..., description="What the billing rules give for the account as it stands. This is a proposal for a person: the save "
                         "sends nothing, applies nothing and cancels nothing.")
    amount: float | None = Field(None, ge=0, description="The amount the proposal is about, as the system gave it, for example "
                                                         "the amount past due or the amount to refund. Leave empty when there is none.")
    quotes: list[ReviewQuote] = Field(default_factory=list, description="The figures and words of the records the finding rests "
                                      "on, each with its source. Leave the list empty to save the review without them.")
    notes: str = Field("", description="Anything else the billing team should know. Leave empty when there is nothing.")
    drafted_by: str = DRAFTED_BY


class RefundRequest(ForgivingModel):
    amount: float = Field(..., gt=0, description="The amount to refund. It cannot be more than the money held unapplied on the account.")
    reason: str = Field(..., min_length=1, description="Why the money is to be refunded, in a sentence, for example that the "
                                                       "premium was paid twice, with the ids of the two payments.")
    pay_to: str = Field(..., min_length=1, description="Who is refunded: the payer of the money, as the payment record names it.")
    drafted_by: str = DRAFTED_BY


class NewPayment(ForgivingModel):
    amount: float = Field(..., gt=0, description="The amount received.")
    method: Literal["bank_debit", "card", "bank_transfer", "cheque", "broker_statement"] = Field(..., description="How it was paid.")
    reference: str = Field("", description="The reference the payer gave. Leave empty when there was none.")
    recorded_by: str = Field(..., min_length=1, description="The billing clerk who records the payment.")


class ReturnedPayment(ForgivingModel):
    reason: Literal["insufficient_funds", "account_closed", "payment_stopped", "card_declined"] = Field(
        ..., description="Why the bank returned the payment.")
    recorded_by: str = Field(..., min_length=1, description="The billing clerk who records the return.")


class ApplyUnapplied(ForgivingModel):
    applied_by: str = Field(..., min_length=1, description="The billing clerk who applies the money.")


class Notice(ForgivingModel):
    notice: Literal["reminder", "notice_of_cancellation"] = Field(..., description="The notice to send.")
    sent_by: str = Field(..., min_length=1, description="The billing clerk who sends it.")


class CancelForNonPayment(ForgivingModel):
    requested_by: str = Field(..., min_length=1, description="The billing supervisor who cancels the policy.")


class ApproveRefund(ForgivingModel):
    draft_version: int = Field(..., ge=1, description="The version number of the saved refund request to approve, as the save returned it.")
    approved_by: str = Field(..., min_length=1, description="The person who approves the refund.")
    role: ROLE = Field(..., description=f"That person's role. A billing clerk approves up to {C.money(500, 2)}; more needs the billing supervisor.")


class WriteOff(ForgivingModel):
    amount: float = Field(..., gt=0, description="The amount to write off. It cannot be more than the amount due on the invoice.")
    reason: str = Field(..., min_length=1, description="Why, in a sentence.")
    approved_by: str = Field(..., min_length=1, description="The person who approves the write-off.")
    role: ROLE = Field(..., description=f"That person's role. A billing clerk writes off up to {C.money(10, 2)} on one invoice; more needs "
                                        "the billing supervisor.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds the billing rules BR-1 to BR-10, one billing account for each policy it "
                                  "bills, the invoices of each account, the payments received and those the bank returned, "
                                  "money held unapplied, delinquencies with the notices sent, and refunds. The system counts "
                                  "every day and adds every amount. A draft is saved with who wrote it, a time and a version "
                                  "number. A change needs a named person.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: ctx.settings.insurer_today
    acc_p = Path(..., description="Billing account id, for example BA-9102.")
    inv_p = Path(..., description="Invoice id, for example INV-9102-03.")
    pay_p = Path(..., description="Payment id, for example PAY-9108-04.")
    dlq_p = Path(..., description="Delinquency id, for example DLQ-9301.")

    def account_or_404(i):
        a = d()["bl_accounts"].get(i)
        if not a:
            raise not_found("billing account", i, "Use search_billing_accounts with the holder's name or the policy id to find the id.")
        return a

    def invoice_or_404(i):
        inv = d()["bl_invoices"].get(i)
        if not inv:
            raise not_found("invoice", i, "Use list_invoices with the billing account id to find ids.")
        return inv

    def payment_or_404(i):
        p = d()["bl_payments"].get(i)
        if not p:
            raise not_found("payment", i, "Use list_payments with the billing account id to find ids.")
        return p

    def delinquency_or_404(i):
        q = d()["bl_delinquencies"].get(i)
        if not q:
            raise not_found("delinquency", i, "Use list_delinquencies to find ids.")
        return q

    def account_row(a):
        pos = position(d(), a, today())
        policy = d()["policies"].get(a["policy_id"]) or {}
        return {"account_id": a["account_id"], "account_number": a["account_number"], "holder": a["holder"],
                "policy_id": a["policy_id"], "policy_status": policy.get("status"), "billing_method": a["billing_method"],
                "payment_plan": a["payment_plan"], "past_due_amount": pos["past_due_amount"], "days_past_due": pos["days_past_due"],
                "unapplied_amount": a["unapplied_amount"], "currency": C.currency}

    def payments_of(account_id):
        rows = [p for p in d()["bl_payments"].values() if p["account_id"] == account_id]
        return sorted(rows, key=lambda p: (p["received_date"], p["payment_id"]))

    # ------------------------------------------------------------ reads
    @reg(app, "get", "/rules", "get_billing_rules", "Get the billing and collections rules",
         "Read the billing rules BR-1 to BR-10, each with its id, name and text: the payment plans, when an invoice is billed and "
         "past due, how a payment is applied, what happens when the bank returns a payment, when a reminder and a notice of "
         "cancellation are sent, when a policy is cancelled for non-payment, when it is reinstated, refunds and write-offs with "
         "who approves them, and agency bill accounts. A number of days exactly on a limit meets the limit.")
    def get_billing_rules():
        return next(iter(d()["bl_rules"].values()))

    @reg(app, "get", "/accounts", "search_billing_accounts", "Search billing accounts",
         "Find billing accounts by the holder's name, the account number or the policy id. Any word of the text may match. With no "
         "text every account is listed. Each row gives the account id, the account number, the holder, the policy it bills with "
         "that policy's status, the billing method (direct_bill or agency_bill), the payment plan, the amount past due with the "
         "days past due worked out by the system, and the money held unapplied." + PAGED)
    def search_billing_accounts(text: str | None = Query(None, description="Words from the holder's name, the account number or "
                                                                           "the policy id, for example Quillby or POL-2006. Leave "
                                                                           "empty to list every account."),
                                past_due_only: bool = Query(False, description="true lists only accounts with an amount past due."),
                                limit: int = LIMIT, offset: int = OFFSET):
        words = [w.lower() for w in (text or "").replace(",", " ").split() if len(w) > 2]
        rows = []
        for a in d()["bl_accounts"].values():
            hay = f"{a['holder']} {a['account_number']} {a['policy_id']} {a['account_id']}".lower()
            if words and not any(w in hay for w in words):
                continue
            row = account_row(a)
            if not past_due_only or row["past_due_amount"] > 0:
                rows.append(row)
        return paged(rows, limit, offset, searched_for=text or "")

    @reg(app, "get", "/accounts/{account_id}", "get_billing_account", "Get one billing account with where it stands",
         "Read one billing account: the holder, the policy it bills with that policy's status and period, the billing method (on "
         "an agency bill account the broker collects; broker and broker_id are empty on every other account, and the producer "
         "of record of a direct bill policy is in the producers register), the payment plan and method, the annual premium, and where the account "
         "stands on the insurer date, worked out by the system: the amount past due with the invoices it is on and the days past "
         "due, the amount billed and not yet due with the next due date, the amount paid, the money held unapplied, and the same "
         "in a sentence. It also gives the id of the open delinquency when there is one, and counts the invoices, the payments "
         "(returned ones apart) and the saved drafts. Use these figures: count no days and add up nothing yourself.")
    def get_billing_account(account_id: str = acc_p):
        a = account_or_404(account_id)
        policy = d()["policies"].get(a["policy_id"]) or {}
        pays = payments_of(account_id)
        dlq = open_delinquency(d(), account_id)
        kept = {k: v for k, v in a.items() if k not in ("review_drafts", "refund_request_drafts")}
        return {**kept, "policy": {k: policy.get(k) for k in ("policy_id", "product", "status", "status_note", "period_start",
                                                               "period_end", "cancelled_on")},
                "position": position(d(), a, today()), "open_delinquency_id": dlq["delinquency_id"] if dlq else None,
                "invoices_on_the_account": len(invoices_of(d(), account_id)), "payments_posted": sum(1 for p in pays if p["status"] == "posted"),
                "payments_returned": sum(1 for p in pays if p["status"] == "returned"),
                "drafts_on_file": {"review_drafts": len(a["review_drafts"]), "refund_request_drafts": len(a["refund_request_drafts"])},
                "read_on": today().isoformat()}

    @reg(app, "get", "/accounts/{account_id}/invoices", "list_invoices", "List the invoices of a billing account",
         "List the invoices of one account, oldest due date first: the invoice id, the instalment and how many there are (both "
         "empty on an invoice that bills an endorsement), for_endorsement (the endorsement the invoice bills, empty on an "
         "instalment), the bill date and the due date, "
         "the total, the amount paid, the amount due, and the status on the insurer date: planned (not billed yet), billed (billed "
         "and not yet past due), past_due (with the days past due), paid, written_off or void (cancelled with the policy). An "
         "invoice that a return premium took to 0.00 has nothing to pay and reads paid, with no payment on it." + PAGED)
    def list_invoices(account_id: str = acc_p,
                      status: str | None = Query(None, description="Only invoices with this status: planned, billed, past_due, "
                                                                   "paid, written_off or void."),
                      limit: int = LIMIT, offset: int = OFFSET):
        account_or_404(account_id)
        keys = ("invoice_id", "instalment", "of", "for_endorsement", "bill_date", "due_date", "total", "amount_paid", "amount_due",
                "status", "days_past_due", "currency")
        rows = [{k: v.get(k) for k in keys} for v in (invoice_view(i, today()) for i in invoices_of(d(), account_id))
                if not status or v["status"] == status]
        return paged(rows, limit, offset, account_id=account_id)

    @reg(app, "get", "/invoices/{invoice_id}", "get_invoice", "Get one invoice",
         "Read one invoice in full: the account and the policy, the instalment, or for_endorsement when the invoice bills the "
         "additional premium of an endorsement, the bill date and the due date, every item with its charge category (premium or "
         "fee), description and amount (a return premium credited on the invoice is an item with an amount below zero), the "
         "total, the amount paid, any amount written off, the amount "
         "due and the status on the insurer date with the days past due, and the payments applied to it, each with its id, date and "
         "amount. A returned payment is not among them: it no longer pays the invoice.")
    def get_invoice(invoice_id: str = inv_p):
        inv = invoice_or_404(invoice_id)
        applied = [{"payment_id": p["payment_id"], "received_date": p["received_date"], "amount": part["amount"]}
                   for p in payments_of(inv["account_id"]) for part in p["applied_to"] if part["invoice_id"] == invoice_id]
        return {**invoice_view(inv, today()), "payments_applied": applied, "read_on": today().isoformat()}

    @reg(app, "get", "/accounts/{account_id}/payments", "list_payments", "List the payments on a billing account",
         "List the payments received on one account, oldest first: the payment id, the date received, the amount, the method, the "
         "reference the payer gave, the status (posted or returned), the invoices it is applied to with the amount on each, the "
         "part of it held unapplied, and for a returned payment the date the bank returned it and the reason. A returned payment "
         "pays nothing: read the status before you count a payment." + PAGED)
    def list_payments(account_id: str = acc_p,
                      status: str | None = Query(None, description="Only payments with this status: posted or returned."),
                      limit: int = LIMIT, offset: int = OFFSET):
        account_or_404(account_id)
        return paged([p for p in payments_of(account_id) if not status or p["status"] == status], limit, offset, account_id=account_id)

    @reg(app, "get", "/payments/{payment_id}", "get_payment", "Get one payment",
         "Read one payment: the account, the date received, the amount, the method, the reference the payer gave, the status "
         "(posted or returned), the invoices it is applied to, the part held unapplied, and for a returned payment the date the "
         "bank returned it and the reason.")
    def get_payment(payment_id: str = pay_p):
        return {**payment_or_404(payment_id), "read_on": today().isoformat()}

    @reg(app, "get", "/delinquencies", "list_delinquencies", "List delinquencies",
         "List the delinquencies: one for each account that has had an amount past due. Each row gives the delinquency id, the "
         "account, the holder, the policy, the status (open, settled, or policy_cancelled), the date it was opened, the days past "
         "due and the amount past due on the insurer date, and the step the billing rules give next." + PAGED)
    def list_delinquencies(status: str | None = Query(None, description="Only delinquencies with this status: open, settled or "
                                                                        "policy_cancelled."),
                           limit: int = LIMIT, offset: int = OFFSET):
        rows = []
        for q in d()["bl_delinquencies"].values():
            if status and q["status"] != status:
                continue
            m = measure_delinquency(d(), q, today())
            rows.append({"delinquency_id": q["delinquency_id"], "account_id": q["account_id"],
                         "holder": d()["bl_accounts"][q["account_id"]]["holder"], "policy_id": q["policy_id"], "status": q["status"],
                         "opened_on": q["opened_on"], "days_past_due": m["days_past_due"], "past_due_amount": m["past_due_amount"],
                         "next_step": m["next_step"]})
        return paged(rows, limit, offset)

    @reg(app, "get", "/delinquencies/{delinquency_id}", "get_delinquency", "Get one delinquency measured against the billing rules",
         "Read one delinquency: the account, the holder, the policy with its status, the date it was opened, the notices sent so "
         "far with the date of each, and the cancellation date the notice of cancellation gives. The system measures it against "
         "the billing rules on the insurer date: the days past due, the amount past due with its invoices, the money held "
         "unapplied, the step the rules give next (wait, send_reminder, send_notice_of_cancellation, wait_for_the_notice_period, "
         "cancel_for_non_payment, apply_the_unapplied_payment, refer_to_the_broker_accounts_team or none), the rule it rests on "
         "and the reason in a sentence. Use this measure: count no days yourself. It changes nothing: a person sends each notice.")
    def get_delinquency(delinquency_id: str = dlq_p):
        q = delinquency_or_404(delinquency_id)
        a = d()["bl_accounts"][q["account_id"]]
        policy = d()["policies"].get(q["policy_id"]) or {}
        return {**q, "holder": a["holder"], "billing_method": a["billing_method"], "policy_status": policy.get("status"),
                "measured": measure_delinquency(d(), q, today()), "read_on": today().isoformat()}

    @reg(app, "get", "/accounts/{account_id}/reinstatement", "check_reinstatement_after_non_payment",
         "Check whether a policy cancelled for non-payment may be reinstated",
         "Measure the policy of one billing account against rule BR-8. The answer says whether the rule applies (the policy must "
         "be cancelled for non-payment) and whether it is met, and gives each of its three conditions with what the system "
         "measured: the money held unapplied beside everything that was past due, the days since the cancellation date, and any "
         "claim or loss report with a date on or after the cancellation date. It reads the policy and the claims systems as they "
         "stand. It changes nothing: reinstate_policy in the policy system reinstates, for a named person.")
    def check_reinstatement_after_non_payment(account_id: str = acc_p):
        a = account_or_404(account_id)
        policy = d()["policies"].get(a["policy_id"])
        if not policy:
            raise not_found("policy", a["policy_id"])
        return reinstatement_position(d(), policy, today())

    @reg(app, "get", "/refunds", "list_refunds", "List the refunds approved",
         "List the refunds approved, newest last: the refund id, the account, the amount, who is paid, the reason, the status "
         "(approved), who approved it with the role, and the date." + PAGED)
    def list_refunds(limit: int = LIMIT, offset: int = OFFSET):
        return paged(list(d()["bl_disbursements"].values()), limit, offset)

    @reg(app, "get", "/accounts/{account_id}/drafts", "list_billing_drafts", "List the drafts saved on a billing account",
         "Read every draft saved on a billing account: the billing reviews and the refund requests, each with its version number, "
         "who wrote it and when. A draft is somebody's proposal, not a fact of the account.")
    def list_billing_drafts(account_id: str = acc_p):
        a = account_or_404(account_id)
        return {"account_id": account_id, "review_drafts": a["review_drafts"], "refund_request_drafts": a["refund_request_drafts"]}

    # ------------------------------------------------------------ drafts
    @reg(app, "post", "/accounts/{account_id}/reviews", "save_billing_review", "Save a review of a billing account (draft)",
         "Save a review of one billing account for the billing team: what the account shows, the billing rule that applies, the "
         "proposal the rule gives and the amount it is about. It may carry the figures and words of the records it rests on. This "
         "is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It sends no notice, applies "
         "no money, refunds nothing and cancels nothing. Refused with 422 when a proposal other than no_action or "
         "refer_to_a_person names no rule.")
    def save_billing_review(body: BillingReview, account_id: str = acc_p):
        a = account_or_404(account_id)
        if body.rule_id is None and body.proposal not in ("no_action", "refer_to_a_person"):
            from fastapi import HTTPException
            raise HTTPException(422, f"The proposal {body.proposal} rests on a billing rule: give its id in rule_id, from BR-1 to BR-10. "
                                     "Nothing was saved.")
        payload = body.model_dump(exclude={"drafted_by", "quotes", "notes"})
        if body.quotes:
            payload["quotes"] = [q.model_dump() for q in body.quotes]
        if body.notes:
            payload["notes"] = body.notes
        v = st.add_draft(a, "review_drafts", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "post", "/accounts/{account_id}/refund-requests", "save_refund_request", "Save a request to refund money held on an account (draft)",
         "Save a request to refund money held unapplied on a billing account: the amount, the reason and who is paid. This is a "
         "draft: stored with who wrote it, a time and a version number. It pays nothing: approve_refund approves it, for a named "
         "person. Refused with 409 when the amount is more than the money held unapplied, or when an amount is past due on the "
         "account: under BR-3 unapplied money is applied to what is past due first.")
    def save_refund_request(body: RefundRequest, account_id: str = acc_p):
        a = account_or_404(account_id)
        check_refund(a, body.amount, "saved")
        v = st.add_draft(a, "refund_request_drafts", body.model_dump(exclude={"drafted_by"}), body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    def check_refund(a, amount, word):
        if amount > a["unapplied_amount"]:
            raise conflict(f"{usd(amount)} is more than the {usd(a['unapplied_amount'])} held unapplied on {a['account_id']}. Nothing was {word}.")
        pos = position(d(), a, today())
        policy = d()["policies"].get(a["policy_id"]) or {}
        if pos["past_due_amount"] > 0 and policy.get("status") != "cancelled":
            raise conflict(f"{usd(pos['past_due_amount'])} is past due on {a['account_id']}. Under BR-3 the money held unapplied is "
                           f"applied to what is past due first: use apply_unapplied_payment. Nothing was {word}.")

    # ------------------------------------------------------------ changes, each for a named person
    @reg(app, "post", "/accounts/{account_id}/payments", "record_payment", "Record a payment received on a billing account (change)",
         "Record a payment received. This is a change and needs the name of the billing clerk. The system applies the money to "
         "the oldest invoice that is billed and not paid in full, then to the next (BR-3); what is left over is held unapplied "
         "on the account. On an account whose policy is cancelled nothing is applied and the whole amount is held. When the "
         "payment clears everything past due, the open delinquency is settled and the policy stays in force (BR-7). The answer "
         "gives the payment with where the money went, and the account as it now stands.")
    def record_payment(body: NewPayment, account_id: str = acc_p):
        a = account_or_404(account_id)
        with st.lock:
            taken = d()["bl_payments"]
            n = len(payments_of(account_id)) + 1
            payment_id = f"PAY-{account_id[3:]}-{n:02d}"
            while payment_id in taken:
                n += 1
                payment_id = f"PAY-{account_id[3:]}-{n:02d}"
            applied = apply_money(d(), a, body.amount, today())
            left = round(body.amount - sum(x["amount"] for x in applied), 2)
            a["unapplied_amount"] = round(a["unapplied_amount"] + left, 2)
            payment = {"payment_id": payment_id, "account_id": account_id, "received_date": today().isoformat(),
                       "amount": float(body.amount), "method": body.method, "reference": body.reference or a["account_number"],
                       "status": "posted", "applied_to": applied, "unapplied_amount": left, "returned_on": None,
                       "return_reason": None, "currency": C.currency, "recorded_by": body.recorded_by}
            taken[payment_id] = payment
            settled = settle_if_paid(d(), a, today())
            st.save()
        return {"applied": True, "kind": "change", "payment": payment,
                "delinquency_settled": settled["delinquency_id"] if settled else None, "position": position(d(), a, today())}

    @reg(app, "post", "/payments/{payment_id}/return", "record_returned_payment", "Record that the bank returned a payment (change)",
         "Record that the bank returned a payment. This is a change and needs the name of the billing clerk. Under BR-4 the "
         f"payment is reversed, the invoices it paid are unpaid again from their own due dates, a returned payment fee of {C.money(25, 2)} "
         "is added to the oldest of them, and a delinquency is opened when one of them is past due and none is open. Refused with "
         "409 when the payment is already returned.")
    def record_returned_payment(body: ReturnedPayment, payment_id: str = pay_p):
        p = payment_or_404(payment_id)
        if p["status"] == "returned":
            raise conflict(f"{payment_id} is already recorded as returned, on {long_date(p['returned_on'])}. Nothing was changed.")
        with st.lock:
            done = return_payment(d(), p, body.reason, today(),
                                  lambda: st.next_free("delinquency", 9401, d()["bl_delinquencies"], lambda k: f"DLQ-{k}"))
            p["return_recorded_by"] = body.recorded_by
            st.save()
        a = d()["bl_accounts"][p["account_id"]]
        return {"applied": True, "kind": "change", "payment": p, **done, "position": position(d(), a, today())}

    @reg(app, "post", "/accounts/{account_id}/apply-unapplied", "apply_unapplied_payment", "Apply the money held unapplied on an account (change)",
         "Apply the money held unapplied on an account to its billed invoices, oldest first (BR-3). This is a change and needs "
         "the name of the billing clerk. When it clears everything past due, the open delinquency is settled. Refused with 409 "
         "when no money is held, when no billed invoice has an amount due, or when the policy is cancelled: money held on a "
         "cancelled policy waits for the decision on reinstatement (BR-8).")
    def apply_unapplied_payment(body: ApplyUnapplied, account_id: str = acc_p):
        a = account_or_404(account_id)
        if a["unapplied_amount"] <= 0:
            raise conflict(f"No money is held unapplied on {account_id}. Nothing was applied.")
        policy = d()["policies"].get(a["policy_id"]) or {}
        if policy.get("status") == "cancelled":
            raise conflict(f"{a['policy_id']} is cancelled. Money held on a cancelled policy is not applied: it waits for the decision "
                           "on reinstatement under BR-8. Nothing was applied.")
        with st.lock:
            applied = apply_money(d(), a, a["unapplied_amount"], today())
            if not applied:
                raise conflict(f"No billed invoice of {account_id} has an amount due. Nothing was applied.")
            used = round(sum(x["amount"] for x in applied), 2)
            a["unapplied_amount"] = round(a["unapplied_amount"] - used, 2)
            left = used
            for p in payments_of(account_id):  # the payments that held the money now say where it went
                if left <= 0:
                    break
                if p["status"] == "posted" and p["unapplied_amount"] > 0:
                    part = min(left, p["unapplied_amount"])
                    p["unapplied_amount"] = round(p["unapplied_amount"] - part, 2)
                    p.setdefault("applied_later", []).append({"amount": part, "applied_on": today().isoformat(), "applied_by": body.applied_by})
                    left = round(left - part, 2)
            settled = settle_if_paid(d(), a, today())
            st.save()
        return {"applied": True, "kind": "change", "account_id": account_id, "applied_to": applied, "amount_applied": used,
                "delinquency_settled": settled["delinquency_id"] if settled else None, "position": position(d(), a, today())}

    @reg(app, "post", "/delinquencies/{delinquency_id}/notices", "send_billing_notice", "Send a reminder or a notice of cancellation (change)",
         "Send a reminder or a notice of cancellation on an open delinquency. This is a change and needs the name of the billing "
         "clerk. A notice of cancellation sets the cancellation date: the day 15 days after the insurer date (BR-6). Refused with "
         "409, with the measure in a sentence, when the billing rules do not give that notice as the next step: too few days past "
         "due, the notice already sent, no reminder before a notice of cancellation, money held unapplied that covers what is "
         "past due, or an agency bill account.")
    def send_billing_notice(body: Notice, delinquency_id: str = dlq_p):
        q = delinquency_or_404(delinquency_id)
        m = measure_delinquency(d(), q, today())
        wanted = "send_reminder" if body.notice == "reminder" else "send_notice_of_cancellation"
        if m["next_step"] != wanted:
            raise conflict(f"The billing rules do not give a {body.notice.replace('_', ' ')} as the next step on {delinquency_id}: the "
                           f"next step is {m['next_step']}. {m['reason']} Nothing was sent.")
        from datetime import timedelta
        with st.lock:
            step = {"step": body.notice, "done_on": today().isoformat(), "by": {"name": body.sent_by, "role": "billing clerk"}}
            q["steps"].append(step)
            if body.notice == "notice_of_cancellation":
                q["cancellation_date"] = (today() + timedelta(days=NOTICE_PERIOD_DAYS)).isoformat()
            st.save()
        return {"applied": True, "kind": "change", "delinquency_id": delinquency_id, "sent": step,
                "cancellation_date_in_the_notice": q["cancellation_date"]}

    @reg(app, "post", "/delinquencies/{delinquency_id}/cancel-policy", "cancel_policy_for_non_payment",
         "Cancel a policy for non-payment at the end of the notice period (change)",
         "Cancel the policy of an open delinquency for non-payment. This is a change and needs the name of the billing "
         "supervisor. The policy is cancelled in the policy system with effect from the cancellation date in the notice, pro "
         "rata, a cancellation transaction is added to the policy, the invoices that fall due on or after that date are void, "
         "and the delinquency ends as policy_cancelled (BR-7). When the schedule names an interested party, such as a "
         "lender, on the last day of cover or on the day this cancellation is made, the answer and the transaction list it "
         "in `interested_parties_to_notify`, as the policy system's cancellation lists it: that party must be told of the "
         "cancellation. So a party an endorsement added after the cancellation date in the notice is named too, when the "
         "schedule names it on the day this cancellation is made. The company holds no notice period for such a party and "
         "records no notice to it, in the notice of cancellation or after. Refused with 409, with the measure in a "
         "sentence, when the rules do not give cancellation as the next step: no notice of cancellation, a cancellation "
         "date still to come, nothing past due any more, or money held unapplied that covers what is past due.")
    def cancel_policy_for_non_payment(body: CancelForNonPayment, delinquency_id: str = dlq_p):
        q = delinquency_or_404(delinquency_id)
        m = measure_delinquency(d(), q, today())
        if m["next_step"] != "cancel_for_non_payment":
            raise conflict(f"The billing rules do not give cancellation as the next step on {delinquency_id}: the next step is "
                           f"{m['next_step']}. {m['reason']} Nothing was cancelled.")
        policy = d()["policies"][q["policy_id"]]
        if policy["status"] != "in_force":
            raise conflict(f"{q['policy_id']} is {policy['status']}, not in force. Nothing was cancelled.")
        with st.lock:
            tid = st.next_free("policy_tx", 5101, d()["policy_transactions"], lambda k: f"PTX-{k}")
            done = cancel_policy(d(), policy, effective=q["cancellation_date"], reason="non_payment", source="insurer",
                                 refund_method="pro_rata", by=body.requested_by, role="billing supervisor", today=today(),
                                 transaction_id=tid)
            q["status"] = "policy_cancelled"
            q["steps"].append({"step": "cancellation", "done_on": today().isoformat(),
                               "by": {"name": body.requested_by, "role": "billing supervisor"}})
            st.save()
        return {"applied": True, "kind": "change", "delinquency_id": delinquency_id, "policy_id": q["policy_id"],
                "cancelled_with_effect_from": q["cancellation_date"], "policy_transaction_id": tid,
                "invoices_voided": done["invoices_voided"],
                "interested_parties_to_notify": done["interested_parties_to_notify"],
                "message": f"{q['policy_id']} is cancelled for non-payment with effect from {long_date(q['cancellation_date'])}."
                           + told_to(done["interested_parties_to_notify"])}

    @reg(app, "post", "/accounts/{account_id}/refunds", "approve_refund", "Approve a saved refund request (change)",
         "Approve a saved refund request and record the refund. This is a change and needs the name and the role of the person "
         "who approves it. The amount leaves the money held unapplied on the account. Refused with 409 when there is no such "
         "saved request, when the amount is now more than the money held, when an amount is past due on the account, or when the "
         f"amount is over {C.money(500, 2)} and the role is billing clerk: a larger refund needs the billing supervisor (BR-9). Exactly "
         f"{C.money(500, 2)} is within the clerk's limit.")
    def approve_refund(body: ApproveRefund, account_id: str = acc_p):
        a = account_or_404(account_id)
        if body.draft_version > len(a["refund_request_drafts"]):
            raise conflict(f"{account_id} has no saved refund request with version {body.draft_version}. Save the request first. Nothing was approved.")
        draft = a["refund_request_drafts"][body.draft_version - 1]
        check_refund(a, draft["amount"], "approved")
        if draft["amount"] > REFUND_CLERK_LIMIT and body.role != "billing supervisor":
            raise conflict(f"{usd(draft['amount'])} is over the billing clerk's limit of {usd(REFUND_CLERK_LIMIT)}. Under BR-9 this refund "
                           "needs the billing supervisor. Nothing was approved.")
        with st.lock:
            refund_id = st.next_free("refund", 9601, d()["bl_disbursements"], lambda k: f"RFD-{k}")
            refund = {"refund_id": refund_id, "account_id": account_id, "amount": draft["amount"], "pay_to": draft["pay_to"],
                      "reason": draft["reason"], "status": "approved", "request_version": body.draft_version,
                      "approved_by": {"name": body.approved_by, "role": body.role}, "approved_on": today().isoformat(), "currency": C.currency}
            d()["bl_disbursements"][refund_id] = refund
            a["unapplied_amount"] = round(a["unapplied_amount"] - draft["amount"], 2)
            left = draft["amount"]
            for p in payments_of(account_id):
                if left <= 0:
                    break
                if p["status"] == "posted" and p["unapplied_amount"] > 0:
                    part = min(left, p["unapplied_amount"])
                    p["unapplied_amount"] = round(p["unapplied_amount"] - part, 2)
                    p.setdefault("refunded", []).append({"refund_id": refund_id, "amount": part})
                    left = round(left - part, 2)
            st.save()
        return {"applied": True, "kind": "change", "refund": refund, "position": position(d(), a, today())}

    @reg(app, "post", "/invoices/{invoice_id}/write-off", "write_off_invoice_amount", "Write off an unpaid amount on an invoice (change)",
         "Write off an unpaid amount on one invoice. This is a change and needs the name and the role of the person who approves "
         "it. Refused with 409 when the amount is more than the amount due on the invoice, when the invoice is void, or when the "
         f"amount is over {C.money(10, 2)} and the role is billing clerk: a larger write-off needs the billing supervisor (BR-9). Exactly "
         f"{C.money(10, 2)} is within the clerk's limit. When the write-off clears everything past due, the open delinquency is settled.")
    def write_off_invoice_amount(body: WriteOff, invoice_id: str = inv_p):
        inv = invoice_or_404(invoice_id)
        due = amount_due(inv)
        if inv["voided"] or body.amount > due:
            raise conflict(f"{usd(body.amount)} cannot be written off on {invoice_id}: " +
                           ("the invoice is void." if inv["voided"] else f"the amount due on it is {usd(due)}.") + " Nothing was written off.")
        if body.amount > WRITE_OFF_CLERK_LIMIT and body.role != "billing supervisor":
            raise conflict(f"{usd(body.amount)} is over the billing clerk's limit of {usd(WRITE_OFF_CLERK_LIMIT)} on one invoice. Under BR-9 "
                           "this write-off needs the billing supervisor. Nothing was written off.")
        a = d()["bl_accounts"][inv["account_id"]]
        with st.lock:
            inv["written_off"] = round(inv["written_off"] + body.amount, 2)
            inv.setdefault("write_offs", []).append({"amount": body.amount, "reason": body.reason, "written_off_on": today().isoformat(),
                                                    "approved_by": {"name": body.approved_by, "role": body.role}})
            settled = settle_if_paid(d(), a, today())
            st.save()
        return {"applied": True, "kind": "change", "invoice": invoice_view(inv, today()),
                "delinquency_settled": settled["delinquency_id"] if settled else None}

    return app
