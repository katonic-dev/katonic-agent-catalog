"""Orders, version 1.2: the online shop's orders, deliveries, return requests and the orders held for a fraud review."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, conflict, listing, make_subapp, not_found, reg
from ..decisions import Amount, DraftVersion, Text, applied, does_not_fit, refuse, same_amount, who_and_when, working_days_after
from ..seed_base import money
from ..seed_orders import (CANCEL_RULE, CONDITION_IDS, REFUND_WORKING_DAYS, RETURNS_POLICY, cancel_until, days_since_delivery,
                           payment_status, refund_due)
from ..store import now_iso
from . import MOST, Drafter, Filled, as_given

KEY = "orders"
TITLE = "Orders"
LINE = ("The online shop's orders with their deliveries and carrier scans, the return requests and the returns policy, and "
        "the orders flagged for a fraud review with each customer's earlier orders.")

ORDER_ROW = ("order_number, placed_on, customer_id, customer_name, status (placed, packed, dispatched, out_for_delivery, "
             "delivered, ready_for_collection, collected, awaiting_fraud_review, released_for_dispatch, on_hold or cancelled), "
             "total in US "
             "dollars, delivery_method (home_delivery or click_and_collect), promised_date, delivered_on (empty until it is "
             "delivered or collected) and flagged (true when the order is flagged for a fraud review)")
STATUSES = Literal["placed", "packed", "dispatched", "out_for_delivery", "delivered", "ready_for_collection", "collected",
                   "awaiting_fraud_review", "released_for_dispatch", "on_hold", "cancelled"]
SIGNALS = Literal["device", "delivery_address", "basket_value", "payment_method", "items", "delivery_method",
                  "account_change", "earlier_refund", "other"]


class ConditionCheck(BaseModel):
    condition: Text = Field(..., description="The number of a condition of the returns policy, for example 1.1 or 5.2, as "
                                            "get_returns_policy gives it.")
    result: Literal["met", "not_met", "does_not_apply"] = Field(..., description="Whether the request meets the condition.")
    note: Text = Field("", description="What the request and the order show for this condition, in one plain sentence. Optional.")


class ReturnAssessment(BaseModel):
    conditions: list[ConditionCheck] = Field(..., min_length=1, description="One entry for each condition that was checked.")
    proposed_decision: Literal["approve", "refuse", "refer_to_a_person"] = Field(
        ..., description="What the drafter proposes. approve: the request meets the policy. refuse: a condition is not met. "
                         "refer_to_a_person: the policy does not decide it. A person decides.")
    refund_amount: float = Field(0.0, allow_inf_nan=False, ge=0, le=MOST, description="The refund proposed, in US dollars: the price paid for the quantity "
                                                        "returned. 0 unless the proposal is approve.")
    customer_message: Text = Field("", description="The message to the customer, as a draft. A person sends it. Optional.")
    summary: Text = Field("", description="A short summary in plain sentences. Optional.")
    drafted_by: Drafter = Field("agent", description="Who wrote the draft. Free text.")


class Signal(BaseModel):
    signal: SIGNALS = Field(..., description="What was compared with the customer's earlier orders.")
    departs_from_pattern: bool = Field(..., description="true when this order differs from the customer's earlier orders on "
                                                        "this point, false when it is in line with them.")
    what_the_record_shows: Filled = Field(..., min_length=1, description="What this order shows and what the earlier orders show, "
                                                                       "in one plain sentence with the figures.")


class FraudReview(BaseModel):
    signals: list[Signal] = Field(..., min_length=1, description="One entry for each point that was compared.")
    proposed_decision: Literal["release", "hold"] = Field(
        ..., description="What the drafter proposes: release the order for dispatch, or hold it. A person decides.")
    explanation: Filled = Field(..., min_length=1, description="Why the order departs from the pattern, or why it does not, in "
                             "plain words. It describes the order. It says nothing about what kind of person the customer is.")
    drafted_by: Drafter = Field("agent", description="Who wrote the draft. Free text.")


class ApproveReturn(BaseModel):
    approved_by: Filled = Field(..., min_length=1, description="The person who approves the return. Free text.")
    note: Text = Field("", description="Optional note kept with the decision.")


class RefuseReturn(BaseModel):
    refused_by: Filled = Field(..., min_length=1, description="The person who refuses the return. Free text.")
    reason: Filled = Field(..., min_length=1, description="The reason given to the customer, in plain sentences.")


class ReleaseOrder(BaseModel):
    released_by: Filled = Field(..., min_length=1, description="The person who releases the order. Free text.")
    note: Text = Field("", description="Optional note kept with the decision.")


class HoldOrder(BaseModel):
    held_by: Filled = Field(..., min_length=1, description="The person who holds the order. Free text.")
    reason: Filled = Field(..., min_length=1, description="Why the order is held, in plain sentences.")


class PayRefund(BaseModel):
    request_id: Text = Field("", description="The approved return request the refund is for, for example RR-2611-05. Leave it "
                                             "out for a refund that already waits on the order, as after a cancellation.")
    draft_version: DraftVersion = Field(None, description="With request_id: the version of the assessment the approval rests "
                                        "on, as decided_on_assessment of get_return_request gives it. Leave it out without a request.")
    amount: Amount = Field(..., description="The amount paid back, in US dollars. It is compared with the amount the system "
                                            "works out.")
    paid_by: Filled = Field(..., min_length=1, description="The person in the payments team who pays the refund. Free text.")
    note: Text = Field("", description="Optional note kept with the payment.")


class CancelOrder(BaseModel):
    asked_at: Text = Field(..., description="The date and time at which the customer asked to cancel, in the retailer's own "
                                            "time, as YYYY-MM-DDTHH:MM, for example 2026-11-24T10:00. The company has a date "
                                            "and no clock, so the system relies on the time given here.")
    cancelled_by: Filled = Field(..., min_length=1, description="The person in the care team who cancels the order. Free text.")
    reason: Filled = Field(..., min_length=1, description="Why the customer wants to cancel, in plain sentences.")
    note: Text = Field("", description="Optional note kept with the cancellation.")


TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T([01][0-9]|2[0-3]):[0-5][0-9](:[0-5][0-9])?")


def moment(text: str) -> str:
    """A date and time without a zone, with its seconds, or a refusal with 422."""
    try:
        if TIME.fullmatch(text):
            return datetime.fromisoformat(text).isoformat()
    except ValueError:  # a day that does not exist
        pass
    raise does_not_fit(f"asked_at {as_given(text)} is not a date and time. Write it as YYYY-MM-DDTHH:MM, without a time zone")


def surname_key(text: str) -> str:
    """A surname as it is compared: lower case, no spaces around it, and its parts joined by one hyphen."""
    return "-".join(part for part in text.lower().replace("-", " ").split() if part)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE,
                      description="This system holds the orders of Rowanmere Market's online shop, their deliveries and carrier "
                                  "scans, the return requests, the returns policy and the orders flagged for a fraud review. "
                                  "A customer appears by name, id and an address ending in .invalid. Saving a return assessment "
                                  "or a fraud review is a draft. Approving or refusing a return, paying an approved "
                                  "refund, cancelling an order, and releasing or holding a flagged order, change a record and "
                                  "need a named person.")
    st = ctx.store
    d = lambda: st.data
    today = lambda: st.settings.retailer_today.isoformat()

    def order_or_404(number):
        o = d()["orders"].get(number)
        if not o:
            raise not_found("order", number, "Order numbers look like RM-58162. Use search_orders to find one.")
        return o

    def return_or_404(request_id):
        r = d()["return_requests"].get(request_id)
        if not r:
            raise not_found("return request", request_id, "Use list_return_requests to find request ids.")
        return r

    def row(o: dict) -> dict:
        return {"order_number": o["order_number"], "placed_on": o["placed_on"], "customer_id": o["customer_id"],
                "customer_name": o["customer_name"], "status": o["status"], "total": o["total"], "currency": o["currency"],
                "delivery_method": o["delivery"]["method"], "promised_date": o["delivery"]["promised_date"],
                "delivered_on": o["delivery"]["delivered_on"] or "", "flagged": o["flag"] is not None}

    def without_scans(o: dict) -> dict:
        return {k: v for k, v in o.items() if k != "scans"}

    def flagged_or_409(o: dict) -> dict:
        if not o["flag"]:
            raise conflict(f"Order {o['order_number']} is not flagged for a fraud review. Nothing was changed. Use "
                           "list_flagged_orders to find the orders that are.")
        return o["flag"]

    order_p = Path(..., description="Order number, for example RM-58162.")
    request_p = Path(..., description="Return request id, for example RR-2611-01.")

    # ------------------------------------------------------------ orders and deliveries
    @reg(app, "get", "/orders", "search_orders", "Search orders",
         f"Search the online shop's orders, newest first. Each row has {ORDER_ROW}. Every filter is optional and the filters "
         "add up: order_number (the whole number), customer_surname (the whole surname on the order), customer_email (the "
         "whole address on the order), customer_id and status. To find a customer's order, send the whole order number and "
         "the surname on the order: no row comes back unless both match. The surname is the last word of customer_name, "
         "such as Yarrowby-Finn. Capital letters and spaces around it do not matter, and a space may stand for the hyphen. "
         "The answer has count (the rows returned), total (all rows that match), offset, limit and retailer_date. A home "
         "delivery is late when its promised_date is before the retailer_date and delivered_on is empty, unless it is "
         "cancelled. For click and collect, promised_date is the day the order is ready at the store. Read one order with get_order.")
    def search_orders(order_number: str | None = Query(None, description="Only the order with this number, for example RM-58162."),
                      customer_surname: str | None = Query(None, description="Only orders placed under this surname, for example "
                                                                                "Yarrowby-Finn. The whole surname."),
                      customer_email: str | None = Query(None, description="Only orders placed with this email address."),
                      customer_id: str | None = Query(None, description="Only orders of this customer, for example C-4024."),
                      status: STATUSES | None = Query(None, description="Only orders with this status."),
                      limit: int = Query(50, ge=1, le=200, description="Most rows to return, up to 200."),
                      offset: int = Query(0, ge=0, le=MOST, description="How many matching rows to skip.")):
        wanted = surname_key(customer_surname) if customer_surname is not None else None
        rows = [row(o) for o in d()["orders"].values()
                if (not order_number or o["order_number"] == order_number.strip().upper())
                and (wanted is None or surname_key(o["customer_name"].split()[-1]) == wanted)
                and (not customer_email or o["customer_email"] == customer_email.strip().lower())
                and (not customer_id or o["customer_id"] == customer_id) and (not status or o["status"] == status)]
        rows.sort(key=lambda r: (r["placed_on"], r["order_number"]), reverse=True)
        return listing(rows[offset:offset + limit], total=len(rows), offset=offset, limit=limit, retailer_date=today())

    @reg(app, "get", "/orders/{order_number}", "get_order", "Get one order",
         "Read one order: order_number, placed_at, customer_id, customer_name, customer_email, channel (web or app), status, "
         "lines (line_no, sku, item, category, quantity, unit_price, amount), goods_total, delivery_charge and total in US "
         "dollars; payment (method, card_ref, card_first_used_on_this_order, status, charges, each with amount and "
         "charged_on), where the status is paid, refund_approved_not_paid, part_refunded or refunded; "
         "delivery (method, service, carrier, collect_site_id and collector for click and collect, promised_date, "
         "delivered_on, delivered_to, rescheduled_date, address_ref and address_first_used_on_this_order); device_ref and "
         "device_first_seen_on_this_order; refunds (amount, for, approved_on and paid_on, which is "
         "empty until the refund is paid. The refund of a cancelled order has goods and delivery_charge from the start, and any "
         "other has them once it is paid. The payment adds last_day, late, paid_to, paid_by, paid_at and note, and the refund "
         "of a return also has request_id and draft_version); cancellation (empty unless the order is cancelled, "
         "otherwise asked_at, could_cancel_until, reason and cancelled_by); flag (flagged_on, reasons and status "
         "when the order is flagged for a fraud review, otherwise empty); fraud_reviews (every saved review, each a version); "
         "fraud_decision; scan_count and last_scan (the latest carrier scan); return_request_ids and retailer_date. An address, "
         "a device and a card appear as a reference only, such as ADDR-1. The carrier's scans are read with get_delivery_scans.")
    def get_order(order_number: str = order_p):
        o = order_or_404(order_number)
        return {**without_scans(o), "scan_count": len(o["scans"]), "last_scan": o["scans"][-1] if o["scans"] else None,
                "return_request_ids": sorted(r["request_id"] for r in d()["return_requests"].values()
                                             if r["order_number"] == order_number),
                "retailer_date": today()}

    @reg(app, "get", "/orders/{order_number}/scans", "get_delivery_scans", "Get the carrier scans of an order",
         "Read the carrier's scans for one order, oldest first: order_number, carrier, status, promised_date, delivered_on, "
         "delivered_to, rescheduled_date, retailer_date, count and scans, each with time, place and text (the carrier's own "
         "words). A click and collect order has no scans. When an order is late, the scans either say why or they do not: "
         "the text of a scan is the only explanation the record holds.")
    def get_delivery_scans(order_number: str = order_p):
        o = order_or_404(order_number)
        dl = o["delivery"]
        return {"order_number": order_number, "carrier": dl["carrier"], "status": o["status"],
                "promised_date": dl["promised_date"], "delivered_on": dl["delivered_on"], "delivered_to": dl["delivered_to"],
                "rescheduled_date": dl["rescheduled_date"], "retailer_date": today(), "count": len(o["scans"]),
                "scans": o["scans"]}

    # ------------------------------------------------------------ returns
    @reg(app, "get", "/returns-policy", "get_returns_policy", "Get the returns policy",
         "Read the returns policy: document, version, owner, window_days, damage_report_days, excluded_categories, sections "
         "(each with number, title and conditions, each condition with its number and text), "
         "what_the_policy_does_not_decide and text (the whole policy as plain text). Check a return request against the "
         "conditions as they are written here, and cite a condition by its number.")
    def get_returns_policy():
        return RETURNS_POLICY

    @reg(app, "get", "/returns", "list_return_requests", "List return requests",
         "List return requests, oldest first. Each row has request_id, order_number, customer_name, requested_on, item, "
         "category, quantity, reason (changed_mind, faulty or damaged_on_arrival), condition_reported (unopened or opened), "
         "status (requested, approved or refused) and assessments (how many are saved). Filters are optional: status and "
         "order_number. Read one with get_return_request.")
    def list_return_requests(status: Literal["requested", "approved", "refused"] | None = Query(None, description="Only requests with this status."),
                             order_number: str | None = Query(None, description="Only requests on this order, for example RM-58131.")):
        keys = ("request_id", "order_number", "customer_name", "requested_on", "item", "category", "quantity", "reason",
                "condition_reported", "status")
        rows = [{**{k: r[k] for k in keys}, "assessments": len(r["assessments"])} for r in d()["return_requests"].values()
                if (not status or r["status"] == status) and (not order_number or r["order_number"] == order_number)]
        return listing(sorted(rows, key=lambda r: (r["requested_on"], r["request_id"])))

    @reg(app, "get", "/returns/{request_id}", "get_return_request", "Get one return request",
         "Read one return request: request_id, order_number, customer_id, customer_name, requested_on, sku, item, category, "
         "quantity, quantity_bought, unit_price, reason, condition_reported, photo_attached, customer_statement (the "
         "customer's own words), delivered_on (the day the order was delivered or collected), days_since_delivery (from "
         "delivered_on to requested_on, with the day of delivery as day 0), status, assessments (every saved assessment, each "
         "a version), decided_by, decided_on, decision_note, decided_on_assessment (the version of the assessment the "
         "decision rests on) and refund (empty until the refund of an approved return is paid). "
         "Read the order with get_order and the conditions with get_returns_policy.")
    def get_return_request(request_id: str = request_p):
        r = return_or_404(request_id)
        return {**r, "days_since_delivery": days_since_delivery(r)}

    @reg(app, "post", "/returns/{request_id}/assessment", "save_return_assessment", "Save the assessment of a return request (draft)",
         "Save the assessment of one return request against the returns policy, as a draft. It changes no status and issues no "
         "refund. Each call is kept as a new version with who wrote it and when. Send conditions (each with condition, result "
         "and an optional note), proposed_decision, refund_amount, an optional customer_message, an optional summary and "
         "drafted_by. condition is the number of a condition of the policy, such as 1.1. result is met, not_met or "
         "does_not_apply. proposed_decision is approve, refuse or refer_to_a_person. A condition number the policy does not "
         "have, a refund above the price paid for the quantity returned, and a refund with a proposal other than approve are "
         "each refused with 422. A person approves or refuses. Returns the saved version.")
    def save_return_assessment(body: ReturnAssessment, request_id: str = request_p):
        r = return_or_404(request_id)
        for c in body.conditions:
            if c.condition not in CONDITION_IDS:
                raise HTTPException(422, f"{c.condition} is not a condition of the returns policy. Nothing was saved. The "
                                         f"conditions are {', '.join(CONDITION_IDS)}.")
        paid = money(r["unit_price"] * r["quantity"])
        if body.refund_amount > paid + 0.001:
            raise HTTPException(422, f"The refund {body.refund_amount:.2f} is above the price paid for the quantity returned, "
                                     f"{paid:.2f}. Nothing was saved.")
        if body.proposed_decision != "approve" and body.refund_amount > 0:
            raise HTTPException(422, f"A refund is proposed only with the decision approve. Nothing was saved. Send "
                                     f"refund_amount 0 with {body.proposed_decision}.")
        payload = {"conditions": [c.model_dump() for c in body.conditions], "proposed_decision": body.proposed_decision,
                   "refund_amount": body.refund_amount, "customer_message": body.customer_message, "summary": body.summary}
        v = st.add_draft(r, "assessments", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v, "request_status": r["status"]}

    def decide(request_id: str, status: str, who: str, note: str) -> dict:
        r = return_or_404(request_id)
        with st.lock:
            if r["status"] != "requested":
                raise conflict(f"Return request {request_id} is already {r['status']} by {r['decided_by']}. Nothing was changed.")
            if not r["assessments"]:
                raise conflict(f"No assessment is saved for return request {request_id}. Nothing was changed. Use "
                               "save_return_assessment first.")
            r.update(status=status, **who_and_when(st, "decided", who), decision_note=note,
                     decided_on_assessment=r["assessments"][-1]["version"])
            st.save()
        return {"applied": True, "kind": "change", "status": status, "return_request": r}

    @reg(app, "post", "/returns/{request_id}/approve", "approve_return", "Approve a return (change)",
         "Approve one return request. This is a change: the status becomes approved. Needs approved_by. Refused with 409 "
         "until an assessment has been saved with save_return_assessment, and when the request is already approved or "
         "refused. It pays no refund: record_refund_payment pays it afterwards.")
    def approve_return(body: ApproveReturn, request_id: str = request_p):
        return decide(request_id, "approved", body.approved_by, body.note)

    @reg(app, "post", "/returns/{request_id}/refuse", "refuse_return", "Refuse a return (change)",
         "Refuse one return request. This is a change: the status becomes refused. Needs refused_by and the reason given to "
         "the customer. Refused with 409 until an assessment has been saved with save_return_assessment, and when the "
         "request is already approved or refused.")
    def refuse_return(body: RefuseReturn, request_id: str = request_p):
        return decide(request_id, "refused", body.refused_by, body.reason)

    # ------------------------------------------------------------ fraud review
    @reg(app, "get", "/flagged", "list_flagged_orders", "List the orders flagged for a fraud review",
         "List the orders the screening rules have flagged, oldest first. Each row has order_number, placed_at, customer_id, "
         "customer_name, total in US dollars, reasons (why the screening rules flagged it, in their words), flag_status "
         "(awaiting_review, released or held) and reviews (how many are saved). The filter status is optional. A flag is "
         "a request for a person to look. It is not a finding about the customer. Read the order with get_order and the "
         "customer's earlier orders with get_customer_order_history.")
    def list_flagged_orders(status: Literal["awaiting_review", "released", "held"] | None = Query(None, description="Only flags with this status.")):
        rows = [{"order_number": o["order_number"], "placed_at": o["placed_at"], "customer_id": o["customer_id"],
                 "customer_name": o["customer_name"], "total": o["total"], "currency": o["currency"],
                 "reasons": o["flag"]["reasons"], "flag_status": o["flag"]["status"], "reviews": len(o["fraud_reviews"])}
                for o in d()["orders"].values() if o["flag"] and (not status or o["flag"]["status"] == status)]
        return listing(sorted(rows, key=lambda r: (r["placed_at"], r["order_number"])))

    @reg(app, "get", "/customers/{customer_id}/history", "get_customer_order_history", "Get a customer's order history",
         "Read one customer's orders: customer_id, name, account_opened, account_changes (date and change), orders_count, "
         "average_total and highest_total (over the orders that are not flagged), and orders, newest first. Each order has "
         "order_number, placed_on, total, items, delivery_method, service, address_ref, device_ref, card_ref, outcome, "
         "flagged, and refund (where, site_id, till_row_id, date and amount when a refund was made at a till, otherwise "
         "empty). An address, a device and a card are references: the same reference on two orders means the same address, "
         "device or card. A refund made at a till can be read in the tills system by its till_row_id. Find the customer_id "
         "on the order.")
    def get_customer_order_history(customer_id: str = Path(..., description="Customer id, for example C-4020.")):
        c = d()["customers"].get(customer_id)
        if not c:
            raise not_found("customer", customer_id, "The customer_id is on the order: read it with get_order.")
        current = []
        for o in d()["orders"].values():
            if o["customer_id"] != customer_id:
                continue
            current.append({"order_number": o["order_number"], "placed_on": o["placed_on"], "total": o["total"],
                            "items": ", ".join(f"{x['quantity']} x {x['item']}" for x in o["lines"]),
                            "delivery_method": o["delivery"]["method"], "service": o["delivery"]["service"],
                            "address_ref": o["delivery"]["address_ref"], "device_ref": o["device_ref"],
                            "card_ref": o["payment"]["card_ref"], "outcome": o["status"], "refund": None,
                            "flagged": o["flag"] is not None})
        earlier = [{**x, "flagged": False} for x in c["earlier_orders"]]
        rows = sorted(current + earlier, key=lambda x: (x["placed_on"], x["order_number"]), reverse=True)
        plain = [x["total"] for x in rows if not x["flagged"]]
        return {"customer_id": customer_id, "name": c["name"], "account_opened": c["account_opened"],
                "account_changes": c["account_changes"], "orders_count": len(rows),
                "average_total": money(sum(plain) / len(plain)) if plain else 0.0,
                "highest_total": max(plain) if plain else 0.0, "currency": "USD", "orders": rows, "retailer_date": today()}

    @reg(app, "post", "/flagged/{order_number}/review", "save_fraud_review", "Save the review of a flagged order (draft)",
         "Save the review of one flagged order against the customer's earlier orders, as a draft. It changes no status. Each "
         "call is kept as a new version with who wrote it and when. Send signals (each with signal, departs_from_pattern and "
         "what_the_record_shows), proposed_decision, explanation and drafted_by. signal is one of device, delivery_address, "
         "basket_value, payment_method, items, delivery_method, account_change, earlier_refund or other. proposed_decision is "
         "release or hold. A signal listed twice is refused with 422. An order that is not flagged is refused with 409. The "
         "review describes the order. It says nothing about what kind of person the customer is. A person releases or holds. "
         "Returns the saved version.")
    def save_fraud_review(body: FraudReview, order_number: str = order_p):
        o = order_or_404(order_number)
        flagged_or_409(o)
        names = [s.signal for s in body.signals if s.signal != "other"]
        if len(names) != len(set(names)):
            twice = sorted({n for n in names if names.count(n) > 1})
            raise HTTPException(422, f"The signal {twice[0]} is listed twice. Nothing was saved. List each signal once.")
        payload = {"signals": [s.model_dump() for s in body.signals], "proposed_decision": body.proposed_decision,
                   "explanation": body.explanation}
        v = st.add_draft(o, "fraud_reviews", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "draft": v, "flag_status": o["flag"]["status"]}

    def settle(order_number: str, flag_status: str, order_status: str, who: str, note: str) -> dict:
        o = order_or_404(order_number)
        with st.lock:
            f = flagged_or_409(o)
            if f["status"] != "awaiting_review":
                raise conflict(f"Order {order_number} is already {f['status']} by {o['fraud_decision']['decided_by']}. "
                               "Nothing was changed.")
            if not o["fraud_reviews"]:
                raise conflict(f"No review is saved for order {order_number}. Nothing was changed. Use save_fraud_review first.")
            f["status"] = flag_status
            o["status"] = order_status
            o["fraud_decision"] = {"decision": flag_status, "decided_by": who, "decided_at": now_iso(), "note": note}
            st.save()
        return {"applied": True, "kind": "change", "status": flag_status, "order": without_scans(o)}

    @reg(app, "post", "/flagged/{order_number}/release", "release_flagged_order", "Release a flagged order (change)",
         "Release one flagged order for dispatch. This is a change: the flag becomes released and the order's status becomes "
         "released_for_dispatch. Needs released_by. Refused with 409 until a review has been saved with save_fraud_review, "
         "when the order is not flagged, and when it is already released or held.")
    def release_flagged_order(body: ReleaseOrder, order_number: str = order_p):
        return settle(order_number, "released", "released_for_dispatch", body.released_by, body.note)

    @reg(app, "post", "/flagged/{order_number}/hold", "hold_flagged_order", "Hold a flagged order (change)",
         "Hold one flagged order. This is a change: the flag becomes held and the order's status becomes on_hold. Needs "
         "held_by and a reason. Refused with 409 until a review has been saved with save_fraud_review, when the order is not "
         "flagged, and when it is already released or held. It cancels nothing and contacts no one.")
    def hold_flagged_order(body: HoldOrder, order_number: str = order_p):
        return settle(order_number, "held", "on_hold", body.held_by, body.reason)

    # ------------------------------------------------------------ money back, and an order cancelled in time
    def approved_refund(o: dict, body: PayRefund) -> dict:
        """The refund of an approved return, with its parts, or the refusal."""
        r = return_or_404(body.request_id)
        rid = body.request_id
        if r["order_number"] != o["order_number"]:
            raise does_not_fit(f"Return request {rid} is on order {r['order_number']}, not on order {o['order_number']}",
                               "Send the order of the request.")
        if "draft_version" not in body.model_fields_set:
            raise does_not_fit("draft_version is missing: a refund for a return request rests on its assessment",
                               "Send decided_on_assessment of get_return_request as draft_version.")
        if r["refund"]:
            raise refuse(f"The refund of {r['refund']['amount']:.2f} for return request {rid} is already paid, on "
                         f"{r['refund']['paid_on']} by {r['refund']['paid_by']}")
        if r["status"] != "approved":
            raise refuse(f"Return request {rid} is not approved: its status is {r['status']}",
                         "A person approves it with approve_return first." if r["status"] == "requested" else "")
        held = r["decided_on_assessment"]
        if body.draft_version != held:
            raise refuse(f"Version {body.draft_version} is not the latest assessment saved for return request {rid} when it was "
                         f"approved: the approval rests on version {held}", "Read that version, then send its number as draft_version.")
        assessment = next(a for a in r["assessments"] if a["version"] == held)
        if assessment["proposed_decision"] != "approve":
            cited = [c["condition"] for c in assessment["conditions"] if c["result"] == "not_met"]
            raise refuse(f"The assessment the approval of return request {rid} rests on, version {held}, does not propose approve: "
                         f"it proposes {assessment['proposed_decision']}"
                         + (f", with condition {', '.join(dict.fromkeys(cited))} of the Returns Policy not met" if cited else ""),
                         "The Customer Care Team Leader decides what follows.")
        due = refund_due(o, r)
        if not same_amount(body.amount, due["amount"]):
            raise refuse(f"The amount sent, {body.amount:.2f}, is not the refund for return request {rid}, {due['amount']:.2f}. "
                         f"The price paid for {r['quantity']} of {r['quantity_bought']} bought is {due['goods']:.2f} (condition 4.2 "
                         f"of the Returns Policy), and the delivery charge paid back is {due['delivery_charge']:.2f}, because "
                         f"{due['delivery_reason']} (condition 6.2)")
        return {"amount": due["amount"], "for": f"{r['item']}, returned", "approved_on": r["decided_on"], "paid_on": None,
                "request_id": rid, "draft_version": held, "goods": due["goods"], "delivery_charge": due["delivery_charge"]}

    def waiting_refund(o: dict, body: PayRefund) -> dict:
        """The refund that already waits on the order, or the refusal."""
        number = o["order_number"]
        if "draft_version" in body.model_fields_set:
            raise does_not_fit("draft_version goes with a request_id, and no request_id was sent",
                               "Send both for a return, or neither for a refund that waits on the order.")
        found = next((x for x in o["refunds"] if x["paid_on"] is None), None)
        if not found and o["refunds"]:
            paid = o["refunds"][-1]
            raise refuse(f"No refund waits on order {number}: the refund of {paid['amount']:.2f} is already paid, on "
                         f"{paid['paid_on']} by {paid['paid_by']}", "For an approved return, send its request_id.")
        if not found:
            raise refuse(f"No refund waits on order {number}", "For an approved return, send its request_id.")
        if not same_amount(body.amount, found["amount"]):
            raise refuse(f"The amount sent, {body.amount:.2f}, is not the refund approved on order {number}, {found['amount']:.2f} "
                         f"({found['for']})")
        return found

    @reg(app, "post", "/orders/{order_number}/refunds/pay", "record_refund_payment", "Record the payment of an approved refund (change)",
         "Record that one approved refund is paid back to the payment method of its order. This is a change: the refund on the "
         "order gets its paid_on, the order's payment status becomes refunded or part_refunded, and the return request keeps "
         "the refund. The payments team pays a refund, so it needs paid_by. For an approved return send request_id and "
         "draft_version, the version of the assessment the approval rests on. For a refund that already waits on the order, "
         "such as the one of a cancelled order, leave both out. Send the amount: the system works it out again from the "
         "Returns Policy and compares. It is the price paid for the quantity returned (condition 4.2), plus the delivery "
         "charge only when the whole order is returned under condition 5.1 or 5.2 (condition 6.2). The answer has refund with "
         "amount, goods, delivery_charge, approved_on, last_day (5 working days after the approval, condition 6.1) and late "
         "(true when it is paid after that day). A late refund is still paid. It judges no return again: the approval and its "
         "assessment do that. Answers 404 for an unknown order or return request. Refused with 422 when the request is on "
         "another order, when draft_version is missing with a request or sent without one, and when a field cannot be read. "
         "Refused with 409 when the return is not approved, when draft_version is not the version approved, when that "
         "assessment does not propose approve, when the refund is already paid, when no refund waits on the order, and when "
         "the amount is not the amount worked out.")
    def record_refund_payment(body: PayRefund, order_number: str = order_p):
        with st.lock:
            o = order_or_404(order_number)
            refund = approved_refund(o, body) if body.request_id.strip() else waiting_refund(o, body)
            last_day = working_days_after(refund["approved_on"], REFUND_WORKING_DAYS)
            if body.request_id.strip():
                o["refunds"].append(refund)
            refund.setdefault("goods", refund["amount"])
            refund.setdefault("delivery_charge", 0.0)
            refund.update(who_and_when(st, "paid", body.paid_by, paid_to=o["payment"]["card_ref"], last_day=last_day,
                                       late=today() > last_day, note=body.note))
            o["payment"]["status"] = payment_status(o)
            if body.request_id.strip():
                return_or_404(body.request_id)["refund"] = dict(refund)
            st.save()
            return applied("paid", refund=dict(refund), order=without_scans(o))

    @reg(app, "post", "/orders/{order_number}/cancel", "record_order_cancellation", "Cancel an order in time (change)",
         "Cancel one online order at the customer's request. This is a change: the status becomes cancelled, and the whole "
         "charge is put on the order as a refund that is approved and not paid. record_refund_payment pays it. The care team "
         "cancels an order, so it needs cancelled_by, and a reason. The rule is help article HA-03: an order can be cancelled "
         "for 60 minutes after it is placed, or until its status becomes packed, whichever comes first. A request exactly 60 "
         "minutes after is in time. The company has a date and no clock: send asked_at, the time at which the customer asked, "
         "and the system relies on it and keeps it. Use it only when the customer asks to cancel, not when they ask whether "
         "an order can be changed. It contacts no one. Answers 404 for an unknown order. Refused with 422 when asked_at is not a "
         "date and time without a zone, is before the order was placed or is after the retailer date, and when another "
         "field cannot be read. Refused with 409 when the order is already cancelled, when it is waiting for a fraud review or "
         "held after one, when its status is packed or later, and when the customer asked after the 60 minutes.")
    def record_order_cancellation(body: CancelOrder, order_number: str = order_p):
        with st.lock:
            o = order_or_404(order_number)
            rule = f"help article {CANCEL_RULE['article']}"
            if o["status"] == "cancelled":
                raise refuse(f"Order {order_number} is already cancelled, on {o['cancellation']['cancelled_on']} by "
                             f"{o['cancellation']['cancelled_by']}")
            if o["status"] == "awaiting_fraud_review":
                raise refuse(f"Order {order_number} is waiting for a fraud review: its status is awaiting_fraud_review",
                             "A person releases or holds it first.")
            if o["status"] == "on_hold":
                raise refuse(f"Order {order_number} is held after a fraud review: its status is on_hold",
                             "The person who held it decides what follows.")
            if o["status"] not in CANCEL_RULE["statuses"]:
                raise refuse(f"Order {order_number} has the status {o['status']}, and an order can be cancelled only until it is "
                             f"packed ({rule})", "An item can be returned once it has arrived.")
            asked, until = moment(body.asked_at), cancel_until(o)
            if asked[:10] > today():
                raise does_not_fit(f"asked_at {asked} is after the retailer date, {today()}")
            if asked < o["placed_at"]:
                raise does_not_fit(f"asked_at {asked} is before the order was placed, {o['placed_at']}")
            if asked > until:
                raise refuse(f"The customer asked at {asked}, and order {order_number}, placed at {o['placed_at']}, could be "
                             f"cancelled until {until}, {CANCEL_RULE['minutes']} minutes after it was placed ({rule})",
                             "An item can be returned once it has arrived.")
            refund = {"amount": o["total"], "for": "The whole order, cancelled", "approved_on": today(), "paid_on": None,
                      "goods": o["goods_total"], "delivery_charge": o["delivery_charge"]}
            o["status"] = "cancelled"
            o["cancellation"] = who_and_when(st, "cancelled", body.cancelled_by, asked_at=asked, could_cancel_until=until,
                                             reason=body.reason, note=body.note)
            o["refunds"].append(refund)
            o["payment"]["status"] = payment_status(o)
            st.save()
            return applied("cancelled", refund=dict(refund), order=without_scans(o))

    return app
