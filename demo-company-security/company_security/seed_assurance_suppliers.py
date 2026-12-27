"""Seed of the supplier part of security assurance: the supplier evidence rules SE-SE-1 to SE-SE-6 and the evidence sets
SESE-9701 and up.

A supplier that handles the company's data sends its security evidence each year: an independent assurance report with
the period it covers, its scope and the exceptions the auditor noted, a security certificate, and the summary of a
penetration test. An evidence set holds what was received. Supplier Security Evidence Review reads one set: a model
picks, from the services the company buys, the one the report's scope excludes, and from the control areas, the one the
auditor noted an exception in; the system checks the periods and writes the follow-up questions.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

CURRENT_DAYS = 365
AREAS = ("access control", "change management", "backup", "incident response", "physical security")
RULES = [
    ("SE-SE-1", "Assurance report period", f"The report is current while its period ended in the {CURRENT_DAYS} days "
     "before the day of the review."),
    ("SE-SE-2", "Certificate", "The security certificate is current to the day it is valid to. No certificate held is "
     "a gap."),
    ("SE-SE-3", "Penetration test", f"The test summary is current while the test was made in the {CURRENT_DAYS} days "
     "before the day of the review. A high finding still open is a gap."),
    ("SE-SE-4", "Scope exclusion", "The one service the company buys that the report's scope says it excludes, or "
     "none stated."),
    ("SE-SE-5", "Exception noted", "The one control area the auditor noted an exception in, or none stated."),
    ("SE-SE-6", "Follow-up questions", "One standard question to the supplier for each out-of-date period, gap, scope "
     "exclusion and exception above."),
]

# evidence set: id, supplier, services bought, report period ended (days ago), certificate valid to (days ago; negative
# is ahead; None is none held), test made (days ago), high findings open, the report's scope, the auditor's exceptions
SETS = [
    ("SESE-9701", "Brenmoor Hosting", ["managed hosting", "managed backup"], 120, -200, 90, 0,
     "This report covers the managed hosting service delivered from the Eastfield and Carrow data centres. The "
     "managed backup service was moved to a subcontractor during the period and is excluded from this report.",
     "No exceptions were noted in the controls tested."),
    ("SESE-9702", "Pellan Payroll Services", ["payroll processing"], 365, 20, 400, 0,
     "This report covers the payroll processing service and the systems that support it.",
     "One exception was noted. For three of forty leavers sampled, access was removed more than five days after the "
     "leaving date."),
    ("SESE-9703", "Kittering Print", ["document printing and mailing"], 60, -150, 30, 0,
     "This report covers the document printing and mailing service at the Kittering works.",
     "No exceptions were noted in the controls tested."),
    ("SESE-9704", "Tolland Courier", ["parcel delivery", "delivery tracking"], 366, -90, 100, 2,
     "This report covers the parcel delivery service and the delivery tracking service.",
     "Exceptions were noted in change management. Two of twenty-five changes sampled had no recorded approval."),
    # the records the changes are tried on (scenarios/assurance-decisions.md)
    ("SESE-9705", "Harrowby Translation", ["document translation"], 365, 0, 365, 0,
     "This report covers the document translation service at the Harrowby office.",
     "No exceptions were noted in the controls tested."),
    ("SESE-9706", "Selwick Archiving", ["records archiving"], 40, None, 60, 1,
     "This report covers the records archiving service at the Selwick store.",
     "No exceptions were noted in the controls tested."),
]


def set_record(today: date, sid, supplier, services, report_end, cert_to, test_on, open_high, scope, exceptions) -> dict:
    return {"id": sid, "supplier": supplier, "services_bought": list(services), "reviewer_id": "EMP-3710",
            "report_period_to": d_ago(today, report_end),
            "certificate_valid_to": None if cert_to is None else d_ago(today, cert_to),
            "test_made_on": d_ago(today, test_on), "test_high_findings_open": open_high,
            "report_scope": scope, "report_exceptions": exceptions, "status": "received, review awaited"}


def build(today: date) -> dict:
    return {
        "sa_supplier_evidence_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "sa_supplier_evidence": {s[0]: set_record(today, *s) for s in SETS},
    }


def counts(d: dict) -> dict:
    return {"supplier evidence sets": len(d.get("sa_supplier_evidence", {}))}


def _arrive(store, n: int):
    """A supplier's evidence arrives: the set of SESE-9703 again, under a new id."""
    sid = f"SESE-{9791 + n}"
    store.data["sa_supplier_evidence"][sid] = set_record(store.settings.company_today, *((sid,) + SETS[2][1:]))
    return sid, f"A supplier's security evidence arrives and is held as {sid}. Its review is awaited."


EVENTS = {"supplier-evidence-received": _arrive}
