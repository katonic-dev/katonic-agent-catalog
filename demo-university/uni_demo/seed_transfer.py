"""Seed of the transfer credit part of the admissions system: the credit rules TCE-1 to TCE-6, the articulation table that
pairs courses of other institutions with the university's modules, and the transfer credit requests TCR-6201 to
TCR-6205, each with the courses of its incoming transcript.

A request holds the courses as the transcript gives them. The system works out every match, grade and total; nothing
here is a finding written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

CREDIT_LIMIT = 120
RECENT_YEARS = 7

RULES = [
    ("TCE-1", "Articulation", "An incoming course that the articulation table lists for its institution is proposed as a "
     "match for the module the table names. A course the table does not list is left unmatched, for the registrar."),
    ("TCE-2", "Grade", "The incoming grade, out of 100, is at or above the table's minimum for the course. A grade exactly on "
     "the minimum meets it. The table sets a minimum mark and says nothing of a course graded pass or fail: that case is "
     "for the registrar."),
    ("TCE-3", "Credits", "The incoming course carries at least the credits of the module it is matched with."),
    ("TCE-4", "Recency", "The course was completed in the last 7 years before the request was received."),
    ("TCE-5", "Credit limit", "The credit proposed for one request is at most 120 credits. Exactly 120 is within the limit."),
    ("TCE-6", "Transcript", "A course without a grade or without credits on the transcript cannot be judged until the "
     "registrar has them."),
]

INSTITUTIONS = {"XIN-71": "Brackwater College", "XIN-72": "Tessaly Institute of Technology",
                "XIN-73": "Corran Valley College"}

# id, institution, external code, external title, module, minimum grade
ARTICULATION = [
    ("ATB-711", "XIN-71", "BWC 110", "Engineering Statics", "MOD-301", 60),
    ("ATB-712", "XIN-71", "BWC 120", "Introduction to Fluids", "MOD-311", 60),
    ("ATB-713", "XIN-71", "BWC 130", "Computing for Engineers", "MOD-302", 55),
    ("ATB-714", "XIN-72", "TIT 201", "Structured Programming", "MOD-302", 65),
    ("ATB-715", "XIN-72", "TIT 205", "Discrete Structures", "MOD-303", 65),
    ("ATB-716", "XIN-72", "TIT 210", "Data Management", "MOD-309", 65),
    ("ATB-717", "XIN-73", "CVC 101", "Business Foundations", "MOD-304", 50),
    ("ATB-718", "XIN-73", "CVC 102", "Bookkeeping and Accounts", "MOD-305", 50),
    ("ATB-719", "XIN-73", "CVC 103", "People at Work", "MOD-312", 50),
    ("ATB-720", "XIN-73", "CVC 104", "Clinical Care Foundations", "MOD-306", 50),
    ("ATB-721", "XIN-73", "CVC 105", "European History", "MOD-307", 50),
    ("ATB-722", "XIN-73", "CVC 106", "Studio Foundations", "MOD-308", 50),
]


def _course(code, title, credits, grade, years_ago):
    return {"code": code, "title": title, "credits": credits, "grade": grade, "completed_years_ago": years_ago}


def _req(today, rid, applicant, programme, institution, received_days, courses):
    received = d_ago(today, received_days)
    out = []
    for code, title, credits, grade, years_ago in courses:
        done = date.fromisoformat(received)
        out.append({"code": code, "title": title, "credits": credits, "grade": grade,
                    "completed_on": done.replace(year=done.year - years_ago, day=min(done.day, 28)).isoformat()})
    return {"id": rid, "applicant_name": applicant, "programme_id": programme, "institution_id": institution,
            "received_on": received, "courses": out, "status": "received, awaiting the registrar"}


def transfer_records(today: date) -> list[dict]:
    return [
        _req(today, "TCR-6201", "Ottilie Brannock", "PRG-21", "XIN-71", 12, [
            ("BWC 110", "Engineering Statics", 20, 74, 1),
            ("BWC 120", "Introduction to Fluids", 20, 60, 1),
            ("BWC 130", "Computing for Engineers", 20, 81, 2)]),
        _req(today, "TCR-6202", "Lucan Pettifer", "PRG-22", "XIN-72", 10, [
            ("TIT 201", "Structured Programming", 20, 71, 1),
            ("TIT 205", "Discrete Structures", 20, 58, 1),
            ("TIT 220", "Web Design Studio", 20, 77, 1)]),
        _req(today, "TCR-6203", "Mabyn Treloar", "PRG-22", "XIN-72", 8, [
            ("TIT 201", "Structured Programming", 20, 68, 2),
            ("TIT 210", "Data Management", 20, None, 2)]),
        _req(today, "TCR-6204", "Jory Haskett", "PRG-21", "XIN-71", 15, [
            ("BWC 110", "Engineering Statics", 20, 66, 3),
            ("BWC 120", "Introduction to Fluids", 20, "pass", 3)]),
        _req(today, "TCR-6205", "Delphine Morwen", "PRG-23", "XIN-73", 6, [
            ("CVC 101", "Business Foundations", 20, 64, 1),
            ("CVC 102", "Bookkeeping and Accounts", 20, 70, 1),
            ("CVC 103", "People at Work", 20, 58, 1),
            ("CVC 104", "Clinical Care Foundations", 40, 61, 2),
            ("CVC 105", "European History", 20, 55, 2),
            ("CVC 106", "Studio Foundations", 40, 66, 2)]),
    ]


def build_transfer(today: date) -> dict:
    return {"ad_transfer_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "ad_institutions": {i: {"id": i, "name": n} for i, n in INSTITUTIONS.items()},
            "ad_articulation": {a: {"id": a, "institution_id": i, "code": c, "title": t, "module_id": m,
                                    "minimum_grade": g} for a, i, c, t, m, g in ARTICULATION},
            "ad_transfer_requests": {r["id"]: r for r in transfer_records(today)}}


def counts(d: dict) -> dict:
    return {"transfer credit requests awaiting the registrar": sum(
        1 for r in d.get("ad_transfer_requests", {}).values() if not r.get("award"))}
