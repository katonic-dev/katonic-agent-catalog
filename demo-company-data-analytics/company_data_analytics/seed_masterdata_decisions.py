"""Seed of the decisions part of the master data hub system: the rules of who decides in it, DT-AU-51 and DT-AU-52.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from datetime import date

SET = "ma_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("DT-AU-51", "A match pair",
     "The steward of the master data entity merges a pair of records or keeps it apart. An unclear pair, "
     "or a decision against the proposal, needs a reason. (DT-MM-4)",
     "decide_match_pair", ["merge", "keep"],
     [{"as": "steward of the entity", "who": "steward_id of ma_entities of entity_id"}],
     None),
    ("DT-AU-52", "A new version of a code list",
     "The owner of a code list takes or holds its new version, and says what each retired code in use "
     "becomes. (DT-CL-4)",
     "decide_code_list_version", ["take", "hold"],
     [{"as": "reference data owner", "who": "owner_id of ma_code_lists of list_id"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in RULES}}
