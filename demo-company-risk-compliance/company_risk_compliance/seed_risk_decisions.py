"""Seed of the decisions part of the risk system: the rules of who decides, RX-AU-21 and RX-AU-22.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "rk_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("RX-AU-21", "A regulator notification",
     "The compliance officer decides, for each regime, whether its regulator is notified. (RX-NP-5)",
     "decide_regulator_notification", ["notify", "do not notify"],
     [{"as": "compliance officer", "who": "EMP-3683"}],
     None),
    ("RX-AU-22", "The ratings of a self-assessment",
     "The head of the risk unit sets the rating of each risk of the unit. (RX-SA-6)",
     "set_self_assessment_ratings", ["set"],
     [{"as": "head of the risk unit", "who": "head_id of rk_units of unit_id"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}}
