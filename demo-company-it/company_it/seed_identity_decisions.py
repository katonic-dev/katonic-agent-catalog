"""Seed of the decisions part of the identity system: the rules of who decides in the identity system, IT-AU-1 to
IT-AU-4. IT-AU-1 stands for the changes of every system and is held here once.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set. The group memberships a
granted access request gives go into a set of their own, which is empty at the start.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "id_authority_rules"
GRANTED = "id_memberships_granted"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("IT-AU-1", "Nobody decides on their own request",
     "Nobody decides on a request they asked for, or on one that is for them. This stands for every "
     "change of every IT system. (ITP-6, ITP-15)",
     None, [],
     [],
     None),
    ("IT-AU-2", "An access request",
     "The line manager of the person the access is for approves an access request. The owner of the "
     "business system approves access to a sensitive group as well, and the IT manager approves access "
     "to a privileged group. Each may refuse it. (ITP-6)",
     "record_access_approval", ["approve", "refuse"],
     [{"as": "line manager", "who": "manager_id of rg_employees of for"},
      {"as": "business system owner", "who": "owner_id of id_business_systems of business_system_id of id_groups of group_id", "when": "the group is sensitive"},
      {"as": "IT manager", "who": "EMP-3018", "when": "the group is privileged"}],
     None),
    ("IT-AU-3", "Granting access",
     "The identity administrator grants the access of an access request once every access rule is met. "
     "The IT manager grants the access that is for the identity administrator or that the identity "
     "administrator asked for. (ITP-6)",
     "grant_access_request", ["grant"],
     [{"as": "identity administrator", "who": "EMP-3610"},
      {"as": "IT manager", "who": "EMP-3018", "when": "the access is for the identity administrator, or the identity administrator asked for it"}],
     None),
    ("IT-AU-4", "A holding under access review",
     "The owner of the business system decides whether an account keeps an access under review. The IT "
     "manager decides on the owner's own access. Where the access review rules are silent, the IT "
     "compliance lead decides. (ITP-11)",
     "decide_access_holding", ["keep", "remove"],
     [{"as": "business system owner", "who": "owner_id of id_business_systems of business_system_id of id_groups of group_id"},
      {"as": "IT manager", "who": "EMP-3018", "when": "the access is the owner's own"},
      {"as": "IT compliance lead", "who": "EMP-3613", "when": "the access review rules are silent"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}, GRANTED: {}}
