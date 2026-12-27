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


ENDED = ("voided", "stopped")   # a payment that ended this way pays nothing: its amount is back in the reserve


def alike(entry: dict, payment: dict) -> bool:
    """Whether a payment of the money record can be the payment of an entry of the claim record: it has the entry's date,
    amount and payee, and it is not an expense payment. A claim record holds what was paid for the loss itself."""
    return (payment.get("cost_type") != "expense" and payment["amount"] == entry.get("amount")
            and payment["payee"] == entry.get("paid_to")
            and payment["issued_on"] == (entry.get("paid_on") or entry.get("date")))


def payment_that_settled(data: dict, claim_id: str, among: set | None = None) -> dict | None:
    """The payment that already settles a claim: a final indemnity payment that is issued or cleared, whichever operation
    issued it and whichever calculation it paid. A claim's settlement is paid once. A voided or stopped payment pays
    nothing, so the settlement can be paid again after one, and a payment of nothing settles nothing. With among, the
    first such payment whose id is one of those given: a state file written before the controls may hold two."""
    ledger = (data.get("claim_money") or {}).get(money_id(claim_id)) or {}
    return next((p for payment_id, p in (ledger.get("payments") or {}).items()
                 if p.get("cost_type") == "indemnity" and p.get("payment_type") == "final" and p["status"] not in ENDED
                 and p["amount"] > 0 and (among is None or payment_id in among)), None)


def reserve_held(data: dict, claim_id: str, cost_type: str = "indemnity") -> float:
    """The outstanding reserve of one cost type that a claim's money holds, and nothing where the claim has no money record."""
    ledger = (data.get("claim_money") or {}).get(money_id(claim_id)) or {}
    return (ledger.get("reserves") or {}).get(cost_type, 0.0)


def payments_read(data: dict, claim: dict) -> list:
    """Every payment on a claim record, in its order there, as (entry, pays, ended, payment_id): whether it pays something,
    the payment of the money record that ended it when the money record says it was voided or stopped, and the id of
    the payment of the money record it is when it pays. A payment of nothing pays nothing, and neither does a payment
    voided or stopped: one marked so on the claim record, or one the claim's money record says was voided or stopped.
    An entry that names its payment is read in the money record by its id. An entry written without an id is one
    payment of the money record with its date, amount and payee that no other entry is, and never an expense payment: it
    pays nothing when every such payment was voided or stopped, and it is read as it stands, with no id, when the money
    record holds no such payment."""
    ledger = (data.get("claim_money") or {}).get(money_id(claim["claim_id"])) or {}
    in_money = ledger.get("payments") or {}
    entries = claim.get("payments") or []
    taken = {e["payment_id"] for e in entries if e.get("payment_id")}   # a payment of the money record is one entry
    told, read = set(), []
    for e in entries:   # a marked entry without an id is the payment that ended as its mark says: it tells no other entry
        if not e.get("payment_id") and e.get("status") in ENDED:
            mine = next((pid for pid, p in in_money.items() if pid not in taken and pid not in told and alike(e, p)
                         and (p["status"], p.get("ended_on"), p.get("end_reason", "")) ==
                         (e["status"], e.get("ended_on"), e.get("end_reason", ""))), None)
            if mine:
                told.add(mine)
    for e in entries:
        if not e.get("amount", 0) > 0 or e.get("status") in ENDED:
            read.append((e, False, None, None))
            continue
        if e.get("payment_id"):
            p = in_money.get(e["payment_id"]) or {}
            ended = p if p.get("status") in ENDED else None
            read.append((e, not ended, ended, e["payment_id"] if p and not ended else None))
            continue
        same = [pid for pid, p in in_money.items() if pid not in taken and alike(e, p)]
        paying = [pid for pid in same if in_money[pid]["status"] not in ENDED]
        # a settlement's entry is a final payment's: a final payment alike is taken before a partial one
        live = next((pid for pid in paying if in_money[pid].get("payment_type") == "final"), paying[0] if paying else None)
        if live:
            taken.add(live)
        elif same:
            ended = next((pid for pid in reversed(same) if pid not in told), same[-1])   # the latest no other entry is told by
            told.add(ended)
            read.append((e, False, in_money[ended], None))
            continue
        read.append((e, True, None, live))
    return read


def payments_that_pay(data: dict, claim: dict) -> list:
    """The payments on a claim record that pay something. Every reader that adds up what was paid on a claim record, or
    tells its last payment, reads them here, by the rule of payments_read."""
    return [e for e, pays, *_ in payments_read(data, claim) if pays]


def settlement_among_the_payments(data: dict, claim: dict) -> dict | None:
    """A payment that settles a claim and is one of the payments on the claim record: a reader that adds up the payments
    of the claim record has then counted the settlement. A final payment issued from the reserve with no entry on the
    claim record settles the claim too, and is not among them, whether it was issued in place of the settlement on the
    claim record or, in a state file written before the controls, before it."""
    counted = {payment_id for _, pays, _, payment_id in payments_read(data, claim) if pays}
    return payment_that_settled(data, claim["claim_id"], among=counted)


def paid_with_lines_held(data: dict, claim: dict) -> bool:
    """Whether a payment on the claim record that pays something paid a saved settlement calculation that holds lines for
    the adjuster, and nobody has dealt with those lines since. What the estimate has above the payment is then not only
    what the settlement took off. The lines are dealt with once the latest saved calculation holds none, once the claim's
    money holds an indemnity reserve (one was set for the further amount, or a payment went back into it), or once the
    money record holds an indemnity payment that pays and is not on the claim record (a further amount issued from the
    reserve): the money's own figures stand from then on."""
    drafts = claim.get("settlement_drafts") or []
    read = [(e, payment_id) for e, pays, _, payment_id in payments_read(data, claim) if pays]
    versions = [e.get("settlement_version") or 0 for e, _ in read]
    if not any(0 < version <= len(drafts) and drafts[version - 1].get("total_held", 0) > 0 for version in versions):
        return False
    if not drafts[-1].get("total_held", 0) > 0 or reserve_held(data, claim["claim_id"]) > 0:
        return False
    counted = {payment_id for _, payment_id in read}
    ledger = (data.get("claim_money") or {}).get(money_id(claim["claim_id"])) or {}
    return not any(p.get("cost_type") == "indemnity" and p["status"] not in ENDED and p["amount"] > 0 and payment_id not in counted
                   for payment_id, p in (ledger.get("payments") or {}).items())


def payments_as_told(data: dict, claim: dict) -> list:
    """The payments on a claim record for a reader that lists them one by one: each as the claim record holds it. One that
    the money record says was voided or stopped, and that the claim record does not mark, is told with that status, the
    day and the reason, as a void or a stop marks an entry."""
    return [{**e, "status": ended["status"], "ended_on": ended.get("ended_on"), "end_reason": ended.get("end_reason", "")}
            if ended else dict(e) for e, _, ended, _ in payments_read(data, claim)]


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
