"""Seed of the decisions part of the data catalogue system: the rules of who decides in it, DT-AU-61 and DT-AU-62.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from datetime import date

SET = "ca_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("DT-AU-61", "The description of a table",
     "The data steward of a table publishes its description. (DTPL-2)",
     "publish_table_description", ["publish"],
     [{"as": "data steward", "who": "steward_id of ca_tables of table_id"}],
     None),
    ("DT-AU-62", "Certifying a table",
     "The data governance lead certifies a table once its steward has described it, a quality check "
     "covers it and no scanned column of it is still to be classified. (DTPL-3, DTPL-5)",
     "certify_table", ["certify"],
     [{"as": "data governance lead", "who": "EMP-3723"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in RULES}}
