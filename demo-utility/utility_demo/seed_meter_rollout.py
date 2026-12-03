"""Meter data, part 3: the smart meter rollout, in weekly batches, with each failed installation as the installer recorded
it, and the rollout rules SM-1 to SM-5 that say from the recorded cause whether a revisit is needed and what it needs.

Nothing here books a revisit, changes a meter or contacts a customer. Every installer and premises named here is
simulated.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [  # id, cause as the installer records it, standing, what the revisit needs
    ("SM-1", "no access", "revisit", "an appointment booked with the customer"),
    ("SM-2", "unsafe meter position", "revisit", "the meter position made safe by an electrician first"),
    ("SM-3", "no signal", "revisit", "an external aerial kit"),
    ("SM-4", "customer refused", "no revisit", "the customer stays on the existing meter and is referred to the customer team"),
    ("SM-5", "cause not recorded", "cannot be told", "the cause to be recorded by the installer before a revisit can be planned"),
]
INSTALLER = "Fenwick Metering"

# batch id, area, region, planned, failed jobs: (job id, premises, old meter, cause or None, installer's note)
BATCHES = [
    ("SMB-7101", "Orchard Gate and Tallowby Down", "Tallowby", 36, []),
    ("SMB-7102", "Mill Cross", "Marlow Reach", 40, [
        ("SMJ-71021", "14 Mill Cross Road, Marlow Reach", "MTR-6214", "no access", "No answer at the door, card left."),
        ("SMJ-71022", "21 Mill Cross Road, Marlow Reach", "MTR-6221", "no access", "Meter cupboard locked; neighbour holds the key."),
        ("SMJ-71023", "3 Mill Cross Lane, Marlow Reach", "MTR-6233", "no signal", "Meter in a cellar; no mobile signal at the meter.")]),
    ("SMB-7103", "Quay Terrace and Saltings Road", "Port Ilvane", 30, [
        ("SMJ-71031", "9 Quay Terrace, Port Ilvane", "MTR-6309", "unsafe meter position", "Meter board is a cracked backing board with old wiring."),
        ("SMJ-71032", "17 Saltings Road, Port Ilvane", "MTR-6317", "customer refused", "The customer asked to keep the existing meter.")]),
    ("SMB-7104", "Tanner Row", "Marlow Reach", 25, [
        ("SMJ-71041", "8 Tanner Row, Marlow Reach", "MTR-6408", "no access", "Gate padlocked."),
        ("SMJ-71042", "30 Tanner Row, Marlow Reach", "MTR-6430", None, "")]),
]


def build_meter_rollout(today: date) -> dict:
    batches = {}
    for bid, area, region, planned, failed in BATCHES:
        jobs = [{"job_id": j, "premises": p, "existing_meter": m, "attempted_on": d_ago(today, 3 + n % 3), "cause": c,
                 "installer_note": note} for n, (j, p, m, c, note) in enumerate(failed)]
        batches[bid] = {"id": bid, "area": area, "region": region, "installer": INSTALLER, "status": "closed",
                        "week_from": d_ago(today, 8), "week_to": d_ago(today, 2), "planned": planned,
                        "installed": planned - len(failed), "failed_installations": jobs}
    rules = {i: {"id": i, "cause": c, "gives": g, "revisit_needs": r} for i, c, g, r in RULES}
    return {"md_rollout_batches": batches, "md_rollout_rules": rules}


def counts(d: dict) -> dict:
    return {"smart meter rollout batches closed": len(d.get("md_rollout_batches", {}))}
