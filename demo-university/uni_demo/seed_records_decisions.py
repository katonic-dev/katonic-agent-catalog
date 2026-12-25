"""Seed of the student records decision rules RDR-1 to RDR-8: who makes each change, on which draft, and what stops it.

A rule that names who decides holds the roles for each operation under roles. The words and the figures are
read from here by the operations, so that a rule and what the service does cannot differ.

EVENTS holds the arrivals of the records system: kind -> maker, as in the other seed files.
"""

from __future__ import annotations

from datetime import date

from .seed_common import rule_rows

RULES = [
    ("RDR-1", "Who decides", "The extensions officer decides an extension request, the registry officer a module "
     "registration request, and the sponsor compliance officer records a report to the immigration authority.",
     {"roles": {"decide_extension_request": ["extensions officer"],
                "decide_module_registration": ["registry officer"],
                "record_sponsor_report": ["sponsor compliance officer"]}}),
    ("RDR-2", "The draft", "A decision on an extension request or a module registration request names the saved draft it "
     "follows by its version, and that draft agrees with the records at the time of the decision."),
    ("RDR-3", "Once", "A decision is made once. Asking for evidence is not a decision on the request."),
    ("RDR-4", "Granting an extension", "An extension is granted when every extension rule is met for the days granted. "
     "Fewer days than asked for may be granted, never more. On grounds the rules do not list, the extensions officer "
     "gives a reason."),
    ("RDR-5", "Refusing", "A refusal rests on a rule that is not met or that is silent. Missing evidence is asked for, and "
     "is no ground to refuse."),
    ("RDR-6", "A place on a module", "A registration takes one place on the module."),
    ("RDR-7", "A sponsor report", "A report to the immigration authority is recorded on the day it is made. One made after "
     "its deadline carries the reason it is late."),
    ("RDR-8", "A mark change", "The moderator of the module decides a mark change made after the moderation, and never the "
     "person who made the change."),
]


def build_records_decisions(today: date) -> dict:
    return {"rc_decision_rules": rule_rows(RULES)}


EVENTS: dict = {}
