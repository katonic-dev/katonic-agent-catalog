"""Seed of the withdrawals part of the finance system: the withdrawal fee rules WFR-1 to WFR-3, the terms of the year
and the withdrawals WDL-7801 to WDL-7805, each with the day the student withdrew and the account as the finance system
holds it: the fee, the payments and the awards credited.

A withdrawal holds what was recorded and posted. The system works out the fee owed or the refund under the rules;
nothing here is a finding written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import AUTUMN_STARTS, SPRING_STARTS, academic_year, d_ago, year_short

FREE_DAYS = 14  # a withdrawal on or before the 14th day of the autumn term carries no fee
# term, first day and last day (days after the university date, negative is before), share of the year's fee owed
TERMS = [("autumn term", AUTUMN_STARTS, 18, 0.25), ("spring term", SPRING_STARTS, 116, 0.5),
         ("summer term", 140, 207, 1.0)]

RULES = [
    ("WFR-1", "Fee liability", "A student who withdraws owes a share of the year's fee by the term the withdrawal falls "
     "in: 25% in the autumn term, 50% in the spring term and the whole fee in the summer term. A withdrawal on or before "
     "the 14th day of the autumn term carries no fee. The day of withdrawal is the last day of attendance the registry "
     "records; without it, the liability cannot be told."),
    ("WFR-2", "Fee owed or refund", "The fee owed is the liability less the payments and the awards credited for terms "
     "already begun. Below zero, the difference is a refund, for the student finance officer to consider; exactly "
     "zero is settled."),
    ("WFR-3", "Awards for later terms", "An award credited for a term that had not begun on the day of withdrawal is "
     "returned to the award in full and does not count against the fee."),
]

# id, student, fee status, mode, fee, withdrew (days before the university date), payments, awards (name, amount, term)
WITHDRAWALS = [
    ("WDL-7801", "STU-24013", "home", "full-time", 9250.0, 57, [("BNK-91011", 4625.0)], []),
    ("WDL-7802", "STU-24015", "home", "full-time", 9250.0, 41, [("BNK-91021", 1000.0)], []),
    ("WDL-7803", "STU-24026", "international", "full-time", 18500.0, 28, [("BNK-91031", 4625.0)],
     [("International merit scholarship", 2000.0, "spring term")]),
    ("WDL-7804", "STU-24018", "home", "full-time", 9250.0, None, [("BNK-91041", 4625.0)], []),
    ("WDL-7805", "STU-24020", "home", "full-time", 9250.0, 14, [("BNK-91051", 2000.0)],
     [("Hardship bursary", 500.0, "autumn term")]),
]


def build_withdrawals(today: date) -> dict:
    return {"fn_withdrawal_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "fn_terms": [{"term": t, "first_day": d_ago(today, -f), "last_day": d_ago(today, -la), "share_owed": s}
                         for t, f, la, s in TERMS],
            "fn_withdrawals": {i: {"id": i, "student_id": s, "year": year_short(academic_year(today)),
                                   "billed_fee_status": fs, "billed_mode": m, "fee_for_the_year": fee,
                                   "withdrew_on": None if on is None else d_ago(today, on),
                                   "payments_posted": [{"reference": r, "amount": x} for r, x in pays],
                                   "awards_credited": [{"award": a, "amount": x, "term": t} for a, x, t in awards],
                                   "status": "withdrawn, account not yet settled"}
                               for i, s, fs, m, fee, on, pays, awards in WITHDRAWALS}}
