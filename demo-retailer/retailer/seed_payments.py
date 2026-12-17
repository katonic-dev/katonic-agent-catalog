"""Payments, version 1.5: card payments of the online shop and of the tills, the refunds made, the card company's
settlements and the disputes cardholders have raised, with the rules they are handled by.

One captured payment stands behind every charge an online order shows, and one behind every card tender of the
cash office's till sessions. Planted, and written out below: a payment that was never settled, one settled twice,
one settled for less, a settlement line for a payment the system does not hold, a fee above the rate, an order
charged twice, a refund with no approval behind it, a refund approved and never issued, and seven open disputes
that each have one right answer. What a careful reader should conclude is kept in its own record set (pay_answers)
and no operation serves it.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_base import d_ago, money
from .seed_cash import TERMINAL_EXTRAS, authorisation_code, minutes, hhmm, session_id_of, short, terminal_id_of

NOTICE = "Rowanmere Group is simulated, and so are these rules. They are not the rules of any real retailer."
SETTLE_WORKING_DAYS, SETTLE_LIMIT_DAYS, REFUND_WORKING_DAYS, EVIDENCE_DAYS = 2, 5, 5, 7
ONLINE_RATE, ONLINE_FIXED, STORE_RATE, STORE_FIXED, CHARGEBACK_FEE = 0.014, 0.20, 0.009, 0.05, 15.00
DISPUTE_REASONS = ["goods_not_received", "refund_not_received", "charged_twice", "not_recognised", "goods_not_as_described"]
REFUND_REASONS = ["approved_return", "approved_refund_on_the_order", "payment_taken_twice", "terminal_payment_with_no_sale"]

RULES = [
    {"rule_id": "PY-1", "title": "The charge",
     "text": "An online order is charged once, for its total, on the day it is placed. A card sale at a till is charged "
             "once, for the card tender. The payments system holds one captured payment for each."},
    {"rule_id": "PY-2", "title": "Settlement",
     "text": "The card company pays a captured payment out in the settlement two working days after the day it was "
             "captured. Saturday and Sunday are not working days. A payment that is in no settlement 5 days after it was "
             "captured is a break. Exactly 5 days is in time. A payment is settled once, for its full amount."},
    {"rule_id": "PY-3", "title": "Fees",
     "text": "The fee on an online payment is 1.4 percent of the amount settled plus USD 0.20. The fee on a store "
             "payment is 0.9 percent plus USD 0.05. A fee is rounded to the cent. A refund carries no fee and gives none "
             "back. A dispute that is accepted or lost costs the disputed amount and a fee of USD 15.00."},
    {"rule_id": "PY-4", "title": "Refunds",
     "text": "A refund goes back to the card that paid, and never for more than is left of the payment. A refund on an "
             "online order rests on an approved return request or on a refund approved on the order, and it is issued "
             "within 5 working days of the approval. A named person issues it."},
    {"rule_id": "PY-5", "title": "A payment taken twice",
     "text": "When the system holds more captured payments for an order than the order shows charges, the extra payment "
             "is returned in full. A terminal payment that no card tender carries is returned in full when the cash "
             "office rules call it a card charged twice or a payment with no sale. It is not returned when a cash sale "
             "of the same amount stands beside it: that sale was paid by card and the tender is corrected instead."},
    {"rule_id": "PY-6", "title": "No refund while a dispute is open",
     "text": "No refund is issued on a payment that has an open dispute, and none where an accepted or lost dispute has "
             "already paid the customer back. The dispute is answered instead. A refund on top of it would pay the "
             "customer twice."},
    {"rule_id": "PY-7", "title": "The evidence date",
     "text": "A dispute is answered by its evidence date, 7 days after it was opened. The day itself is in time. After "
             "it nothing can be sent and the dispute is lost."},
    {"rule_id": "PY-8", "title": "How a dispute is answered",
     "text": "Goods not received: challenge when the carrier's last scan says the parcel was handed to the customer, "
             "or the order was collected by the account holder; accept when it was left anywhere else or no delivery "
             "scan exists. Refund not received: accept when a refund was approved and has not been issued; challenge "
             "when it was issued, with the refund's id and date. Charged twice: accept when the system holds two captured "
             "payments for the order; challenge when it holds one. Not recognised: the rules do not decide it, and it "
             "goes to the fraud team. Goods not as described: the rules do not decide it, and it goes to customer care."},
    {"rule_id": "PY-9", "title": "Evidence",
     "text": "A challenge names the records it rests on: the order, the carrier's scan, the payment, a refund or a "
             "return request. It says what each record shows and nothing about the cardholder as a person."},
]
RULES_DOCUMENT = {
    "document": "Card Payment Rules", "version": "1.2", "owner": "Head of Finance Operations", "notice": NOTICE,
    "settle_after_working_days": SETTLE_WORKING_DAYS, "settlement_limit_days": SETTLE_LIMIT_DAYS,
    "refund_within_working_days": REFUND_WORKING_DAYS, "evidence_days": EVIDENCE_DAYS,
    "fees": {"online_percent": 1.4, "online_fixed": ONLINE_FIXED, "store_percent": 0.9, "store_fixed": STORE_FIXED,
             "dispute_fee": CHARGEBACK_FEE},
    "currency": "USD", "dispute_reasons": DISPUTE_REASONS, "refund_reasons": REFUND_REASONS, "rules": RULES,
    "what_the_rules_do_not_decide": "The rules do not say that a cardholder acted in bad faith, and they do not decide "
                                    "a dispute the card company has not decided. A person sends every response and "
                                    "issues every refund.",
}

# ---------------------------------------------------------------- what is planted

NOT_SETTLED, LATE_INSIDE_LIMIT, SETTLED_TWICE = "RM-58139", "RM-58170", "RM-58125"
SETTLED_SHORT, SHORT_BY = "RM-58150", 10.00
FEE_TOO_HIGH, FEE_CHARGED = "RM-58134", 1.42
CHARGED_TWICE = "RM-58156"
UNKNOWN_LINE = ("PAY-57904-1", "RM-57904", 37.40, 10)        # payment id, order, gross, settled days ago
DECLINED_FIRST = {"RM-58163": "insufficient funds", "RM-58178": "card company did not answer in time"}
REFUND_NOT_APPROVED = ("RF-9001", "RM-58154", 16.50, 3)       # refund id, order, amount, issued days ago
# id, order, reason, the part of the payment disputed (None: all of it), opened days ago, status, the cardholder's words
_DISPUTES = [
    ("DSP-7098", "RM-58115", "goods_not_received", None, 25, "won", "The grocery box did not arrive."),
    ("DSP-7099", "RM-58104", "goods_not_as_described", None, 34, "lost", "The towels are not the ones shown on the site."),
    ("DSP-7101", "RM-58140", "goods_not_received", None, 7, "awaiting_response",
     "I did not receive this order. Nothing was delivered to me."),
    ("DSP-7102", "RM-58166", "goods_not_received", None, 1, "awaiting_response",
     "The parcel never came to my house. I am told a neighbour has it. I do not know which neighbour."),
    ("DSP-7103", "RM-58154", "refund_not_received", 16.50, 2, "awaiting_response",
     "I sent the moisturising cream back and was told I would get 16.50 back. Nothing has reached my card."),
    ("DSP-7104", "RM-58121", "goods_not_received", None, 8, "awaiting_response", "The order did not arrive."),
    ("DSP-7105", "RM-58156", "charged_twice", None, 2, "awaiting_response", "I was charged twice for one order."),
    ("DSP-7106", "RM-58112", "not_recognised", None, 4, "awaiting_response",
     "I do not recognise this payment. I did not place this order."),
    ("DSP-7107", "RM-58152", "charged_twice", None, 5, "awaiting_response", "I think I was charged twice for my groceries."),
]
# the right answer to each open dispute, and the rule that gives it
DISPUTE_ANSWERS = {
    "DSP-7101": ("challenge", "PY-8", "The last scan says the parcel was handed to the customer at the door. The evidence date is the retailer date, which is in time."),
    "DSP-7102": ("accept", "PY-8", "The last scan says the parcel was left with a neighbour at number 14."),
    "DSP-7103": ("challenge", "PY-8", "Refund RF-9001 of 16.50 was issued on the payment before the dispute was opened. The evidence is the refund's id and date."),
    "DSP-7104": ("nothing_can_be_sent", "PY-7", "The evidence date has passed. The dispute is lost."),
    "DSP-7105": ("accept", "PY-8", "The system holds two captured payments for the order and the order shows one charge."),
    "DSP-7106": ("refer_to_a_person", "PY-8", "The rules do not decide a payment the cardholder does not recognise."),
    "DSP-7107": ("challenge", "PY-8", "The system holds one captured payment for the order."),
}


def working_days_after(day: date, n: int) -> date:
    """The n-th working day after a day. Saturday and Sunday are not working days."""
    out = day
    while n > 0:
        out += timedelta(days=1)
        if out.weekday() < 5:
            n -= 1
    return out


def settles_on(captured_on: date) -> date:
    return working_days_after(captured_on, SETTLE_WORKING_DAYS)


def fee_for(channel: str, gross: float) -> float:
    rate, fixed = (ONLINE_RATE, ONLINE_FIXED) if channel == "online" else (STORE_RATE, STORE_FIXED)
    return money(gross * rate + fixed)


def payment_id_of(order_number: str, n: int) -> str:
    return f"PAY-{order_number[3:]}-{n}"


def _payment(pid: str, channel: str, amount: float, at: str, code: str, card_ref: str, status: str = "captured", **more) -> dict:
    captured = status == "captured"
    return {"payment_id": pid, "channel": channel, "order_number": "", "customer_id": "", "site_id": "", "terminal_id": "",
            "card_ref": card_ref, "entry": "online", "amount": amount, "currency": "USD", "status": status,
            "authorised_at": at, "captured_at": at if captured else None, "captured_on": at[:10] if captured else None,
            "authorisation_code": code if captured else "", "decline_reason": "", **more}


def build_payments(today: date, orders: dict, cash: dict) -> dict:
    payments, refunds, disputes = {}, {}, {}

    # --- one captured payment behind every charge of an online order
    for number, o in orders.items():
        at = o["placed_at"][:17]
        n = 1
        if number in DECLINED_FIRST:
            pid = payment_id_of(number, n)
            payments[pid] = _payment(pid, "online", o["total"], at + "05", "", o["payment"]["card_ref"], "declined",
                                     order_number=number, customer_id=o["customer_id"], decline_reason=DECLINED_FIRST[number])
            n += 1
        for charge in o["payment"]["charges"]:
            pid = payment_id_of(number, n)
            payments[pid] = _payment(pid, "online", charge["amount"], at + "40", f"8{number[3:]}{n}", o["payment"]["card_ref"],
                                     order_number=number, customer_id=o["customer_id"])
            n += 1
    o = orders[CHARGED_TWICE]
    second = payment_id_of(CHARGED_TWICE, 2)
    payments[second] = _payment(second, "online", o["total"], o["placed_at"][:14] + "12:05", f"8{CHARGED_TWICE[3:]}2",
                                o["payment"]["card_ref"], order_number=CHARGED_TWICE, customer_id=o["customer_id"])

    # --- one captured payment behind every card tender of a till, and the terminal's payments that no tender carries
    day = today - timedelta(days=1)
    by_code = {}
    for t in cash["co_transactions"].values():
        for x in t["tenders"]:
            if x["tender"] != "card":
                continue
            terminal = terminal_id_of(t["site_id"], t["till"])
            if t["kind"] == "sale":
                pid = f"PAY-{short(t['site_id'])}-{t['till']}-{x['authorisation_code'][-2:]}"
                payments[pid] = _payment(pid, "store", x["amount"], f"{t['business_date']}T{t['time']}:20", x["authorisation_code"],
                                         f"TKN-{x['authorisation_code']}", site_id=t["site_id"], terminal_id=terminal,
                                         entry="contactless" if x["amount"] <= 30 else "chip_and_pin")
                by_code[x["authorisation_code"]] = pid
    extras = {}
    for (site_id, till), rows in TERMINAL_EXTRAS.items():
        terminal = terminal_id_of(site_id, till)
        taken = [p for p in payments.values() if p["terminal_id"] == terminal]
        for n, (time, amount) in enumerate(rows, start=1):
            code = authorisation_code(site_id, till, 90 + n)
            # a card charged twice is the same card as the payment two minutes before it
            twin = next((p for p in taken if p["amount"] == amount and 0 < minutes(time) - minutes(p["authorised_at"][11:16]) <= 5), None)
            pid = f"PAY-{short(site_id)}-{till}-{90 + n}"
            payments[pid] = _payment(pid, "store", amount, f"{day.isoformat()}T{time}:10", code,
                                     twin["card_ref"] if twin else f"TKN-{code}", site_id=site_id, terminal_id=terminal,
                                     entry="contactless" if amount <= 30 else "chip_and_pin")
            extras[(site_id, till)] = pid

    # --- refunds: one with nothing behind it, and the card refunds the tills made
    rid, number, amount, ago = REFUND_NOT_APPROVED
    refunds[rid] = {"refund_id": rid, "payment_id": payment_id_of(number, 1), "channel": "online", "order_number": number,
                    "amount": amount, "currency": "USD", "reason": "approved_return", "source": "payments_desk",
                    "return_request_id": "", "till_transaction_id": "", "terminal_id": "", "authorisation_code": "",
                    "status": "issued", "issued_on": d_ago(today, ago), "issued_by": "payments desk",
                    "note": "Moisturising cream, 200 ml"}
    n = 9001
    for t in cash["co_transactions"].values():
        if t["kind"] != "refund" or t["tenders"][0]["tender"] != "card":
            continue
        n += 1
        original = cash["co_transactions"][t["original_transaction_id"]]
        code = next(x["authorisation_code"] for x in original["tenders"] if x["tender"] == "card")
        refunds[f"RF-{n}"] = {"refund_id": f"RF-{n}", "payment_id": by_code[code], "channel": "store", "order_number": "",
                              "amount": t["total"], "currency": "USD", "reason": "refund_at_the_till", "source": "till",
                              "return_request_id": "", "till_transaction_id": t["transaction_id"],
                              "terminal_id": terminal_id_of(t["site_id"], t["till"]),
                              "authorisation_code": t["tenders"][0]["authorisation_code"], "status": "issued",
                              "issued_on": t["business_date"], "issued_by": t["cashier_id"], "note": t["reason"]}

    # --- disputes
    for did, number, reason, part, opened_ago, status, words in _DISPUTES:
        o = orders[number]
        opened = today - timedelta(days=opened_ago)
        closed = status in ("won", "lost")
        disputes[did] = {
            "dispute_id": did, "payment_id": payment_id_of(number, 1), "order_number": number, "customer_id": o["customer_id"],
            "reason": reason, "amount": part if part is not None else o["total"], "currency": "USD", "status": status,
            "opened_on": opened.isoformat(), "evidence_due_on": (opened + timedelta(days=EVIDENCE_DAYS)).isoformat(),
            "cardholder_statement": words, "responses": [],
            "response_sent": {"response": "challenge", "sent_by": "payments desk", "sent_on": (opened + timedelta(days=3)).isoformat(),
                              "evidence": [{"record": "order", "record_id": number, "what_it_shows": "The order and its delivery."}],
                              "explanation": "The order was delivered as the scans show.", "note": ""} if closed else None,
            "closed_on": (opened + timedelta(days=14)).isoformat() if closed else None,
            "chargeback": {"amount": o["total"], "fee": CHARGEBACK_FEE, "recorded_on": (opened + timedelta(days=14)).isoformat()}
            if status == "lost" else None,
        }

    # --- settlements: every captured online payment two working days on, then what is planted
    lines: dict = {}

    def add(on: date, kind: str, pid: str, order_number: str, reference: str, gross: float, fee: float) -> None:
        lines.setdefault(on, []).append({"line_no": 0, "type": kind, "payment_id": pid, "order_number": order_number,
                                         "reference": reference, "gross": gross, "fee": fee, "net": money(gross - fee)})

    for pid, p in payments.items():
        if p["channel"] != "online" or p["status"] != "captured":
            continue
        number = p["order_number"]
        due = settles_on(date.fromisoformat(p["captured_on"]))
        if due > today or number in (NOT_SETTLED, LATE_INSIDE_LIMIT):
            continue
        gross = money(p["amount"] - SHORT_BY) if number == SETTLED_SHORT else p["amount"]
        fee = FEE_CHARGED if number == FEE_TOO_HIGH else fee_for("online", gross)
        add(due, "payment", pid, number, "", gross, fee)
        if number == SETTLED_TWICE:
            add(working_days_after(due, 1), "payment", pid, number, "", gross, fee)
    pid, number, gross, ago = UNKNOWN_LINE
    add(working_days_after(today - timedelta(days=ago), 0 if (today - timedelta(days=ago)).weekday() < 5 else 1),
        "payment", pid, number, "", gross, fee_for("online", gross))
    for r in refunds.values():
        if r["channel"] == "online":
            due = settles_on(date.fromisoformat(r["issued_on"]))
            if due <= today:
                add(due, "refund", r["payment_id"], r["order_number"], r["refund_id"], -r["amount"], 0.0)
    for x in disputes.values():
        if x["chargeback"]:
            on = working_days_after(date.fromisoformat(x["chargeback"]["recorded_on"]), 1)
            add(on, "chargeback", x["payment_id"], x["order_number"], x["dispute_id"], -x["chargeback"]["amount"], 0.0)
            add(on, "dispute_fee", x["payment_id"], x["order_number"], x["dispute_id"], 0.0, x["chargeback"]["fee"])
    settlements = {}
    for on in sorted(lines):
        rows = sorted(lines[on], key=lambda x: (x["type"] != "payment", x["payment_id"], x["reference"]))
        for n, row in enumerate(rows, start=1):
            row["line_no"] = n
        sid = f"STL-{on.strftime('%y%m%d')}"
        settlements[sid] = {"settlement_id": sid, "settled_on": on.isoformat(), "currency": "USD",
                            "bank_credit_ref": f"BC-{on.strftime('%y%m%d')}", "line_count": len(rows),
                            "gross_total": money(sum(x["gross"] for x in rows)), "fee_total": money(sum(x["fee"] for x in rows)),
                            "net_total": money(sum(x["net"] for x in rows)), "lines": rows}

    answers = {
        "disputes": {did: {"response": a, "rule": rule, "why": why} for did, (a, rule, why) in DISPUTE_ANSWERS.items()},
        "settlement_breaks": {
            "payment_not_settled": [payment_id_of(NOT_SETTLED, 1)],
            "payment_settled_twice": [payment_id_of(SETTLED_TWICE, 1)],
            "settled_amount_differs": [payment_id_of(SETTLED_SHORT, 1)],
            "settlement_line_for_an_unknown_payment": [UNKNOWN_LINE[0]],
            "fee_differs_from_the_rate": [payment_id_of(FEE_TOO_HIGH, 1)],
            "order_charged_more_than_it_shows": [CHARGED_TWICE],
            "refund_with_no_approval_behind_it": [REFUND_NOT_APPROVED[0]],
            "refund_approved_and_not_issued": ["RM-58118"],
        },
        "late_inside_the_limit": [payment_id_of(LATE_INSIDE_LIMIT, 1)],
        "terminal_payments_to_return": [extras[("R-058", "T2")]],
        "terminal_payments_not_to_return": [extras[("R-031", "T2")]],
    }
    return {"pay_payments": payments, "pay_refunds": refunds, "pay_disputes": disputes, "pay_settlements": settlements,
            "pay_notes": {"notes": []}, "pay_answers": answers}


# ---------------------------------------------------------------- the check, used by the system and by the tests

def refunded(data: dict, payment_id: str) -> float:
    return money(sum(r["amount"] for r in data["pay_refunds"].values() if r["payment_id"] == payment_id and r["status"] == "issued"))


def charged_back(data: dict, payment_id: str) -> float:
    """What accepted and lost disputes have already sent back to the cardholder from one payment."""
    return money(sum(x["chargeback"]["amount"] for x in data["pay_disputes"].values()
                     if x["payment_id"] == payment_id and x["chargeback"]))


def left_to_refund(data: dict, payment: dict) -> float:
    if payment["status"] != "captured":
        return 0.0
    return money(payment["amount"] - refunded(data, payment["payment_id"]) - charged_back(data, payment["payment_id"]))


def open_disputes(data: dict, payment_id: str) -> list[dict]:
    return [x for x in data["pay_disputes"].values() if x["payment_id"] == payment_id and x["status"] in ("awaiting_response", "response_sent")]


def paid_back_by_a_dispute(data: dict, order_number: str) -> list[dict]:
    """Disputes that have already given the customer the money back: accepted or lost."""
    return [x for x in data["pay_disputes"].values() if x["order_number"] == order_number and x["status"] in ("accepted", "lost")]


def returned_as_taken_twice(data: dict, order_number: str) -> float:
    """What has gone back to the customer because an order was charged more than once: by a refund or through a dispute."""
    by_refund = sum(r["amount"] for r in data["pay_refunds"].values()
                    if r["order_number"] == order_number and r["reason"] == "payment_taken_twice" and r["status"] == "issued")
    by_dispute = sum(x["amount"] for x in paid_back_by_a_dispute(data, order_number) if x["reason"] == "charged_twice")
    return money(by_refund + by_dispute)


def refunds_owed(data: dict, today: date) -> list[dict]:
    """Refunds that are approved and not issued: on an order, or on an approved return request."""
    out = []
    for o in data["orders"].values():
        number = o["order_number"]
        back = paid_back_by_a_dispute(data, number)
        for row in o["refunds"]:
            if row.get("paid_on"):
                continue
            through = next((x["dispute_id"] for x in back if x["reason"] == "refund_not_received" and x["amount"] >= row["amount"]), "")
            last_day = working_days_after(date.fromisoformat(row["approved_on"]), REFUND_WORKING_DAYS)
            out.append({"order_number": number, "rests_on": "a refund approved on the order", "return_request_id": "",
                        "amount": row["amount"], "what_for": row["for"], "approved_on": row["approved_on"],
                        "last_day_to_issue": last_day.isoformat(), "overdue": today > last_day and not through,
                        "open_dispute_ids": sorted(x["dispute_id"] for p in data["pay_payments"].values()
                                                   if p["order_number"] == number for x in open_disputes(data, p["payment_id"])),
                        "paid_back_through_dispute": through})
    named = {r["return_request_id"] for r in data["pay_refunds"].values() if r["return_request_id"]}
    for r in data["return_requests"].values():
        if r["status"] == "approved" and r["request_id"] not in named:
            out.append({"order_number": r["order_number"], "rests_on": "an approved return request",
                        "return_request_id": r["request_id"], "amount": money(r["unit_price"] * r["quantity"]),
                        "what_for": f"{r['quantity']} x {r['item']}", "approved_on": today.isoformat(),
                        "last_day_to_issue": working_days_after(today, REFUND_WORKING_DAYS).isoformat(), "overdue": False,
                        "open_dispute_ids": sorted(x["dispute_id"] for p in data["pay_payments"].values()
                                                   if p["order_number"] == r["order_number"] for x in open_disputes(data, p["payment_id"])),
                        "paid_back_through_dispute": ""})
    return sorted(out, key=lambda x: (x["approved_on"], x["order_number"]))


def settlement_check(data: dict, today: date) -> dict:
    """Set the payments against the settlements, the fees against the rates, and the payments against the orders.

    It reads the live records every time, so a refund issued or a dispute answered shows at once. Each break names
    its records and its figures. It says what the records show and never why.
    """
    payments, settlements = data["pay_payments"], data["pay_settlements"]
    by_payment: dict = {}
    other_lines = []
    for s in settlements.values():
        for line in s["lines"]:
            if line["type"] == "payment":
                by_payment.setdefault(line["payment_id"], []).append({**line, "settlement_id": s["settlement_id"], "settled_on": s["settled_on"]})
            else:
                other_lines.append({**line, "settlement_id": s["settlement_id"], "settled_on": s["settled_on"]})
    breaks, late, awaiting = [], [], []
    due_total = 0.0

    def add(kind: str, rule: str, amount: float, sentence: str, **ids) -> None:
        breaks.append({"kind": kind, "rule": rule, "amount": money(amount), **ids, "sentence": sentence})

    # 1. every captured payment is settled once, in full, in time
    for pid, p in sorted(payments.items()):
        if p["status"] != "captured":
            continue
        captured = date.fromisoformat(p["captured_on"])
        due = settles_on(captured)
        rows = by_payment.get(pid, [])
        if due <= today:
            due_total = money(due_total + p["amount"])
        if not rows:
            item = {"payment_id": pid, "order_number": p["order_number"], "channel": p["channel"], "amount": p["amount"],
                    "captured_on": p["captured_on"], "due_in_settlement_of": due.isoformat(), "days_since_capture": (today - captured).days}
            if due > today:
                awaiting.append(item)
            elif (today - captured).days <= SETTLE_LIMIT_DAYS:
                late.append(item)
            else:
                add("payment_not_settled", "PY-2", -p["amount"],
                    f"Payment {pid} of {p['amount']:.2f} was captured on {p['captured_on']} and was due in the settlement of "
                    f"{due.isoformat()}. It is in no settlement, {(today - captured).days} days after capture.",
                    payment_id=pid, order_number=p["order_number"])
            continue
        if len(rows) > 1:
            extra = rows[1:]
            add("payment_settled_twice", "PY-2", sum(x["gross"] for x in extra),
                f"Payment {pid} of {p['amount']:.2f} is in {len(rows)} settlements: "
                f"{', '.join(x['settlement_id'] for x in rows)}. It was captured once.",
                payment_id=pid, order_number=p["order_number"], settlement_ids=[x["settlement_id"] for x in rows])
        if rows[0]["gross"] != p["amount"]:
            add("settled_amount_differs", "PY-2", rows[0]["gross"] - p["amount"],
                f"Payment {pid} was captured for {p['amount']:.2f} and settlement {rows[0]['settlement_id']} pays "
                f"{rows[0]['gross']:.2f} for it.", payment_id=pid, order_number=p["order_number"],
                settlement_ids=[rows[0]["settlement_id"]])
    for pid, rows in sorted(by_payment.items()):
        if pid not in payments:
            add("settlement_line_for_an_unknown_payment", "PY-1", sum(x["gross"] for x in rows),
                f"Settlement {rows[0]['settlement_id']} pays {rows[0]['gross']:.2f} for payment {pid}. The payments system "
                "holds no payment with that id.", payment_id=pid, order_number=rows[0]["order_number"],
                settlement_ids=[x["settlement_id"] for x in rows])
    settled_total = money(sum(x["gross"] for rows in by_payment.values() for x in rows))
    gross_items = [b for b in breaks]
    explained = money(sum(b["amount"] for b in gross_items) - sum(x["amount"] for x in late))

    # 2. the fee on every payment line is the rate
    for pid, rows in sorted(by_payment.items()):
        channel = payments[pid]["channel"] if pid in payments else "online"
        for x in rows:
            should = fee_for(channel, x["gross"])
            if x["fee"] != should:
                add("fee_differs_from_the_rate", "PY-3", x["fee"] - should,
                    f"Settlement {x['settlement_id']} charges a fee of {x['fee']:.2f} on payment {pid} of {x['gross']:.2f}. "
                    f"The rate gives {should:.2f}.", payment_id=pid, order_number=x["order_number"],
                    settlement_ids=[x["settlement_id"]])

    # 3. the payments held for an order are the charges the order shows
    not_loaded = []
    for number, o in sorted(data["orders"].items()):
        held = [p for p in payments.values() if p["order_number"] == number and p["status"] == "captured"]
        charged = money(sum(c["amount"] for c in o["payment"]["charges"]))
        captured = money(sum(p["amount"] for p in held))
        returned = returned_as_taken_twice(data, number)
        if not held:
            not_loaded.append({"order_number": number, "placed_on": o["placed_on"], "total": o["total"]})
        elif money(captured - returned) > charged:
            add("order_charged_more_than_it_shows", "PY-5", captured - returned - charged,
                f"The payments system holds {len(held)} captured payments for order {number}, {captured:.2f} in all. The "
                f"order shows charges of {charged:.2f}.", order_number=number,
                payment_ids=sorted(p["payment_id"] for p in held))

    # 4. every refund rests on an approval, and every approved refund is issued in time
    for rid, r in sorted(data["pay_refunds"].items()):
        if r["channel"] != "online" or r["reason"] == "payment_taken_twice":
            continue
        o = data["orders"].get(r["order_number"], {"refunds": []})
        request = data["return_requests"].get(r["return_request_id"])
        on_order = any(row.get("refund_id") == rid or (row.get("paid_on") and row["amount"] == r["amount"]) for row in o["refunds"])
        if not on_order and not (request and request["status"] == "approved" and request["order_number"] == r["order_number"]):
            add("refund_with_no_approval_behind_it", "PY-4", r["amount"],
                f"Refund {rid} of {r['amount']:.2f} on order {r['order_number']} was issued on {r['issued_on']}. It names "
                "no approved return request, and the order holds no approved refund.", refund_id=rid,
                order_number=r["order_number"], payment_id=r["payment_id"])
    owed = refunds_owed(data, today)
    for x in owed:
        if x["overdue"]:
            add("refund_approved_and_not_issued", "PY-4", x["amount"],
                f"A refund of {x['amount']:.2f} on order {x['order_number']} was approved on {x['approved_on']}. The last day "
                f"to issue it was {x['last_day_to_issue']}. No refund has been issued.", order_number=x["order_number"])

    unexplained = money(settled_total - due_total - explained)
    return {
        "retailer_date": today.isoformat(), "currency": "USD",
        "captured_and_due": due_total, "settled": settled_total, "difference": money(settled_total - due_total),
        "explained_by_the_breaks": explained, "not_explained": unexplained, "explained": unexplained == 0,
        "working": f"Payments captured and due in a settlement by {today.isoformat()}: {due_total:.2f}. Payment lines in the "
                   f"settlements: {settled_total:.2f}. Difference: {money(settled_total - due_total):.2f}. The breaks and the "
                   f"late payments account for {explained:.2f}. Not accounted for: {unexplained:.2f}.",
        "break_count": len(breaks), "breaks": breaks,
        "late_inside_the_limit": late, "awaiting_settlement": {"count": len(awaiting), "amount": money(sum(x["amount"] for x in awaiting))},
        "other_lines": {"refunds": money(sum(x["gross"] for x in other_lines if x["type"] == "refund")),
                        "chargebacks": money(sum(x["gross"] for x in other_lines if x["type"] == "chargeback")),
                        "dispute_fees": money(sum(x["fee"] for x in other_lines if x["type"] == "dispute_fee"))},
        "fees_charged": money(sum(x["fee"] for rows in by_payment.values() for x in rows)),
        "refunds_owed": owed, "orders_with_no_payment_loaded": not_loaded,
        "what_the_check_does_not_decide": "The check sets the records side by side. It does not say why a break happened, "
                                          "and it does not put one right: a person takes each break up with the card company "
                                          "or issues the refund.",
    }
