"""Seed of the finance system: the fee schedule and the fee rules FE-1 to FE-6, the student fee accounts FEE-5701 to
FEE-5705 for the academic year with their charges, credits and posted payments, and the bank lines the student finance
office received.

An account holds what was billed, credited and posted. The system works out every difference; nothing here is a
difference written by hand.

The arrival `bank-payment-received` adds one bank line, from BNK-90101 upward, that is not posted.
"""

from __future__ import annotations

from datetime import date

from .seed_common import academic_year, d_ago, usd, year_short

RULES = [
    ("FE-1", "Tuition fee", "The tuition fee charged is the fee schedule's fee for the fee status and the mode of study "
     "the account is billed on: USD 9,250.00 home full-time, USD 18,500.00 international full-time, half of the full-time "
     "fee for part-time study."),
    ("FE-2", "Fee status", "The fee status the account is billed on is the student's fee status in the register."),
    ("FE-3", "Awards credited", "Every award notified to the finance office for the year is credited to the account in "
     "full."),
    ("FE-4", "Payments posted", "Every payment the bank received for the account is posted to it, for the same amount."),
    ("FE-5", "Balance", "The balance shown is the fee charged, less the credits and the payments posted."),
    ("FE-6", "Change of mode", "The fee schedule sets one fee for the year. It says nothing of a change of mode of study "
     "partway through the year: that case is for the student finance officer. Without a change, the rule does not apply."),
]

SCHEDULE = {("home", "full-time"): 9250.0, ("international", "full-time"): 18500.0}


def _acc(today, fid, student, status, mode, charged, credits, posted, balance, notified=(), bank=(), mode_change=None):
    return {"id": fid, "student_id": student, "year": year_short(academic_year(today)), "billed_fee_status": status,
            "billed_mode": mode, "tuition_charged": charged,
            "credits": [{"award": a, "amount": x} for a, x in credits],
            "awards_notified": [{"award": a, "amount": x} for a, x in notified],
            "payments_posted": [{"reference": r, "amount": x, "posted_on": d_ago(today, n)} for r, x, n in posted],
            "bank_lines": [{"reference": r, "amount": x, "received_on": d_ago(today, n)} for r, x, n in bank],
            "balance_shown": balance, "mode_change": mode_change, "status": "open"}


def fee_records(today: date) -> list[dict]:
    return [
        _acc(today, "FEE-5701", "STU-24001", "home", "full-time", 9250.0, [], [("BNK-90011", 4625.0, 60)], 4625.0,
             bank=[("BNK-90011", 4625.0, 61)]),
        _acc(today, "FEE-5702", "STU-24003", "home", "full-time", 9250.0, [("Hardship bursary", 1000.0)],
             [("BNK-90021", 4625.0, 58)], 3625.0, notified=[("Hardship bursary", 1500.0)],
             bank=[("BNK-90021", 4625.0, 59)]),
        _acc(today, "FEE-5703", "STU-24006", "home", "full-time", 9250.0, [], [("BNK-90031", 2000.0, 70)], 7250.0,
             bank=[("BNK-90031", 2000.0, 71), ("BNK-90032", 2000.0, 12)]),
        _acc(today, "FEE-5704", "STU-24005", "home", "full-time", 9250.0, [], [("BNK-90041", 9250.0, 65)], 0.0,
             bank=[("BNK-90041", 9250.0, 66)]),
        _acc(today, "FEE-5705", "STU-24012", "home", "part-time", 4625.0, [], [("BNK-90051", 2312.5, 50)], 2312.5,
             bank=[("BNK-90051", 2312.5, 51)],
             mode_change={"from": "full-time", "to": "part-time", "on": d_ago(today, 40)}),
    ]


def build_finance(today: date) -> dict:
    from .seed_enquiries import build_enquiries
    from .seed_finance_decisions import build_finance_decisions
    from .seed_grants import build_grants
    from .seed_proposals import build_proposals
    from .seed_withdrawals import build_withdrawals
    return {"fn_fee_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "fn_fee_accounts": {a["id"]: a for a in fee_records(today)}, **build_grants(today), **build_enquiries(today),
            **build_proposals(today), **build_withdrawals(today),
            **build_finance_decisions(today)}


def counts(d: dict) -> dict:
    return {"fee accounts open": len(d.get("fn_fee_accounts", {})), "grants active": len(d.get("fn_grants", {}))}


# ------------------------------------------------------------------ the arrival
ARRIVALS = [("FEE-5701", 500.0), ("FEE-5705", 250.0)]  # the fee account and the amount received, in turn


def _new_bank_line(store, n: int):
    accounts = store.data["fn_fee_accounts"]
    account, amount = accounts[ARRIVALS[n % len(ARRIVALS)][0]], ARRIVALS[n % len(ARRIVALS)][1]
    taken = {b["reference"] for a in accounts.values() for b in a["bank_lines"]}
    ref = store.next_free("bank line", 90101, taken, lambda k: f"BNK-{k}")
    account["bank_lines"].append({"reference": ref, "amount": amount,
                                  "received_on": store.settings.university_today.isoformat()})
    return ref, (f"The bank received a payment: {ref} for {usd(amount)}, held on fee account {account['id']} and not posted. "
                 "Review the account.")


EVENTS = {"bank-payment-received": _new_bank_line}
