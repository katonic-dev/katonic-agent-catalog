"""Seed of the engineering system, the part of Safety Occurrence Trend Report: the safety office's monthly tally of
occurrences by event category, for the fifteen months to the month before the company's month, and the three months the
report can be run for.

A count not recorded is left empty. The months are counted back from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import month_back

# A month's count is above the alert level when it is more than the average of the twelve months before it plus twice
# their standard deviation. A count exactly on the alert level is within it.
HISTORY_MONTHS = 12
SPREAD = 2
CATEGORIES = ("bird strike", "unruly passenger", "unstable approach", "rejected take-off")

# Oldest month first: fifteen months, the last of them the month before the company's month.
TALLY = {
    "bird strike":       [2, 1, 3, 2, 2, 3, 1, 2, 2, 3, 2, 1, 2, 2, 6],
    "unruly passenger":  [3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
    "unstable approach": [None, 4, 5, 4, 6, 5, 4, 5, 4, 5, 6, 4, 5, 4, 5],
    "rejected take-off": [1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1],
}
REPORT_MONTHS = 3


def build_trend(today: date) -> dict:
    n = len(TALLY["bird strike"])
    months = [month_back(today, n - i) for i in range(n)]
    return {"en_occurrence_tally": {m: {c: TALLY[c][i] for c in CATEGORIES} for i, m in enumerate(months)},
            "en_trend_months": [{"id": m} for m in months[-REPORT_MONTHS:]]}
