"""Seed of the coverage part of security monitoring: the coverage rules SE-CM-1 to SE-CM-4, the threat profiles
SETP-1 and up and the coverage reviews SECV-9501 and up.

A threat profile names a kind of attacker the company expects and the techniques that kind uses, each with a priority.
A coverage review asks how the inventory of detection rules covers one profile. Attack Technique Coverage Map reads one
review with each technique of the profile measured against the rules tagged with it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

TEST_DAYS = 200
RULES = [
    ("SE-CM-1", "Covered", "A technique is covered when at least one detection rule tagged with it is switched on and "
     "was tested in the last 200 days. A test exactly 200 days before counts."),
    ("SE-CM-2", "Untested", "A technique is untested when a rule tagged with it is switched on, but none was tested in "
     "the last 200 days or ever."),
    ("SE-CM-3", "Not covered", "A technique is not covered when no rule is tagged with it, or every rule tagged with "
     "it is switched off."),
    ("SE-CM-4", "Top gaps", "The gaps are listed with the techniques not covered first, then the untested ones, and "
     "inside each the high priority techniques of the profile first."),
]

# profile: id, name, words, techniques with priority
PROFILES = [
    ("SETP-1", "Ransom groups", "Groups that get in by mail or a stolen sign-in, spread, and encrypt files for ransom.",
     [("SETQ-102", "high"), ("SETQ-107", "high"), ("SETQ-109", "high"), ("SETQ-111", "high"), ("SETQ-117", "high"),
      ("SETQ-110", "medium"), ("SETQ-112", "medium"), ("SETQ-120", "medium"), ("SETQ-122", "medium")]),
    ("SETP-2", "Business mail fraud", "People who take over a mailbox to redirect a payment.",
     [("SETQ-101", "high"), ("SETQ-103", "high"), ("SETQ-118", "high"), ("SETQ-104", "medium"),
      ("SETQ-105", "medium")]),
    ("SETP-3", "An insider taking data", "A member of staff or a contractor who takes company data out.",
     [("SETQ-115", "high"), ("SETQ-116", "high"), ("SETQ-113", "medium"), ("SETQ-114", "medium"),
      ("SETQ-121", "medium")]),
]

# review: id, profile, opened (days ago)
REVIEWS = [("SECV-9501", "SETP-1", 1), ("SECV-9502", "SETP-2", 1), ("SECV-9503", "SETP-3", 0)]


def review_record(today: date, rid, profile, days) -> dict:
    return {"id": rid, "profile_id": profile, "opened_on": d_ago(today, days), "status": "open"}


def build(today: date) -> dict:
    return {
        "mo_coverage_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_threat_profiles": {p: {"id": p, "name": n, "words": w,
                                   "techniques": [{"technique_id": t, "priority": pr} for t, pr in techs]}
                               for p, n, w, techs in PROFILES},
        "mo_coverage_reviews": {r[0]: review_record(today, *r) for r in REVIEWS},
    }


def counts(d: dict) -> dict:
    return {"threat profiles": len(d.get("mo_threat_profiles", {})),
            "coverage reviews": len(d.get("mo_coverage_reviews", {}))}


def _arrive(store, n: int):
    """A new coverage review of the business mail fraud profile."""
    rid = f"SECV-{9591 + n}"
    store.data["mo_coverage_reviews"][rid] = review_record(store.settings.company_today, rid, "SETP-2", 0)
    return rid, f"A coverage review, {rid}, is opened for the threat profile SETP-2. Its coverage map awaits drafting."


EVENTS = {"coverage-review": _arrive}
