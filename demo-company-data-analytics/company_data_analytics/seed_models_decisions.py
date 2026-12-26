"""Seed of the decisions part of the model registry system: the rules of who decides in it, DT-AU-41.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from datetime import date

SET = "mo_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("DT-AU-41", "A model record",
     "The owner named on the registry entry fills the blank fields of a model record and signs it. (DT- "
     "MR-6)",
     "sign_model_record", ["sign"],
     [{"as": "model owner", "who": "owner_id of mo_registry of entry_id"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in RULES}}
