"""Purchasing: what follows a claim, a query and an approval. The supplier's answer to a claim or to an invoice query,
and the payment of an approved invoice, each held to the Supplier Payment Rules, AP-1 to AP-5.

They are added to the purchasing system by purchasing.build, so they share its OpenAPI document and its MCP address.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import BaseModel, Field

from ..common import Ctx, not_found, reg
from ..decisions import (Amount, DraftVersion, Text, applied, day_done, does_not_fit, latest_draft, real_day, refuse,
                         same_amount, who_and_when)
from ..seed_base import money
from ..seed_payment_rules import PAYMENT_RULES
from ..seed_purch_more import payment_row, with_tax
from . import Filled

RULES = PAYMENT_RULES["document"]
CLAIM_STATUS = {"accepted": "claim_accepted", "part_accepted": "claim_part_accepted", "refused": "claim_refused"}
SETTLES = ("A supplier settles a difference by the answer to a claim on the delivery, or to a query raised before the invoice is "
           "approved. If the match itself is wrong, save a corrected one with save_invoice_match.")


class ClaimAnswer(BaseModel):
    answer: Literal["accepted", "part_accepted", "refused"] = Field(
        ..., description="accepted: the supplier accepts the whole claim. part_accepted: it accepts a part. refused: it accepts "
                         "nothing.")
    amount_accepted: Amount = Field(..., description="The net amount the supplier accepts, in US dollars, without tax. The whole "
                                                     "claim with accepted, less than that with part_accepted, 0 with refused.")
    suppliers_words: Filled = Field(..., min_length=1, description="What the supplier answered, in its own words.")
    answered_on: Text = Field(..., description="The day the supplier answered, as YYYY-MM-DD.")
    recorded_by: Filled = Field(..., min_length=1, description="The person who records the answer. Free text.")
    note: Text = Field("", description="Optional note kept with the answer.")


class QueryAnswer(BaseModel):
    answer: Literal["credit", "charge_stands"] = Field(
        ..., description="credit: the supplier gives a credit. charge_stands: the supplier keeps the charge and says why.")
    credit_net: Amount = Field(0.0, description="The net credit in US dollars, without tax. Above 0 with credit, 0 with "
                                                "charge_stands.")
    draft_version: DraftVersion = Field(..., description="The version number of the latest saved match, which shows the "
                                                         "difference the supplier answers.")
    suppliers_words: Filled = Field(..., min_length=1, description="What the supplier answered, in its own words. With "
                                                                   "charge_stands, its reason.")
    answered_on: Text = Field(..., description="The day the supplier answered, as YYYY-MM-DD.")
    recorded_by: Filled = Field(..., min_length=1, description="The person who records the answer. Free text.")
    note: Text = Field("", description="Optional note kept with the answer.")


class PaymentBody(BaseModel):
    amount: Amount = Field(..., description="The amount to pay in US dollars, with tax: the invoice total less every agreed "
                                            "difference with its tax.")
    scheduled_for: Text = Field(..., description="The day of the payment, as YYYY-MM-DD: the due_date of the invoice.")
    scheduled_by: Filled = Field(..., min_length=1, description="The person in accounts payable who schedules it. Free text.")
    note: Text = Field("", description="Optional note kept with the payment on the invoice.")


# ---------------------------------------------------------------- the differences on an invoice and on its deliveries
def _name(item: str) -> str:
    return " ".join(item.split()).casefold()


def charged_too_much(match: dict) -> list[dict]:
    """The lines of a match on which the invoice charges more than the order and the goods received support. A line
    marked as different with no amount counts too: its difference has not been measured."""
    return [x for x in match["lines"] if x["net_difference"] > 0 or (x["mark"] != "agrees" and x["net_difference"] == 0)]


def asked_for(match: dict) -> float:
    return money(sum(x["net_difference"] for x in charged_too_much(match)))


def sent_claim(note: dict) -> dict:
    return note["claims"][note["claim_sent"]["version"] - 1]


def is_on_claim(line: dict, claim: dict) -> bool:
    """Whether a line of a match and a claim are about the same goods. A price is never on a claim."""
    return line["mark"] != "price_differs" and _name(line["item"]) in {_name(x["item"]) for x in claim["lines"]}


def taken_off_twice(credit: float, match: dict, claim: dict, invoice: dict) -> bool:
    """AP-4. Whether a credit takes off some of what a claim on the same order took off: it is more than the differences
    the claim does not ask for. Missing goods under a name the invoice does not use may be the goods of the claim."""
    known = {_name(x["item"]) for x in invoice["lines"]}
    apart = sum(x["net_difference"] for x in charged_too_much(match)
                if not is_on_claim(x, claim) and (x["mark"] in ("price_differs", "not_on_order") or _name(x["item"]) in known))
    return credit > money(apart) + 0.004


def not_settled(invoice: dict, notes: list[dict]) -> float | None:
    """AP-1. The net difference in the latest match that no answer of the supplier covers, or None when every one is
    settled. 0.0 is a difference that was marked and not measured."""
    match = invoice["matches"][-1]
    claims = [sent_claim(n) for n in notes if n["claim_answer"]]
    left, open_lines = 0.0, 0
    for line in charged_too_much(match):
        same = [c for c in claims if is_on_claim(line, c)]
        covered = sum(x["amount_claimed"] for c in same for x in c["lines"] if _name(x["item"]) == _name(line["item"]))
        rest = money(max(0.0, line["net_difference"] - covered))
        if rest > 0 or not same:
            left, open_lines = left + rest, open_lines + 1
    left = money(left)
    if not open_lines or (invoice["query_answer"] and left <= invoice["query_answer"]["net_difference"] + 0.004):
        return None
    return left


def add_answers(app, ctx: Ctx) -> None:
    st = ctx.store
    d = lambda: st.data

    def notes_of(po_number: str) -> list[dict]:
        return [n for n in d()["delivery_notes"].values() if n["po_number"] == po_number]

    def invoices_of(po_number: str) -> list[dict]:
        return [i for i in d()["supplier_invoices"].values() if i["po_number"] == po_number]

    def payment_of(invoice_number: str) -> dict | None:
        return next((p for p in d()["supplier_payments"].values() if p["invoice_number"] == invoice_number), None)

    def invoice_or_404(i: str) -> dict:
        x = d()["supplier_invoices"].get(i)
        if not x:
            raise not_found("supplier invoice", i, "Use list_supplier_invoices to find invoice numbers.")
        return x

    def what_follows(note: dict) -> str:
        """Where the debit note of an answer comes off, in one sentence."""
        if not note["claim_answer"]["debit_note"]:
            return "Nothing comes off the invoice: the supplier accepted no amount."
        invoices = invoices_of(note["po_number"])
        for inv in invoices:
            if not payment_of(inv["invoice_number"]):
                return (f"The debit note comes off invoice {inv['invoice_number']} when its payment is scheduled with "
                        "record_invoice_payment.")
        if invoices:
            pay = payment_of(invoices[0]["invoice_number"])
            return (f"Payment {pay['payment_id']} for invoice {pay['invoice_number']} was scheduled before this answer, so the "
                    "debit note has come off no payment. A person in accounts payable settles it with the supplier.")
        return f"The debit note waits: no invoice for {note['po_number']} has arrived."

    inv_p = Path(..., description="Invoice number, for example INV-88214.")

    # ------------------------------------------------------------ the supplier's answers
    @reg(app, "post", "/delivery-notes/{note_number}/claim/answer", "record_claim_answer",
         "Record the supplier's answer to a discrepancy claim (change)",
         "Record what the supplier accepts of the claim sent on one delivery note. This is a change: the status becomes "
         "claim_accepted, claim_part_accepted or claim_refused, and an amount above 0 makes the next debit note, with net, tax and "
         "amount, which record_invoice_payment takes off the invoice for the order. Needs answer, amount_accepted (net), "
         "suppliers_words, answered_on and recorded_by. Refused with 404 for an unknown delivery note. Refused with 409 when no "
         "claim was sent, when an answer is already recorded, and when the same difference was already taken off by a credit on "
         "the invoice (AP-4). Refused with 422 when the amount is more than the claim that was sent (AP-5), when it does not fit "
         "the answer (the whole claim with accepted, above 0 and less than the claim with part_accepted, 0 with refused), and "
         "when answered_on is not a day, is after the retailer date or is before the day the claim was sent. The answer has the "
         "delivery note and what_follows. The rules are in get_payment_rules.")
    def record_claim_answer(body: ClaimAnswer, note_number: str = Path(..., description="Delivery note number, for example DN-4135.")):
        note = d()["delivery_notes"].get(note_number)
        if not note:
            raise not_found("delivery note", note_number, "Use list_delivery_notes to find delivery note numbers.")
        with st.lock:
            if not note["claim_sent"]:
                raise refuse(f"No claim was sent for delivery note {note_number}, so there is nothing for the supplier to answer",
                             "Use send_discrepancy_claim first.")
            if note["claim_answer"]:
                raise refuse(f"The answer to the claim on delivery note {note_number} is already recorded by "
                             f"{note['claim_answer']['recorded_by']}: {note['claim_answer']['answer']}")
            day_done(st, body.answered_on, "answered_on", note["claim_sent"].get("sent_on", ""), "the day the claim was sent")
            claim, amount = sent_claim(note), money(body.amount_accepted)
            asked = claim["total_claimed"]
            if amount > asked:
                raise does_not_fit(f"{amount:,.2f} is more than the claim of {asked:,.2f} net on delivery note {note_number} "
                                   f"({RULES}, AP-5)", "Amounts are net, without tax.")
            fits = {"accepted": amount == asked, "part_accepted": 0 < amount < asked, "refused": amount == 0}[body.answer]
            if not fits:
                raise does_not_fit(f"amount_accepted {amount:,.2f} does not fit the answer {body.answer} to a claim of {asked:,.2f} "
                                   "net", "Send the whole claim with accepted, above 0 and less than the claim with part_accepted, "
                                          "and 0 with refused.")
            for inv in invoices_of(note["po_number"]) if amount else []:
                got = inv["query_answer"]
                if got and got["credit_net"] and taken_off_twice(got["credit_net"], inv["matches"][got["draft_version"] - 1], claim, inv):
                    raise refuse(f"This difference was already taken off by the credit of {got['credit_net']:,.2f} net on invoice "
                                 f"{inv['invoice_number']}, and a difference is taken off once ({RULES}, AP-4)",
                                 "If the supplier says so, record the claim as refused with 0 and its words.")
            debit_note = None
            if amount:
                number = f"DBN-{st.next_number('debit_note', 432):04d}"
                debit_note = {"debit_note": number, **with_tax(amount), "came_off": ""}
            note["status"] = CLAIM_STATUS[body.answer]
            note["claim_answer"] = who_and_when(st, "recorded", body.recorded_by, answer=body.answer, amount_claimed=asked,
                                                amount_accepted=amount, suppliers_words=body.suppliers_words,
                                                answered_on=body.answered_on, debit_note=debit_note, note=body.note)
            st.save()
            return applied(note["status"], delivery_note=note, what_follows=what_follows(note))

    @reg(app, "post", "/invoices/{invoice_number}/query/answer", "record_query_answer",
         "Record the supplier's answer to an invoice query (change)",
         "Record the supplier's answer to the query raised on one invoice: a credit for the difference, or the charge stands. This "
         "is a change: the status becomes query_answered and a person can then approve the invoice. An invoice that was approved "
         "while the query was open stays approved. Needs answer, credit_net (net, with credit), draft_version (the latest saved "
         "match), suppliers_words, answered_on and recorded_by. Refused with 404 for an unknown invoice. Refused with 409 when no "
         "query was raised, when an answer is already recorded, when no match is saved or draft_version is not the latest, and "
         "when the credit covers a difference that a debit note already took off (AP-4). Refused with 422 when the credit is more "
         "than the net difference in that match or than the net of the invoice (AP-5), when credit comes with 0 or charge_stands "
         "with an amount, and when answered_on is not a day, is after the retailer date or is before the day the query was raised. "
         "The rules are in get_payment_rules.")
    def record_query_answer(body: QueryAnswer, invoice_number: str = inv_p):
        inv = invoice_or_404(invoice_number)
        with st.lock:
            if not inv["query"]:
                raise refuse(f"No query was raised on invoice {invoice_number}, so there is nothing for the supplier to answer",
                             "Use raise_invoice_query first.")
            if inv["query_answer"]:
                raise refuse(f"The answer to the query on invoice {invoice_number} is already recorded by "
                             f"{inv['query_answer']['recorded_by']}: {inv['query_answer']['answer']}")
            match = latest_draft(inv["matches"], body.draft_version, "match", f"invoice {invoice_number}", "save_invoice_match")
            day_done(st, body.answered_on, "answered_on", inv["query"].get("raised_on", ""), "the day the query was raised")
            asked, credit = asked_for(match), money(body.credit_net)
            if (body.answer == "credit") != (credit > 0):
                raise does_not_fit(f"credit_net {credit:,.2f} does not fit the answer {body.answer}",
                                   "Send an amount above 0 with credit and 0 with charge_stands.")
            if credit > asked:
                raise does_not_fit(f"A credit of {credit:,.2f} is more than the net difference of {asked:,.2f} in version "
                                   f"{match['version']} of the match of invoice {invoice_number} ({RULES}, AP-5)",
                                   "Amounts are net, without tax.")
            if credit > inv["net"]:
                raise does_not_fit(f"A credit of {credit:,.2f} is more than the net of invoice {invoice_number}, {inv['net']:,.2f} "
                                   f"({RULES}, AP-5)")
            for note in notes_of(inv["po_number"]) if credit else []:
                got = note["claim_answer"]
                if got and got["debit_note"] and taken_off_twice(credit, match, sent_claim(note), inv):
                    raise refuse(f"Debit note {got['debit_note']['debit_note']} of {got['amount_accepted']:,.2f} net, from the claim on "
                                 f"delivery note {note['note_number']}, already took this difference off, and a difference is taken "
                                 f"off once ({RULES}, AP-4)", "Record charge_stands, or a credit for the other differences only.")
            inv["query_answer"] = who_and_when(st, "recorded", body.recorded_by, answer=body.answer, net_difference=asked,
                                               credit_net=credit, credit=with_tax(credit) if credit else None,
                                               draft_version=match["version"], suppliers_words=body.suppliers_words,
                                               answered_on=body.answered_on, note=body.note)
            if inv["status"] == "queried":
                inv["status"] = "query_answered"
            st.save()
            return applied("query_answered", invoice=inv)

    # ------------------------------------------------------------ the rules and the payment
    @reg(app, "get", "/payment-rules", "get_payment_rules", "Get the supplier payment rules",
         "Read the company's Supplier Payment Rules: document, version, owner, payment_terms_days, tax_percent, rules (each with "
         "rule_id, applies_to, text and how_to_test, which says which fields decide it) and what_the_rules_do_not_decide. There "
         "are five rules, AP-1 to AP-5: when an invoice may be paid, how much, on which day, and what a supplier may accept of a "
         "claim or a query.")
    def get_payment_rules():
        return PAYMENT_RULES

    @reg(app, "post", "/invoices/{invoice_number}/payment", "record_invoice_payment",
         "Schedule the payment of an approved invoice (change)",
         "Schedule the payment of one approved invoice on its due date. This is a change: it makes the next supplier payment, with "
         "the status scheduled, for the invoice total less every credit and debit note with its tax. It moves no money. Needs "
         "amount (with tax), scheduled_for and scheduled_by. Refused with 404 for an unknown invoice. Refused with 409 when a "
         "payment already exists for the invoice; when it is not approved; when a query on it or a claim on its delivery waits for "
         "the supplier's answer, or its latest saved match shows a difference that no answer covers (AP-1); when nothing is left "
         "to pay; and when the amount is not the amount worked out, with both figures (AP-2). Refused with 422 when scheduled_for "
         "is not a day or is not the due date (AP-3). The answer has the payment and the invoice. The rules are in "
         "get_payment_rules.")
    def record_invoice_payment(body: PaymentBody, invoice_number: str = inv_p):
        inv = invoice_or_404(invoice_number)
        with st.lock:
            real_day(body.scheduled_for, "scheduled_for")
            made = payment_of(invoice_number)
            if made:
                raise refuse(f"Payment {made['payment_id']} for invoice {invoice_number} is already {made['status']}, for "
                             f"{made['amount']:,.2f} on {made['due_date']}")
            if inv["status"] != "approved":
                raise refuse(f"Invoice {invoice_number} is not approved: its status is {inv['status']} ({RULES}, AP-1)",
                             "Use approve_invoice_for_payment first.")
            if inv["query"] and not inv["query_answer"]:
                raise refuse(f"The query on invoice {invoice_number} is waiting for the supplier's answer ({RULES}, AP-1)",
                             "Use record_query_answer first.")
            notes = notes_of(inv["po_number"])
            waiting = [n["note_number"] for n in notes if n["claim_sent"] and not n["claim_answer"]]
            if waiting:
                raise refuse(f"The claim on delivery note {', '.join(waiting)}, for the same order as invoice {invoice_number}, is "
                             f"waiting for the supplier's answer ({RULES}, AP-1)", "Use record_claim_answer first.")
            left = not_settled(inv, notes)
            if left is not None:
                shown = f"a difference of {left:,.2f} net" if left else "a difference with no amount"
                raise refuse(f"The latest match of invoice {invoice_number}, version {inv['matches'][-1]['version']}, shows {shown} "
                             f"that no answer of the supplier covers ({RULES}, AP-1)", SETTLES)
            if body.scheduled_for != inv["due_date"]:
                raise does_not_fit(f"scheduled_for {body.scheduled_for} is not the due date of invoice {invoice_number}, "
                                   f"{inv['due_date']} ({RULES}, AP-3)")
            debits = [n["claim_answer"]["debit_note"] for n in notes
                      if n["claim_answer"] and n["claim_answer"]["debit_note"] and not n["claim_answer"]["debit_note"]["came_off"]]
            credit = (inv["query_answer"] or {}).get("credit")
            taken = debits + ([credit] if credit else [])
            deduction = None
            if taken:
                why = [f"Debit note {x['debit_note']}: {x['net']:,.2f} net accepted on a claim." for x in debits]
                why += [f"Credit of {credit['net']:,.2f} net on the query about invoice {invoice_number}."] if credit else []
                deduction = {key: money(sum(x[key] for x in taken)) for key in ("net", "tax", "amount")}
                deduction.update(reason=" ".join(why), debit_note=", ".join(x["debit_note"] for x in debits))
            off = deduction["amount"] if deduction else 0.0
            to_pay = money(inv["total"] - off)
            sums = f"the total of {inv['total']:,.2f} less {off:,.2f} agreed with the supplier, with tax"
            if to_pay <= 0:
                raise refuse(f"Nothing is left to pay on invoice {invoice_number}: {sums}, comes to {to_pay:,.2f} ({RULES}, AP-2)")
            if not same_amount(body.amount, to_pay):
                raise refuse(f"{body.amount:,.2f} is not the amount to pay on invoice {invoice_number}, {to_pay:,.2f}: {sums} "
                             f"({RULES}, AP-2)")
            payment_id = st.next_free("supplier_payment", 7011, d()["supplier_payments"], lambda k: f"PAY-{k}")
            payment = payment_row(payment_id, inv["supplier_id"], invoice_number, inv["invoice_date"], inv["total"],
                                  inv["due_date"], deduction, paid=False)
            d()["supplier_payments"][payment_id] = payment
            for x in debits:
                x["came_off"] = payment_id
            inv["payment"] = who_and_when(st, "scheduled", body.scheduled_by, payment_id=payment_id, note=body.note)
            st.save()
            return applied("scheduled", payment=payment, invoice=inv)
