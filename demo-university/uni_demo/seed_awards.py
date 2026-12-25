"""Seed of the scholarships part of the admissions system: the awards AWD-61 to AWD-63 with their figures, the
scholarship criteria SC-1 to SC-7, and the scholarship applications SCA-5190 (already awarded) and SCA-5201 to SCA-5205.

A scholarship application names a student of the register, so the programme, the mode of study and the fee status are
read from the register and never copied here.
"""

from __future__ import annotations

from datetime import date

from .seed_common import academic_year, at, year_short

CRITERIA = [
    ("SC-1", "Level of study", "The student's programme is at the award's level of study: undergraduate or postgraduate."),
    ("SC-2", "Mode of study", "The award is for students studying full-time. The criteria say nothing of a student who "
     "studies part-time: that case is for the scholarships officer."),
    ("SC-3", "Fee status", "Where the award names a fee status, the student's fee status in the register is that status. "
     "Where it names none, the criterion does not apply."),
    ("SC-4", "Academic record", "The student's average mark for the last completed year of study is at or above the "
     "award's minimum. A mark exactly on the minimum meets it."),
    ("SC-5", "Household income", "For an award that turns on income, the household income on the income statement is at or "
     "below the award's threshold. An income exactly on the threshold meets it. Without an income statement no income is "
     "read. For an award that does not turn on income, the criterion does not apply."),
    ("SC-6", "Statements", "The application carries a personal statement and a supporting statement from the personal "
     "tutor."),
    ("SC-7", "Other awards", "The student holds no other scholarship of the university for the same year."),
]

# Each award is for the academic year after the one of the university date.
AWARDS = [
    {"id": "AWD-61", "name": "Corrowdale Access Scholarship", "level": "undergraduate", "fee_status": "home",
     "minimum_average": 55, "income_threshold": 32000, "amount": 3000},
    {"id": "AWD-62", "name": "Corrowdale Merit Scholarship", "level": "undergraduate", "fee_status": None,
     "minimum_average": 80, "income_threshold": None, "amount": 2500},
    {"id": "AWD-63", "name": "Data Analytics Postgraduate Award", "level": "postgraduate", "fee_status": "international",
     "minimum_average": 65, "income_threshold": None, "amount": 4000},
]

STATEMENTS = ("a personal statement", "a supporting statement from the personal tutor")


def _sca(today, sid, student, award, average, income, statements=STATEMENTS, income_statement=True, days=12,
         status="received, awaiting assessment"):
    return {"id": sid, "student_id": student, "award_id": award, "average_mark_last_year": average,
            "household_income": income if income_statement else None, "income_statement_attached": income_statement,
            "statements_attached": list(statements), "received_at": at(today, days, "14:20"), "status": status}


def scholarship_records(today: date) -> list[dict]:
    return [
        _sca(today, "SCA-5190", "STU-24013", "AWD-62", 84, None, income_statement=False, days=40,
             status=f"awarded for {year_short(academic_year(today, 1))}"),
        _sca(today, "SCA-5201", "STU-24003", "AWD-61", 63, 32000),
        _sca(today, "SCA-5202", "STU-24013", "AWD-61", 70, 25400, days=10),
        _sca(today, "SCA-5203", "STU-24011", "AWD-61", 58, None, income_statement=False, days=9),
        _sca(today, "SCA-5204", "STU-24012", "AWD-61", 66, 21000, days=8),
        _sca(today, "SCA-5205", "STU-24018", "AWD-62", 78, None, income_statement=False, days=6),
    ]


def build_awards(today: date) -> dict:
    return {
        "ad_scholarship_criteria": {i: {"id": i, "title": t, "words": w} for i, t, w in CRITERIA},
        "ad_awards": {a["id"]: {**a, "year": year_short(academic_year(today, 1))} for a in AWARDS},
        "ad_scholarship_applications": {a["id"]: a for a in scholarship_records(today)},
    }


def counts(d: dict) -> dict:
    return {"scholarship applications awaiting assessment": sum(
        1 for a in d.get("ad_scholarship_applications", {}).values() if a.get("status", "").startswith("received"))}
