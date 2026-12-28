"""Seed of the remediation part of the control testing system: the remediation rules RX-RA-1 to RX-RA-4, the remediation
actions of the issue tracker RXRA-1 to RXRA-17, and the weekly digests of a function's actions RXOD-6101 to RXOD-6106.

An issue, an incident or a risk is put right by remediation actions. The action agreed for an audit finding is held with
its closure request, in the internal audit system. Each action belongs to a function, has an owner and a due date, and
keeps the number of times its due date was moved. Each week the issue manager reads a digest of a function's open actions: those past due, with a reminder drafted for each owner, and those that meet the escalation
rule, for the head of function. Overdue Remediation Action Digest reads one digest with every open action measured.
The actions RXRA-13 to RXRA-17 and the digest RXOD-6106 are those the head of plant engineering decides on.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

ESCALATE_DAYS = 30
ESCALATE_MOVES = 2

RULES = [
    ("RX-RA-1", "Past due", "An open action past its due date is past due, and a reminder is drafted for its owner."),
    ("RX-RA-2", "Escalation", f"An action more than {ESCALATE_DAYS} days past due, or whose due date has moved "
     f"{ESCALATE_MOVES} times or more, meets the escalation rule. The head of function decides on escalation. An action "
     f"exactly {ESCALATE_DAYS} days past due does not meet it."),
    ("RX-RA-3", "Owner", "Where the owner of an action is not in the employee register, the reminder is drafted for the "
     "head of function."),
    ("RX-RA-4", "Not past due", "An open action not yet due is listed with no reminder. A closed action is left out."),
]

# action, function (department), title, raised from, owner, due (days before the company date; negative: not yet due),
# times the due date moved, closed (days before the company date) or None
ACTIONS = [
    ("RXRA-1", "DEP-11", "Check the vendor master file for a bank account held twice", "RXR-7", "EMP-3006", 12, 0, None),
    ("RXRA-2", "DEP-11", "Reconcile the suspense account each month end", "RXR-8", "EMP-3011", 45, 1, None),
    ("RXRA-3", "DEP-11", "Record the second signature on cash counts", "RXR-8", "EMP-3008", 20, 0, 10),
    ("RXRA-4", "DEP-13", "Disable leavers' accounts on their last working day", "RXR-16", "EMP-3019", -10, 2, None),
    ("RXRA-5", "DEP-13", "Test a restore of the finance system backup", "RXR-14", "EMP-2990", 5, 0, None),
    ("RXRA-6", "DEP-15", "Keep the guard check sheets at the night shift", "RXR-1", "EMP-3025", 18, 1, None),
    ("RXRA-7", "DEP-15", "Brief relief setters on clearing a jam", "RXI-1", "EMP-3024", 30, 0, None),
    ("RXRA-8", "DEP-14", "Approve a second source for galvanised coil", "RXR-12", "EMP-3021", 40, 0, None),
    ("RXRA-9", "DEP-14", "Add a conflict declaration to tender scoring", "RXR-13", "EMP-3022", -5, 0, None),
    ("RXRA-10", "DEP-18", "Inspect the racking in the second warehouse", "RXI-3", "EMP-3033", -14, 0, None),
    ("RXRA-11", "DEP-18", "Keep a tracker of forklift licence renewals", "RXJ-3", "EMP-3034", 70, 1, 60),
    ("RXRA-12", "DEP-18", "Mark the pedestrian routes in aisle 6", "RXI-3", "EMP-3035", -21, 1, None),
    ("RXRA-13", "DEP-17", "Fit a lockout point on press 3", "RXI-1", "EMP-3031", 12, 0, None),
    ("RXRA-14", "DEP-17", "Update the maintenance plan of the press line", "RXR-3", "EMP-3031", 10, 1, None),
    ("RXRA-15", "DEP-17", "Label the isolators of the presses", "RXI-1", "EMP-3031", 30, 0, None),
    ("RXRA-16", "DEP-17", "Replace the worn guard of press 5", "RXI-1", "EMP-3031", 31, 0, None),
    ("RXRA-17", "DEP-17", "Agree a maintenance window with production", "RXR-3", "EMP-3030", 5, 0, None),
]

# digest, function, opened days before the company date
DIGESTS = [
    ("RXOD-6101", "DEP-11", 0),
    ("RXOD-6102", "DEP-13", 0),
    ("RXOD-6103", "DEP-15", 0),
    ("RXOD-6104", "DEP-14", 0),
    ("RXOD-6105", "DEP-18", 0),
    ("RXOD-6106", "DEP-17", 0),
]
STATUS = "awaiting the issue manager"
ARRIVALS = [0, 2]


def digest_record(today: date, did, function, opened) -> dict:
    return {"id": did, "function_id": function, "opened_on": d_ago(today, opened), "status": STATUS}


def build(today: date) -> dict:
    return {
        "ct_remediation_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ct_remediation_actions": {
            a: {"id": a, "function_id": f, "title": t, "raised_from": src, "owner_id": o, "due_on": d_ago(today, due),
                "due_date_moves": moves, "closed_on": d_ago(today, cl) if cl is not None else None,
                "status": "closed" if cl is not None else "open"}
            for a, f, t, src, o, due, moves, cl in ACTIONS},
        "ct_action_digests": {r[0]: digest_record(today, *r) for r in DIGESTS},
    }


def counts(d: dict) -> dict:
    return {"remediation actions": len(d.get("ct_remediation_actions", {})),
            "action digests": len(d.get("ct_action_digests", {}))}


def _arrive(store, n: int):
    """A new weekly digest: the actions of a function on file, on the company date."""
    row = DIGESTS[ARRIVALS[n % len(ARRIVALS)]]
    did = f"RXOD-{6901 + n}"
    store.data["ct_action_digests"][did] = digest_record(store.settings.company_today, did, row[1], 0)
    return did, f"The weekly digest {did} of the remediation actions of {row[1]} was opened. It awaits the issue manager."


EVENTS = {"action-digest": _arrive}
