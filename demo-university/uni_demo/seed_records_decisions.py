"""Seed of the student records decision rules RDR-1 to RDR-8: who makes each change, on which draft, and what stops it.

A rule that names who decides holds the roles for each operation under roles. The words and the figures are
read from here by the operations, so that a rule and what the service does cannot differ.

EVENTS holds the arrivals of the records system: kind -> maker, as in the other seed files.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, rule_rows
from .seed_extensions import RECEIVED, WAITING

RULES = [
    ("RDR-1", "Who decides", "The extensions officer decides an extension request, the registry officer a module "
     "registration request, and the sponsor compliance officer records a report to the immigration authority.",
     {"roles": {"decide_extension_request": ["extensions officer"],
                "decide_module_registration": ["registry officer"],
                "record_sponsor_report": ["sponsor compliance officer"]}}),
    ("RDR-2", "The draft", "A decision on an extension request or a module registration request, and a request for "
     "evidence, name the saved draft they follow by its version, and that draft agrees with the records at that time."),
    ("RDR-3", "Once", "A decision is made once. Asking for evidence is not a decision on the request, and "
     "is done once as well."),
    ("RDR-4", "Granting an extension", "An extension is granted when every extension rule is met for the days granted. "
     "Fewer days than asked for may be granted, never more. On grounds the rules do not list, the extensions officer "
     "gives a reason."),
    ("RDR-5", "Refusing", "A refusal rests on a rule that is not met or that is silent, and gives a reason. Missing "
     "evidence is asked for and a mark not yet confirmed is awaited: neither is a ground to refuse."),
    ("RDR-6", "A place on a module", "A student is registered when every registration rule is met. A registration takes one "
     "place on the module and puts the module in the student's timetable."),
    ("RDR-7", "A sponsor report", "A report to the immigration authority is recorded on the day it is made. One made after "
     "its deadline carries the reason it is late."),
    ("RDR-8", "A mark change", "The moderator of the module, and never the person who made the change, accepts or reverses, with "
     "a reason, a mark change made on the day of the moderation or later. A reversal puts the earlier mark back."),
]


def build_records_decisions(today: date) -> dict:
    return {"rc_decision_rules": rule_rows(RULES)}


# ------------------------------------------------------------------ the arrival
# The evidence that arrives, in turn: the request, the evidence, and the time of day it is received.
ARRIVING = [("EXR-5403", "a medical note", "11:20"), ("EXR-5405", "a letter from the family doctor", "14:05")]


def _new_evidence(store, n: int):
    """Evidence for an extension request: first the medical note EXR-5403 lacks, then a second letter for EXR-5405, whose
    grounds the rules do not list. After these two, a further copy of one of them in turn. A request that waits for the
    evidence awaits a decision again; one already decided keeps its decision."""
    ident, what, clock = ARRIVING[n % len(ARRIVING)]
    request = store.data["rc_extension_requests"][ident]
    copy = what in request["evidence_attached"]
    if not copy:
        request["evidence_attached"].append(what)
    request.setdefault("evidence_received", []).append(
        {"what": f"a further copy of {what}" if copy else what,
         "received_at": at(store.settings.university_today, 0, clock)})
    if request["status"] == WAITING:
        request["status"] = RECEIVED
    return ident, (f"Evidence was received for the extension request {ident} of {request['student_id']}: "
                   f"{'a further copy of ' if copy else ''}{what}. Check it.")


EVENTS: dict = {"extension-evidence-received": _new_evidence}
