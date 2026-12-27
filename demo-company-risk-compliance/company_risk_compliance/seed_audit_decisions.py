"""Seed of the decisions part of the internal audit system: the rules of who decides, RX-AU-1, RX-AU-51 and RX-AU-52.
RX-AU-1 stands for the changes of every system and is held here once.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "au_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("RX-AU-1", "Nobody decides on their own request or their own work",
     "Nobody decides on a request they made or on work of their own. Where the rules give that decision to the "
     "person themselves, their line manager in the register holds it. This stands for every change of every risk "
     "and compliance system.",
     None, [],
     [],
     None),
    ("RX-AU-51", "Closing a finding",
     "An internal auditor or the internal audit manager closes a finding or sends the closure request back. No "
     "finding is closed with no management response on file. (RX-FC-4, RX-RP-5)",
     "decide_finding_closure", ["close", "send back"],
     [{"as": "senior internal auditor", "who": "EMP-3694"},
      {"as": "internal auditor", "who": "EMP-3695"},
      {"as": "internal auditor for IT", "who": "EMP-3696"},
      {"as": "internal audit manager", "who": "EMP-3058"}],
     None),
    ("RX-AU-52", "Signing off a workpaper",
     "The senior internal auditor or the internal audit manager signs an audit workpaper off or sends it back, "
     "and never the person who prepared it. (RX-WR-6)",
     "sign_off_audit_workpaper", ["sign off", "send back"],
     [{"as": "senior internal auditor", "who": "EMP-3694"},
      {"as": "internal audit manager", "who": "EMP-3058"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}}
