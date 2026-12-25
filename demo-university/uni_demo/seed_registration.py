"""Seed of the module registration part of the records system: the registration rules MRR-1 to MRR-3, the modules open
for registration in the spring term with their prerequisites, places and sessions, each student's module results and
current registrations, and the registration requests MRQ-6601 to MRQ-6605.

A request names a student and the module asked for. The system measures every prerequisite, the sessions against the
student's timetable and the places left; nothing here is a finding written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, spring_term

PASS_MARK = 40

RULES = [
    ("MRR-1", "Prerequisites", "Each prerequisite module is passed with a confirmed mark of at least 40. A mark exactly 40 "
     "passes. A mark an exam board has not confirmed cannot be counted until it is confirmed. A module with no result held "
     "is missing."),
    ("MRR-2", "Timetable", "No session of the module overlaps a session of a module the student is already registered for, "
     "on the same day of the teaching week. A session that starts when another ends does not overlap it."),
    ("MRR-3", "Places", "The module has a place left: the students registered are fewer than its capacity. The last place "
     "is a place left."),
]


def _s(kind, day, start, end):
    return {"kind": kind, "day": day, "start": start, "end": end}


# module, capacity, registered, prerequisites, sessions
OFFERINGS = {
    "MOD-309": (40, 38, ["MOD-302"], [_s("laboratory class", "day 2", "10:00", "12:00")]),
    "MOD-311": (30, 29, ["MOD-301"], [_s("lecture", "day 3", "09:00", "10:00")]),
    "MOD-303": (40, 31, [], [_s("lecture", "day 1", "11:00", "12:00"), _s("seminar", "day 2", "12:00", "13:00")]),
    "MOD-312": (60, 41, [], [_s("seminar", "day 3", "10:00", "11:00")]),
    "MOD-305": (26, 26, ["MOD-304", "MOD-312"], [_s("seminar", "day 2", "09:00", "11:00")]),
    "MOD-304": (110, 96, [], [_s("lecture", "day 1", "10:00", "12:00")]),
    "MOD-310": (40, 22, [], [_s("lecture", "day 2", "09:00", "11:00")]),
}

# student, results (module, mark, confirmed), registered modules
HISTORY = {
    "STU-24003": ([("MOD-302", 68, True)], ["MOD-303"]),
    "STU-24013": ([("MOD-302", 35, True)], ["MOD-303", "MOD-310"]),
    "STU-24011": ([("MOD-301", 58, False)], []),
    "STU-24001": ([("MOD-301", 40, True)], ["MOD-312"]),
    "STU-24004": ([("MOD-304", 62, True)], ["MOD-304"]),
}

# id, student, module, received days ago
REQUESTS = [
    ("MRQ-6601", "STU-24003", "MOD-309", 3),
    ("MRQ-6602", "STU-24013", "MOD-309", 3),
    ("MRQ-6603", "STU-24011", "MOD-311", 2),
    ("MRQ-6604", "STU-24001", "MOD-311", 2),
    ("MRQ-6605", "STU-24004", "MOD-305", 1),
]


def build_registration(today: date) -> dict:
    return {"rc_registration_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_module_offerings": {"spring offering of " + m: {"module_id": m, "term": spring_term(today), "capacity": c,
                                                               "registered": r, "prerequisites": p, "sessions": s}
                                    for m, (c, r, p, s) in OFFERINGS.items()},
            "rc_module_history": {"history of " + st: {"student_id": st,
                                                      "results": [{"module_id": m, "mark": k, "confirmed": f}
                                                                  for m, k, f in res],
                                                      "registered": reg}
                                  for st, (res, reg) in HISTORY.items()},
            "rc_registration_requests": {i: {"id": i, "student_id": st, "module_id": m, "received_on": d_ago(today, n),
                                             "term": spring_term(today), "status": "received, awaiting the registry"}
                                         for i, st, m, n in REQUESTS}}
