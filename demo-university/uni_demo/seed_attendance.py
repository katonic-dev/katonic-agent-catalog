"""Seed of the attendance part of the records system: the attendance rules AR-1 to AR-5 and each monitored month's
counts for seven students of the register. A month is the calendar month as YYYY-MM, counted back from the university
date: the month of the university date and the two before it are held.

For each student and month the records hold the sessions held, the sessions attended, the authorised absences and the
sessions with no register taken. The records system works out the percentage and the standing; nothing here is a
percentage written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import period_of

RULES = [
    ("AR-1", "Who is monitored", "Attendance is monitored for students studying full-time. A student studying part-time "
     "is not monitored, and their row says so."),
    ("AR-2", "The percentage", "Attendance is the sessions attended as a percentage of the sessions held with a register "
     "taken, after taking authorised absences out of both counts, to one decimal place."),
    ("AR-3", "First threshold", "Attendance below 80% in a month reaches the first threshold. 80.0% is not below 80%."),
    ("AR-4", "Second threshold", "Attendance below 60% in a month reaches the second threshold. 60.0% is not below 60%: "
     "it reaches the first threshold only."),
    ("AR-5", "Registers missing", "Where more than a quarter of a student's sessions held in the month have no register "
     "taken, the attendance cannot be told for that month. Exactly a quarter can still be told."),
]

STUDENTS = ["STU-24001", "STU-24002", "STU-24003", "STU-24006", "STU-24011", "STU-24012", "STU-24014"]

# months back from the university date -> student -> (held, attended, authorised, no register)
COUNTS = {
    2: {"STU-24001": (32, 30, 0, 0), "STU-24002": (35, 28, 0, 0), "STU-24003": (36, 36, 0, 0),
        "STU-24006": (30, 25, 0, 0), "STU-24011": (33, 29, 0, 0), "STU-24012": (16, 9, 0, 0),
        "STU-24014": (34, 31, 0, 0)},
    1: {"STU-24001": (40, 26, 0, 0), "STU-24002": (40, 21, 0, 0), "STU-24003": (40, 24, 0, 0),
        "STU-24006": (40, 34, 0, 0), "STU-24011": (40, 33, 2, 0), "STU-24012": (18, 7, 0, 0),
        "STU-24014": (40, 38, 0, 0)},
    0: {"STU-24001": (36, 30, 0, 0), "STU-24002": (40, 22, 0, 12), "STU-24003": (36, 24, 6, 0),
        "STU-24006": (36, 32, 0, 0), "STU-24011": (36, 24, 0, 9), "STU-24012": (16, 15, 0, 0),
        "STU-24014": (36, 33, 0, 0)},
}


def build_attendance(today: date) -> dict:
    months = {}
    for back, rows in COUNTS.items():
        period = period_of(today, back)
        months[period] = {"id": period, "period": period, "students": {
            sid: {"student_id": sid, "sessions_held": h, "sessions_attended": a, "authorised_absences": u,
                  "sessions_without_register": n} for sid, (h, a, u, n) in rows.items()}}
    return {"rc_attendance_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_attendance_months": months}
