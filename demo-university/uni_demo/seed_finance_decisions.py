"""Seed of the finance decision rules FDR-1 to FDR-6: who makes each change, on which draft, and what stops it.

A rule that names who decides holds the roles for each operation under roles, and one with a limit of
authority holds it for each role under limits, in USD. The words and the figures are
read from here by the operations, so that a rule and what the service does cannot differ.
"""

from __future__ import annotations

from datetime import date

from .seed_common import rule_rows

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


def build_finance_decisions(today: date) -> dict:
    return {"fn_decision_rules": rule_rows(RULES)}
