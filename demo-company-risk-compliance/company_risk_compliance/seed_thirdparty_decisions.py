"""Seed of the decisions part of the third-party risk system: the rules of who decides, RX-AU-41 to RX-AU-45.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "tp_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("RX-AU-41", "An intake request",
     "The third-party risk analyst accepts a third party at tier 2 or tier 3, or refuses the request.",
     "decide_intake_request", ["accept", "refuse"],
     [{"as": "third-party risk analyst", "who": "EMP-3689"}],
     None),
    ("RX-AU-42", "An intake request at tier 1",
     "The third-party risk manager accepts a third party at tier 1.",
     "decide_intake_request", ["accept"],
     [{"as": "third-party risk manager", "who": "EMP-3688"}],
     None),
    ("RX-AU-43", "The tier of a third party",
     "A third party is accepted at tier 1 where the company's operations stop if its service stops. One that "
     "holds personal data, has access to a system of the company, or is expected to cost USD 50,000 or more in a "
     "year is never accepted at tier 3. (RX-TI-1, RX-TI-2, RX-TI-3, RX-TI-4)",
     "decide_intake_request", ["accept"],
     [{"as": "third-party risk analyst", "who": "EMP-3689"},
      {"as": "third-party risk manager", "who": "EMP-3688", "when": "the tier is tier 1"}],
     {"usd": 50000}),
    ("RX-AU-44", "The rating of a third party",
     "The third-party risk analyst rates a third party of tier 2 or tier 3 on its due diligence file.",
     "rate_third_party", ["satisfactory", "satisfactory with actions", "not satisfactory"],
     [{"as": "third-party risk analyst", "who": "EMP-3689"}],
     None),
    ("RX-AU-45", "The rating of a third party at tier 1",
     "The third-party risk manager rates a third party of tier 1 on its due diligence file.",
     "rate_third_party", ["satisfactory", "satisfactory with actions", "not satisfactory"],
     [{"as": "third-party risk manager", "who": "EMP-3688"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}}
