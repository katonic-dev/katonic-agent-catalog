"""Seed of the publishing part of the service desk system: the rules of who decides on help pages, problem records and
incident updates, IT-AU-15 to IT-AU-17.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "sd_publishing_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("IT-AU-15", "A help page",
     "The knowledge manager publishes a how-to page.",
     "publish_help_page", ["publish"],
     [{"as": "knowledge manager", "who": "EMP-3611"}],
     None),
    ("IT-AU-16", "A problem record",
     "The problem manager opens a problem record, adds incidents to an open one, or decides that none "
     "is opened. (ITP-19) Where the problem rules are silent, the IT manager decides, and gives a reason.",
     "open_problem_record", ["open", "add", "none"],
     [{"as": "problem manager", "who": "EMP-3608"},
      {"as": "IT manager", "who": "EMP-3018", "when": "the problem rules are silent"}],
     None),
    ("IT-AU-17", "An update on a major incident",
     "The major incident manager who runs the incident sends the update to the people affected. "
     "(ITP-16)",
     "send_major_incident_update", ["send"],
     [{"as": "major incident manager of the incident", "who": "major_incident_manager_id"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}}
