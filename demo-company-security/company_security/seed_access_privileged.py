"""Seed of the privileged access part of access security: the review rules SE-PA-1 to SE-PA-4, the quarterly
privileged access reviews SEPV-8401 to SEPV-8406 and the privileged assignments SEPA-8501 and up.

A privileged access review covers one privileged role for a quarter. It names the departments whose people may hold the
role. An assignment gives one account a role: the day it was assigned and the day the account last used it, or none
where it never did. Privileged Access Review Preparation reads one review with a keep or remove proposal worked out for
each assignment, for the role's owner to certify. The assignments of SEPV-8405 and SEPV-8406 are the ones the change
decide_privileged_assignment is tried on.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import d_ago

RULES = [
    ("SE-PA-1", "Unused", "An assignment the account has not used in 90 days or more is proposed for removal. Exactly "
     "90 days counts."),
    ("SE-PA-2", "Never used", "An assignment never used and assigned more than 30 days before is proposed for removal. "
     "Exactly 30 days is not more."),
    ("SE-PA-3", "Department", "An assignment whose holder works in a department the review does not name is proposed "
     "for removal."),
    ("SE-PA-4", "Service accounts", "An assignment held by a service account is confirmed by the account's owner each "
     "quarter."),
]
UNUSED_DAYS = 90
NEVER_USED_DAYS = 30
STATUS = "open for certification"

# review, role, quarter, departments allowed, opened days ago
REVIEWS = [
    ("SEPV-8401", "SEPR-1", ["DEP-13"], 3),
    ("SEPV-8402", "SEPR-7", ["DEP-11", "DEP-13"], 3),
    ("SEPV-8403", "SEPR-6", ["DEP-13"], 3),
    ("SEPV-8404", "SEPR-5", ["DEP-13"], 3),
    ("SEPV-8405", "SEPR-8", ["DEP-12", "DEP-13"], 3),
    ("SEPV-8406", "SEPR-4", ["DEP-13"], 3),
]

# assignment, role, account, assigned days ago, last used days ago (None: never)
ASSIGNMENTS = [
    ("SEPA-8501", "SEPR-1", "SEU-8111", 900, 2),
    ("SEPA-8502", "SEPR-1", "SEU-8112", 400, 89),
    ("SEPA-8503", "SEPR-1", "SEU-8113", 300, 90),
    ("SEPA-8504", "SEPR-1", "SEU-8114", 700, 1),
    ("SEPA-8511", "SEPR-7", "SEU-8115", 900, 5),
    ("SEPA-8512", "SEPR-7", "SEU-8116", 200, 30),
    ("SEPA-8513", "SEPR-7", "SEU-8117", 150, 12),
    ("SEPA-8521", "SEPR-6", "SEU-8118", 800, 3),
    ("SEPA-8522", "SEPR-6", "SEU-8113", 45, None),
    ("SEPA-8523", "SEPR-6", "SEU-8119", 30, None),
    ("SEPA-8531", "SEPR-5", "SEU-8111", 900, 7),
    ("SEPA-8532", "SEPR-5", "SEU-8120", 500, 20),
    ("SEPA-8541", "SEPR-8", "SEU-8161", 700, 4),
    ("SEPA-8542", "SEPR-8", "SEU-8116", 300, 15),
    ("SEPA-8543", "SEPR-8", "SEU-8145", 700, 89),
    ("SEPA-8544", "SEPR-8", "SEU-8112", 200, 12),
    ("SEPA-8551", "SEPR-4", "SEU-8113", 400, 89),
]


def quarter_of(day: date) -> str:
    return f"Q{(day.month - 1) // 3 + 1} {day.year}"


def review_record(today: date, rid, role, departments, opened) -> dict:
    return {"id": rid, "role_id": role, "quarter": quarter_of(today - timedelta(days=opened)), "departments_allowed": list(departments),
            "opened_on": d_ago(today, opened), "status": STATUS}


def build(today: date) -> dict:
    return {
        "ac_privileged_review_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ac_privileged_reviews": {row[0]: review_record(today, *row) for row in REVIEWS},
        "ac_privileged_assignments": {a: {"id": a, "role_id": r, "account_id": acc, "assigned_on": d_ago(today, n),
                                          "last_used_on": d_ago(today, used) if used is not None else None}
                                      for a, r, acc, n, used in ASSIGNMENTS},
    }


def counts(d: dict) -> dict:
    return {"privileged access reviews": len(d.get("ac_privileged_reviews", {})),
            "privileged assignments": len(d.get("ac_privileged_assignments", {}))}


def _arrive(store, n: int):
    """A new review: the firewall administrator role, opened on the company date, with the role's assignments."""
    rid = f"SEPV-{8901 + n}"
    today = store.settings.company_today
    store.data["ac_privileged_reviews"][rid] = review_record(today, rid, "SEPR-5", ["DEP-13"], 0)
    return rid, f"A privileged access review, {rid}, is opened. Its pack awaits the role's owner."


EVENTS = {"privileged-review": _arrive}
