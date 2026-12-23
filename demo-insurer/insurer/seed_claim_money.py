"""Seed data, claim money: for each claim, its reserve lines and every reserve change, payment and recovery as a transaction.

A claim's money is held apart from the claim file. Each claim with an estimate starts with one indemnity reserve of that
estimate, set on the day the claim was reported. Six claims carry more, each for a case of SCENARIOS.md: CLM-4009, CLM-4010,
CLM-4011, CLM-4014, SCL-7801 and SCL-7804.
"""

from __future__ import annotations

from .company import C

from datetime import date

from .seed_policy import d_ago

COST_TYPES = {"indemnity": "what is paid for the loss itself", "expense": "what is paid to handle the claim, such as a loss adjuster's fee"}


def money_id(claim_id: str) -> str:
    """The id of a claim's money record: CLM-4009 has CMN-4009. No two record sets share an id."""
    return "CMN-" + claim_id.split("-", 1)[1]


def empty_ledger(claim_id: str) -> dict:
    return {"money_id": money_id(claim_id), "claim_id": claim_id, "currency": C.currency, "reserves": {"indemnity": 0.0, "expense": 0.0}, "transactions": [],
            "payments": {}, "recoveries": {}, "reserve_proposal_drafts": []}


def post(ledger: dict, kind: str, cost_type: str | None, amount: float, on: str, by: dict, note: str = "", **more) -> dict:
    """Add one transaction to a claim's money. The id counts up within the claim."""
    number = ledger["claim_id"].split("-")[1]
    tx = {"transaction_id": f"CT-{number}-{len(ledger['transactions']) + 1}", "type": kind, "cost_type": cost_type,
          "amount": round(float(amount), 2), "on": on, "by": by, "note": note, **more}
    ledger["transactions"].append(tx)
    return tx


def set_reserve(ledger: dict, cost_type: str, outstanding: float, on: str, by: dict, note: str) -> dict:
    change = round(outstanding - ledger["reserves"][cost_type], 2)
    kind = "reserve_set" if not any(t["type"].startswith("reserve") and t["cost_type"] == cost_type for t in ledger["transactions"]) else "reserve_change"
    ledger["reserves"][cost_type] = round(float(outstanding), 2)
    return post(ledger, kind, cost_type, change, on, by, note, outstanding_after=round(float(outstanding), 2))


def add_payment(ledger: dict, cost_type: str, amount: float, payment_type: str, payee_type: str, payee: str, method: str,
                on: str, by: dict, note: str = "") -> dict:
    number = ledger["claim_id"].split("-")[1]
    payment_id = f"CP-{number}-{len(ledger['payments']) + 1}"
    released = 0.0
    before = ledger["reserves"][cost_type]
    after = round(before - amount, 2) if payment_type == "partial" else 0.0
    if payment_type == "final":
        released = round(before - amount, 2)
    ledger["reserves"][cost_type] = max(after, 0.0)
    payment = {"payment_id": payment_id, "cost_type": cost_type, "amount": round(float(amount), 2), "payment_type": payment_type,
               "payee_type": payee_type, "payee": payee, "method": method, "status": "issued", "issued_on": on, "cleared_on": None,
               "ended_on": None, "end_reason": "", "reserve_before": before, "reserve_released_by_a_final_payment": released,
               "approved_by": by, "note": note, "currency": C.currency}
    ledger["payments"][payment_id] = payment
    post(ledger, "payment", cost_type, amount, on, by, note, payment_id=payment_id, outstanding_after=ledger["reserves"][cost_type])
    return payment


def build_claim_money(today: date, claims: dict) -> dict:
    handler, senior = {"role": "handler"}, {"role": "senior adjuster"}
    money = {}
    for claim in claims.values():
        if claim["estimate"] is None:
            continue
        ledger = empty_ledger(claim["claim_id"])
        set_reserve(ledger, "indemnity", claim["estimate"], claim["reported_date"], handler,
                    "First reserve, set at the estimate when the claim was reported.")
        money[ledger["money_id"]] = ledger

    # CLM-4009, escape of water, cover accepted: an interim payment to the drying contractor that has cleared, an expense
    # reserve for the loss adjuster, and the adjuster's fee paid and not yet cleared.
    m = money["CMN-4009"]
    p = add_payment(m, "indemnity", 3000.0, "partial", "vendor", "Tallowby Drying Services", "bank_transfer", d_ago(today, 12), senior,
                    "Interim payment for drying the kitchen and the hall.")
    p.update(status="cleared", cleared_on=d_ago(today, 9))
    set_reserve(m, "expense", 600.0, d_ago(today, 12), senior, "Loss adjuster's fee expected.")
    add_payment(m, "expense", 350.0, "partial", "vendor", "Marlow Reach Loss Adjusters", "bank_transfer", d_ago(today, 3), handler,
                "Loss adjuster's first fee note.")

    # CLM-4010, declined: the reserve was taken down to nothing on the day of the decision. Nothing was paid.
    m = money["CMN-4010"]
    set_reserve(m, "indemnity", 0.0, claims["CLM-4010"]["decision"]["decided_on"], senior, "Cover declined: the reserve is released.")

    # CLM-4014, motor, cover accepted: a cheque to the repairer was issued and then voided, because it named the wrong
    # payee. A voided payment pays nothing: its amount is back in the reserve.
    m = money["CMN-4014"]
    p = add_payment(m, "indemnity", 1200.0, "partial", "vendor", "Quarry Bank Motors", "cheque", d_ago(today, 6), handler,
                    "Interim payment on the repair.")
    p.update(status="voided", ended_on=d_ago(today, 4), end_reason="The cheque named the wrong payee.")
    m["reserves"]["indemnity"] = round(m["reserves"]["indemnity"] + 1200.0, 2)
    post(m, "payment_voided", "indemnity", -1200.0, d_ago(today, 4), handler, "The cheque named the wrong payee.",
         payment_id=p["payment_id"], outstanding_after=m["reserves"]["indemnity"])

    # CLM-4011, fire, cover accepted: the reserve was raised after the builder's second estimate.
    m = money["CMN-4011"]
    set_reserve(m, "indemnity", 12400.0, d_ago(today, 5), senior, "Raised after the builder's second estimate.")

    # SCL-7801, motor: the interim payment to the repairer the claim record shows. The rest of the repair stays in the reserve.
    for pay in claims["SCL-7801"]["payments"]:
        add_payment(money["CMN-7801"], "indemnity", pay["amount"], "partial", "vendor", pay["paid_to"], "bank_transfer", pay["date"],
                    senior, pay["paid_for"])

    # SCL-7804, fire: a loss adjuster was appointed three days ago, so the fee is reserved like the one on CLM-4009.
    set_reserve(money["CMN-7804"], "expense", 600.0, d_ago(today, 3), handler, "Loss adjuster's fee expected.")
    return money
