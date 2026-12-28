"""Seed of the intake part of the third-party risk system: the questions and checks of the inherent risk questionnaire
RX-TI-1 to RX-TI-8, the services the company's third parties provide now, RXSV-1 to RXSV-6, and the requests for a new
third party RXN-2101 to RXN-2110. RXN-2106 to RXN-2110 are the ones decide_intake_request is tried on.

A member of staff who wants a new third party raises an intake request: the vendor, its number in the company registry,
the service and its category, and the answers to the intake form. The third-party risk analyst pre-screens it: the
inherent risk questionnaire is filled in from the request, and the vendor master and the current services are checked
for the same vendor or the same service. Third-Party Intake Pre-Screen reads one request with every question and check
measured. The analyst sets the tier.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

SPEND_LINE = 50000

RULES = [
    ("RX-TI-1", "Personal data", "Will the third party hold or see personal data of the company's staff or customers?"),
    ("RX-TI-2", "Access to the company's systems", "Will the third party have access to a system of the company?"),
    ("RX-TI-3", "A critical operation", "Would the company's operations stop if the service stopped?"),
    ("RX-TI-4", "Spend in a year", f"What does the company expect to spend with the third party in a year, and is it at "
     f"or above USD {SPEND_LINE:,}? A spend of exactly USD {SPEND_LINE:,} is at or above it."),
    ("RX-TI-5", "Where it is delivered from", "From where will the service be delivered?"),
    ("RX-TI-6", "Subcontractors", "Will the third party use subcontractors to deliver the service?"),
    ("RX-TI-7", "Already a vendor", "Does the vendor master hold a third party with the same company number or the same "
     "name? A shared word in a name is not the same name."),
    ("RX-TI-8", "Already a service", "Does a third party already provide a service in the same category?"),
]

# service, third party, the service, its category
SERVICES = [
    ("RXSV-1", "RXV-1", "supply of galvanised steel coil", "raw materials"),
    ("RXSV-2", "RXV-2", "payroll processing", "payroll services"),
    ("RXSV-3", "RXV-3", "hosting of the finance system", "data centre hosting"),
    ("RXSV-4", "RXV-4", "road haulage between Northgate and Ferry Row", "road haulage"),
    ("RXSV-5", "RXV-5", "office cleaning at Northgate", "cleaning"),
    ("RXSV-6", "RXV-6", "galvanising of fittings", "metal finishing"),
]

ANSWERS = ("personal_data", "system_access", "critical_operation", "annual_spend_usd", "delivered_from",
           "subcontractors")

# request, raised days before the company date, requester, department, vendor, company number, service, category,
# the answers in the order of ANSWERS (None: not answered)
REQUESTS = [
    ("RXN-2101", 2, "EMP-3036", "DEP-19", "Saltmarsh Signage Works", "51120874", "printing the livery of the delivery vans",
     "signage and print",
     ("no", "no", "no; the vans can run without new livery for a month", 18000,
      "the supplier's own works at Marlow Reach", "none")),
    ("RXN-2102", 3, "EMP-3033", "DEP-18", "Brindlecombe Freight", "48213307", "night trunking of pallets to Port Ilvane",
     "road haulage",
     ("yes: the names and mobile numbers of the drivers on the routes", "no", "yes; the deliveries to Port Ilvane stop", 120000,
      "the supplier's depot at Ferry Row", "none")),
    ("RXN-2103", 1, "EMP-3018", "DEP-13", "Kestrel Point Hosting", "60331492", "hosting of the warehouse management system",
     "data centre hosting",
     ("yes: the names of warehouse staff who sign in", "yes: the warehouse management system", "yes; the warehouse "
      "cannot pick orders", 64000, "two data centres in Meridia", "the supplier's own network engineers only")),
    ("RXN-2104", 4, "EMP-3015", "DEP-12", "Larkhollow Learning", "38842210", "online safety training for the plant",
     "training",
     (None, "no; the HR officer enrols the staff on the supplier's own site", "no", 50000,
      "online, from the supplier's offices at Marlow Reach",
      None)),
    ("RXN-2105", 2, "EMP-3300", "DEP-14", "Corvane Precision Tools", "72019953", "regrinding of the press tools",
     "tooling services",
     ("no", "no", "no; the press shop holds a second set of tools", 26500, "the supplier's works at Northgate", "none")),
    ("RXN-2106", 2, "EMP-3050", "DEP-23", "Marram Access Platforms", "70318845",
     "hire of access platforms for service visits", "plant hire",
     ("no", "no", "no; visits can be moved by a week", 49999, "the supplier's yard at Marlow Reach", "none")),
    ("RXN-2107", 2, "EMP-3050", "DEP-23", "Sedgeley Visit Diaries", "70455120", "a diary app for the field technicians",
     "field software",
     ("yes: the technicians' names and routes", "yes: the service planning system", "no; the paper diary is kept", 50000,
      "one data centre in Meridia", "none")),
    ("RXN-2108", 1, "EMP-3689", "DEP-25", "Lantern Row Research", "70512276", "company ownership searches",
     "research services", ("no", "no", "no", 9000, "online, from the supplier's office in Meridia", "none")),
    ("RXN-2109", 1, "EMP-3030", "DEP-17", "Copperline Window Care", "70620931", "window cleaning of the plant", "cleaning",
     ("no", "no", "no", 12000, "the supplier's depot at Northgate", "none")),
    ("RXN-2110", 1, "EMP-3030", "DEP-17", "Fenwater Calibration", "70733458", "calibration of the torque tools",
     "calibration", ("no", "no", "yes; final inspection stops", 21000, "the supplier's laboratory at Northgate", None)),
]
STATUS = "awaiting the third-party risk analyst"
ARRIVALS = [0, 3]


def request_record(today: date, rid, raised, requester, department, vendor, number, service, category, answers) -> dict:
    return {"id": rid, "raised_on": d_ago(today, raised), "requester_id": requester, "department_id": department,
            "vendor_name": vendor, "company_number": number, "service": service, "category": category,
            "answers": dict(zip(ANSWERS, answers)), "status": STATUS}


def build(today: date) -> dict:
    return {
        "tp_intake_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "tp_services": {i: {"id": i, "third_party_id": tp, "service": s, "category": c} for i, tp, s, c in SERVICES},
        "tp_intake_requests": {r[0]: request_record(today, *r) for r in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"intake requests": len(d.get("tp_intake_requests", {}))}


def _arrive(store, n: int):
    """A new intake request: one of the requests on file, raised again."""
    row = REQUESTS[ARRIVALS[n % len(ARRIVALS)]]
    rid = f"RXN-{2901 + n}"
    store.data["tp_intake_requests"][rid] = request_record(store.settings.company_today, rid, 0, *row[2:])
    return rid, f"An intake request, {rid}, was raised for a new third party, {row[4]}. It awaits the third-party risk analyst."


EVENTS = {"intake-request": _arrive}
