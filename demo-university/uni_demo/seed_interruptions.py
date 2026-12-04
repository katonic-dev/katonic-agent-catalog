"""Seed of the interruptions part of the records system: the interruption rules ISR-1 to ISR-5 and the requests to
interrupt studies IRQ-7101 to IRQ-7105, each with the student, the grounds, the day the interruption starts, its length,
the day the request was received and any evidence.

A request holds what the student sent. The system measures every rule, the fee effect and the visa effect; nothing here
is a finding written by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

MOST_MONTHS = 12
LATE_DAYS = 30
EVIDENCE_AFTER_MONTHS = 3
# the share of the year's fee charged by the term the interruption starts in: (term, last day of the term in days after
# the university date, share)
TERM_SHARES = [("autumn term", 31, 0.25), ("spring term", 121, 0.5), ("summer term", 274, 1.0)]

RULES = [
    ("ISR-1", "Length", "An interruption lasts at most 12 months. Exactly 12 months is within the limit."),
    ("ISR-2", "When asked", "The request is received before the interruption starts, or at most 30 days after it starts."),
    ("ISR-3", "Evidence", "An interruption of more than 3 months on health or personal grounds carries evidence, such as a "
     "letter from a doctor. One of 3 months or less needs none."),
    ("ISR-4", "Fee effect", "A student who interrupts is charged a share of the year's fee by the term the interruption "
     "starts in: 25% in the autumn term, 50% in the spring term and the whole fee in the summer term. A part-time "
     "student's fee is half the full-time fee."),
    ("ISR-5", "Visa effect", "A sponsored student's interruption is reportable to the immigration authority under SPD-1, "
     "within 10 working days of the day it starts. A student who is not sponsored has no visa effect."),
]

# id, student, grounds, starts (days from today, negative is past), months, received days ago, evidence
REQUESTS = [
    ("IRQ-7101", "STU-24012", "health", 10, 6, 2, "a letter from a doctor"),
    ("IRQ-7102", "STU-24025", "personal", -20, 12, 19, "a letter from a family support service"),
    ("IRQ-7103", "STU-24014", "personal", 40, 18, 3, "a letter from a family support service"),
    ("IRQ-7104", "STU-24003", "work placement", -45, 2, 0, None),
    ("IRQ-7105", "STU-24024", "health", -25, 5, 24, "to follow"),
]


def build_interruptions(today: date) -> dict:
    return {"rc_interruption_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_interruption_requests": {i: {"id": i, "student_id": s, "grounds": g, "starts_on": d_ago(today, -n),
                                             "months": m, "received_on": d_ago(today, r), "evidence": e,
                                             "status": "received, awaiting the registry"}
                                         for i, s, g, n, m, r, e in REQUESTS}}
