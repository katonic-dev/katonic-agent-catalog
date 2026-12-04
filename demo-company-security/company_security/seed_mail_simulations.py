"""Seed of the simulation part of the mail security system: the simulation rules SE-PS-1 to SE-PS-5, the closed
phishing simulations SEPZ-21 and up and their results by department, SESM-2101 and up.

A phishing simulation is a harmless mail the awareness officer sends to staff to see who clicks and who reports. The
system keeps the results by department only: how many mails were delivered, how many recipients clicked the link, how
many entered a password on the practice page, and how many reported the mail. No result names a person. Phishing
Simulation Results Summary reads one simulation with each department measured.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

SMALL = 5
CLICK_LIMIT = 20.0
REPORT_FLOOR = 30.0
RULES = [
    ("SE-PS-1", "By department", "Results are given by department. No individual is listed."),
    ("SE-PS-2", "Small departments", "A department with fewer than 5 recipients is merged with the other small ones "
     "into one line, so that no person can be read from the figures. A department with exactly 5 is shown on its own."),
    ("SE-PS-3", "Credential session", "Where a recipient entered a password on the practice page, the department is "
     "proposed the credential session."),
    ("SE-PS-4", "Short course", "Where 20% of recipients or more clicked, the department is proposed the short "
     "course. Exactly 20% counts."),
    ("SE-PS-5", "Report reminder", "Where fewer than 30% of recipients reported the mail, the department is proposed "
     "the reminder on the report button. Exactly 30% is enough."),
]

# simulation: id, name, sent (days ago), closed (days ago), results
SIMULATIONS = [
    ("SEPZ-21", "Invoice query exercise", 24, 17,
     ["SESM-2101", "SESM-2102", "SESM-2103", "SESM-2104", "SESM-2105", "SESM-2106"]),
    ("SEPZ-22", "Parcel notice exercise", 17, 10, ["SESM-2201", "SESM-2202", "SESM-2203"]),
    ("SEPZ-23", "Password expiry exercise", 10, 3, ["SESM-2301", "SESM-2302"]),
]

# result: id, department, delivered, clicked, entered a password, reported
RESULTS = [
    ("SESM-2101", "DEP-11", 20, 4, 0, 9),
    ("SESM-2102", "DEP-20", 25, 8, 3, 5),
    ("SESM-2103", "DEP-15", 30, 3, 0, 6),
    ("SESM-2104", "DEP-16", 4, 2, 0, 1),
    ("SESM-2105", "DEP-14", 3, 0, 0, 2),
    ("SESM-2106", "DEP-12", 5, 0, 0, 3),
    ("SESM-2201", "DEP-18", 18, 1, 0, 9),
    ("SESM-2202", "DEP-19", 12, 2, 0, 4),
    ("SESM-2203", "DEP-21", 10, 1, 0, 3),
    ("SESM-2301", "DEP-13", 8, 0, 0, 7),
    ("SESM-2302", "DEP-22", 16, 5, 0, 2),
]
OWNER = "EMP-3711"


def simulation_record(today: date, sid, name, sent, closed, results) -> dict:
    return {"id": sid, "name": name, "sent_on": d_ago(today, sent), "closed_on": d_ago(today, closed),
            "owner_id": OWNER, "result_ids": list(results), "status": "closed"}


def build(today: date) -> dict:
    return {
        "ml_simulation_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ml_simulations": {s[0]: simulation_record(today, *s) for s in SIMULATIONS},
        "ml_simulation_results": {r: {"id": r, "department_id": dep, "delivered": n, "clicked": c,
                                      "entered_a_password": e, "reported": rep}
                                  for r, dep, n, c, e, rep in RESULTS},
    }


def counts(d: dict) -> dict:
    return {"simulations": len(d.get("ml_simulations", {})),
            "simulation results": len(d.get("ml_simulation_results", {}))}


def _arrive(store, n: int):
    """A simulation closes: a second record of the parcel notice exercise, with the same results."""
    sid = f"SEPZ-{91 + n}"
    store.data["ml_simulations"][sid] = simulation_record(store.settings.company_today, sid,
                                                          "Parcel notice exercise, second record", 17, 10,
                                                          ["SESM-2201", "SESM-2202", "SESM-2203"])
    return sid, f"A phishing simulation, {sid}, is closed. Its results summary awaits the awareness officer."


EVENTS = {"simulation-closed": _arrive}
