"""Seed of the decisions part of the access security system: the rules of who decides, SE-AU-1 and
SE-AU-11 to SE-AU-13. SE-AU-1 stands for the changes of every system and is held here once.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set. An assignment a review
removes is held in ac_removed_assignments, which is empty at the start.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "ac_authority_rules"
REMOVED = "ac_removed_assignments"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("SE-AU-1", "Nobody decides on their own request",
     "Nobody decides on a request they made, on their own access or on their own account. Their line manager in the "
     "company's register decides in their place. This stands for every change of every security system.",
     None, [],
     [{"as": "line manager", "who": "manager_id of rg_employees of employee_id"}],
     None),
    ("SE-AU-11", "An assignment under privileged access review",
     "The owner of the privileged role decides whether an assignment is kept or removed. Where the owner of the role "
     "has not started yet, the owner's line manager decides. The assignment of a service account is decided by the "
     "owner of the account. (SE-PA-4)",
     "decide_privileged_assignment", ["keep", "remove"],
     [{"as": "owner of the role", "who": "owner_id of ac_privileged_roles of role_id"},
      {"as": "line manager of the owner of the role",
       "who": "manager_id of rg_employees of owner_id of ac_privileged_roles of role_id",
       "when": "the owner of the role has not started yet"},
      {"as": "owner of the account", "who": "employee_id of ac_accounts of account_id", "when": "the account is a service account"}],
     None),
    ("SE-AU-12", "An account under account check",
     "The identity security engineer decides whether an account is disabled or kept, and names the owner of a "
     "service account.",
     "decide_checked_account", ["disable", "keep", "name an owner"],
     [{"as": "identity security engineer", "who": "EMP-3709"}],
     None),
    ("SE-AU-13", "A change to an administrator group",
     "The identity security engineer lets a change to an administrator group stand or orders it reversed.",
     "decide_group_change", ["let it stand", "reverse"],
     [{"as": "identity security engineer", "who": "EMP-3709"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in deepcopy(RULES)}, REMOVED: {}}
