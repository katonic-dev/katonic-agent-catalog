"""Seed of the student support system: the safeguarding procedure SP-1 to SP-6 and the safeguarding concerns
SGC-6101 to SGC-6104 as they were recorded, and the student handbook's twenty sections HB-1 to HB-20.

A concern holds when it was raised, recorded and passed to the safeguarding lead, and which parts of the form are filled
in. The account in the reporter's own words stays on the record for the safeguarding lead: the system works out which
steps were recorded and when, and never what the account means.

Kept on purpose in the handbook and never corrected: HB-9 gives 10 working days to appeal a decision and HB-10 gives
15; HB-15 on parking says nothing of a charge; no section says anything of pets in halls.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

PROCEDURE = [
    ("SP-1", "Recorded in time", "A member of staff records a concern within 24 hours of it being raised with them. "
     "Exactly 24 hours is in time."),
    ("SP-2", "Passed to the safeguarding lead", "The record is passed to the safeguarding lead within 24 hours of being "
     "recorded. Exactly 24 hours is in time."),
    ("SP-3", "The account", "The account of what was seen or said, in the reporter's own words, is attached to the "
     "record."),
    ("SP-4", "The reporter", "The reporter's name and role are on the record."),
    ("SP-5", "Immediate danger", "The form's question on whether anyone was in immediate danger, and whether the "
     "emergency services were called, is answered."),
    ("SP-6", "Who the concern is about", "The procedure is written for concerns about students of the university. It "
     "says nothing of a concern about someone who is not a student: that case is for the safeguarding lead."),
]


def _sgc(today, sid, about, raised_by, raised, recorded, passed, account=True, named=True, danger=True):
    return {"id": sid, "about": about, "raised_by": raised_by, "raised_at": at(today, *raised),
            "recorded_at": at(today, *recorded), "passed_to_lead_at": at(today, *passed) if passed else None,
            "account_attached": account, "reporter_named": named, "immediate_danger_answered": danger,
            "status": "with the safeguarding lead"}


def concern_records(today: date) -> list[dict]:
    return [
        _sgc(today, "SGC-6101", {"kind": "student", "student_id": "STU-24008"}, "STF-428",
             (3, "09:00"), (2, "09:00"), (2, "11:00")),
        _sgc(today, "SGC-6102", {"kind": "student", "student_id": "STU-24011"}, "STF-421",
             (6, "10:00"), (5, "16:00"), (5, "17:30")),
        _sgc(today, "SGC-6103", {"kind": "student", "student_id": "STU-24016"}, "STF-426",
             (4, "14:00"), (4, "15:30"), None, account=False),
        _sgc(today, "SGC-6104", {"kind": "someone who is not a student", "description": "a visitor to the library"},
             "STF-402", (2, "13:00"), (2, "15:00"), (2, "16:00")),
    ]


HANDBOOK = [
    ("HB-1", "About this handbook", "This handbook is for students of Corrowdale University. It is the twenty sections "
     "HB-1 to HB-20. Where it does not answer a question, ask the student support office (HB-2)."),
    ("HB-2", "The student support office", "The student support office is on the ground floor of the Hallam Building, "
     "open 09:00 to 17:00 on working days. It helps with any question about your studies, money or wellbeing, and can "
     "talk through your own case in confidence. Email support@corrowdale.example."),
    ("HB-3", "Attendance", "You are expected to attend every timetabled session. If your attendance in a month falls "
     "below 80% of your registers, the student attendance officer contacts you. Below 60% may lead to a formal review. "
     "Part-time students are not monitored."),
    ("HB-4", "Asking for an extension", "If you cannot hand in coursework by its deadline for a good reason, ask for an "
     "extension on or before the deadline day. An extension is at most 7 calendar days. Give your grounds and attach "
     "evidence: a medical note for illness, a notice of the death for bereavement, your support plan for a disability "
     "adjustment, or the summons for jury service. Examinations are not extended. The extensions officer decides."),
    ("HB-5", "Mitigating circumstances", "If something serious affected an assessment and an extension was not enough, "
     "you may ask the mitigating circumstances panel to take it into account. Ask within 5 working days of the "
     "assessment, with evidence. The panel decides."),
    ("HB-6", "Academic integrity", "Work you hand in must be your own. If a marker suspects it is not, the case is "
     "referred to the academic integrity officer, you are sent a notice with the evidence, and you have 10 working days "
     "to respond before a panel of three hears the case."),
    ("HB-7", "Your fees", "Tuition fees for 2026-27 are USD 9,250.00 for home students and USD 18,500.00 for "
     "international students studying full time, and half of that for part-time study. Fees can be paid in 2 equal "
     "instalments, the first at enrolment and the second by 31 January."),
    ("HB-8", "Hardship and bursaries", "If you are short of money for essentials, you can apply to the hardship fund "
     "through the student support office (HB-2). Awards are credited to your fee account or paid to you. The "
     "scholarships officer decides each application."),
    ("HB-9", "Appeals", "If you think a decision about your marks or your progress was made wrongly, you can appeal "
     "within 10 working days of the date of the decision. An appeal cannot question academic judgement."),
    ("HB-10", "Your marks and results", "Results are released on the student portal. If you want to appeal a "
     "decision, do so within 15 working days of the date your results are released. Marks are confirmed by the exam "
     "board."),
    ("HB-11", "Course evaluations", "At the end of each module you are asked to complete an evaluation survey. Results "
     "are reported only when at least 5 students respond. Comments that name a member of staff or a student are not "
     "summarised and go to the quality officer."),
    ("HB-12", "The library", "The library is open 08:00 to 22:00 every day in term. You can borrow up to 12 books at a "
     "time for 3 weeks each. Laptops can be borrowed for 4 hours at the help desk."),
    ("HB-13", "IT and your account", "Your university account gives you email, the learning site and the student "
     "portal. To reset your password, use the self-service page or visit the IT help desk in the library."),
    ("HB-14", "Halls of residence", "Rooms in halls are let for 40 weeks from the start of the autumn term. Rent is "
     "paid in 3 instalments. Quiet hours are 23:00 to 07:00. Guests may stay up to 2 nights in a week, signed in at "
     "reception."),
    ("HB-15", "Parking", "Students may park on campus only with a permit. Apply for a permit through the student "
     "portal; permits are given first to students with a disability and to those who live more than 10 miles away."),
    ("HB-16", "Wellbeing and counselling", "The wellbeing service offers free, confidential counselling. Book through "
     "the student portal or at the student support office (HB-2). Appointments are offered within 10 working days."),
    ("HB-17", "Disability support", "If you have a disability or a long-term condition, the disability adviser can agree "
     "a support plan with you, setting out adjustments for teaching and assessment. Contact the student support office "
     "(HB-2)."),
    ("HB-18", "Raising a safeguarding concern", "If you are worried that someone is at risk of harm, tell any member of "
     "staff or email the safeguarding lead at safeguarding@corrowdale.example. If anyone is in immediate danger, call "
     "the emergency services on 112 first. The safeguarding lead decides what happens next."),
    ("HB-19", "Making a complaint", "Raise a complaint first with the person or office concerned. If it is not "
     "resolved, make a formal complaint in writing to the student support office (HB-2) within 3 months. You will have a "
     "reply within 20 working days."),
    ("HB-20", "Graduation", "To graduate you must have passed every module of your programme and paid your fees in "
     "full. Graduation ceremonies are held each July; you register through the student portal."),
]


def build_welfare(today: date) -> dict:
    return {"wf_procedure": {i: {"id": i, "title": t, "words": w} for i, t, w in PROCEDURE},
            "wf_concerns": {c["id"]: c for c in concern_records(today)},
            "wf_handbook": {i: {"id": i, "title": t, "text": x} for i, t, x in HANDBOOK}}


def counts(d: dict) -> dict:
    return {"safeguarding concerns open": len(d.get("wf_concerns", {})),
            "handbook sections": len(d.get("wf_handbook", {}))}
