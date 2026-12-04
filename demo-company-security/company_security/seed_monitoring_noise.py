"""Seed of the noise part of security monitoring: the noise rules SE-NR-1 to SE-NR-4 and the monthly detection reviews
SEDV-6101 to SEDV-6104, each with the alert tallies of the detection rules it covers.

A detection review covers a group of detection rules for one calendar month. For each rule it holds what the alert
queue closed that month: the alerts closed as false positives, the alerts closed as true positives, and the alerts
still open, which are not judged. Noisy Detection Rule Report reads one review with every rule measured.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, period_of

RULES = [
    ("SE-NR-1", "Enough alerts to judge", "A rule is judged only when 20 or more of its alerts were closed in the month. "
     "Exactly 20 is enough. Alerts still open are not counted."),
    ("SE-NR-2", "Noisy", "A rule whose false positives are 80 per cent or more of its closed alerts is noisy. Exactly 80 "
     "per cent counts as noisy."),
    ("SE-NR-3", "For review", "A rule whose false positives are 50 per cent or more, and below 80 per cent, of its "
     "closed alerts is for review. Exactly 50 per cent counts."),
    ("SE-NR-4", "Working", "Every other rule with enough alerts is working."),
]
MIN_CLOSED = 20
NOISY_SHARE = 80.0
REVIEW_SHARE = 50.0
STATUS = "awaiting the detection engineer"

# detection review, scope, months back, {rule: (false positives, true positives, still open)}
REVIEWS = [
    ("SEDV-6101", "Endpoint rules", 1, {
        "SEDR-19": (188, 12, 4), "SEDR-34": (40, 10, 0), "SEDR-33": (26, 14, 2), "SEDR-16": (18, 1, 0),
        "SEDR-24": (9, 13, 1), "SEDR-26": (10, 30, 0), "SEDR-22": (4, 3, 0)}),
    ("SEDV-6102", "Identity and mail rules", 1, {
        "SEDR-11": (300, 20, 6), "SEDR-12": (5, 25, 0), "SEDR-13": (79, 21, 3), "SEDR-20": (2, 6, 0),
        "SEDR-21": (60, 40, 1)}),
    ("SEDV-6103", "Network rules", 1, {
        "SEDR-14": (12, 8, 2), "SEDR-18": (45, 0, 0), "SEDR-27": (30, 30, 0), "SEDR-30": (10, 40, 0)}),
    ("SEDV-6104", "Cloud and data rules", 1, {
        "SEDR-25": (4, 18, 0), "SEDR-29": (8, 20, 1), "SEDR-35": (1, 2, 0)}),
]

# rule: the most common cause of its false positives in the queue's closing notes, and the tuning that would leave it out
CAUSES = {
    "SEDR-19": ("the software deployment tool's own encoded commands", "leave out commands signed by the software deployment tool"),
    "SEDR-34": ("remote support tools the service desk installs", "leave out the remote support tools on the approved software list"),
    "SEDR-33": ("the finance team's own reporting macros", "leave out macros from the finance reporting templates"),
    "SEDR-11": ("one account locked by an old password on a phone", "count failures across five or more accounts only"),
    "SEDR-13": ("staff travelling to the sales offices abroad", "leave out countries on the approved travel list"),
    "SEDR-21": ("supplier portals registered within the month", "leave out domains on the supplier register"),
    "SEDR-18": ("the plant's own maintenance laptops", "leave out the maintenance laptops of plant engineering"),
    "SEDR-14": ("the nightly copy to the backup server", "leave out transfers to the backup server"),
    "SEDR-27": ("the service desk's remote support sessions", "leave out sessions from the service desk's workstations"),
}


def review_record(today: date, rid, scope, months_back, tallies) -> dict:
    return {"id": rid, "scope": scope, "period": period_of(today, months_back), "prepared_on": d_ago(today, 0),
            "rules_covered": list(tallies),
            "tallies": [{"rule_id": r, "false_positives": fp, "true_positives": tp, "still_open": o,
                         **({"most_common_false_positive": CAUSES[r][0], "tuning_suggested": CAUSES[r][1]}
                            if r in CAUSES else {})}
                        for r, (fp, tp, o) in tallies.items()],
            "status": STATUS}


def build(today: date) -> dict:
    return {
        "mo_noise_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_detection_reviews": {row[0]: review_record(today, *row) for row in REVIEWS},
    }


def counts(d: dict) -> dict:
    return {"detection reviews": len(d.get("mo_detection_reviews", {}))}


def _arrive(store, n: int):
    """A new detection review: the endpoint rules for the month just gone, with their tallies."""
    rid = f"SEDV-{6901 + n}"
    store.data["mo_detection_reviews"][rid] = review_record(store.settings.company_today, rid, "Endpoint rules", 1,
                                                            REVIEWS[0][3])
    return rid, f"A detection review, {rid}, is ready for the endpoint rules. Its noise report awaits the detection engineer."


EVENTS = {"detection-review": _arrive}
