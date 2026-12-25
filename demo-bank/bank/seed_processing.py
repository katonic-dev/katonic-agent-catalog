"""Seed data, card processing: authorisations, how each one cleared, and the chargebacks raised with the card scheme.

Nothing here changes a card, a card payment, a dispute or a booked entry, and one card payment is added for a chargeback
that closed for the cardholder and was never credited. An authorisation is the approval a
merchant asked for before a payment; a chargeback is the case the bank raises with the card scheme for a payment a
customer disputes. Five records need something done, each for a case of SCENARIOS.md. Every record is simulated,
and the scheme rules are the simulated scheme's own.
"""

from __future__ import annotations

from datetime import date, timedelta

RAISE_WITHIN_DAYS = 120
MERCHANT_ANSWERS_WITHIN_DAYS = 21
BANK_ANSWERS_WITHIN_DAYS = 14

RULES = [
    {"rule_id": "CB-1", "title": "Time to raise a chargeback",
     "text": f"A chargeback is raised within {RAISE_WITHIN_DAYS} days of the date of the payment. After that the scheme refuses it."},
    {"rule_id": "CB-2", "title": "Time for the merchant to answer",
     "text": f"The merchant's bank answers a chargeback with a representment within {MERCHANT_ANSWERS_WITHIN_DAYS} days of the day it was "
             "raised. If no representment arrives in that time, the chargeback stands and the case closes for the cardholder."},
    {"rule_id": "CB-3", "title": "Time for the card issuer to answer a representment",
     "text": f"The card issuer answers a representment within {BANK_ANSWERS_WITHIN_DAYS} days of the day it was received: it accepts "
             "the representment, or it takes the case to pre-arbitration. If the issuer does not answer in that time, the "
             "representment stands and the case closes for the merchant."},
    {"rule_id": "CB-4", "title": "Categories",
     "text": "Every chargeback has one category: fraud (the cardholder did not make or allow the payment), authorisation (the "
             "payment was cleared without a valid authorisation), processing_error (a wrong amount, a duplicate, a payment cleared "
             "late) or consumer_dispute (goods or services not received or not as described, a refund not given)."},
    {"rule_id": "CB-5", "title": "Evidence",
     "text": "A representment succeeds only when its evidence answers the reason of the chargeback. Evidence that a payment was "
             "authorised does not answer a claim that a refund was not given, and a statement that a refund was sent does not "
             "answer it either unless the refund reached the card."},
]

# authorisation, card, amount, merchant, channel, days ago, time, status, the card payments that cleared it, hold, note
AUTHORISATIONS = [
    ("AUT-8001", "CRD-2002", 80.00, "Quickfuel Station 44", "chip", 2, "07:52", "pending", [], "HLD-7001", ""),
    ("AUT-8002", "CRD-2002", 120.00, "Velvet Rail Tickets", "online", 16, "21:14", "expired", [], "HLD-7002",
     "The merchant never cleared it. It expired 7 days after it was approved."),
    ("AUT-8003", "CRD-2006", 54.20, "Kestrel Sports", "online", 6, "13:30", "reversed", [], "HLD-7005", "The merchant reversed it 3 days later."),
    ("AUT-8004", "CRD-2010", 310.00, "Ironwood Electronics", "chip", 3, "16:05", "pending", [], "HLD-7006", ""),
    ("AUT-8005", "CRD-2003", 42.00, "Harbourlight Cinema", "chip", 12, "18:05", "cleared", ["CTX-2003-D01", "CTX-2003-D02"], None, ""),
    ("AUT-8006", "CRD-2010", 34.05, "Lantern Books", "chip", 30, "13:23", "cleared", ["CTX-2010-040"], None, ""),
    ("AUT-8007", "CRD-2007", 26.70, "Pennyfarthing Bakery", "chip", 22, "12:22", "cleared", ["CTX-2007-027"], None, ""),
    ("AUT-8008", "CRD-2002", 34.05, "Marlow Reach Grocers", "chip", 32, "13:23", "cleared", ["CTX-2002-008"], None, ""),
    ("AUT-8009", "CRD-2004", 34.05, "Tallowby Pharmacy", "chip", 31, "13:23", "cleared", ["CTX-2004-016"], None, ""),
    ("AUT-8010", "CRD-2004", 18.40, "Copperpot Cafe", "contactless", 1, "08:41", "declined", [], None, "Declined: the card is blocked."),
]

# chargeback, dispute of the cards system or None, card payment, category, reason, raised days ago, represented days ago or None, stage,
# what the customer said, the merchant's evidence as (kind, text)
CHARGEBACKS = [
    ("CBK-5001", "DSP-6001", "CTX-2003-D02", "processing_error", "duplicate_processing", 8, None, "raised",
     "Charged twice one minute apart for one booking.", []),
    ("CBK-5002", None, "CTX-2010-040", "consumer_dispute", "refund_not_given", 20, 6, "represented",
     "The customer took the books back to the shop on {d25} and was told the USD 34.05 would go back to the card. It has not.",
     [("merchant_statement", "Lantern Books says: a refund of USD 34.05 was sent to the card on {d7}. Our till shows the return."),
      ("till_record", "Return of 2 items, USD 34.05, entered at the till on {d25}. Refund method: card. Refund status: queued.")]),
    ("CBK-5003", None, "CTX-2007-027", "processing_error", "wrong_amount", 18, 5, "represented",
     "The customer says the bakery order came to USD 16.70 and the card was charged USD 26.70.",
     [("signed_receipt", "Pennyfarthing Bakery receipt: 1 celebration cake USD 22.00, 2 loaves USD 4.70, total USD 26.70. Chip and PIN "
                         "verified."),
      ("authorisation_record", "The amount the cardholder approved at the terminal was USD 26.70.")]),
    ("CBK-5004", None, "CTX-2002-008", "consumer_dispute", "goods_not_as_described", 29, 17, "represented",
     "The customer says the hamper bought at the grocer's was past its date and the shop refused to take it back.",
     [("merchant_statement", "Marlow Reach Grocers says: the goods were in date when sold and no return was asked for.")]),
    ("CBK-5005", None, "CTX-2004-016", "consumer_dispute", "refund_not_given", 28, None, "raised",
     "The customer returned an unopened item the same week and was promised the USD 34.05 back.", []),
]


def _d(today: date, days_ago: int) -> str:
    return (today - timedelta(days=days_ago)).isoformat()


def build_processing(today: date, cards: dict, card_txns: dict) -> dict:
    auths = {}
    for aid, card, amount, merchant, channel, ago, time, status, cleared, hold, note in AUTHORISATIONS:
        auths[aid] = {"authorisation_id": aid, "card_id": card, "account_id": cards[card]["account_id"], "amount": amount,
                      "currency": "USD", "merchant": merchant, "channel": channel, "date": _d(today, ago), "time": time,
                      "status": status, "expires_on": _d(today, ago - 7) if status in ("pending", "expired") else None,
                      "cleared_by": list(cleared), "hold_id": hold, "note": note}
    cases = {}
    days = {f"d{n}": _d(today, n) for n in range(60)}
    for cid, dispute, txn, category, reason, raised, answered, stage, said, evidence in CHARGEBACKS:
        t = card_txns[txn]
        events = [{"date": _d(today, raised), "event": "raised", "by": "Disputes team",
                   "note": "Chargeback raised with the scheme for the card payment."}]
        if answered is not None:
            events.append({"date": _d(today, answered), "event": "represented", "by": "The merchant's bank",
                           "note": "Representment received with the merchant's evidence."})
        cases[cid] = {"chargeback_id": cid, "dispute_id": dispute, "card_id": t["card_id"], "customer_id": cards[t["card_id"]]["customer_id"],
                      "card_transaction_id": txn, "merchant": t["merchant"], "amount": t["amount"], "currency": t["currency"],
                      "transaction_date": t["date"], "category": category, "reason": reason, "stage": stage,
                      "raised_on": _d(today, raised), "represented_on": None if answered is None else _d(today, answered),
                      "customer_said": said.format(**days),
                      "evidence": [{"evidence_id": f"{cid}-E{n}", "kind": kind, "text": text.format(**days)}
                                   for n, (kind, text) in enumerate(evidence, start=1)],
                      "events": events, "assessments": [], "decision": None, "cardholder_credit": None}
    return {"cp_authorisations": auths, "cp_chargebacks": cases, "cp_rules": {r["rule_id"]: dict(r) for r in RULES}}


def add_cases(today: date, data: dict) -> None:
    """CBK-5006: a chargeback the bank won and never credited, with an amount above what a disputes officer may approve."""
    tid, cid, paid, raised, closed = "CTX-2007-K01", "CBK-5006", 58, 48, 26
    card = data["cards"]["CRD-2007"]
    data["card_transactions"][tid] = {
        **data["card_transactions"]["CTX-2007-027"], "card_transaction_id": tid, "date": _d(today, paid), "time": "17:42", "amount": 84.20,
        "merchant": "Kestrel Sports"}
    last_day = _d(today, raised - MERCHANT_ANSWERS_WITHIN_DAYS)
    note = f"No representment by {last_day} (rule CB-2)."
    data["cp_chargebacks"][cid] = {
        "chargeback_id": cid, "dispute_id": None, "card_id": card["card_id"], "customer_id": card["customer_id"], "card_transaction_id": tid,
        "merchant": "Kestrel Sports", "amount": 84.20, "currency": "USD", "transaction_date": _d(today, paid), "category": "consumer_dispute",
        "reason": "goods_not_received", "stage": "closed_for_cardholder", "raised_on": _d(today, raised), "represented_on": None,
        "customer_said": "The customer paid in the shop for running shoes to be sent to his home. They never came and the shop stopped "
                         "answering his calls.",
        "evidence": [],
        "events": [{"date": _d(today, raised), "event": "raised", "by": "Disputes team",
                    "note": "Chargeback raised with the scheme for the card payment."},
                   {"date": _d(today, closed), "event": "closed_for_cardholder", "by": "Quentin Larkrise", "note": note}],
        "assessments": [],
        "decision": {"decision": "closed_unanswered", "decided_by": "Quentin Larkrise", "decided_on": _d(today, closed),
                     "decided_at": f"{_d(today, closed)}T10:20:00+00:00", "reason": note},
        "cardholder_credit": None}
