"""Seed of the remediation part of exposure management: the remediation rules SE-VR-1 to SE-VR-5 of the vulnerability
management standard and the accepted fix shortlists SESL-5301 to SESL-5304.

An accepted shortlist is the fix shortlist of one scan run as the vulnerability management lead accepted it: the day it
was accepted, who accepted it, and each finding with the rank accepted. The rules set the days to fix for each rank,
counted from the day of acceptance, and move a due date that is not a working day to the next working day.
Vulnerability Remediation Request reads one accepted shortlist with one request worked out for each asset owner.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("SE-VR-1", "Fix first", "A finding accepted as fix first is fixed within 7 days of the day the shortlist is "
     "accepted."),
    ("SE-VR-2", "Fix next", "A finding accepted as fix next is fixed within 14 days of acceptance."),
    ("SE-VR-3", "Fix in cycle", "A finding accepted as fix in cycle is fixed within 30 days of acceptance."),
    ("SE-VR-4", "Working days", "A due date that is not a working day moves to the next working day. A due date on a "
     "working day stays."),
    ("SE-VR-5", "No fix published", "A finding with no fix published gets no due date: its owner agrees a workaround "
     "with the vulnerability management lead."),
]
DAYS = {"fix first": 7, "fix next": 14, "fix in cycle": 30}
STATUS = "accepted; requests not yet raised"

# accepted shortlist, scan run, accepted days ago, accepted by, findings with the rank accepted
SHORTLISTS = [
    ("SESL-5301", "SESR-5101", 1, "EMP-3708", [("SEF-5201", "fix first"), ("SEF-5202", "fix first"),
                                              ("SEF-5203", "fix in cycle"), ("SEF-5204", "fix in cycle"),
                                              ("SEF-5205", "fix in cycle")]),
    ("SESL-5302", "SESR-5102", 2, "EMP-3708", [("SEF-5211", "fix next"), ("SEF-5212", "fix in cycle"),
                                              ("SEF-5213", "fix in cycle")]),
    ("SESL-5303", "SESR-5103", 0, "EMP-3708", [("SEF-5221", "fix next"), ("SEF-5222", "no fix published"),
                                              ("SEF-5223", "no fix published"), ("SEF-5224", "fix in cycle"),
                                              ("SEF-5225", "fix in cycle")]),
    ("SESL-5304", "SESR-5104", 0, "EMP-3708", [("SEF-5231", "fix in cycle")]),
]


def shortlist_record(today: date, sid, run, accepted, by, rows) -> dict:
    return {"id": sid, "scan_run_id": run, "accepted_on": d_ago(today, accepted), "accepted_by": by,
            "findings": [{"finding_id": f, "rank": rank} for f, rank in rows], "status": STATUS}


def build(today: date) -> dict:
    return {
        "ex_remediation_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ex_accepted_shortlists": {row[0]: shortlist_record(today, *row) for row in SHORTLISTS},
    }


def counts(d: dict) -> dict:
    return {"accepted shortlists": len(d.get("ex_accepted_shortlists", {}))}


def _arrive(store, n: int):
    """A shortlist accepted: the workstations' run, accepted on the company date."""
    sid = f"SESL-{5901 + n}"
    store.data["ex_accepted_shortlists"][sid] = shortlist_record(store.settings.company_today, sid, "SESR-5104", 0,
                                                                 "EMP-3708", [("SEF-5231", "fix in cycle")])
    return sid, f"A fix shortlist, {sid}, is accepted. Its remediation requests await the vulnerability management lead."


EVENTS = {"shortlist-accepted": _arrive}
