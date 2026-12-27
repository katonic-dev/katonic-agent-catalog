"""Seed of the decisions part of the control testing system: the rules of who decides, RX-AU-31 and RX-AU-32.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "ct_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("RX-AU-31", "A remediation action",
     "The head of the function an action belongs to moves its due date, closes it or escalates it. A reason is given to "
     "close an action, and to move one that meets the escalation rule or meets it by the move. (RX-RA-2)",
     "decide_remediation_action", ["move the due date", "close", "escalate"],
     [{"as": "head of the function", "who": "head_id of rg_departments of function_id"}],
     None),
    ("RX-AU-32", "Raising a control issue",
     "The compliance monitoring analyst raises a control issue from a check that failed or drifted. The control's owner "
     "owns the issue. (RX-CM-4)",
     "raise_control_issue", ["raise"],
     [{"as": "compliance monitoring analyst", "who": "EMP-3697"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}}
