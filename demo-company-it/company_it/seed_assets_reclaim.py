"""Seed of the reclamation part of the assets system: seats given by request beyond the role profiles, the reclamation
rules IT-SR-1 to IT-SR-3, and the reclamation runs RCL-8001 to RCL-8005.

A reclamation run is the monthly usage scan of one software product: it lists the seats not used in the 60 days before
the scan, or never used. The seats here were given by request, so a part of them goes unused; each carries the day its
holder's line manager was told the seat may be taken back, and any answer. The rules are ITP-14 and ITP-9.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("IT-SR-1", "Not used for 90 days", "A seat not used for 90 days is taken back, counted from its last use, or from the "
     "day it was assigned when it was never used. A seat last used exactly 90 days before counts as not used for 90 days. "
     "(ITP-14)"),
    ("IT-SR-2", "The line manager told first", "A seat is taken back only after the holder's line manager has been told. "
     "(ITP-14)"),
    ("IT-SR-3", "A leaver's seats", "The seats of a leaver are taken back for others. (ITP-9)"),
]
DAYS = 90
SCAN_WORDS = "seats not used in the 60 days before the scan, or never used"

# seat, product, holder, assigned days ago, last used days ago (None: never), line manager told days ago, answer
SEATS = [
    ("SEAT-6-3013", "SWP-6", "EMP-3013", 410, 75, None, None),
    ("SEAT-2-3041", "SWP-2", "EMP-3041", 380, 121, 28, None),
    ("SEAT-2-3040", "SWP-2", "EMP-3040", 300, 90, 10, None),
    ("SEAT-5-3243", "SWP-5", "EMP-3243", 260, 100, None, None),
    ("SEAT-5-3022", "SWP-5", "EMP-3022", 40, None, None, None),
    ("SEAT-4-3020", "SWP-4", "EMP-3020", 500, 104, 20,
     (18, "Keep it: Magnus runs the supplier review at the start of each quarter.")),
    ("SEAT-3-3028", "SWP-3", "EMP-3028", 620, 95, 12, None),
    ("SEAT-3-3029", "SWP-3", "EMP-3029", 131, None, 12, None),
]

# run, product, seats the scan found
RUNS = [
    ("RCL-8001", "SWP-6", ["SEAT-6-3013"]),
    ("RCL-8002", "SWP-2", ["SEAT-2-3040", "SEAT-2-3041"]),
    ("RCL-8003", "SWP-5", ["SEAT-5-3022", "SEAT-5-3243"]),
    ("RCL-8004", "SWP-4", ["SEAT-4-3020"]),
    ("RCL-8005", "SWP-3", ["SEAT-3-3028", "SEAT-3-3029"]),
]


def build(today: date) -> dict:
    seats = {}
    for sid, product, holder, assigned, used, told, answer in SEATS:
        seats[sid] = {"id": sid, "product_id": product, "employee_id": holder, "assigned_on": d_ago(today, assigned),
                      "last_used": d_ago(today, used) if used is not None else None, "given_by": "an access request",
                      "manager_told_on": d_ago(today, told) if told is not None else None,
                      "manager_answer": ({"on": d_ago(today, answer[0]), "words": answer[1]} if answer else None)}
    return {
        "as_reclamation_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "as_seats_reclaim": seats,
        "as_reclamation_runs": {r: {"id": r, "product_id": p, "scanned_on": d_ago(today, 0), "scan": SCAN_WORDS,
                                    "seats_found": list(found), "status": "awaiting the IT asset manager"}
                                for r, p, found in RUNS},
    }


def counts(d: dict) -> dict:
    return {"reclamation runs": len(d.get("as_reclamation_runs", {}))}


def _arrive(store, n: int):
    """A new reclamation run: the month's usage scan of the statistics package."""
    rid = f"RCL-{8901 + n}"
    store.data["as_reclamation_runs"][rid] = {
        "id": rid, "product_id": "SWP-6", "scanned_on": d_ago(store.settings.company_today, 0), "scan": SCAN_WORDS,
        "seats_found": ["SEAT-6-3013"], "status": "awaiting the IT asset manager"}
    return rid, f"A reclamation run, {rid}, arrived for SWP-6 Statistics package. It awaits the IT asset manager."


EVENTS = {"reclamation-run": _arrive}
