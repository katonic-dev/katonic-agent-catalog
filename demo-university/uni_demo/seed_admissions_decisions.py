"""Seed of the admissions decision rules ADR-1 to ADR-5: who makes each change, on which draft, and what stops it.

A rule that names who decides holds the roles for each operation under roles. The words and the figures are
read from here by the operations, so that a rule and what the service does cannot differ.
"""

from __future__ import annotations

from datetime import date

from .seed_common import rule_rows

RULES = [
    ("ADR-1", "Who decides", "The admissions officer decides a conditional offer, and the registrar awards transfer credit.",
     {"roles": {"decide_conditional_offer": ["admissions officer"], "award_transfer_credit": ["registrar"]}}),
    ("ADR-2", "The draft", "A decision names the saved draft it follows by its version, and that draft agrees with the "
     "records at the time of the decision. A decision is made once."),
    ("ADR-3", "Confirming an offer", "A conditional offer is confirmed when every condition is met."),
    ("ADR-4", "Withdrawing an offer", "A conditional offer is withdrawn, with a reason, when a condition is not met. While a "
     "result is awaited or not confirmed, the offer is neither confirmed nor withdrawn."),
    ("ADR-5", "Awarding credit", "Credit is awarded only for courses of the request that have a proposed match, within the "
     "credit limit. For a course the rules are silent on, the registrar gives a reason. A course left out of the award "
     "receives no credit on the request."),
]


def build_admissions_decisions(today: date) -> dict:
    return {"ad_decision_rules": rule_rows(RULES)}
