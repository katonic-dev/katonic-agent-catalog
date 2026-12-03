"""Seed of the academic integrity part of the records system: the procedure's steps AI-1 to AI-7 and the referred
cases AIC-5501 to AIC-5505, with AIC-5390, an earlier case closed last year, as a plain record.

A case holds what happened and when: the work and its marker, the day it was marked and the day it was referred, the
evidence with the referral, the notice to the student, the student's response, and the panel named. It holds no
finding: the panel hears the case.
"""

from __future__ import annotations

from datetime import date

from .seed_common import add_working_days, working_day_back

STEPS = [
    ("AI-1", "Referral in time", "The marker refers the case within 10 working days of marking the work. A referral on the "
     "10th working day is in time."),
    ("AI-2", "Evidence with the referral", "The referral carries the marked work and the marker's statement of what was "
     "found."),
    ("AI-3", "Notice to the student", "The student is sent a notice of the allegation with the evidence."),
    ("AI-4", "The student's response", "The student has 10 working days from the notice to respond. A response on the last "
     "day is in time. While the period runs and no response is in, the step is outstanding."),
    ("AI-5", "The panel", "The panel is three members of staff, none of whom marked the work or is the student's personal "
     "tutor."),
    ("AI-6", "Earlier cases", "Any earlier case of the student's is listed for the panel."),
    ("AI-7", "Kind of work", "The procedure is written for work submitted by one student. It says nothing of group work: "
     "that case is for the academic integrity officer."),
]

EVIDENCE = ("the marked work", "the marker's statement")


def _case(today, cid, student, course, marker, marked_back, referred_after, notice_back, response_after, panel,
          group=False, evidence=EVIDENCE, status="referred, preparing for the panel"):
    marked = working_day_back(today, marked_back)
    notice = working_day_back(today, notice_back) if notice_back is not None else None
    return {"id": cid, "student_id": student, "course_id": course, "marker_id": marker, "group_work": group,
            "marked_on": marked, "referred_on": add_working_days(marked, referred_after),
            "evidence_with_referral": list(evidence), "notice_sent_on": notice,
            "response_received_on": add_working_days(notice, response_after) if notice and response_after else None,
            "panel_ids": list(panel), "status": status}


def integrity_records(today: date) -> list[dict]:
    return [
        _case(today, "AIC-5390", "STU-24007", "MOD-307", "STF-427", 260, 5, 250, 6, ("STF-421", "STF-424", "STF-430"),
              status="closed last year"),
        _case(today, "AIC-5501", "STU-24013", "MOD-303", "STF-423", 30, 10, 14, 10, ("STF-421", "STF-424", "STF-429")),
        _case(today, "AIC-5502", "STU-24007", "MOD-307", "STF-427", 32, 12, 12, 6, ("STF-421", "STF-424", "STF-430")),
        _case(today, "AIC-5503", "STU-24020", "MOD-308", "STF-428", 12, 4, 3, None, ("STF-421", "STF-424", "STF-427")),
        _case(today, "AIC-5504", "STU-24009", "MOD-310", "STF-423", 25, 3, 16, 7, ("STF-421", "STF-423", "STF-429")),
        _case(today, "AIC-5505", "STU-24016", "MOD-306", "STF-426", 26, 6, 15, 8, ("STF-421", "STF-424", "STF-429"),
              group=True),
    ]


def build_integrity(today: date) -> dict:
    return {"rc_integrity_steps": {i: {"id": i, "title": t, "words": w} for i, t, w in STEPS},
            "rc_integrity_cases": {c["id"]: c for c in integrity_records(today)}}
