"""Seed of the outpatient attendances, part of the access system: the missed appointment rules NS-1 to NS-4, the outpatient
appointments OPA-7301 to OPA-7313 with how each ended and when the patient was told of it, and the outpatient weeks they
fall in, each week named by its Monday.

Every patient is one of the register's. A date is counted from the organisation date (30 Nov 2026 is a Monday, so the
weeks below start on Mondays at that date; another organisation date moves them with it).
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at

NOSHOW_RULES = [
    ("NS-1", "A missed appointment", "An appointment the patient did not attend and did not cancel before it is a missed "
     "appointment. An appointment the hospital cancelled or moved, or that the patient cancelled before it, is not."),
    ("NS-2", "Rebook", "After a missed appointment that is not the second in a row in its pathway, the patient is offered a "
     "new appointment."),
    ("NS-3", "The discharge threshold", "A second missed appointment in a row in the same pathway (the same patient and "
     "service) brings the patient to the discharge threshold: the consultant decides whether the patient goes back to the "
     "referrer. A child under 16, or a patient with the register's safeguarding or vulnerability flag, never reaches the "
     "threshold: the patient is rebooked and the named clinician is told."),
    ("NS-4", "Told of the appointment", "An appointment counts as missed only where the record shows the patient was told of "
     "it. Where the record does not show it, whether the appointment counts cannot be told: the outpatient manager settles "
     "it."),
]


def appointment_records(today: date) -> list[dict]:
    # day n of the week that starts w weeks before the organisation date's week (the organisation date is a Monday)
    def day(weeks_back, weekday):
        return weeks_back * 7 - weekday

    def opa(aid, patient, service, clinic, weeks_back, weekday, clock, outcome, told_days=None, cancelled_days=None):
        n = day(weeks_back, weekday)
        return {"id": aid, "patient_id": patient, "service": service, "clinic_id": clinic, "at": at(today, n, clock),
                "outcome": outcome,
                "told_at": at(today, n + told_days, "10:00") if told_days is not None else None,
                "cancelled_at": at(today, n + cancelled_days, "12:00") if cancelled_days is not None else None}

    return [
        # the week of 19 Oct 2026: the first missed appointments of two pathways
        opa("OPA-7301", "PAT-1103", "cardiology", "CLN-41", 6, 0, "09:30", "did not attend", told_days=14),
        opa("OPA-7302", "PAT-1132", "paediatrics", "CLN-43", 6, 1, "10:00", "did not attend", told_days=14),
        # the week of 2 Nov 2026: nothing missed
        opa("OPA-7303", "PAT-1108", "gastroenterology", "CLN-42", 4, 0, "11:00", "attended", told_days=21),
        opa("OPA-7304", "PAT-1112", "orthopaedics", "CLN-41", 4, 1, "14:30", "cancelled by the hospital", told_days=21,
            cancelled_days=4),
        opa("OPA-7305", "PAT-1115", "dermatology", "CLN-42", 4, 2, "09:00", "cancelled by the patient", told_days=21,
            cancelled_days=1),
        # the week of 9 Nov 2026: two first missed appointments
        opa("OPA-7306", "PAT-1117", "dermatology", "CLN-42", 3, 0, "09:30", "did not attend", told_days=15),
        opa("OPA-7307", "PAT-1120", "gastroenterology", "CLN-42", 3, 2, "15:00", "did not attend", told_days=15),
        opa("OPA-7308", "PAT-1111", "orthopaedics", "CLN-41", 3, 3, "10:30", "attended", told_days=20),
        # the week of 16 Nov 2026: a second miss in a row, and a child's second miss in a row
        opa("OPA-7309", "PAT-1103", "cardiology", "CLN-41", 2, 0, "09:30", "did not attend", told_days=12),
        opa("OPA-7310", "PAT-1132", "paediatrics", "CLN-43", 2, 1, "10:00", "did not attend", told_days=12),
        opa("OPA-7311", "PAT-1109", "orthopaedics", "CLN-41", 2, 2, "11:00", "attended", told_days=20),
        # the week of 23 Nov 2026: a missed appointment with no record of the patient being told
        opa("OPA-7312", "PAT-1126", "general surgery", "CLN-41", 1, 1, "13:30", "did not attend"),
        opa("OPA-7313", "PAT-1131", "medicine for older people", "CLN-43", 1, 3, "10:00", "cancelled by the hospital",
            told_days=18, cancelled_days=2),
    ]


def monday_of(iso: str) -> str:
    d = date.fromisoformat(iso[:10])
    return (d - timedelta(days=d.weekday())).isoformat()


def build_noshow(today: date) -> dict:
    appointments = appointment_records(today)
    weeks: dict = {}
    for a in appointments:
        monday = monday_of(a["at"])
        week = weeks.setdefault(monday, {"id": monday, "week_starts": monday,
                                         "week_ends": (date.fromisoformat(monday) + timedelta(days=6)).isoformat(),
                                         "appointment_ids": []})
        week["appointment_ids"].append(a["id"])
    return {
        "ac_noshow_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in NOSHOW_RULES},
        "ac_outpatient_appointments": {a["id"]: a for a in appointments},
        "ac_outpatient_weeks": dict(sorted(weeks.items())),
    }
