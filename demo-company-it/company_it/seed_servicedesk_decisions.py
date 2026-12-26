"""Seed of the decisions part of the service desk system: the rules of who decides on changes and tickets, IT-AU-11 to
IT-AU-14.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "sd_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("IT-AU-11", "A change request",
     "The change manager approves a change request or sends it back. A high-risk change is decided by "
     "the change board, whose chair is the change manager. (ITP-15)",
     "decide_change_request", ["approve", "send back"],
     [{"as": "change manager", "who": "EMP-3607"},
      {"as": "change board", "who": "EMP-3607", "when": "the change is high risk by the matrix"}],
     None),
    ("IT-AU-12", "A change of the change manager's own",
     "The IT manager decides on a change request that the change manager asked for or carries out. "
     "(ITP-15)",
     "decide_change_request", ["approve", "send back"],
     [{"as": "IT manager", "who": "EMP-3018"}],
     None),
    ("IT-AU-13", "Closing a ticket",
     "The technician who holds a ticket closes it, or the service desk lead does. Neither closes a ticket "
     "they raised (IT-AU-1).",
     "close_ticket", ["close"],
     [{"as": "technician who holds the ticket", "who": "assignee_id"},
      {"as": "service desk lead", "who": "EMP-3600"}],
     None),
    ("IT-AU-14", "Reopening a ticket",
     "The person who raised a ticket reopens it, or the service desk lead does, up to 14 days after it "
     "was closed. After that a new ticket is opened. Reopening only asks for the work to go on, so IT-AU-1 "
     "does not bar the person who raised it.",
     "reopen_ticket", ["reopen"],
     [{"as": "person who raised the ticket", "who": "opened_by"},
      {"as": "service desk lead", "who": "EMP-3600"}],
     {"days": 14}),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}}
