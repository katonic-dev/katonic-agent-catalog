"""Seed of the decisions part of the exposure management system: the rules of who decides, SE-AU-21 to SE-AU-24.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "ex_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("SE-AU-21", "A security exception",
     "The vulnerability management lead approves or refuses an exception to a security standard. How long it may "
     "last is set by SE-EX-3. (SEPC-5, SEPY-4)",
     "decide_exception_request", ["approve", "refuse"],
     [{"as": "vulnerability management lead", "who": "EMP-3708"}],
     None),
    ("SE-AU-22", "A security exception for a critical system",
     "For a critical system, the head of information security approves or refuses the exception as well. It is "
     "granted when both have approved it. (SEPC-5, SEPY-4)",
     "decide_exception_request", ["approve", "refuse"],
     [{"as": "head of information security", "who": "EMP-3700"}],
     None),
    ("SE-AU-23", "The result of a retest",
     "The vulnerability management lead records the result of a retest of a penetration test finding.",
     "record_retest_result", ["record"],
     [{"as": "vulnerability management lead", "who": "EMP-3708"}],
     None),
    ("SE-AU-24", "A fix shortlist",
     "The vulnerability management lead accepts the fix shortlist of a scan run.",
     "accept_fix_shortlist", ["accept"],
     [{"as": "vulnerability management lead", "who": "EMP-3708"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in deepcopy(RULES)}}
