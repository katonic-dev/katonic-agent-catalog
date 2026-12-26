"""Seed of the decisions part of the security assurance system: the rules of who decides, SE-AU-61 and SE-AU-62.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "sa_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("SE-AU-61", "The answers to a customer's questionnaire",
     "The security assurance lead releases the answers to a customer's security questionnaire.",
     "release_questionnaire_answers", ["release"],
     [{"as": "security assurance lead", "who": "EMP-3710"}],
     None),
    ("SE-AU-62", "The security evidence of a supplier",
     "The security assurance lead accepts the security evidence of a supplier or sends it back. (SEPC-9)",
     "sign_off_supplier_evidence", ["accept", "send back"],
     [{"as": "security assurance lead", "who": "EMP-3710"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in deepcopy(RULES)}}
