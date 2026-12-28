"""Seed of the sponsorship part of the records system: the reporting rules SPD-1 to SPD-4, the sponsored students, the
events recorded on their studies SPE-7011 to SPE-7051, and the reporting reviews SPS-7001 to SPS-7005, each one school's
events for a month.

An event holds what the records hold: the student, the kind of event, the day it takes effect where it is recorded and
the day it was reported where it was. A review is for the month its latest event was recorded in. The system works out
every deadline; nothing here is a finding written by hand.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import d_ago, is_working_day, month_name, working_day_back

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

LAST_DAY = "deadline day"  # the event's 10th working day is the university date, or the first working day after it

# id, student, kind, takes effect days ago (None: not recorded), recorded days ago, reported days ago (None: not reported)
EVENTS = [
    ("SPE-7011", "STU-24021", "withdrawal", 3, 2, None),
    ("SPE-7012", "STU-24025", "interruption of studies", 20, 19, None),
    ("SPE-7013", "STU-24009", "change of module", 12, 12, None),
    ("SPE-7021", "STU-24022", "change of programme", 15, 14, 5),
    ("SPE-7022", "STU-24005", "non-enrolment", None, 6, None),
    ("SPE-7031", "STU-24023", "withdrawal", LAST_DAY, LAST_DAY, None),
    ("SPE-7041", "STU-24024", "interruption of studies", 25, 24, 2),
    ("SPE-7051", "STU-24026", "change of module", 40, 40, None),
]

# id, school, events
REVIEWS = [
    ("SPS-7001", "SCL-11", ["SPE-7011", "SPE-7012", "SPE-7013"]),
    ("SPS-7002", "SCL-12", ["SPE-7021", "SPE-7022"]),
    ("SPS-7003", "SCL-13", ["SPE-7031"]),
    ("SPS-7004", "SCL-14", ["SPE-7041"]),
    ("SPS-7005", "SCL-11", ["SPE-7051"]),
]


def _deadline_day_event(today: date) -> tuple[str, str]:
    """The day an event takes effect and the day it is recorded, so that its 10th working day is the university date, or
    the first working day after it when the university date is not a working day."""
    due = today
    while not is_working_day(due):
        due += timedelta(days=1)
    recorded = working_day_back(due, REPORT_WORKING_DAYS - 1)
    return d_ago(date.fromisoformat(recorded), 1), recorded


def build_sponsorship(today: date) -> dict:
    effect, recorded = _deadline_day_event(today)

    def ago(n, on_the_deadline):
        return None if n is None else on_the_deadline if n == LAST_DAY else d_ago(today, n)

    events = {e: {"id": e, "student_id": s, "kind": k, "takes_effect_on": ago(a, effect), "recorded_on": ago(r, recorded),
                  "reported_on": ago(p, None)} for e, s, k, a, r, p in EVENTS}

    def month(ids):
        return month_name(max(events[i]["recorded_on"] for i in ids)[:7])

    return {"rc_sponsor_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_sponsored_students": {"sponsorship of " + s: {"student_id": s, "status": "sponsored"} for s in SPONSORED},
            "rc_sponsor_events": events,
            "rc_sponsor_reviews": {i: {"id": i, "school_id": sc, "month": month(ev), "event_ids": ev,
                                       "status": "open, for the sponsor compliance officer"} for i, sc, ev in REVIEWS}}
