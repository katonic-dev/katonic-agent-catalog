"""Seed of the sponsorship part of the records system: the reporting rules SPD-1 to SPD-4, the sponsored students, the
events recorded on their studies SPE-7011 to SPE-7051, and the reporting reviews SPS-7001 to SPS-7005, each one school's
events for a month.

An event holds what the records hold: the student, the kind of event, the day it takes effect where it is recorded and
the day it was reported where it was. The system works out every deadline; nothing here is a finding written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

REPORT_WORKING_DAYS = 10
REPORTABLE = ("withdrawal", "interruption of studies", "change of programme", "non-enrolment")

RULES = [
    ("SPD-1", "Reportable events", "A sponsored student's withdrawal, interruption of studies, change of programme or "
     "failure to enrol by the enrolment deadline is reportable to the immigration authority."),
    ("SPD-2", "Deadline", "A reportable event is reported within 10 working days of the day it takes effect. A report on "
     "the 10th working day is in time."),
    ("SPD-3", "Not reportable", "A change of module, of personal tutor or of contact details is not reportable."),
    ("SPD-4", "Day not recorded", "An event recorded without the day it takes effect cannot be given a deadline until the "
     "day is recorded."),
]

SPONSORED = ["STU-24005", "STU-24009", "STU-24021", "STU-24022", "STU-24023", "STU-24024", "STU-24025", "STU-24026"]

# id, student, kind, takes effect days ago (None: not recorded), recorded days ago, reported days ago (None: not reported)
EVENTS = [
    ("SPE-7011", "STU-24021", "withdrawal", 3, 2, None),
    ("SPE-7012", "STU-24025", "interruption of studies", 20, 19, None),
    ("SPE-7013", "STU-24009", "change of module", 12, 12, None),
    ("SPE-7021", "STU-24022", "change of programme", 15, 14, 5),
    ("SPE-7022", "STU-24005", "non-enrolment", None, 6, None),
    ("SPE-7031", "STU-24023", "withdrawal", 14, 13, None),
    ("SPE-7041", "STU-24024", "interruption of studies", 25, 24, 2),
    ("SPE-7051", "STU-24026", "change of module", 40, 40, None),
]

# id, school, month, events
REVIEWS = [
    ("SPS-7001", "SCL-11", "November 2026", ["SPE-7011", "SPE-7012", "SPE-7013"]),
    ("SPS-7002", "SCL-12", "November 2026", ["SPE-7021", "SPE-7022"]),
    ("SPS-7003", "SCL-13", "November 2026", ["SPE-7031"]),
    ("SPS-7004", "SCL-14", "November 2026", ["SPE-7041"]),
    ("SPS-7005", "SCL-11", "October 2026", ["SPE-7051"]),
]


def build_sponsorship(today: date) -> dict:
    def ago(n):
        return None if n is None else d_ago(today, n)

    return {"rc_sponsor_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_sponsored_students": {"sponsorship of " + s: {"student_id": s, "status": "sponsored"} for s in SPONSORED},
            "rc_sponsor_events": {e: {"id": e, "student_id": s, "kind": k, "takes_effect_on": ago(a), "recorded_on": ago(r),
                                      "reported_on": ago(p)} for e, s, k, a, r, p in EVENTS},
            "rc_sponsor_reviews": {i: {"id": i, "school_id": sc, "month": mo, "event_ids": ev,
                                       "status": "open, for the sponsor compliance officer"} for i, sc, mo, ev in REVIEWS}}
