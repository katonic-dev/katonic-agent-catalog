"""Seed of the EHS system, the company's environment, health and safety records: the safety incident reports SIR-2101 to
SIR-2105 (SIR-2199 is not held) with their witness statements and the reports made to the regulator, and the incident
rules SI-1 to SI-6. The arrival safety-incident-reported adds a report from SIR-2170.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, first_free, long_date
from .seed_ehs_decisions import EVENTS as DECISION_EVENTS, build_decisions

SI_RULES = [
    ("SI-1", "Reported in time",
     "An incident is reported within 24 hours of the time it happened; exactly 24 hours is in time. Later is late."),
    ("SI-2", "Reportable to the regulator",
     "An injury with more than 7 days lost, or a dangerous occurrence, is reportable; exactly 7 days lost is not. An injury "
     "with 7 days lost or fewer, or a near miss, is not reportable. An injury with no days lost recorded cannot be told."),
    ("SI-3", "The regulator's report",
     "A reportable incident is reported to the regulator within 15 days of the day it happened. A report on file is filed. "
     "Without one, it is due up to and on the fifteenth day, and overdue after it."),
    ("SI-4", "Witness statements",
     "An injury or a dangerous occurrence has at least one witness statement on file. A near miss needs none."),
    ("SI-5", "Immediate actions",
     "The immediate actions taken are recorded on the report."),
    ("SI-6", "The proposal",
     "Any regulator's report overdue: a regulator report overdue. Otherwise days lost that cannot be told: cannot tell. "
     "Otherwise a regulator's report due: a regulator report to file by its due date. Otherwise reported late, or a "
     "statement or the immediate actions missing: report incomplete. Otherwise report complete. The safety manager "
     "decides what is reported to the regulator and when; the review files nothing."),
]
REGULATOR_DAYS = 15
KINDS = ("injury", "dangerous occurrence", "near miss")


def incidents(today: date) -> list[dict]:
    def sir(iid, kind, line, occurred, reported, title, injured=None, days_lost=None, actions="", words="", by="EMP-403",
            statements=(), regulator=None):
        return {"id": iid, "kind": kind, "line_id": line, "occurred_at": occurred, "reported_at": reported, "title": title,
                "injured_person": injured, "days_lost": days_lost, "immediate_actions": actions, "account": words,
                "reported_by": by, "statements": list(statements), "regulator_report": regulator, "status": "open"}
    return [
        sir("SIR-2101", "injury", "LN-12", at(today, 12, "10:20"), at(today, 12, "13:05"),
            "Hand cut on the impeller edge", injured="EMP-423", days_lost=7,
            actions="Wound dressed by the first aider; cut-resistant gloves issued to the bench.",
            words="Lifting an impeller from the tote, the edge caught the back of my hand.", by="EMP-403",
            statements=[{"id": "WST-2201", "by": "EMP-424", "taken_on": d_ago(today, 12)}]),
        sir("SIR-2102", "injury", "LN-11", at(today, 20, "14:40"), at(today, 20, "16:00"),
            "Wrist fractured in a fall at the lathe", injured="EMP-422", days_lost=12,
            actions="First aid given and the person taken to hospital; the spilt coolant cleaned and the area barriered.",
            words="Slipped on coolant by the lathe and put my hand out.", by="EMP-404",
            statements=[{"id": "WST-2202", "by": "EMP-420", "taken_on": d_ago(today, 19)}]),
        sir("SIR-2103", "injury", "LN-21", at(today, 6, "09:15"), at(today, 6, "11:30"),
            "Back strain lifting a compound bale", injured="EMP-427", days_lost=None,
            actions="Bale lifting moved to the hoist; manual handling check booked.",
            words="Twisted when lifting a bale onto the mixer table.", by="EMP-405",
            statements=[{"id": "WST-2203", "by": "EMP-428", "taken_on": d_ago(today, 6)}]),
        sir("SIR-2104", "dangerous occurrence", "LN-13", at(today, 4, "15:50"), at(today, 3, "15:50"),
            "Test rig hose burst at test pressure", actions="Rig isolated and locked off; hoses on both rigs quarantined.",
            words="The supply hose to the rig burst at 16 bar; nobody was standing at the rig.", by="EMP-403",
            statements=[{"id": "WST-2204", "by": "EMP-425", "taken_on": d_ago(today, 3)}]),
        sir("SIR-2105", "near miss", "LN-22", at(today, 8, "07:30"), at(today, 7, "13:30"),
            "Pallet slid off the forks near the valve bench", actions="",
            words="A pallet of valve bodies slid off the forks as the truck turned; nobody was hit.", by="EMP-405"),
    ]


def build_ehs(today: date) -> dict:
    data = {
        "ehs_si_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in SI_RULES},
        "ehs_incidents": {x["id"]: x for x in incidents(today)},
    }
    for name, records in build_decisions(today).items():  # it may add records to a set made above
        data.setdefault(name, {}).update(records)
    return data


def counts(d: dict) -> dict:
    return {"safety incident reports open": sum(1 for x in d.get("ehs_incidents", {}).values() if x["status"] == "open")}


SIR_TEMPLATES = [
    ("near miss", "LN-11", "Swarf guard left open on the lathe", "Guard closed and the interlock checked.",
     "The swarf guard was found open with the spindle running; nobody was near it."),
    ("injury", "LN-22", "Finger pinched in the valve assembly press", "First aid given; the press guard adjusted.",
     "My finger was caught as the press closed on a valve body."),
]


def incident_reported(store, n: int):
    """A safety incident is reported: SIR-2170 onward, from the two templates in turn, reported an hour after it happened."""
    today = store.settings.plant_today
    kind, line, title, actions, words = SIR_TEMPLATES[n % len(SIR_TEMPLATES)]
    iid = f"SIR-{first_free(store.data['ehs_incidents'], 'SIR-', 2170, passed_over=(2199,))}"
    store.data["ehs_incidents"][iid] = {
        "id": iid, "kind": kind, "line_id": line, "occurred_at": at(today, 0, "08:00"), "reported_at": at(today, 0, "09:00"),
        "title": title, "injured_person": "EMP-431" if kind == "injury" else None, "days_lost": 0 if kind == "injury" else None,
        "immediate_actions": actions, "account": words, "reported_by": "EMP-405", "statements": [],
        "regulator_report": None, "status": "open"}
    return iid, f"Safety incident {iid} is reported on {long_date(d_ago(today, 0))}: {title}."


EVENTS = {"safety-incident-reported": incident_reported, **DECISION_EVENTS}
