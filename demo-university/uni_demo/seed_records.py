"""Seed of the student records system: the register every other system reads.

The register holds the schools, the programmes, the courses (modules), the staff with their role, and the students with
their date of birth, programme, year of study, mode of study, fee status and personal tutor. Every other system reads it
and none changes it. A later part of the records system adds its own records beside it (attendance, extension requests,
academic integrity cases, course evaluations), each in a seed function of its own.

The helpers at the end (student_of, staff_of, programme_of, course_of, school_of, name_of) are what the other systems
import. Each reads with .get, so it works while a record set is empty.
"""

from __future__ import annotations

from datetime import date

from .seed_common import born


def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


# ------------------------------------------------------------------ schools, programmes, courses
SCHOOLS = [
    ("SCL-11", "School of Engineering and Computing"),
    ("SCL-12", "Business School"),
    ("SCL-13", "School of Health Sciences"),
    ("SCL-14", "School of Arts and Humanities"),
]

PROGRAMMES = [
    # id, name, school, level, years
    ("PRG-21", "BEng Civil Engineering", "SCL-11", "undergraduate", 3),
    ("PRG-22", "BSc Computer Science", "SCL-11", "undergraduate", 3),
    ("PRG-23", "BA Business Management", "SCL-12", "undergraduate", 3),
    ("PRG-24", "BSc Nursing", "SCL-13", "undergraduate", 3),
    ("PRG-25", "BA History", "SCL-14", "undergraduate", 3),
    ("PRG-26", "BA Fine Art", "SCL-14", "undergraduate", 3),
    ("PRG-27", "MSc Data Analytics", "SCL-11", "postgraduate taught", 1),
]

COURSES = [
    # id, title, programme, credits, leader
    ("MOD-301", "Structural Analysis 1", "PRG-21", 20, "STF-421"),
    ("MOD-302", "Programming Fundamentals", "PRG-22", 20, "STF-422"),
    ("MOD-303", "Discrete Mathematics", "PRG-22", 20, "STF-423"),
    ("MOD-304", "Principles of Marketing", "PRG-23", 20, "STF-424"),
    ("MOD-305", "Financial Accounting", "PRG-23", 20, "STF-425"),
    ("MOD-306", "Foundations of Nursing Practice", "PRG-24", 40, "STF-426"),
    ("MOD-307", "Early Modern Europe", "PRG-25", 20, "STF-427"),
    ("MOD-308", "Studio Practice 1", "PRG-26", 40, "STF-428"),
    ("MOD-309", "Databases", "PRG-22", 20, "STF-422"),
    ("MOD-310", "Statistics for Data Analytics", "PRG-27", 20, "STF-423"),
    ("MOD-311", "Fluid Mechanics", "PRG-21", 20, "STF-429"),
    ("MOD-312", "Organisational Behaviour", "PRG-23", 20, "STF-430"),
]


# ------------------------------------------------------------------ staff
STAFF = [
    # id, name, role, school (None: a central office)
    ("STF-401", "Dr Ilsa Fernhow", "admissions tutor", None),
    ("STF-402", "Tobiah Crane", "admissions officer", None),
    ("STF-403", "Marisol Penhale", "scholarships officer", None),
    ("STF-404", "Garrick Lunde", "student attendance officer", None),
    ("STF-405", "Wenna Thorley", "extensions officer", None),
    ("STF-406", "Dr Osmund Vey", "academic integrity officer", None),
    ("STF-407", "Petronella Ashby", "timetabling officer", None),
    ("STF-408", "Cyrus Banfield", "student finance officer", None),
    ("STF-409", "Elowen Strand", "quality officer", None),
    ("STF-410", "Hadrian Moss", "research finance officer", None),
    ("STF-411", "Prof Imelda Rook", "head of school", "SCL-11"),
    ("STF-412", "Bertrand Okonjo-Hale", "safeguarding lead", None),
    ("STF-413", "Sabine Quarrie", "school manager", "SCL-11"),
    ("STF-414", "Prof Lucan Dresser", "head of school", "SCL-12"),
    ("STF-415", "Averil Tonkin", "registry officer", None),
    ("STF-416", "Dorian Speke", "sponsor compliance officer", None),
    ("STF-417", "Merryn Falk", "exams officer", None),
    ("STF-418", "Dr Callum Ansty", "registrar", None),
    ("STF-419", "Rosamund Keld", "student finance manager", None),
    ("STF-421", "Dr Annika Sollis", "lecturer", "SCL-11"),
    ("STF-422", "Dr Remy Kastell", "senior lecturer", "SCL-11"),
    ("STF-423", "Dr Priya Wendover", "lecturer", "SCL-11"),
    ("STF-424", "Dr Mateo Galloway", "senior lecturer", "SCL-12"),
    ("STF-425", "Joanna Treffry", "lecturer", "SCL-12"),
    ("STF-426", "Dr Hesper Lowe", "senior lecturer", "SCL-13"),
    ("STF-427", "Dr Caius Benmore", "professor", "SCL-14"),
    ("STF-428", "Linnea Ostrova", "lecturer", "SCL-14"),
    ("STF-429", "Dr Felix Arundel", "lecturer", "SCL-11"),
    ("STF-430", "Dr Odile Rasmussen", "lecturer", "SCL-12"),
    ("STF-431", "Dr Tamsin Vance", "lecturer", "SCL-11"),
    ("STF-432", "Bram Cottrell", "lecturer", "SCL-11"),
    ("STF-433", "Dr Ines Halloran", "reader", "SCL-11"),
    ("STF-434", "Dr Gideon Marsh", "visiting fellow", "SCL-11"),
    ("STF-435", "Nell Ashcombe", "teaching fellow", "SCL-11"),
    ("STF-436", "Dr Ruth Okafor", "lecturer", "SCL-11"),
    ("STF-437", "Dr Pavel Lindqvist", "senior lecturer", "SCL-11"),
    ("STF-438", "Kit Mercer", "lecturer", "SCL-11"),
]


# ------------------------------------------------------------------ students
def student_records(today: date) -> list[dict]:
    """The students. A date of birth is built from the university date: born(today, years, days) is a person who turned
    `years` that many days before it."""

    def s(sid, name, years, days, programme, year, mode="full-time", fee_status="home", tutor="STF-421"):
        return {"id": sid, "name": name, "date_of_birth": born(today, years, days), "programme_id": programme,
                "year_of_study": year, "mode": mode, "fee_status": fee_status, "personal_tutor_id": tutor}

    return [
        s("STU-24001", "Aled Brightwater", 19, 40, "PRG-21", 2),
        s("STU-24002", "Mirela Castell", 18, 120, "PRG-22", 1, tutor="STF-422"),
        s("STU-24003", "Joss Penwick", 20, 210, "PRG-22", 2, tutor="STF-422"),
        s("STU-24004", "Safiya Rowntree", 19, 15, "PRG-23", 1, tutor="STF-424"),
        s("STU-24005", "Teodor Malin", 21, 300, "PRG-23", 3, fee_status="international", tutor="STF-424"),
        s("STU-24006", "Wren Ellingham", 18, 60, "PRG-24", 1, tutor="STF-426"),
        s("STU-24007", "Hollis Drake", 22, 5, "PRG-25", 3, tutor="STF-427"),
        s("STU-24008", "Odalys Varga", 19, 250, "PRG-26", 2, tutor="STF-428"),
        s("STU-24009", "Corin Hask", 24, 100, "PRG-27", 1, fee_status="international", tutor="STF-423"),
        s("STU-24010", "Elodie Marchbank", 18, 30, "PRG-22", 1, tutor="STF-422"),
        s("STU-24011", "Rafe Tolliver", 20, 180, "PRG-21", 2, tutor="STF-421"),
        s("STU-24012", "Agnes Whitlow", 35, 90, "PRG-23", 2, mode="part-time", tutor="STF-425"),
        s("STU-24013", "Benedikt Sorrell", 19, 200, "PRG-22", 2, tutor="STF-423"),
        s("STU-24014", "Lior Fennick", 18, 10, "PRG-21", 1, tutor="STF-429"),
        s("STU-24015", "Kasia Morrow", 17, 70, "PRG-22", 1, tutor="STF-422"),
        s("STU-24016", "Tobin Achterley", 20, 150, "PRG-24", 2, tutor="STF-426"),
        s("STU-24017", "Ysolde Harrow", 23, 40, "PRG-27", 1, tutor="STF-423"),
        s("STU-24018", "Pim Calloway", 19, 300, "PRG-25", 2, tutor="STF-427"),
        s("STU-24019", "Nadia Quill", 21, 20, "PRG-23", 3, tutor="STF-430"),
        s("STU-24020", "Ewan Strand", 18, 200, "PRG-26", 1, tutor="STF-428"),
        s("STU-24021", "Anouk Vessel", 26, 120, "PRG-27", 1, fee_status="international", tutor="STF-423"),
        s("STU-24022", "Kofi Asante-Brook", 20, 45, "PRG-23", 2, fee_status="international", tutor="STF-424"),
        s("STU-24023", "Mei Lindqvar", 19, 80, "PRG-24", 1, fee_status="international", tutor="STF-426"),
        s("STU-24024", "Rasmus Ottley", 21, 160, "PRG-25", 2, fee_status="international", tutor="STF-427"),
        s("STU-24025", "Zainab Corrin", 20, 230, "PRG-21", 2, fee_status="international", tutor="STF-421"),
        s("STU-24026", "Ilyas Morvane", 19, 15, "PRG-21", 1, fee_status="international", tutor="STF-429"),
    ]


def build_register(today: date) -> dict:
    return {
        "rc_schools": _keyed([{"id": i, "name": n} for i, n in SCHOOLS]),
        "rc_programmes": _keyed([{"id": i, "name": n, "school_id": sc, "level": lv, "years": y}
                                 for i, n, sc, lv, y in PROGRAMMES]),
        "rc_courses": _keyed([{"id": i, "title": t, "programme_id": p, "credits": c, "leader_id": lead}
                              for i, t, p, c, lead in COURSES]),
        "rc_staff": _keyed([{"id": i, "name": n, "role": r, "school_id": sc} for i, n, r, sc in STAFF]),
        "rc_students": _keyed(student_records(today)),
    }


# ------------------------------------------------------------------ helpers other systems import
def _get(d: dict, name: str, ident: str | None) -> dict | None:
    return d.get(name, {}).get((ident or "").strip().upper())


def student_of(d: dict, ident: str | None) -> dict | None:
    return _get(d, "rc_students", ident)


def staff_of(d: dict, ident: str | None) -> dict | None:
    return _get(d, "rc_staff", ident)


def programme_of(d: dict, ident: str | None) -> dict | None:
    return _get(d, "rc_programmes", ident)


def course_of(d: dict, ident: str | None) -> dict | None:
    return _get(d, "rc_courses", ident)


def school_of(d: dict, ident: str | None) -> dict | None:
    return _get(d, "rc_schools", ident)


def name_of(d: dict, ident: str | None) -> str | None:
    """The name (or a course's title) of any register id, or None when the register holds no such id."""
    for rec in (student_of(d, ident), staff_of(d, ident), programme_of(d, ident), school_of(d, ident)):
        if rec:
            return rec.get("name")
    course = course_of(d, ident)
    return course.get("title") if course else None


def who(d: dict, ident: str | None) -> str:
    """An id with its name, as the replies write it: STF-401 Dr Ilsa Fernhow."""
    name = name_of(d, ident)
    return f"{ident} {name}" if name else str(ident or "")


# ------------------------------------------------------------------ the whole records system
# Each part of the records system gives its record sets from the university date. A part is added to PARTS as it is built.
from .seed_attendance import build_attendance  # noqa: E402
from .seed_extensions import build_extensions  # noqa: E402
from .seed_integrity import build_integrity  # noqa: E402
from .seed_evaluations import build_evaluations  # noqa: E402
from .seed_graduation import build_graduation  # noqa: E402
from .seed_registration import build_registration  # noqa: E402
from .seed_exam_boards import build_exam_boards  # noqa: E402
from .seed_sponsorship import build_sponsorship  # noqa: E402
from .seed_interruptions import build_interruptions  # noqa: E402
from .seed_monitoring import build_monitoring  # noqa: E402
from .seed_outcomes import build_outcomes  # noqa: E402
from .seed_data_returns import build_data_returns  # noqa: E402
from .seed_advising import build_advising  # noqa: E402
from .seed_library import build_library  # noqa: E402
from .seed_records_decisions import EVENTS, build_records_decisions  # noqa: E402, F401  (EVENTS: the arrivals)
PARTS: list = [build_register, build_attendance, build_extensions, build_integrity, build_evaluations, build_graduation,
               build_registration, build_exam_boards, build_sponsorship, build_interruptions, build_monitoring,
               build_outcomes, build_data_returns, build_advising, build_library,
               build_records_decisions]


def build_records(today: date) -> dict:
    out: dict = {}
    for part in PARTS:
        out.update(part(today))
    return out


def counts(d: dict) -> dict:
    return {"students in the register": len(d.get("rc_students", {})),
            "staff in the register": len(d.get("rc_staff", {}))}
