"""People, part 6: the mandatory courses and each employee's mandatory training records, for Training Compliance Check
(TC-1 to TC-4).

Cases, for the month after the company's month (Dec 2026 at the company date 30 Nov 2026): TRR-5701 overdue and TRR-5702
due on the month's first day, both of EMP-3026; TRR-5703 due in the month (EMP-3035); TRR-5705 overdue on the company date
itself (EMP-3037), while TRR-5706 was renewed before its due date; TRR-5708 a course with no renewal period held (EMP-3047);
TRR-5709 a record with no completion recorded (EMP-3051); TRR-5710 and TRR-5711 current (EMP-3019, the clean employee).
EMP-3060 holds no record. Every date is written against 30 Nov 2026 and moves with the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_people_rules import TC_RULES
from .seed_registry import written_to_date

# course id, name, renewal period in months (None: none held)
COURSES = [
    ("TCC-501", "health and safety refresher", 12),
    ("TCC-502", "forklift operation course", 24),
    ("TCC-503", "data protection course", 12),
    ("TCC-504", "working at height course", 36),
    ("TCC-505", "first aid at work course", None),
]

# record, employee, course, completions as written (oldest first), booked on as written (None: none), notes withheld
RECORDS = [
    ("TRR-5701", "EMP-3026", "TCC-501", ["9 Nov 2024", "15 Nov 2025"], "8 Dec 2026", 0),
    ("TRR-5702", "EMP-3026", "TCC-503", ["1 Dec 2025"], None, 0),
    ("TRR-5703", "EMP-3035", "TCC-502", ["20 Dec 2024"], None, 0),
    ("TRR-5704", "EMP-3035", "TCC-501", ["3 Mar 2026"], None, 0),
    ("TRR-5705", "EMP-3037", "TCC-501", ["30 Nov 2025"], None, 1),
    ("TRR-5706", "EMP-3037", "TCC-503", ["10 Oct 2025", "25 Nov 2026"], None, 0),
    ("TRR-5707", "EMP-3047", "TCC-504", ["4 Jan 2024"], None, 0),
    ("TRR-5708", "EMP-3047", "TCC-505", ["12 Feb 2025"], None, 0),
    ("TRR-5709", "EMP-3051", "TCC-501", [], None, 0),
    ("TRR-5710", "EMP-3019", "TCC-501", ["14 Jun 2026"], None, 0),
    ("TRR-5711", "EMP-3019", "TCC-503", ["2 Sep 2026"], None, 0),
]


def build_training(today: date) -> dict:
    w = lambda s: written_to_date(today, s)  # noqa: E731
    return {
        "pp_mandatory_courses": {cid: {"id": cid, "name": name, "renewal_months": months} for cid, name, months in COURSES},
        "pp_mandatory_training": {
            rid: {"id": rid, "employee_id": emp, "course_id": course, "completions": [w(x) for x in done],
                  "booked_on": w(booked) if booked else None,
                  "notes": [{"personal_details": True}] * withheld}
            for rid, emp, course, done, booked, withheld in RECORDS},
        "pp_training_rules": {rid: {"id": rid, "text": text} for rid, text in TC_RULES},
    }
