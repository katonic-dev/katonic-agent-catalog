"""Seed of the self-assessment part of the risk system: the pre-read rules RX-SA-1 to RX-SA-6, and the self-assessments
of the risk units, the ones held, RXW-3001 to RXW-3006, and the ones opened for this cycle, RXW-3101 to RXW-3106.
RXW-3106 is the one set_self_assessment_ratings is tried on.

Each quarter a risk unit holds its risk and control self-assessment: the unit head rates each risk of the unit's
register. Before the workshop the risk team prepares a pre-read: for each risk, the rating of the last self-assessment,
what changed since (incidents, indicators, issues, test results) and the gaps of the register (an owner no longer in
the register, a review overdue, a risk with no control, a possible duplicate). Risk Self-Assessment Pre-Read reads one
self-assessment with every risk measured. The unit head sets every rating.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

REVIEW_EVERY = 365
LAST_HELD = 91

RULES = [
    ("RX-SA-1", "What changed since the last self-assessment",
     "For each risk: the incidents logged against it, the readings of its key risk indicators that crossed the threshold "
     "either way, the issues of its controls opened or closed, and the results of the tests of its controls, each after "
     "the day of the last self-assessment. A record of that day was in the last self-assessment. A reading at its "
     "threshold is not over it."),
    ("RX-SA-2", "A current owner", "Each risk has an owner who is in the company's register of employees."),
    ("RX-SA-3", "Reviewed within a year",
     f"Each risk is reviewed at least once every {REVIEW_EVERY} days. A review that falls due on the day of the pre-read "
     "is not yet overdue."),
    ("RX-SA-4", "At least one control", "Each risk has at least one control of the control library that treats it."),
    ("RX-SA-5", "No duplicate",
     "Two risks of a unit whose titles have the same words, leaving out a, an, the, of, to, in, at, by and for, are a "
     "possible duplicate. A shared word is not the same title."),
    ("RX-SA-6", "The unit head rates", "The unit head sets each rating at the workshop. The pre-read gives the rating of "
     "the last self-assessment beside each risk, and sets none."),
]

# self-assessment held, unit, the ratings set at it
HELD = [
    ("RXW-3001", "RXU-1", {"RXR-1": "medium", "RXR-2": "medium", "RXR-3": "low"}),
    ("RXW-3002", "RXU-2", {"RXR-4": "medium", "RXR-5": "medium", "RXR-6": "low"}),
    ("RXW-3003", "RXU-4", {"RXR-7": "high", "RXR-8": "medium", "RXR-9": "medium", "RXR-10": "low"}),
    ("RXW-3004", "RXU-5", {"RXR-11": "medium", "RXR-13": "medium"}),
    ("RXW-3005", "RXU-6", {"RXR-14": "high", "RXR-15": "medium", "RXR-16": "low"}),
    ("RXW-3006", "RXU-3", {"RXR-17": "medium", "RXR-18": "high"}),
]

# self-assessment opened for this cycle, unit, opened (days before the company date), the last one held
CYCLE = [
    ("RXW-3101", "RXU-1", 3, "RXW-3001"),
    ("RXW-3102", "RXU-2", 3, "RXW-3002"),
    ("RXW-3103", "RXU-4", 2, "RXW-3003"),
    ("RXW-3104", "RXU-5", 2, "RXW-3004"),
    ("RXW-3105", "RXU-6", 1, "RXW-3005"),
    ("RXW-3106", "RXU-3", 2, "RXW-3006"),
]
STATUS = "awaiting the unit head"
ARRIVALS = [0, 2]


def opened_record(today: date, sid: str, unit: str, opened: int, last: str) -> dict:
    return {"id": sid, "unit_id": unit, "opened_on": d_ago(today, opened), "last_self_assessment_id": last,
            "ratings": {}, "status": STATUS}


def build(today: date) -> dict:
    held = {s: {"id": s, "unit_id": u, "held_on": d_ago(today, LAST_HELD), "ratings": dict(r), "status": "held"}
            for s, u, r in HELD}
    opened = {s: opened_record(today, s, u, n, last) for s, u, n, last in CYCLE}
    return {
        "rk_self_assessment_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rk_self_assessments": {**held, **opened},
    }


def counts(d: dict) -> dict:
    return {"self-assessments": len(d.get("rk_self_assessments", {}))}


def _arrive(store, n: int):
    """A new self-assessment: one of the cycle's units, opened again. It names the last one held for the unit, and of
    several held on one day the one held last: held_order is the running number set_self_assessment_ratings gives."""
    row = CYCLE[ARRIVALS[n % len(ARRIVALS)]]
    sid = f"RXW-{3901 + n}"
    held = [s for s in store.data["rk_self_assessments"].values() if s["unit_id"] == row[1] and s["status"] == "held"]
    last = max(held, key=lambda s: (s["held_on"], s.get("held_order", 0)))["id"]
    store.data["rk_self_assessments"][sid] = opened_record(store.settings.company_today, sid, row[1], 0, last)
    unit = store.data["rk_units"][row[1]]["name"]
    return sid, f"A self-assessment, {sid}, was opened for the risk unit {unit}. It awaits the unit head."


EVENTS = {"self-assessment": _arrive}
