"""Seed data, loan servicing: the instalments, repayments, arrears on record, agreed arrangements and unallocated receipts.

Nothing here adds or changes a loan, a customer or a transaction. Each loan the bank already holds gets its servicing
record: the instalments that fell due in the last 90 days, the repayments received (with the booked entry of the core
system where the customer paid from an account at this bank), and the arrears the nightly run wrote. The arrears agree
with the arrears the collections system holds on each call. Two loans are wrong on purpose, each for a case of
SCENARIOS.md. Every record is simulated.
"""

from __future__ import annotations

from datetime import date, timedelta

# loan: rate in percent a year, early repayment fee in percent of the principal outstanding,
# instalments as (due days ago, paid days ago or None), days until the next instalment, how repayments arrive
SERVICING = {
    "LN-9001": (7.25, 1.0, [], 15, "Direct debit from ACC-1019-01"),
    "LN-9002": (6.50, 1.0, [(80, 80), (50, 50), (20, None)], 10, "Transfer from an account at Tessaly Mutual Bank"),
    "LN-9003": (4.10, 0.0, [(69, 70), (39, None), (9, None)], 21, "Direct debit from ACC-1013-01"),
    "LN-9004": (8.00, 1.0, [(70, 70), (40, 41), (10, None)], 20, "Transfer from an account at Brevnia Savings Union"),
    "LN-9005": (6.90, 0.0, [(73, 72), (43, 42), (13, None)], 17, "Direct debit from ACC-1012-01"),
    "LN-9101": (9.90, 0.0, [(73, 75), (43, None), (13, None)], 17, "Direct debit from ACC-1002-01"),
    "LN-9102": (9.90, 0.0, [(52, 50), (22, None)], 8, "Direct debit from ACC-1004-01"),
    "LN-9103": (9.90, 0.0, [(64, 63), (34, None), (4, None)], 26, "Direct debit from ACC-1005-01"),
}

# The longest an arrangement may run, by its kind: the lengths the conduct rule CR-05 gives for its hardship options.
ARRANGEMENT_LIMITS = {
    "payment_deferral": {"kind": "payment_deferral", "most_months": 3, "rule_id": "CR-05",
                         "text": "A payment holiday runs for up to 3 months: at most 3 monthly instalments of a loan are deferred, those "
                                 "deferred by an earlier arrangement counted."},
    "catch_up_plan": {"kind": "catch_up_plan", "most_months": 6, "rule_id": "CR-05",
                      "text": "The amount overdue is paid in reduced parts for up to 6 months."},
}

# The instalment of LN-9002 due 20 days ago was deferred by agreement, and the nightly run still counts it as late.
DEFERRED = ("LN-9002", 20)


def _d(today: date, days_ago: int) -> str:
    return (today - timedelta(days=days_ago)).isoformat()


def split_backwards(outstanding: float, instalment: float, rate: float, paid: int) -> list[tuple[float, float]]:
    """The interest and principal of each of the last paid instalments, newest first, from the principal outstanding now."""
    out, after, r = [], outstanding, rate / 1200
    for _ in range(paid):
        before = round((after + instalment) / (1 + r), 2)
        principal = round(before - after, 2)
        out.append((round(instalment - principal, 2), principal))
        after = before
    return out


def build_loan_servicing(today: date, loans: dict, accounts: dict, transactions: dict) -> dict:
    servicing = {}
    for lid, (rate, fee, rows, next_in, source) in SERVICING.items():
        ln = loans[lid]
        inst = ln["monthly_instalment"]
        paid_rows = [r for r in rows if r[1] is not None]
        splits = list(reversed(split_backwards(ln["outstanding"], inst, rate, len(paid_rows))))
        mine = {a for a, acc in accounts.items() if acc["customer_id"] == ln["customer_id"]}
        instalments, repayments = [], []
        for n, (due, paid) in enumerate(rows, start=1):
            iid = f"{lid}-I{n:02d}"
            row = {"instalment_id": iid, "due_date": _d(today, due), "amount_due": inst, "repayment_id": None}
            if paid is not None:
                interest, principal = splits[len(repayments)]
                booked = next((t["transaction_id"] for t in transactions.values() if t["account_id"] in mine
                               and t["type"] == "loan_repayment" and t["date"] == _d(today, paid) and t["amount"] == inst), None)
                rid = f"RPY-{lid[3:]}-{len(repayments) + 1:02d}"
                repayments.append({"repayment_id": rid, "loan_id": lid, "received_on": _d(today, paid), "amount": inst,
                                   "currency": "USD", "source": source, "transaction_id": booked, "instalment_id": iid,
                                   "allocated_to_interest": interest, "allocated_to_principal": principal})
                row["repayment_id"] = rid
            instalments.append(row)
        late = [r for r in rows if r[1] is None]
        oldest = max((due for due, _ in late), default=0)
        servicing[lid] = {
            "loan_id": lid, "rate_percent_a_year": rate, "early_repayment_fee_percent": fee, "repayments_arrive_by": source,
            "instalments": instalments, "repayments": repayments, "next_instalment_due": _d(today, -next_in),
            "arrears_on_record": {"written_on": today.isoformat(), "instalments_behind": len(late),
                                  "amount_overdue": round(inst * len(late), 2), "days_past_due": oldest, "currency": "USD"},
            "arrangement_drafts": [],
        }
    lid, due = DEFERRED
    arrangements = {"ARR-8001": {
        "arrangement_id": "ARR-8001", "loan_id": lid, "kind": "payment_deferral", "status": "agreed",
        "instalment_id": next(i["instalment_id"] for i in servicing[lid]["instalments"] if i["due_date"] == _d(today, due)),
        "agreed_on": _d(today, 26), "agreed_by": "Corisande Halloway, business lending",
        "terms": "The instalment is not due on its date. It is added to the end of the loan, and the loan runs one month longer. "
                 "The customer asked for it while a machine was out of use for repair."}}
    receipts = {
        "RCT-6101": {"receipt_id": "RCT-6101", "received_on": _d(today, 11), "amount": loans["LN-9004"]["monthly_instalment"],
                     "currency": "USD", "payer_name": "Orchard Lane Dental Group", "payer_bank": "Brevnia Savings Union",
                     "reference": "Loan 9040 instalment", "status": "unallocated", "allocated_to": None,
                     "note": "The reference names a loan the bank does not have, so the run allocated it to nothing."},
        "RCT-6102": {"receipt_id": "RCT-6102", "received_on": _d(today, 6), "amount": 300.00, "currency": "USD",
                     "payer_name": "T. Garrowby", "payer_bank": "Aldoria Commerce Bank", "reference": "loan",
                     "status": "unallocated", "allocated_to": None,
                     "note": "The reference names no loan, and the payer is not a borrower the run could find."},
    }
    return {"ln_servicing": servicing, "ln_arrangements": arrangements, "ln_receipts": receipts,
            "ln_arrangement_limits": {kind: dict(row) for kind, row in ARRANGEMENT_LIMITS.items()}}
