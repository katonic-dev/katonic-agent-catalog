"""Seed of the rotas, part of the inpatient system: the rota rules RS-1 to RS-4, the staffing establishment of each ward
(the staff each early, late and night shift needs at each grade) and the rota weeks of 7 Dec, 14 Dec, 21 Dec and 28 Dec
2026, each named by its Monday. A rota week holds, for each ward, whether its rota is published, and the shifts that are
not staffed exactly as the establishment asks; every other shift is staffed at its establishment.

A date is counted from the Monday of the organisation date's week, so a rota week starts on a Monday on every organisation
date (30 Nov 2026 is a Monday).
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import d_ahead

GRADES = ("registered nurse", "healthcare assistant")
SHIFTS = ("early", "late", "night")
WARD_IDS = ("WRD-31", "WRD-32", "WRD-33", "WRD-34", "WRD-35", "WRD-36")

ROTA_RULES = [
    ("RS-1", "The establishment", "Each ward's establishment sets the staff each early, late and night shift needs at each "
     "grade: registered nurse and healthcare assistant."),
    ("RS-2", "A filled shift", "A shift is filled at a grade when the staff on it at that grade reach the establishment. Bank "
     "and agency staff count at their own grade."),
    ("RS-3", "Own grade only", "A member of staff counts only toward their own grade: a healthcare assistant on a shift never "
     "counts toward its registered nurse establishment."),
    ("RS-4", "A published rota", "A ward's shifts can be checked only once its rota for the week is published. Where it is not, "
     "the shifts cannot be checked. The staffing manager decides how an unfilled shift is covered; this review books no one."),
]

# ward: {grade: (early, late, night)}
ESTABLISHMENT = {
    "WRD-31": {"registered nurse": (5, 5, 4), "healthcare assistant": (3, 3, 2)},
    "WRD-32": {"registered nurse": (4, 4, 3), "healthcare assistant": (3, 3, 2)},
    "WRD-33": {"registered nurse": (4, 4, 3), "healthcare assistant": (2, 2, 1)},
    "WRD-34": {"registered nurse": (4, 4, 3), "healthcare assistant": (2, 2, 1)},
    "WRD-35": {"registered nurse": (4, 4, 3), "healthcare assistant": (1, 1, 1)},
    "WRD-36": {"registered nurse": (3, 3, 2), "healthcare assistant": (3, 3, 2)},
}


def _shift(ward, day, shift, grade, own, *, bank_or_agency=0, lower_grade=0) -> dict:
    """A shift not staffed exactly at its establishment: the staff of its own grade on it (bank and agency included),
    how many of those are bank or agency, and any staff of a lower grade put on it."""
    return {"ward_id": ward, "date": day, "shift": shift, "grade": grade, "own_grade_on_it": own,
            "bank_or_agency": bank_or_agency, "lower_grade_on_it": lower_grade}


def establishment_key(ward_id: str) -> str:
    """A ward's establishment is kept under its own id, so that it never shares an id with the ward in the register."""
    return "EST-" + ward_id


def rota_week_records(today: date) -> list[dict]:
    this_monday = today - timedelta(days=today.weekday())

    def week(n, published, shifts):
        monday = d_ahead(this_monday, 7 * n)
        return {"id": monday, "week_starts": monday, "week_ends": d_ahead(this_monday, 7 * n + 6),
                "published_ward_ids": list(published), "shifts_not_as_establishment": shifts}

    def day(n, weekday):
        return d_ahead(this_monday, 7 * n + weekday)

    every = list(WARD_IDS)
    return [
        # 7 Dec 2026: every shift filled; one night filled with an agency nurse, who counts
        week(1, every, [_shift("WRD-34", day(1, 2), "night", "registered nurse", 3, bank_or_agency=1)]),
        # 14 Dec 2026: two shifts short
        week(2, every, [_shift("WRD-31", day(2, 1), "early", "registered nurse", 4),
                        _shift("WRD-32", day(2, 3), "night", "healthcare assistant", 1)]),
        # 21 Dec 2026: a healthcare assistant put on a registered nurse's night
        week(3, every, [_shift("WRD-33", day(3, 1), "night", "registered nurse", 2, lower_grade=1)]),
        # 28 Dec 2026: Curlew Ward's rota not published
        week(4, [w for w in every if w != "WRD-36"], []),
    ]


def build_rota(today: date) -> dict:
    return {
        "ip_rota_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in ROTA_RULES},
        "ip_staffing_establishment": {establishment_key(w): {"ward_id": w, **{g: dict(zip(SHIFTS, n)) for g, n in grades.items()}}
                                      for w, grades in ESTABLISHMENT.items()},
        "ip_rota_weeks": {r["id"]: r for r in rota_week_records(today)},
    }
