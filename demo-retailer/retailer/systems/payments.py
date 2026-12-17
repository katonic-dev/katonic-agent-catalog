"""Payments, version 1.5: the card payments of the online shop and of the tills, refunds, the card company's
settlements with their check, and cardholder disputes with their responses."""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, paged, reg
from ..seed_base import money
from ..seed_payments import (CHARGEBACK_FEE, RULES_DOCUMENT, charged_back, left_to_refund, open_disputes, refunded,
                             refunds_owed, returned_as_taken_twice, settlement_check, settles_on)
from .cashoffice import reconcile

KEY = "payments"
TITLE = "Payments"
LINE = ("Card payments of the online shop and of the tills, the refunds made, the card company's settlements and the check "
        "of them against the payments, and cardholder disputes with their evidence dates and responses.")

BREAKS = Literal["payment_not_settled", "payment_settled_twice", "settled_amount_differs",
                 "settlement_line_for_an_unknown_payment", "fee_differs_from_the_rate", "order_charged_more_than_it_shows",
                 "refund_with_no_approval_behind_it", "refund_approved_and_not_issued", "other"]
NOTE_STEPS = Literal["none", "raise_with_the_card_company", "issue_the_refund", "return_the_extra_payment", "ask_a_person"]
PAYMENT_FIELDS = ("payment_id, channel (online or store), order_number (online), customer_id (online), site_id and terminal_id "
                  "(store), card_ref (a reference, never a card number), entry (online, contactless or chip_and_pin), amount "
                  "in US dollars, status (captured or declined), authorised_at, captured_at, captured_on, authorisation_code "
                  "and decline_reason")
REFUND_FIELDS = ("refund_id, payment_id, channel, order_number, amount in US dollars, reason, source (payments_desk or till), "
                 "return_request_id, till_transaction_id, terminal_id, authorisation_code, status, issued_on, issued_by and note")
DISPUTE_ROW = ("dispute_id, payment_id, order_number, customer_id, reason, amount in US dollars, status (awaiting_response, "
               "response_sent, accepted, won or lost), opened_on, evidence_due_on, days_left (to the evidence date: 0 is the "
               "last day, below 0 is too late), can_still_be_answered and drafts (how many responses are saved)")


class NoteBreak(BaseModel):
    kind: BREAKS = Field(..., description="What was found, as get_settlement_reconciliation names it, or other.")
    amount: float = Field(..., description="The amount of the break in US dollars. Negative when money is missing from the settlements.")
    record_ids: list[str] = Field(..., min_length=1, description="The ids the break rests on: a payment id, a settlement id, "
                                  "a refund id, a dispute id or an order number.")
    what_the_records_show: str = Field(..., min_length=1, description="What those records show, in one plain sentence with "
                                       "the figures. It gives no cause.")


class SettlementNote(BaseModel):
    breaks: list[NoteBreak] = Field(default_factory=list, description="One entry for each break. Empty when there is none.")
    unexplained_amount: float = Field(0.0, description="The part of the difference between payments due and payments settled "
                                                       "that no break explains, in US dollars.")
    proposed_next_steps: list[NOTE_STEPS] = Field(..., min_length=1, description="What the drafter proposes, one or more. none "
                                                  "stands alone. A person does every step.")
    summary: str = Field("", description="A short summary in plain sentences. Optional.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


class Evidence(BaseModel):
    record: Literal["order", "delivery_scan", "payment", "refund", "return_request", "settlement"] = Field(
        ..., description="The kind of record. delivery_scan is the carrier's last scan of the order.")
    record_id: str = Field(..., min_length=1, description="The id of the record. For order and delivery_scan it is the order "
                                                          "number of the disputed payment.")
    what_it_shows: str = Field(..., min_length=1, description="What the record shows, in one plain sentence.")


class DisputeResponse(BaseModel):
    proposed_response: Literal["challenge", "accept", "refer_to_a_person"] = Field(
        ..., description="challenge: send evidence that the payment stands. accept: give the money back through the dispute. "
                         "refer_to_a_person: the rules do not decide it.")
    evidence: list[Evidence] = Field(default_factory=list, description="The records a challenge rests on. A challenge needs at "
                                                                      "least one. Each record must belong to the disputed order.")
    explanation: str = Field(..., min_length=1, description="Why this response, in plain sentences, with the rule. It says "
                                                            "nothing about the cardholder as a person.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


class SendResponse(BaseModel):
    sent_by: str = Field(..., min_length=1, description="The person who sends the response. Free text.")
    note: str = Field("", description="Optional note kept with the response.")


class Refund(BaseModel):
    amount: float = Field(..., gt=0, description="The amount to refund in US dollars. Never more than is left of the payment.")
    reason: Literal["approved_return", "approved_refund_on_the_order", "payment_taken_twice", "terminal_payment_with_no_sale"] = Field(
        ..., description="What the refund rests on. approved_return: an approved return request, named in return_request_id. "
                         "approved_refund_on_the_order: a refund the order shows as approved and not paid. payment_taken_twice: "
                         "the system holds more captured payments than the sale or order has charges. "
                         "terminal_payment_with_no_sale: a terminal payment with no sale beside it.")
    return_request_id: str = Field("", description="The approved return request, for example RR-2611-01. Needed for the reason "
                                                   "approved_return and left empty otherwise.")
    issued_by: str = Field(..., min_length=1, description="The person who issues the refund. Free text.")
    note: str = Field("", description="Optional note kept with the refund.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds one card payment for every charge of an online order and for every card "
                                  "tender of the cash office's till sessions, the refunds made, the settlements the card "
                                  "company has paid out, and the disputes cardholders have raised. A card appears as a "
                                  "reference only, never as a number. Saving a reconciliation note or a dispute response is a "
                                  "draft. Sending a dispute response and issuing a refund are changes: each needs a named "
                                  "person and is refused when the records do not support it. Nothing here moves real money.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: st.settings.retailer_today

    def payment_or_404(payment_id: str) -> dict:
        p = d()["pay_payments"].get(payment_id)
        if not p:
            raise not_found("card payment", payment_id, "Payment ids look like PAY-58118-1 or PAY-R058-T2-91. Use list_card_payments.")
        return p

    def dispute_or_404(dispute_id: str) -> dict:
        x = d()["pay_disputes"].get(dispute_id)
        if not x:
            raise not_found("card dispute", dispute_id, "Dispute ids look like DSP-7101. Use list_card_disputes.")
        return x

    def days_left(x: dict) -> int:
        return (date.fromisoformat(x["evidence_due_on"]) - today()).days

    def answerable(x: dict) -> bool:
        return x["status"] == "awaiting_response" and days_left(x) >= 0

    def dispute_row(x: dict) -> dict:
        keys = ("dispute_id", "payment_id", "order_number", "customer_id", "reason", "amount", "currency", "status",
                "opened_on", "evidence_due_on")
        return {**{k: x[k] for k in keys}, "days_left": days_left(x), "can_still_be_answered": answerable(x),
                "drafts": len(x["responses"])}

    def settlement_lines(payment_id: str) -> list[dict]:
        return [{"settlement_id": s["settlement_id"], "settled_on": s["settled_on"], **line}
                for s in d()["pay_settlements"].values() for line in s["lines"] if line["payment_id"] == payment_id]

    def till_side(p: dict) -> tuple[str, dict | None]:
        """For a store payment: the transaction whose card tender carries it, or the cash office's finding about it."""
        session = next((s for s in d()["co_sessions"].values()
                        if s["terminal_id"] == p["terminal_id"] and s["business_date"] == p["captured_on"]), None)
        if not session:
            return "", None
        for t in d()["co_transactions"].values():
            if t["session_id"] == session["session_id"] and t["kind"] == "sale" and any(
                    x["tender"] == "card" and x["authorisation_code"] == p["authorisation_code"] for x in t["tenders"]):
                return t["transaction_id"], None
        finding = next((f for f in reconcile(d(), session["session_id"])["findings"]
                        if f["records"].get("payment_id") == p["payment_id"]), None)
        return "", finding

    payment_p = Path(..., description="Payment id, for example PAY-58118-1.")
    dispute_p = Path(..., description="Dispute id, for example DSP-7101.")

    @reg(app, "get", "/rules", "get_payment_rules", "Get the card payment rules",
         "Read the card payment rules: document, version, owner, settle_after_working_days, settlement_limit_days, "
         "refund_within_working_days, evidence_days, fees (online_percent, online_fixed, store_percent, store_fixed and "
         "dispute_fee), currency, dispute_reasons, refund_reasons, rules (each with rule_id, title and text) and "
         "what_the_rules_do_not_decide. There are nine rules, PY-1 to PY-9. They say when a payment is settled and what "
         "fee it carries, what a refund rests on, when a payment taken twice is returned, that no refund is issued while a "
         "dispute is open, and how each kind of dispute is answered. Cite a rule by its id.")
    def get_payment_rules():
        return RULES_DOCUMENT

    @reg(app, "get", "/payments", "list_card_payments", "List card payments",
         f"List the card payments, oldest first. Each row has {PAYMENT_FIELDS}. Every filter is optional and the filters add "
         "up: order_number, channel, status, site_id and terminal_id. The answer has count, total, limit, offset and "
         "next_offset (empty on the last page): there are more payments than one page, so read on with offset until "
         "next_offset is empty. An online payment belongs to one order. A store payment belongs to one card terminal, and "
         "its authorisation_code is the code on the card tender of one till transaction in the cash office.")
    def list_card_payments(
            order_number: str | None = Query(None, description="Only payments of this online order, for example RM-58156."),
            channel: Literal["online", "store"] | None = Query(None, description="Only online payments or only store payments."),
            status: Literal["captured", "declined"] | None = Query(None, description="Only payments with this status."),
            site_id: str | None = Query(None, description="Only store payments taken at this site, for example R-058."),
            terminal_id: str | None = Query(None, description="Only payments of this card terminal, for example R-058-T2."),
            limit: int = Query(100, ge=1, le=500, description="Most rows to return, up to 500."),
            offset: int = Query(0, ge=0, description="How many matching rows to skip.")):
        rows = [p for p in d()["pay_payments"].values()
                if (not order_number or p["order_number"] == order_number) and (not channel or p["channel"] == channel)
                and (not status or p["status"] == status) and (not site_id or p["site_id"] == site_id)
                and (not terminal_id or p["terminal_id"] == terminal_id)]
        return paged(sorted(rows, key=lambda p: (p["authorised_at"], p["payment_id"])), limit, offset)

    @reg(app, "get", "/payments/{payment_id}", "get_card_payment", "Get one card payment",
         f"Read one card payment: {PAYMENT_FIELDS}. It adds refunds (every refund on the payment), refunded, charged_back "
         "(what an accepted or lost dispute has already sent back), left_to_refund, disputes (each as list_card_disputes "
         "gives it), due_in_settlement_of (the settlement date the rules give for it), settlement_lines (each settlement "
         "line that pays it, with settlement_id, settled_on, gross, fee and net) and, for a store payment, "
         "till_transaction_id (the till transaction whose card tender carries it, or empty) and till_finding (what the cash "
         "office check says about a terminal payment that no card tender carries, or empty).")
    def get_card_payment(payment_id: str = payment_p):
        p = payment_or_404(payment_id)
        out = {**p, "refunds": [r for r in d()["pay_refunds"].values() if r["payment_id"] == payment_id],
               "refunded": refunded(d(), payment_id), "charged_back": charged_back(d(), payment_id),
               "left_to_refund": left_to_refund(d(), p),
               "disputes": [dispute_row(x) for x in d()["pay_disputes"].values() if x["payment_id"] == payment_id],
               "due_in_settlement_of": settles_on(date.fromisoformat(p["captured_on"])).isoformat() if p["captured_on"] else None,
               "settlement_lines": settlement_lines(payment_id)}
        if p["channel"] == "store":
            out["till_transaction_id"], out["till_finding"] = till_side(p)
        return out

    @reg(app, "get", "/refunds", "list_card_refunds", "List card refunds",
         f"List the refunds made to cards, by id. Each row has {REFUND_FIELDS}. The filters payment_id, order_number and "
         "channel are optional. A refund with the source till was rung up at a till and its till_transaction_id names the "
         "refund transaction. A refund with the source payments_desk was issued in this system. The answer also has "
         "refunds_owed: every refund that is approved and not issued, with order_number, rests_on, return_request_id, amount, "
         "what_for, approved_on, last_day_to_issue, overdue, open_dispute_ids and paid_back_through_dispute.")
    def list_card_refunds(
            payment_id: str | None = Query(None, description="Only refunds on this payment, for example PAY-58154-1."),
            order_number: str | None = Query(None, description="Only refunds on this online order, for example RM-58154."),
            channel: Literal["online", "store"] | None = Query(None, description="Only refunds on online payments or on store payments.")):
        rows = [r for r in d()["pay_refunds"].values()
                if (not payment_id or r["payment_id"] == payment_id) and (not order_number or r["order_number"] == order_number)
                and (not channel or r["channel"] == channel)]
        owed = [x for x in refunds_owed(d(), today()) if not order_number or x["order_number"] == order_number]
        return listing(sorted(rows, key=lambda r: r["refund_id"]), refunds_owed=owed)

    @reg(app, "get", "/settlements", "list_settlements", "List settlements",
         "List the settlements the card company has paid out, oldest first. Each row has settlement_id, settled_on, "
         "bank_credit_ref, line_count, gross_total, fee_total and net_total in US dollars. net_total is what reached the "
         "bank account. Read the lines with get_settlement. The settlements hold the online payments. A store payment of "
         "the day before the retailer date is not yet due in a settlement.")
    def list_settlements():
        rows = [{k: v for k, v in s.items() if k != "lines"} for s in d()["pay_settlements"].values()]
        return listing(sorted(rows, key=lambda s: s["settled_on"]))

    @reg(app, "get", "/settlements/{settlement_id}", "get_settlement", "Get one settlement",
         "Read one settlement: settlement_id, settled_on, currency, bank_credit_ref, line_count, gross_total, fee_total, "
         "net_total and lines. Each line has line_no, type (payment, refund, chargeback or dispute_fee), payment_id, "
         "order_number, reference (the refund or dispute a line belongs to), gross, fee and net. A refund and a chargeback "
         "have a negative gross. A dispute fee has a gross of 0 and a fee. An unknown id is refused with 404.")
    def get_settlement(settlement_id: str = Path(..., description="Settlement id, for example STL-261118.")):
        s = d()["pay_settlements"].get(settlement_id)
        if not s:
            raise not_found("settlement", settlement_id, "Settlement ids look like STL-261118. Use list_settlements.")
        return s

    @reg(app, "get", "/reconciliation", "get_settlement_reconciliation", "Check the payments against the settlements",
         "Check the payments against the settlements, the fees against the rates, the payments against the orders and the "
         "refunds against their approvals. It reads the records as they stand now. The answer has captured_and_due (the "
         "payments due in a settlement by the retailer date), settled (the payment lines of the settlements), difference, "
         "explained_by_the_breaks, not_explained, explained, working (the sum in words), break_count and breaks. Each break "
         "has kind, rule, amount, the ids it rests on and a sentence. The kinds are payment_not_settled, "
         "payment_settled_twice, settled_amount_differs, settlement_line_for_an_unknown_payment, fee_differs_from_the_rate, "
         "order_charged_more_than_it_shows, refund_with_no_approval_behind_it and refund_approved_and_not_issued. "
         "late_inside_the_limit lists payments that missed their settlement and are still inside the limit of 5 days: they "
         "are not breaks. awaiting_settlement counts payments not yet due. other_lines totals the refund, chargeback and "
         "dispute fee lines. refunds_owed lists refunds approved and not issued. The check says what the records show. It "
         "gives no cause and puts nothing right.")
    def get_settlement_reconciliation():
        return settlement_check(d(), today())

    @reg(app, "get", "/reconciliation/notes", "list_settlement_reconciliation_notes", "List the saved settlement reconciliation notes",
         "List every saved settlement reconciliation note, by version. Each has version, drafted_by, drafted_at, breaks "
         "(kind, amount, record_ids, what_the_records_show), unexplained_amount, proposed_next_steps and summary. The list "
         "is empty when nothing was saved.")
    def list_settlement_reconciliation_notes():
        return listing(d()["pay_notes"]["notes"])

    @reg(app, "post", "/reconciliation/notes", "save_settlement_reconciliation_note", "Save a settlement reconciliation note (draft)",
         "Save a settlement reconciliation note, as a draft. It changes no payment, settlement or refund. Each call is kept "
         "as a new version with who wrote it and when. Send breaks (each with kind, amount, record_ids and "
         "what_the_records_show; an empty list when there is none), unexplained_amount, proposed_next_steps, an optional "
         "summary and drafted_by. A next step is none, raise_with_the_card_company, issue_the_refund, "
         "return_the_extra_payment or ask_a_person. Every id in record_ids must be a payment, a settlement, a refund, a "
         "dispute or an order the systems hold, or a payment id that a settlement line names. An id that is none of these "
         "is refused with 422, and so is none sent together with another step. Returns the saved version.")
    def save_settlement_reconciliation_note(body: SettlementNote):
        data = d()
        known = set(data["pay_payments"]) | set(data["pay_settlements"]) | set(data["pay_refunds"]) | set(data["pay_disputes"])
        known |= set(data["orders"]) | {line["payment_id"] for s in data["pay_settlements"].values() for line in s["lines"]}
        for b in body.breaks:
            for rid in b.record_ids:
                if rid not in known:
                    raise HTTPException(422, f"{rid} is not a payment, settlement, refund, dispute or order the systems hold. "
                                             "Nothing was saved.")
        if "none" in body.proposed_next_steps and len(body.proposed_next_steps) > 1:
            raise HTTPException(422, "none stands alone in proposed_next_steps. Nothing was saved. Send none, or the steps "
                                     "without it.")
        payload = {"breaks": [b.model_dump() for b in body.breaks], "unexplained_amount": body.unexplained_amount,
                   "proposed_next_steps": list(body.proposed_next_steps), "summary": body.summary}
        v = st.add_draft(data["pay_notes"], "notes", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v}

    @reg(app, "get", "/disputes", "list_card_disputes", "List card disputes",
         f"List the disputes cardholders have raised with the card company, newest first. Each row has {DISPUTE_ROW}. The "
         "filter status is optional. A dispute with the status awaiting_response waits for the retailer: it is answered by its "
         "evidence date or it is lost. Read one with get_card_dispute.")
    def list_card_disputes(status: Literal["awaiting_response", "response_sent", "accepted", "won", "lost"] | None = Query(
            None, description="Only disputes with this status.")):
        rows = [dispute_row(x) for x in d()["pay_disputes"].values() if not status or x["status"] == status]
        return listing(sorted(rows, key=lambda x: (x["opened_on"], x["dispute_id"]), reverse=True), retailer_date=today().isoformat())

    @reg(app, "get", "/disputes/{dispute_id}", "get_card_dispute", "Get one card dispute",
         f"Read one dispute: {DISPUTE_ROW}, and cardholder_statement, responses (every saved response, each a version), "
         "response_sent (the response that was sent, or empty), closed_on and chargeback (amount, fee and recorded_on when "
         "the dispute was accepted or lost). It adds what the other records hold about the order, so that the answer can "
         "rest on them: order (order_number, status, placed_on, total, delivery_method, carrier, delivered_on, delivered_to, "
         "collector and last_scan, the carrier's latest scan), payments_for_the_order (payment_id, status, amount, "
         "captured_on, refunded and left_to_refund), charges_on_the_order, refunds_on_the_order, refunds_owed and "
         "return_request_ids. retailer_date is the date the days are counted from.")
    def get_card_dispute(dispute_id: str = dispute_p):
        x = dispute_or_404(dispute_id)
        data = d()
        o = data["orders"][x["order_number"]]
        held = [p for p in data["pay_payments"].values() if p["order_number"] == x["order_number"]]
        return {**dispute_row(x), "cardholder_statement": x["cardholder_statement"], "responses": x["responses"],
                "response_sent": x["response_sent"], "closed_on": x["closed_on"], "chargeback": x["chargeback"],
                "order": {"order_number": o["order_number"], "status": o["status"], "placed_on": o["placed_on"], "total": o["total"],
                          "delivery_method": o["delivery"]["method"], "carrier": o["delivery"]["carrier"],
                          "delivered_on": o["delivery"]["delivered_on"], "delivered_to": o["delivery"]["delivered_to"],
                          "collector": o["delivery"]["collector"], "last_scan": o["scans"][-1] if o["scans"] else None},
                "payments_for_the_order": [{"payment_id": p["payment_id"], "status": p["status"], "amount": p["amount"],
                                            "captured_on": p["captured_on"], "refunded": refunded(data, p["payment_id"]),
                                            "left_to_refund": left_to_refund(data, p)}
                                           for p in sorted(held, key=lambda p: p["payment_id"])],
                "charges_on_the_order": money(sum(c["amount"] for c in o["payment"]["charges"])),
                "refunds_on_the_order": [r for r in data["pay_refunds"].values() if r["order_number"] == x["order_number"]],
                "refunds_owed": [r for r in refunds_owed(data, today()) if r["order_number"] == x["order_number"]],
                "return_request_ids": sorted(r["request_id"] for r in data["return_requests"].values()
                                             if r["order_number"] == x["order_number"]),
                "retailer_date": today().isoformat()}

    @reg(app, "post", "/disputes/{dispute_id}/response", "save_dispute_response", "Save a response to a card dispute (draft)",
         "Save a response to one dispute, as a draft. It sends nothing to the card company and changes no status. Each call "
         "is kept as a new version with who wrote it and when. Send proposed_response (challenge, accept or "
         "refer_to_a_person), evidence (each with record, record_id and what_it_shows), explanation and drafted_by. A "
         "challenge needs at least one evidence record. Every evidence record must exist and belong to the disputed order: "
         "the order and its delivery scan by the order number, a payment, a refund or a return request of that order, or a "
         "settlement that holds a line for one of its payments. A record that does not is refused with 422. Refused with "
         "409 when the dispute no longer waits for a response. The answer says can_still_be_sent: after the evidence date a "
         "draft can be saved and nothing can be sent. Returns the saved version.")
    def save_dispute_response(body: DisputeResponse, dispute_id: str = dispute_p):
        x = dispute_or_404(dispute_id)
        data = d()
        if x["status"] != "awaiting_response":
            raise conflict(f"Dispute {dispute_id} has the status {x['status']}. It no longer waits for a response. Nothing was saved.")
        if body.proposed_response == "challenge" and not body.evidence:
            raise HTTPException(422, "A challenge needs at least one evidence record. Nothing was saved.")
        number = x["order_number"]
        own = {"order": {number}, "delivery_scan": {number} if data["orders"][number]["scans"] else set(),
               "payment": {p["payment_id"] for p in data["pay_payments"].values() if p["order_number"] == number},
               "refund": {r["refund_id"] for r in data["pay_refunds"].values() if r["order_number"] == number},
               "return_request": {r["request_id"] for r in data["return_requests"].values() if r["order_number"] == number},
               "settlement": {s["settlement_id"] for s in data["pay_settlements"].values()
                              if any(line["order_number"] == number for line in s["lines"])}}
        for e in body.evidence:
            if e.record_id not in own[e.record]:
                raise HTTPException(422, f"{e.record_id} is not a {e.record.replace('_', ' ')} of order {number}, the order of "
                                         f"dispute {dispute_id}. Nothing was saved.")
        payload = {"proposed_response": body.proposed_response, "evidence": [e.model_dump() for e in body.evidence],
                   "explanation": body.explanation}
        v = st.add_draft(x, "responses", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v, "dispute_id": dispute_id, "can_still_be_sent": answerable(x),
                "days_left": days_left(x)}

    @reg(app, "post", "/disputes/{dispute_id}/send", "send_dispute_response", "Send the saved response to a card dispute (change)",
         "Send the latest saved response of one dispute to the card company. This is a change. A challenge sets the status "
         "to response_sent and the card company decides later. An accept sets the status to accepted, closes the dispute and "
         "records the chargeback: the disputed amount goes back to the cardholder and the dispute fee of 15.00 is charged. "
         "Needs sent_by. Refused with 409 when no response is saved, when the dispute no longer waits for a response, when "
         "the evidence date has passed (the day itself is in time), and when the latest saved response refers the dispute to "
         "a person. Returns the dispute after the change.")
    def send_dispute_response(body: SendResponse, dispute_id: str = dispute_p):
        x = dispute_or_404(dispute_id)
        with st.lock:
            if x["status"] != "awaiting_response":
                raise conflict(f"Dispute {dispute_id} has the status {x['status']}. It no longer waits for a response. Nothing was changed.")
            if days_left(x) < 0:
                raise conflict(f"The evidence date of dispute {dispute_id} was {x['evidence_due_on']} and the retailer date is "
                               f"{today().isoformat()}. Nothing can be sent after the evidence date. Nothing was changed.")
            if not x["responses"]:
                raise conflict(f"Dispute {dispute_id} has no saved response. Save one with save_dispute_response first. "
                               "Nothing was changed.")
            draft = x["responses"][-1]
            if draft["proposed_response"] == "refer_to_a_person":
                raise conflict(f"The latest saved response of dispute {dispute_id} refers it to a person. A person decides it "
                               "and saves a response that challenges or accepts. Nothing was changed.")
            on = today().isoformat()
            x["response_sent"] = {"response": draft["proposed_response"], "sent_by": body.sent_by, "sent_on": on,
                                  "evidence": draft["evidence"], "explanation": draft["explanation"], "note": body.note,
                                  "version": draft["version"]}
            if draft["proposed_response"] == "accept":
                x.update(status="accepted", closed_on=on,
                         chargeback={"amount": x["amount"], "fee": CHARGEBACK_FEE, "recorded_on": on})
            else:
                x["status"] = "response_sent"
            st.save()
            return {"applied": True, "kind": "change", "dispute": {**dispute_row(x), "response_sent": x["response_sent"],
                                                                   "closed_on": x["closed_on"], "chargeback": x["chargeback"]}}

    @reg(app, "post", "/payments/{payment_id}/refunds", "issue_refund", "Issue a refund on a card payment (change)",
         "Issue a refund to the card that paid. This is a change: a refund is added to the payment. Needs amount, reason and "
         "issued_by, and return_request_id for the reason approved_return. A refund is issued only when the records support "
         "it, and it is refused with 409 and the figures otherwise: when the payment was declined; when the amount is above "
         "what is left of the payment; when a dispute is open on the order (rule PY-6); for approved_return, unless the "
         "return request is approved, belongs to the order, has no refund yet and covers the amount; for "
         "approved_refund_on_the_order, unless the order shows a refund of that amount as approved and not paid; for "
         "payment_taken_twice on an online order, unless the system holds more captured payments than the order shows "
         "charges; for a store payment, when a card tender of a till transaction carries it, when a cash sale of the same "
         "amount stands beside it (the tender is corrected in the cash office instead), and when the reason does not fit "
         "what the cash office check shows. A store payment is returned in full. For approved_refund_on_the_order and "
         "approved_return the order then shows the refund as paid, and its payment status becomes part_refunded or "
         "refunded. Returns the refund and what is left of the payment.")
    def issue_refund(body: Refund, payment_id: str = payment_p):
        p = payment_or_404(payment_id)
        data = d()
        amount = money(body.amount)
        with st.lock:
            if p["status"] != "captured":
                raise conflict(f"Payment {payment_id} was declined ({p['decline_reason']}). Nothing was taken, so nothing can be "
                               "refunded. Nothing was changed.")
            left = left_to_refund(data, p)
            if amount > left:
                raise conflict(f"Payment {payment_id} was for {p['amount']:.2f}. {refunded(data, payment_id):.2f} has been "
                               f"refunded and {charged_back(data, payment_id):.2f} went back through a dispute, so {left:.2f} is "
                               f"left. The amount sent is {amount:.2f}. Nothing was changed.")
            order, request = None, None
            if p["channel"] == "online":
                order = data["orders"][p["order_number"]]
                open_now = sorted(x["dispute_id"] for other in data["pay_payments"].values()
                                  if other["order_number"] == p["order_number"] for x in open_disputes(data, other["payment_id"]))
                if open_now:
                    raise conflict(f"Dispute {', '.join(open_now)} is open on order {p['order_number']}. No refund is issued "
                                   "while a dispute is open (rule PY-6): the dispute is answered instead. Nothing was changed.")
                if body.reason == "approved_return":
                    request = data["return_requests"].get(body.return_request_id)
                    if not request:
                        raise not_found("return request", body.return_request_id, "Send return_request_id, for example RR-2611-01.")
                    covers = money(request["unit_price"] * request["quantity"])
                    named = [r["refund_id"] for r in data["pay_refunds"].values() if r["return_request_id"] == request["request_id"]]
                    if request["order_number"] != p["order_number"] or request["status"] != "approved" or named or amount > covers:
                        raise conflict(f"Return request {request['request_id']} is on order {request['order_number']}, has the "
                                       f"status {request['status']} and covers {covers:.2f}. "
                                       f"{'Refund ' + named[0] + ' already names it. ' if named else ''}Payment {payment_id} is "
                                       f"on order {p['order_number']} and the amount sent is {amount:.2f}. A refund rests on an "
                                       "approved return request of the same order, once, for no more than it covers. Nothing "
                                       "was changed.")
                elif body.reason == "approved_refund_on_the_order":
                    row = next((x for x in order["refunds"] if not x["paid_on"] and x["amount"] == amount), None)
                    if not row:
                        shown = ", ".join(f"{x['amount']:.2f} approved on {x['approved_on']}" for x in order["refunds"] if not x["paid_on"])
                        raise conflict(f"Order {p['order_number']} shows no refund of {amount:.2f} that is approved and not paid. "
                                       f"It shows: {shown or 'none'}. Nothing was changed.")
                elif body.reason == "payment_taken_twice":
                    held = money(sum(x["amount"] for x in data["pay_payments"].values()
                                     if x["order_number"] == p["order_number"] and x["status"] == "captured"))
                    charged = money(sum(c["amount"] for c in order["payment"]["charges"]))
                    extra = money(held - returned_as_taken_twice(data, p["order_number"]) - charged)
                    if amount > extra:
                        raise conflict(f"The system holds captured payments of {held:.2f} for order {p['order_number']}, the "
                                       f"order shows charges of {charged:.2f}, and "
                                       f"{returned_as_taken_twice(data, p['order_number']):.2f} has already gone back as taken "
                                       f"twice. {max(extra, 0.0):.2f} is extra and the amount sent is {amount:.2f}. Nothing was changed.")
                else:
                    raise conflict(f"Payment {payment_id} is an online payment. The reason terminal_payment_with_no_sale is for "
                                   "a store payment. Nothing was changed.")
            else:
                transaction_id, finding = till_side(p)
                if body.reason in ("approved_return", "approved_refund_on_the_order"):
                    raise conflict(f"Payment {payment_id} is a store payment. A store sale is refunded at the till, and this "
                                   "reason is for an online order. Nothing was changed.")
                if transaction_id:
                    raise conflict(f"Payment {payment_id} of {p['amount']:.2f} is the card tender of till transaction "
                                   f"{transaction_id}. It paid for a sale and is not returned. Nothing was changed.")
                kind = finding["kind"] if finding else ""
                if kind == "cash_sale_the_terminal_took_by_card":
                    raise conflict(f"Payment {payment_id} of {p['amount']:.2f} stands beside cash sale "
                                   f"{finding['records']['transaction_id']} of the same amount. The sale was paid by card, so "
                                   "the tender is corrected in the cash office and the payment is not returned (rule PY-5). "
                                   "Nothing was changed.")
                fits = {"card_payment_taken_twice": "payment_taken_twice", "terminal_payment_with_no_sale": "terminal_payment_with_no_sale"}
                if fits.get(kind) != body.reason:
                    raise conflict(f"The cash office check shows payment {payment_id} as "
                                   f"{kind.replace('_', ' ') if kind else 'a payment it has no finding for'}. That does not fit "
                                   f"the reason {body.reason}. Nothing was changed.")
                if amount != p["amount"]:
                    raise conflict(f"A terminal payment is returned in full. Payment {payment_id} is for {p['amount']:.2f} and "
                                   f"the amount sent is {amount:.2f}. Nothing was changed.")
            on = today().isoformat()
            rid = f"RF-{max(int(r[3:]) for r in data['pay_refunds']) + 1}"
            row = {"refund_id": rid, "payment_id": payment_id, "channel": p["channel"], "order_number": p["order_number"],
                   "amount": amount, "currency": "USD", "reason": body.reason, "source": "payments_desk",
                   "return_request_id": request["request_id"] if request else "", "till_transaction_id": "", "terminal_id": "",
                   "authorisation_code": "", "status": "issued", "issued_on": on, "issued_by": body.issued_by, "note": body.note}
            data["pay_refunds"][rid] = row
            if order and body.reason in ("approved_return", "approved_refund_on_the_order"):
                if request:
                    order["refunds"].append({"amount": amount, "for": f"{request['quantity']} x {request['item']}, returned",
                                             "approved_on": on, "paid_on": on})
                else:
                    next(x for x in order["refunds"] if not x["paid_on"] and x["amount"] == amount)["paid_on"] = on
                paid_back = money(sum(x["amount"] for x in order["refunds"] if x["paid_on"]))
                waiting = any(not x["paid_on"] for x in order["refunds"])
                order["payment"]["status"] = ("refund_approved_not_paid" if waiting
                                              else "refunded" if paid_back >= order["total"] else "part_refunded")
            st.save()
            return {"applied": True, "kind": "change", "refund": row, "payment_id": payment_id,
                    "left_to_refund": left_to_refund(data, p)}

    return app
