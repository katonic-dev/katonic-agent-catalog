"""Seed of the decisions part of the assets system: the rules of who decides in the assets system, IT-AU-31 to
IT-AU-33.

A rule names the change it is for, what is decided, each role that holds the decision and how the person is found
(systems/decisions.py reads it), and the figure it sets, if any. A role with `when` holds the decision only then. No
operation writes an employee id: it asks the rule. The agents' own rules are in other sets, and no agent reads these.
The records a change is tried on stand with their like, in the seed part that holds their set.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date

SET = "as_authority_rules"
FIELDS = ("id", "title", "words", "operation_id", "decision", "held_by", "limit")
RULES = [
    ("IT-AU-31", "An exception for a device",
     "The IT compliance lead approves or refuses an exception for a device out of compliance, with an "
     "end date at most 90 days ahead. (ITP-12)",
     "decide_device_exception", ["approve", "refuse"],
     [{"as": "IT compliance lead", "who": "EMP-3613"}],
     {"days": 90}),
    ("IT-AU-32", "A software renewal",
     "The contract owner decides whether a software contract is renewed or ended. A renewal that costs "
     "more for the new term than for the term before is approved by the IT finance manager as well. "
     "(ITP-14) The IT finance manager may refuse it, with a reason, and it goes back to the person who "
     "approved it first, who ends the contract or gives a reason to renew it again.",
     "decide_software_renewal", ["renew", "end", "refuse"],
     [{"as": "contract owner", "who": "contract_owner_id of as_software_renewal of product_id"},
      {"as": "IT finance manager", "who": "EMP-3614", "when": "the new term costs more"}],
     None),
    ("IT-AU-33", "A renewal after its notice date",
     "Once the notice date of a software contract has passed, the IT manager renews it or ends the "
     "contract, and gives a reason. For a new term the seats are not lowered; a contract that ends has no "
     "new term, so it may still be ended. The notice date itself is in time.",
     "decide_software_renewal", ["renew", "end"],
     [{"as": "IT manager", "who": "EMP-3018"}],
     None),
]


def build(today: date) -> dict:
    return {SET: {r[0]: dict(zip(FIELDS, deepcopy(r))) for r in RULES}}
