"""Seed of the student outcomes part of the records system: the outcome rules OTH-1 to OTH-5, the register's counts of
each programme's entrants by status, and the outcome reports OTR-7501 to OTR-7505, each one school's programmes in one
mode of study.

A cohort holds counts of entrants by the status the register records: no student is named. The system works out the
rates and sets them against the thresholds; nothing here is a finding written by hand.
"""

from __future__ import annotations

from datetime import date

FEWEST = 20  # a rate on fewer entrants is given but not set against the threshold
# the thresholds by mode of study: (continuation, completion), in per cent
THRESHOLDS = {"full-time": (80.0, 75.0), "part-time": (60.0, 55.0)}

RULES = [
    ("OTH-1", "Continuation", "The share of the entrants of 2024 to 2025 who are still studying or have qualified one "
     "year on. The threshold is 80% full time and 60% part time."),
    ("OTH-2", "Completion", "The share of the entrants of 2021 to 2022 who have qualified four years on. The threshold "
     "is 75% full time and 55% part time."),
    ("OTH-3", "At the threshold", "A rate exactly at the threshold is at it, which is not below it."),
    ("OTH-4", "Too few to judge", "A rate on fewer than 20 entrants is given but not set against the threshold."),
    ("OTH-5", "Unknown statuses", "An entrant with no status recorded is unknown. If counting the unknown entrants as "
     "continuing or as not continuing would put a rate on either side of the threshold, the rate cannot be told."),
]

# programme, mode, continuation (continuing, qualified, left, unknown), completion (qualified, studying, left, unknown)
COHORTS = [
    ("PRG-21", "full-time", (88, 2, 10, 0), (80, 6, 14, 0)),
    ("PRG-22", "full-time", (96, 0, 24, 0), (78, 7, 15, 0)),
    ("PRG-27", "full-time", (2, 11, 2, 0), (14, 0, 1, 0)),
    ("PRG-23", "full-time", (153, 0, 47, 0), (160, 10, 30, 0)),
    ("PRG-24", "full-time", (78, 0, 17, 5), (82, 4, 14, 0)),
    ("PRG-25", "full-time", (42, 0, 8, 0), (40, 2, 8, 0)),
    ("PRG-26", "full-time", (36, 0, 4, 0), (28, 2, 10, 0)),
    ("PRG-23", "part-time", (22, 0, 8, 0), (17, 4, 9, 0)),
]

# id, school, mode, programmes
REPORTS = [
    ("OTR-7501", "SCL-11", "full-time", ["PRG-21", "PRG-22", "PRG-27"]),
    ("OTR-7502", "SCL-12", "full-time", ["PRG-23"]),
    ("OTR-7503", "SCL-13", "full-time", ["PRG-24"]),
    ("OTR-7504", "SCL-14", "full-time", ["PRG-25", "PRG-26"]),
    ("OTR-7505", "SCL-12", "part-time", ["PRG-23"]),
]


def build_outcomes(today: date) -> dict:
    def c(t, names):
        return dict(zip(names, t))
    return {"rc_outcome_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "rc_outcome_cohorts": {f"outcomes of {p} {m}": {
                "programme_id": p, "mode": m,
                "continuation_entrants_2024_to_2025": c(a, ("still studying", "qualified", "left", "unknown")),
                "completion_entrants_2021_to_2022": c(b, ("qualified", "still studying", "left", "unknown"))}
                for p, m, a, b in COHORTS},
            "rc_outcome_reports": {i: {"id": i, "school_id": s, "mode": m, "programmes": ps,
                                       "status": "to prepare for the quality committee"} for i, s, m, ps in REPORTS}}
