"""Seed of the finance decision rules FDR-1 to FDR-6: who makes each change, on which draft, and what stops it; and the
entries on the fee accounts, FLE-8001 to FLE-8012.

A rule that names who decides holds the roles for each operation under roles, and one with a limit of
authority holds it for each role under limits, in USD. The words and the figures are
read from here by the operations, so that a rule and what the service does cannot differ.

The entries are written from the fee accounts themselves, one for each charge, credit and payment, so the entries of an
account add up to its balance. An account whose student changed mode of study is charged for the first mode, then changed.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, rule_rows
from .seed_finance import SCHEDULE, fee_records

CHARGED, CREDITED = 75, 60  # days before the university date: the year's tuition charge, and the opening credits

RULES = [
    ("FDR-1", "Posting a payment", "The student finance officer posts a bank line once, whole, to the fee account it is held "
     "on.", {"roles": {"post_bank_payment": ["student finance officer"]}}),
    ("FDR-2", "Crediting an award", "The student finance officer credits an award up to the amount notified for the fee "
     "account. The system works out what is short.", {"roles": {"credit_notified_award": ["student finance officer"]}}),
    ("FDR-3", "Sending a reply", "The student finance officer sends a reply to an enquiry once, when every topic asked "
     "about agrees with the records and none is to be settled or confirmed first.",
     {"roles": {"send_finance_enquiry_reply": ["student finance officer"]}}),
    ("FDR-4", "Reversing an entry", "No entry on a fee account is deleted. The student finance manager reverses a payment or "
     "a credit, once, with a reason.", {"roles": {"reverse_account_entry": ["student finance manager"]}}),
    ("FDR-5", "Authority over a refund", "The student finance officer approves a refund of up to USD 1,000.00, exactly USD "
     "1,000.00 included. A larger one needs the student finance manager.",
     {"roles": {"settle_withdrawal": ["student finance officer", "student finance manager"]},
      "limits": {"student finance officer": 1000.0}}),
    ("FDR-6", "Settling a withdrawal", "A withdrawal is settled once, from the saved check, and that check agrees with the "
     "records at the time."),
]


def _entries_of(today: date, a: dict) -> list[tuple]:
    """The entries of one account in the order of their days: day, kind, what, reference, change to the balance."""
    change = a["mode_change"]
    billed_first = SCHEDULE[(a["billed_fee_status"], "full-time")] if change else a["tuition_charged"]
    rows = [(d_ago(today, CHARGED), "charge", f"Tuition fee for {a['year']}, {a['billed_fee_status']} "
             f"{change['from'] if change else a['billed_mode']}", "-", billed_first)]
    rows += [(d_ago(today, CREDITED), "credit", "Award credited", c["award"], -c["amount"]) for c in a["credits"]]
    rows += [(p["posted_on"], "payment", "Payment received by the bank", p["reference"], -p["amount"])
             for p in a["payments_posted"]]
    if change:
        rows.append((change["on"], "charge", f"Tuition fee for {a['year']} changed to {a['billed_fee_status']} {change['to']}",
                     "-", a["tuition_charged"] - billed_first))
    return sorted(rows, key=lambda r: r[0])


def opening_entries(today: date) -> dict:
    rows = [(a["id"], *r) for a in fee_records(today) for r in _entries_of(today, a)]
    return {f"FLE-{n}": {"id": f"FLE-{n}", "fee_account_id": acc, "kind": kind, "what": what, "reference": ref,
                         "amount": abs(change), "change_to_balance": change, "entered_on": day}
            for n, (acc, day, kind, what, ref, change) in enumerate(rows, start=8001)}


def build_finance_decisions(today: date) -> dict:
    return {"fn_decision_rules": rule_rows(RULES), "fn_account_entries": opening_entries(today)}
