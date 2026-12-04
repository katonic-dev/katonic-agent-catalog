"""Seed of the engineering system, the part of Aircraft Maintenance Due List: the airline's maintenance programme (the
tasks MPT-101 to MPT-104 for the narrowbody jets and MPT-201 to MPT-203 for the regional turboprops, each with its
interval), each aircraft's flight hours and cycles on the company date, and the last time each task was done on each
aircraft.

An interval counts in flight hours, cycles or calendar days, or in two of them, and then the task is due at whichever
comes first. A task with no accomplishment recorded on an aircraft cannot be counted. Each function takes the company
date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# The window of the due list: a task is due when it falls due within this many of its measure from the company date.
WINDOW = {"flight_hours": 100, "cycles": 100, "days": 30}
MEASURE_WORDS = {"flight_hours": "flight hours", "cycles": "cycles", "days": "days"}


def _task(tid: str, title: str, applies_to: str, **interval) -> dict:
    return {"id": tid, "title": title, "applies_to": applies_to, "interval": interval}


# The maintenance programme: each task, the kind of aircraft it applies to and its interval.
TASKS = [
    _task("MPT-101", "Engine borescope inspection", "narrowbody jet", flight_hours=1500),
    _task("MPT-102", "Main landing gear lubrication", "narrowbody jet", cycles=400),
    _task("MPT-103", "Emergency lighting battery check", "narrowbody jet", days=180),
    _task("MPT-104", "Wheel and brake wear check", "narrowbody jet", flight_hours=300, days=60),
    _task("MPT-201", "Propeller blade inspection", "regional turboprop", flight_hours=800),
    _task("MPT-202", "Emergency equipment check", "regional turboprop", days=90),
    _task("MPT-203", "Landing gear lubrication", "regional turboprop", cycles=300),
]

# Each aircraft's flight hours and cycles on the company date, as the technical records hold them.
UTILISATION = {
    "ACF-301": (14200, 9100), "ACF-302": (15640, 10020), "ACF-303": (12980, 8410),
    "ACF-304": (16300, 11050), "ACF-305": (9420, 11300), "ACF-306": (8900, 10700),
}


def utilisation(today: date) -> list[dict]:
    """A list, so that the aircraft ids stay the operations system's record set alone."""
    return [{"aircraft_id": aid, "flight_hours": h, "cycles": c, "as_of": today.isoformat()}
            for aid, (h, c) in UTILISATION.items()]


def _done(today: date, aid: str, tid: str, days_ago: int, hours: int, cycles: int) -> dict:
    return {"id": f"{tid}/{aid}", "aircraft_id": aid, "task_id": tid, "done_on": d_ago(today, days_ago),
            "at_flight_hours": hours, "at_cycles": cycles, "certified_by": "certifying engineer, base maintenance"}


def task_history(today: date) -> list[dict]:
    t = today
    return [
        # ACF-301: nothing due in the window
        _done(t, "ACF-301", "MPT-101", 210, 13500, 8620), _done(t, "ACF-301", "MPT-102", 40, 14000, 8980),
        _done(t, "ACF-301", "MPT-103", 60, 13950, 8930), _done(t, "ACF-301", "MPT-104", 10, 14150, 9070),
        # ACF-302: the borescope 20 flight hours past; the gear and the brakes due in the window, the brakes on its edge
        _done(t, "ACF-302", "MPT-101", 300, 14120, 9050), _done(t, "ACF-302", "MPT-102", 70, 15200, 9700),
        _done(t, "ACF-302", "MPT-103", 100, 15100, 9640), _done(t, "ACF-302", "MPT-104", 30, 15500, 9930),
        # ACF-303: the borescope exactly 100 flight hours away and the lighting check due on the company date
        _done(t, "ACF-303", "MPT-101", 280, 11580, 7600), _done(t, "ACF-303", "MPT-102", 60, 12600, 8200),
        _done(t, "ACF-303", "MPT-103", 180, 12100, 7890), _done(t, "ACF-303", "MPT-104", 20, 12900, 8380),
        # ACF-304: no landing gear lubrication recorded
        _done(t, "ACF-304", "MPT-101", 150, 15200, 10380), _done(t, "ACF-304", "MPT-103", 40, 16080, 10900),
        _done(t, "ACF-304", "MPT-104", 5, 16250, 11020),
        # ACF-305: the emergency equipment check five days past, its hours and cycles well inside
        _done(t, "ACF-305", "MPT-201", 120, 8920, 10700), _done(t, "ACF-305", "MPT-202", 95, 9000, 10800),
        _done(t, "ACF-305", "MPT-203", 40, 9200, 11150),
        # ACF-306: nothing due in the window
        _done(t, "ACF-306", "MPT-201", 80, 8600, 10380), _done(t, "ACF-306", "MPT-202", 10, 8850, 10640),
        _done(t, "ACF-306", "MPT-203", 30, 8750, 10550),
    ]


def build_due(today: date) -> dict:
    return {"en_programme_tasks": {x["id"]: x for x in TASKS},
            "en_utilisation": utilisation(today),
            "en_task_history": {x["id"]: x for x in task_history(today)}}
