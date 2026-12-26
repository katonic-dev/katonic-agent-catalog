"""Seed of the decisions part of the cloud system: the rules of who decides in the cloud system, IT-AU-51 and
IT-AU-52.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "cl_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("IT-AU-51", "A commitment to the cloud provider",
     "The IT finance manager approves or refuses a commitment. One of USD 10,000.00 or more is "
     "approved by the chief financial officer as well. (ITP-17, ITP-27)",
     "decide_commitment_proposal", ["approve", "refuse"],
     [{"as": "IT finance manager", "who": "EMP-3614"},
      {"as": "chief financial officer", "who": "EMP-3001", "when": "the commitment costs USD 10,000.00 or more"}],
     {"usd": 10000}),
    ("IT-AU-52", "A showback run",
     "The IT finance manager signs a showback run off. (ITP-26)",
     "sign_off_showback_run", ["sign off"],
     [{"as": "IT finance manager", "who": "EMP-3614"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}}
