"""Seed of the decisions part of the operations system: the rules of who decides in the operations system, IT-AU-41.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "op_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("IT-AU-41", "A ticket from an alert",
     "The infrastructure lead opens the incident ticket a group of alerts calls for. (ITP-22)",
     "open_alert_ticket", ["open"],
     [{"as": "infrastructure lead", "who": "EMP-3603"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}}
