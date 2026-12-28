"""Seed of the decisions part of the security monitoring system: the rules of who decides, SE-AU-31 and SE-AU-32.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "mo_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("SE-AU-31", "Containment",
     "The security operations lead approves or refuses containment of a target. For a target of high criticality "
     "the incident response lead does, and for a critical one the head of information security does. (SE-CT-4)",
     "decide_containment_ask", ["approve", "refuse"],
     [{"as": "security operations lead", "who": "EMP-3701"},
      {"as": "incident response lead", "who": "EMP-3705", "when": "the target is of high criticality"},
      {"as": "head of information security", "who": "EMP-3700", "when": "the target is critical"}],
     None),
    ("SE-AU-32", "An alert",
     "A security analyst or a senior security analyst closes an alert as expected activity or opens a case on it.",
     "settle_alert", ["close as expected activity", "open a case"],
     [{"as": "security analyst", "who": "title security analyst"},
      {"as": "senior security analyst", "who": "title senior security analyst"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in deepcopy(RULES)}}
