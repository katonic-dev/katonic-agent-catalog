"""Seed of the decisions part of the security incident register: the rules of who decides, SE-AU-41 and SE-AU-42.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "ir_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("SE-AU-41", "The severity of an incident",
     "The lead of an incident sets its severity, or the incident response lead does.",
     "set_incident_severity", ["set"],
     [{"as": "lead of the incident", "who": "lead_id"},
      {"as": "incident response lead", "who": "EMP-3705"}],
     None),
    ("SE-AU-42", "Closing an incident",
     "The lead of an incident closes it. The head of information security closes an incident of severity 1. "
     "(SESV-1)",
     "close_incident", ["close"],
     [{"as": "lead of the incident", "who": "lead_id"},
      {"as": "head of information security", "who": "EMP-3700", "when": "the incident is of severity 1"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in deepcopy(RULES)}}
