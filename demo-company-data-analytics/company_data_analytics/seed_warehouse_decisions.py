"""Seed of the decisions part of the data warehouse system: the rules of who decides in it, DT-AU-1 and DT-AU-11 to
DT-AU-15. DT-AU-1 stands for the changes of every system and is held here once.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from datetime import date

SET = "wh_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("DT-AU-1", "Nobody decides on their own request",
     "Nobody decides on their own request, their own proposal or their own access. Their line manager "
     "does, or the next manager up where the line manager already decides on it in another role. This "
     "stands for every change of every data and analytics system.",
     None, [],
     [],
     None),
    ("DT-AU-11", "Access to a table",
     "The data owner of the table approves an access request or declines it. (DTPL-1, DT-AR-4)",
     "decide_access_request", ["approve", "decline"],
     [{"as": "data owner", "who": "owner_id of ca_tables of table_id"}],
     None),
    ("DT-AU-12", "Access to a restricted or personal table",
     "Access to a restricted table is approved by the data governance lead as well as the data owner, "
     "and access to a personal table by the privacy steward as well. Each may decline it. (DT-AR-4, "
     "DTPL-6)",
     "decide_access_request", ["approve", "decline"],
     [{"as": "data governance lead", "who": "EMP-3723", "when": "the table is restricted"},
      {"as": "privacy steward", "who": "EMP-3731", "when": "the table is personal"}],
     None),
    ("DT-AU-13", "Access the policy does not allow",
     "Access for a department the access policy does not list is an exception. The data governance lead "
     "approves it as well, and every approval of it gives a reason. (DT-AR-1)",
     "decide_access_request", ["approve", "decline"],
     [{"as": "data governance lead", "who": "EMP-3723"}],
     None),
    ("DT-AU-14", "A grant under recertification",
     "The data owner keeps or revokes each grant of a recertification. Keeping a grant that is unused, "
     "or whose holder's role has changed, needs a reason. A grant held by a person whose department the "
     "access policy does not list is revoked. (DT-RA-4)",
     "decide_recertified_grant", ["keep", "revoke"],
     [{"as": "data owner", "who": "owner_id"}],
     None),
    ("DT-AU-15", "Whether a column is personal data",
     "The privacy steward of a field scan confirms whether a column that matches a pattern is personal "
     "data. (DT-PD-3)",
     "confirm_field_classification", ["personal", "not personal"],
     [{"as": "privacy steward", "who": "steward_id"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in RULES}}
