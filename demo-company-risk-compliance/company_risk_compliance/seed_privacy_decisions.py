"""Seed of the decisions part of the privacy and AI governance system: the rules of who decides, RX-AU-61 and RX-AU-62.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "pv_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("RX-AU-61", "An impact assessment",
     "The data protection officer concludes a data protection impact assessment. A project goes ahead only when every "
     "section has a source, and only with a condition where it uses special category data or the data leaves Meridia. "
     "(RX-DP-5)",
     "conclude_impact_assessment", ["may go ahead", "may go ahead with conditions", "may not go ahead"],
     [{"as": "data protection officer", "who": "EMP-3692"}],
     None),
    ("RX-AU-62", "The class of an AI system",
     "The AI governance committee classifies an AI system. Its members are the AI governance lead and the data "
     "protection officer, and a class stands when both have given the same one. No class is below what the answers "
     "touch, and a class above it needs a reason. (RX-AC-5)",
     "classify_ai_system", ["prohibited", "high risk", "transparency duty", "no duty"],
     [{"as": "AI governance lead", "who": "EMP-3693"},
      {"as": "data protection officer", "who": "EMP-3692"}],
     {"members": 2}),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}}
