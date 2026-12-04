"""Seed of the breach part of the risk system: the breach review rules RX-KB-1 to RX-KB-5, and the indicator breach
reviews RXKB-5101 to RXKB-5105, one for each unit and month-end reading.

At each month end the indicators of a unit are read. The risk manager reviews them: each indicator over its threshold,
with its trend and the incidents and open issues linked to its risk, so that the risk owner states the cause and the
action. Key Risk Indicator Breach Review reads one review with every indicator of the unit measured. The indicators,
readings and incidents are those of the register part; the issues are the control testing system's.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

WINDOW_DAYS = 90

RULES = [
    ("RX-KB-1", "Over the threshold", "A reading over its threshold is a breach. A reading at the threshold is not over "
     "it."),
    ("RX-KB-2", "Trend", "The trend is the last three readings to the review's reading, oldest first, and whether the "
     "latest is up, down or the same as the one before."),
    ("RX-KB-3", "Linked incidents", f"The incidents logged against the indicator's risk in the {WINDOW_DAYS} days to the "
     "reading. An incident logged after the reading is not linked."),
    ("RX-KB-4", "Linked open issues", "The open issues raised against a control of the indicator's risk. A closed issue "
     "is not linked."),
    ("RX-KB-5", "Cause and action", "The risk owner states the cause and the action for each breach."),
]

# review, unit, the month-end reading it reviews (days before the company date)
REVIEWS = [
    ("RXKB-5101", "RXU-1", 2),
    ("RXKB-5102", "RXU-2", 2),
    ("RXKB-5103", "RXU-4", 2),
    ("RXKB-5104", "RXU-5", 61),
    ("RXKB-5105", "RXU-6", 2),
]
STATUS = "awaiting the risk manager"
ARRIVALS = [0, 2]


def review_record(today: date, rid, unit, read) -> dict:
    return {"id": rid, "unit_id": unit, "reading_on": d_ago(today, read), "status": STATUS}


def build(today: date) -> dict:
    return {
        "rk_breach_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rk_breach_reviews": {r[0]: review_record(today, *r) for r in REVIEWS},
    }


def counts(d: dict) -> dict:
    return {"indicator breach reviews": len(d.get("rk_breach_reviews", {}))}


def _arrive(store, n: int):
    """A new review: the indicators of a unit on file, read again at the latest month end."""
    row = REVIEWS[ARRIVALS[n % len(ARRIVALS)]]
    rid = f"RXKB-{5901 + n}"
    store.data["rk_breach_reviews"][rid] = review_record(store.settings.company_today, rid, row[1], 2)
    return rid, (f"The month-end indicators of {row[1]} were read, and the breach review {rid} was opened. It awaits the "
                 "risk manager.")


EVENTS = {"indicator-readings": _arrive}
