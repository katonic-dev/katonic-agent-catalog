"""Seed of the decisions part of the reporting and metrics system: the rules of who decides in it, DT-AU-31.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from datetime import date

SET = "rp_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("DT-AU-31", "Retiring a dashboard",
     "The BI lead decides whether a dashboard is retired, and then the dashboard's owner confirms. Where "
     "no owner is on file the BI lead decides alone and gives a reason. (DT-DR-2)",
     "decide_dashboard_retirement", ["retire", "keep"],
     [{"as": "BI lead", "who": "EMP-3728"},
      {"as": "dashboard owner", "who": "owner_id", "when": "the BI lead has decided to retire the dashboard"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in RULES}}
