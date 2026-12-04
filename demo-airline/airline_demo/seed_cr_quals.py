"""Seed of the crew system, the part of Crew Qualification Expiry List: the dates to which each crew member's
qualifications are valid (the licence or the cabin crew attestation, the medical certificate, recurrent training and
recency), as the crew training office records them.

A qualification is valid up to and including its date. A date not recorded is left empty. Each function takes the
company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# A qualification that lapses within this many days of the review is listed to renew. Exactly this many is within.
WINDOW_DAYS = 60

ITEMS = {
    "captain": ("licence", "medical certificate", "recurrent training", "recency"),
    "first officer": ("licence", "medical certificate", "recurrent training", "recency"),
    "cabin crew": ("cabin crew attestation", "medical certificate", "recurrent training"),
}


def qualifications(today: date) -> list[dict]:
    """Days from the company date to the end of each qualification's validity; None is not recorded."""
    ahead = {
        # CRM-2101: the medical certificate lapses in 20 days, with planned duties after it
        "CRM-2101": {"licence": 900, "medical certificate": 20, "recurrent training": 150, "recency": 75},
        # CRM-2102: every qualification current
        "CRM-2102": {"licence": 1100, "medical certificate": 200, "recurrent training": 240, "recency": 61},
        # CRM-2103: recency exactly on the window
        "CRM-2103": {"licence": 700, "medical certificate": 300, "recurrent training": 120, "recency": 60},
        # CRM-2104: recurrent training lapsed three days ago
        "CRM-2104": {"licence": 800, "medical certificate": 180, "recurrent training": -3, "recency": 90},
        # CRM-2105: no medical certificate date recorded
        "CRM-2105": {"cabin crew attestation": 1500, "medical certificate": None, "recurrent training": 100},
    }
    return [{"crew_id": cid, "item": item, "valid_to": None if n is None else d_ago(today, -n),
             "recorded_by": "crew training office"}
            for cid, items in ahead.items() for item, n in items.items()]


def build_quals(today: date) -> dict:
    # The training file of each crew member, which holds the expiry list drafts. A list, so the crew ids stay the crew
    # system's record set alone.
    return {"cr_qualifications": qualifications(today),
            "cr_training_files": [{"id": cid} for cid in ("CRM-2101", "CRM-2102", "CRM-2103", "CRM-2104", "CRM-2105")]}
