"""Seed of the board part of security assurance: the board report rules SE-BD-1 to SE-BD-6 and the quarter packs
SEBQ-9401 and up, each with the quarter's incident counts, its operational figures and three extracts of the security
risk register, SERK-1 and up.

Each quarter the head of information security reports to the board. A quarter pack holds what the report is drawn
from: the incidents of the quarter by severity beside the quarter before, the median time to triage an alert and the
share of staff who clicked a simulated phishing mail, and three risks of the register, each with its owner's
assessment in free text. Board Security Report reads one pack: a model picks, for each risk, the direction its owner's
assessment gives, and the system writes the figures and the points for the board.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

TRIAGE_TARGET_MINUTES = 30
PLACES = ("first risk", "second risk", "third risk")
DIRECTIONS = ("rising", "steady", "falling", "not said")
SEVERITIES = ("critical", "high", "medium", "low")
RULES = [
    ("SE-BD-1", "Incidents of the quarter", "The incidents of the quarter by severity, beside the quarter before."),
    ("SE-BD-2", "Operational figures", f"The median time to triage an alert against the target of "
     f"{TRIAGE_TARGET_MINUTES} minutes, and the share of staff who clicked a simulated phishing mail beside the "
     "quarter before. A median of exactly the target is within it."),
    ("SE-BD-3", "First risk", "The direction the owner's assessment gives the first risk: rising, steady or falling, "
     "or not said."),
    ("SE-BD-4", "Second risk", "The same for the second risk."),
    ("SE-BD-5", "Third risk", "The same for the third risk."),
    ("SE-BD-6", "Points for the board", "One point for each critical incident count above none, each figure outside "
     "its target and each rising risk."),
]

# pack: id, quarter ended (days ago), incidents (critical, high, medium, low), the quarter before, median triage
# minutes, click rate percent, click rate the quarter before, risks: (id, title, owner, the owner's assessment)
PACKS = [
    ("SEBQ-9401", 61, (1, 2, 5, 9), (0, 3, 4, 11), 42, 6.5, 8.0, [
        ("SERK-1", "Ransom attack on the plant network", "EMP-3700",
         "Two suppliers in our sector were hit in the quarter, and the plant network still has segments that are not "
         "separated. We judge this risk higher than in the quarter before."),
        ("SERK-2", "Mailbox takeover and payment fraud", "EMP-3709",
         "Multi-factor sign-in covers every finance mailbox. The assessment is unchanged from the quarter before."),
        ("SERK-3", "Loss of customer data from cloud storage", "EMP-3712",
         "The public links that were found are closed and the scan runs every day. We judge this risk lower than in "
         "the quarter before."),
    ]),
    ("SEBQ-9402", 153, (0, 3, 4, 11), (0, 2, 6, 8), 30, 8.0, 7.5, [
        ("SERK-1", "Ransom attack on the plant network", "EMP-3700",
         "The work to separate the plant network is on plan. The assessment is unchanged from the quarter before."),
        ("SERK-2", "Mailbox takeover and payment fraud", "EMP-3709",
         "Three attempted payment redirections reached finance staff, against one in the quarter before. The risk "
         "has gone up."),
        ("SERK-4", "A supplier with access to the ERP", "EMP-3710",
         "The supplier's assurance report was received late in the quarter. No assessment was made in the quarter."),
    ]),
    ("SEBQ-9403", 244, (0, 2, 6, 8), (0, 2, 5, 10), 24, 7.5, 9.0, [
        ("SERK-1", "Ransom attack on the plant network", "EMP-3700",
         "Backups of the plant servers were restored in a test. We judge this risk lower than in the quarter "
         "before."),
        ("SERK-2", "Mailbox takeover and payment fraud", "EMP-3709",
         "No attempt reached finance staff in the quarter. The assessment is unchanged."),
        ("SERK-3", "Loss of customer data from cloud storage", "EMP-3712",
         "The storage scan found nothing new. The assessment is unchanged."),
    ]),
]


def pack_record(today: date, pid, ended, incidents, before, triage, clicks, clicks_before, risks) -> dict:
    return {"id": pid, "quarter_ended_on": d_ago(today, ended), "presenter_id": "EMP-3700",
            "incidents": dict(zip(SEVERITIES, incidents)), "incidents_quarter_before": dict(zip(SEVERITIES, before)),
            "median_triage_minutes": triage, "phishing_click_percent": clicks,
            "phishing_click_percent_quarter_before": clicks_before,
            "risks": [{"id": r, "title": t, "owner_id": o, "assessment": a} for r, t, o, a in risks],
            "status": "pack closed, narrative awaited"}


def build(today: date) -> dict:
    return {
        "sa_board_report_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "sa_quarter_packs": {p[0]: pack_record(today, *p) for p in PACKS},
    }


def counts(d: dict) -> dict:
    return {"quarter packs": len(d.get("sa_quarter_packs", {}))}


def _arrive(store, n: int):
    """A quarter pack is closed: the pack of SEBQ-9403 again, under a new id."""
    pid = f"SEBQ-{9491 + n}"
    store.data["sa_quarter_packs"][pid] = pack_record(store.settings.company_today, *((pid,) + PACKS[2][1:]))
    return pid, f"A quarter pack is closed as {pid}. Its narrative for the board is awaited."


EVENTS = {"quarter-pack-closed": _arrive}
