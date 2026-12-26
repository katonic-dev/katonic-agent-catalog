"""Seed of the reply part of mail protection: the verdicts the security analysts confirmed, SEVC-6501 to SEVC-6505, each
over one campaign with the reports employees made of it, SECR-6601 and up.

A confirmed verdict is the analyst's word on one campaign: the sender, the subject, the verdict, who confirmed it and
when. Each report of a campaign gives its sender and subject, the employee who reported it, when, and the day a reply was
sent where one was.
Phishing Reporter Reply reads one confirmed verdict and drafts the reply to each employee who reported the campaign, in
the approved wording for the verdict. SEVC-6505 is the one the change send_reporter_replies is tried on.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

STATUS = "verdict confirmed, replies to send"

# verdict: sender, subject, verdict, confirmed by, confirmed days ago and clock
VERDICTS = [
    ("SEVC-6501", "billing@parcelhub-notices.example", "Your parcel could not be delivered", "phishing", "EMP-3702", 1,
     "11:20"),
    ("SEVC-6502", "rota@tarnwell-staffing.example", "Shift swap request", "simulation", "EMP-3713", 2, "15:05"),
    ("SEVC-6503", "scans@copier-docs.example", "Scanned document 4471", "malware", "EMP-3704", 1, "09:40"),
    ("SEVC-6504", "events@tarnwell.example", "Site open day sign-up", "safe", "EMP-3703", 3, "13:30"),
    ("SEVC-6505", "prizes@gift-draw.example", "You have won a hamper", "spam", "EMP-3702", 1, "10:15"),
]

CAMPAIGN = {row[0]: (row[1], row[2]) for row in VERDICTS}

# report: the campaign of a verdict, reported by, reported days ago and clock, replied days ago (None: no reply sent)
REPORTS = [
    ("SECR-6601", "SEVC-6501", "EMP-3044", 2, "08:41", None),
    ("SECR-6602", "SEVC-6501", "EMP-3016", 2, "08:57", 1),
    ("SECR-6603", "SEVC-6501", "EMP-3055", 2, "09:12", None),
    ("SECR-6611", "SEVC-6502", "EMP-3025", 3, "10:02", None),
    ("SECR-6612", "SEVC-6502", "EMP-3034", 3, "10:15", None),
    ("SECR-6613", "SEVC-6502", "EMP-3025", 3, "10:48", None),
    ("SECR-6621", "SEVC-6503", "EMP-3042", 2, "16:30", None),
    ("SECR-6622", "SEVC-6503", "EMP-3009", 2, "16:44", None),
    ("SECR-6631", "SEVC-6504", "EMP-3051", 4, "12:05", None),
    ("SECR-6641", "SEVC-6505", "EMP-3037", 2, "08:20", None),
    ("SECR-6642", "SEVC-6505", "EMP-3038", 2, "08:45", 1),
    ("SECR-6643", "SEVC-6505", "EMP-3037", 2, "09:05", None),
]


def verdict_record(today: date, vid, sender, subject, verdict, by, days, clock) -> dict:
    return {"id": vid, "sender_address": sender, "subject": subject, "verdict": verdict, "confirmed_by": by,
            "confirmed_at": at(today, days, clock), "status": STATUS}


def build(today: date) -> dict:
    return {
        "ml_confirmed_verdicts": {row[0]: verdict_record(today, *row) for row in VERDICTS},
        "ml_campaign_reports": {r: {"id": r, "sender_address": CAMPAIGN[v][0], "subject": CAMPAIGN[v][1],
                                    "reported_by": by, "reported_at": at(today, days, clock),
                                    "replied_on": d_ago(today, replied) if replied is not None else None}
                                for r, v, by, days, clock, replied in REPORTS},
    }


def counts(d: dict) -> dict:
    return {"confirmed verdicts": len(d.get("ml_confirmed_verdicts", {})),
            "campaign reports": len(d.get("ml_campaign_reports", {}))}


def _arrive(store, n: int):
    """A new confirmed verdict: a safe email, with the one report of SEVC-6504 again."""
    vid = f"SEVC-{6901 + n}"
    today = store.settings.company_today
    store.data["ml_confirmed_verdicts"][vid] = verdict_record(today, vid, "events@tarnwell.example",
                                                              "Site open day sign-up", "safe", "EMP-3703", 0, "09:30")
    return vid, f"An analyst confirms a verdict, {vid}. Its replies await drafting."


EVENTS = {"verdict-confirmed": _arrive}
