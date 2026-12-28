"""Seed of the closure part of the internal audit system: the closure rules RX-FC-1 to RX-FC-4, and the closure requests
RXFC-9501 to RXFC-9508, each for a finding of the findings part, with the parts of the agreed action and the evidence the
action owner submitted. An action is agreed on or after the day of the management response to its finding. RXFC-9507 is
for RXF-7103, which has no management response on file. RXFC-9506 to RXFC-9508 are the cases of the change
decide_finding_closure (systems/audit_decisions.py), and no agent's tests read them.

When an action owner says an agreed action is done, they submit evidence and ask for the finding to be closed. The
auditor checks the evidence against each part of the agreed action. Finding Closure Evidence Pack reads one request
with every part measured. The auditor confirms implementation; no read and no pack closes a finding.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-FC-1", "Each part evidenced", "Each part of the agreed action has at least one item of evidence set against it."),
    ("RX-FC-2", "After the agreement", "Evidence dated before the day the action was agreed does not show the action was "
     "done, and is listed as such."),
    ("RX-FC-3", "No evidence", "A part with no evidence set against it is listed, for the action owner."),
    ("RX-FC-4", "No closure", "The pack sets evidence against the action. The auditor confirms implementation and closes "
     "the finding."),
]

# request, finding, action owner, agreed (days before the company date), parts (label, words), evidence (label, title,
# dated days before, parts it is set against)
REQUESTS = [
    ("RXFC-9501", "RXF-7101", "EMP-3006", 60,
     [("P1", "Add the call-back step to the cover checklist"), ("P2", "Brief the cover clerks on the call-back record")],
     [("E1", "Cover checklist, version 3, with the call-back step", 20, ["P1"]),
      ("E2", "Briefing attendance sheet of the cover clerks", 15, ["P2"])]),
    ("RXFC-9502", "RXF-7102", "EMP-3017", 50,
     [("P1", "Remove the approval role from the people who key changes"),
      ("P2", "Report each month on any person holding both roles")],
     [("E1", "Role listing of the payroll system after the change", 10, ["P1"])]),
    ("RXFC-9503", "RXF-7104", "EMP-3033", 40,
     [("P1", "Hold write-offs pending until approved"), ("P2", "Train the count team on the pending state")],
     [("E1", "Screen print of the pending state in the stock system", 55, ["P1"]),
      ("E2", "Training record of the count team", 12, ["P2"])]),
    ("RXFC-9504", "RXF-7105", "EMP-3036", 35,
     [("P1", "Brief relief drivers on the checks at induction"), ("P2", "Keep check sheets in each van")],
     [("E1", "Induction checklist with the vehicle check section", 14, ["P1"]),
      ("E2", "Photographs of the check sheet holders in the vans", 9, ["P2"]),
      ("E3", "Check sheets for the last four weeks", 3, ["P2"])]),
    ("RXFC-9505", "RXF-7102", "EMP-3018", 45,
     [("P1", "Split the keying role and the approval role in the payroll system"),
      ("P2", "Block any request that would give one person both roles")],
     [("E1", "Email from the payroll team asking for the two roles to be split", 70, ["P1"])]),
    ("RXFC-9506", "RXF-7105", "EMP-3036", 35,
     [("P1", "Brief relief drivers on the checks at induction"), ("P2", "Keep check sheets in each van")],
     [("E1", "Induction checklist with the vehicle check section, signed", 35, ["P1"]),
      ("E2", "Check sheets of all vans for the last six weeks", 2, ["P2"])]),
    ("RXFC-9507", "RXF-7103", "EMP-3018", 45,
     [("P1", "Send the leaver list daily instead of weekly"),
      ("P2", "Compare the list with the enabled accounts each day")],
     [("E1", "Daily leaver lists of the last two weeks", 4, ["P1"]),
      ("E2", "Daily comparisons of the last two weeks, signed", 3, ["P2"])]),
    ("RXFC-9508", "RXF-7102", "EMP-3017", 50,
     [("P1", "Remove the approval role from the people who key changes"),
      ("P2", "Report each month on any person holding both roles")],
     [("E1", "Role listing of the payroll system after the change", 10, ["P1"]),
      ("E2", "First monthly report on the roles", 51, ["P2"])]),
]
STATUS = "awaiting the auditor"
ARRIVALS = [0, 3]


def request_record(today: date, rid, finding, owner, agreed, parts, evidence) -> dict:
    return {"id": rid, "finding_id": finding, "action_owner_id": owner, "agreed_on": d_ago(today, agreed),
            "parts": [{"label": lb, "words": w} for lb, w in parts],
            "evidence": [{"label": lb, "title": t, "dated": d_ago(today, n), "parts": list(p)} for lb, t, n, p in evidence],
            "status": STATUS}


def build(today: date) -> dict:
    return {
        "au_closure_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "au_closure_requests": {r[0]: request_record(today, *r) for r in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"closure requests": len(d.get("au_closure_requests", {}))}


def _arrive(store, n: int):
    """A new closure request: one on file, submitted again."""
    row = REQUESTS[ARRIVALS[n % len(ARRIVALS)]]
    rid = f"RXFC-{9901 + n}"
    store.data["au_closure_requests"][rid] = request_record(store.settings.company_today, rid, *row[1:])
    return rid, f"The action owner asked for the finding {row[1]} to be closed, in {rid}. It awaits the auditor."


EVENTS = {"closure-request": _arrive}
