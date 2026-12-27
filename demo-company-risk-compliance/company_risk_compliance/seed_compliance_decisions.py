"""Seed of the decisions part of the compliance system: the rules of who decides, RX-AU-11 to RX-AU-13.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "cp_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("RX-AU-11", "A declaration",
     "The declarant's line manager approves or refuses a gift, hospitality or conflict declaration. (RX-GC-2)",
     "decide_declaration", ["approve", "refuse"],
     [{"as": "line manager of the declarant", "who": "manager_id of rg_employees of declarant_id"}],
     None),
    ("RX-AU-12", "Opening an ethics case",
     "The ethics and investigations lead opens an ethics case on a speak-up report. (RX-SU-6)",
     "open_ethics_case", ["open"],
     [{"as": "ethics and investigations lead", "who": "EMP-3690"}],
     None),
    ("RX-AU-13", "The investigator of a case",
     "The ethics and investigations lead gives a case to no investigator whose name is in the report. The "
     "refusal does not say why, so that it tells no one whom a report names.",
     "open_ethics_case", ["open"],
     [{"as": "ethics and investigations lead", "who": "EMP-3690"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}}
