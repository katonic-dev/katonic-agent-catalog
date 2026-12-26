"""Seed of the decisions part of the mail protection system: the rules of who decides, SE-AU-51 and SE-AU-52.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "ml_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("SE-AU-51", "The verdict on a reported email",
     "A security analyst or a senior security analyst confirms the verdict on a reported email.",
     "confirm_email_verdict", ["phishing", "spam", "safe", "simulation"],
     [{"as": "security analyst", "who": "title security analyst"},
      {"as": "senior security analyst", "who": "title senior security analyst"}],
     None),
    ("SE-AU-52", "The replies to the people who reported",
     "The analyst who confirmed the verdict sends the replies to the people who reported the email.",
     "send_reporter_replies", ["send"],
     [{"as": "analyst who confirmed the verdict", "who": "confirmed_by"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, r)) for r in deepcopy(RULES)}}
