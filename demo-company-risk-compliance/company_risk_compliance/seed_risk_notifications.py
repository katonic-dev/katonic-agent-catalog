"""Seed of the notifications part of the risk system: the notification rules RX-NP-1 to RX-NP-5, the notification rule
matrix RXNM-1 to RXNM-4 (one regime each, every one simulated: the regulators and laws of Meridia), and the incident
notification cases RXNC-9001 to RXNC-9008, each an incident reported from a department with the facts known so far.
RXNC-9006 to RXNC-9008 are the ones decide_regulator_notification is tried on.

When an incident is reported, the compliance officer must know quickly which regimes may need a notification, which
criteria the facts meet, the clock each runs from, and which facts are still missing. Incident Notification Readiness
Pack reads one case with every regime that may apply measured, and fills in each regulator's form from the facts. The
compliance officer decides whether to notify; nothing here notifies or sends.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("RX-NP-1", "The regimes", "Every regime of the matrix whose kinds of incident include one of the incident's kinds "
     "is looked at."),
    ("RX-NP-2", "Criteria met", "Where the facts held meet a regime's criteria, the pack says so, with the clock the "
     "regime runs from and when it runs out."),
    ("RX-NP-3", "Facts missing", "Where a fact the criteria turn on is not yet known and could change the answer, the "
     "pack lists it."),
    ("RX-NP-4", "The form", "The regulator's form is filled in from the facts held, and every field with no fact is left "
     "blank and named."),
    ("RX-NP-5", "No notification", "The compliance officer decides whether to notify. The pack sends nothing to any "
     "regulator."),
]
# regime, regulator, title, kinds of incident, clock words, form fields (label, fact)
MATRIX = [
    ("RXNM-1", "Meridia Data Protection Office", "Personal data breach", ["personal data"],
     "72 hours from the moment the company became aware",
     [("Nature of the breach", "title"), ("Records affected", "records_affected"),
      ("Likely effect on the people", "effect_on_people"), ("Measures taken", "measures")]),
    ("RXNM-2", "Meridia Financial Markets Board", "Major ICT incident", ["ict"],
     "4 hours from classification as major, and at the latest 24 hours from awareness",
     [("Service affected", "service"), ("Clients affected", "clients_affected_pct"),
      ("Duration", "duration_hours"), ("Data lost", "data_lost"),
      ("Economic impact", "economic_impact_usd"), ("Measures taken", "measures")]),
    ("RXNM-3", "Meridia Workplace Safety Inspectorate", "Reportable injury or dangerous occurrence", ["injury"],
     "10 days from the incident",
     [("What happened", "title"), ("Days off work", "injury_days_off"), ("Dangerous occurrence", "dangerous_occurrence"),
      ("Measures taken", "measures")]),
    ("RXNM-4", "Meridia Payment Systems Board", "Payment fraud loss", ["payment fraud"],
     "5 days from discovery",
     [("What happened", "title"), ("Loss in USD", "fraud_loss_usd"), ("Measures taken", "measures")]),
]
# The facts of the major ICT incident worksheet of RXNM-2: label, fact, test words
ICT_CRITERIA = [
    ("C1", "critical_service", "a critical service is affected"),
    ("C2", "clients_affected_pct", "10% of clients or more are affected"),
    ("C3", "duration_hours", "the incident lasts 24 hours or more"),
    ("C4", "data_lost", "data is lost"),
    ("C5", "economic_impact_usd", "the economic impact is USD 100,000 or more"),
    ("C6", "territories", "2 territories or more are affected"),
]

# case, department, owner, kinds, occurred / aware / classified (days ago, clock; classified may be None), facts
CASES = [
    ("RXNC-9001", "IT", "EMP-3018", ["ict", "personal data"], (1, "02:40"), (1, "13:40"), (0, "09:15"),
     {"title": "The finance system and the customer payment portal down after a failed storage upgrade",
      "service": "the customer payment portal", "critical_service": True, "clients_affected_pct": 12,
      "duration_hours": 30, "data_lost": False, "economic_impact_usd": 40000, "territories": 1,
      "personal_data": False, "measures": "Restored from the standby site; the upgrade rolled back"}),
    ("RXNC-9002", "Security", "EMP-3019", ["personal data"], (6, "22:05"), (2, "10:30"), None,
     {"title": "A leaver's account used to read customer records after the leaving day", "personal_data": True,
      "records_affected": 1840, "effect_on_people": None, "measures": "Account disabled; access logs kept"}),
    ("RXNC-9003", "Operations", "EMP-3024", ["injury"], (2, "13:20"), (2, "13:25"), None,
     {"title": "A press operator's arm caught while clearing a jam at press 2", "injury_days_off": 12,
      "dangerous_occurrence": False, "measures": "Press 2 stopped and locked out; guard checked"}),
    ("RXNC-9004", "Finance", "EMP-3003", ["payment fraud"], (9, "11:00"), (4, "15:45"), None,
     {"title": "A supplier payment sent to a bank account changed by a fraudulent email", "fraud_loss_usd": 38500,
      "measures": "Recall asked of the receiving bank; supplier bank details locked"}),
    ("RXNC-9005", "IT", "EMP-3018", ["ict", "personal data"], (1, "02:30"), (1, "03:10"), None,
     {"title": "The customer portal exposed other customers' order history after a release", "service":
      "the customer portal", "critical_service": True, "clients_affected_pct": None, "duration_hours": 26,
      "data_lost": None, "economic_impact_usd": None, "territories": 1, "personal_data": True,
      "records_affected": 620, "effect_on_people": "Names, addresses and orders seen by other customers",
      "measures": "Release rolled back; affected customers listed"}),
    ("RXNC-9006", "Finance", "EMP-3003", ["payment fraud"], (6, "09:30"), (5, "11:00"), None,
     {"title": "A customer refund paid twice to an account opened in a false name", "fraud_loss_usd": 50000,
      "measures": "Second payment recalled; the account blocked"}),
    ("RXNC-9007", "Customer service", "EMP-3043", ["personal data"], (4, "16:00"), (3, "10:00"), None,
     {"title": "An order export sent to the wrong customer", "personal_data": True, "records_affected": 85,
      "effect_on_people": "Names and addresses seen by one other customer",
      "measures": "The customer confirmed the file is deleted"}),
    ("RXNC-9008", "Finance", "EMP-3003", ["personal data", "payment fraud"], (2, "14:00"), (1, "09:00"), None,
     {"title": "A payslip file opened from a false mail, and one payment changed", "personal_data": True,
      "records_affected": 14, "effect_on_people": None, "fraud_loss_usd": 49999,
      "measures": "Password changed; the bank told"}),
]
STATUS = "awaiting the compliance officer"
ARRIVALS = [2, 1]


def case_record(today: date, cid, department, owner, kinds, occurred, aware, classified, facts) -> dict:
    return {"id": cid, "department": department, "owner_id": owner, "kinds": list(kinds),
            "occurred_at": at(today, *occurred), "aware_at": at(today, *aware),
            "classified_at": at(today, *classified) if classified else None, "facts": dict(facts), "status": STATUS}


def build(today: date) -> dict:
    return {
        "rk_notification_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rk_notification_matrix": {m: {"id": m, "regulator": r, "title": t, "kinds": list(k), "clock": c,
                                       "form_fields": [{"label": lb, "fact": f} for lb, f in fields]}
                                   for m, r, t, k, c, fields in MATRIX},
        "rk_notification_cases": {c[0]: case_record(today, *c) for c in CASES},
    }


def counts(d: dict) -> dict:
    return {"incident notification cases": len(d.get("rk_notification_cases", {}))}


def _arrive(store, n: int):
    """A new incident reported: one on file, reported again."""
    row = CASES[ARRIVALS[n % len(ARRIVALS)]]
    cid = f"RXNC-{9901 + n}"
    store.data["rk_notification_cases"][cid] = case_record(store.settings.company_today, cid, *row[1:])
    return cid, f"{row[1]} reported an incident, in {cid}. It awaits the compliance officer."


EVENTS = {"incident-reported": _arrive}
