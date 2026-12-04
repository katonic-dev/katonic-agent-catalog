"""Seed of the attestations part of the compliance system: the attestation rules RX-PA-1 to RX-PA-4, the attestation
campaign RXPC-1, the attestations RXAR-1 onwards, the long leave on file, and the follow-ups of each manager's team
RXAF-9301 to RXAF-9305.

Each year staff attest that they have read the code of conduct. A campaign opens on a day and is due on another; a
person who joins after it opened has 30 days from their start. After the due date the compliance officer follows up
each manager's team: who has not attested, with a reminder drafted for each, and the exceptions, such as long leave.
Policy Attestation Follow-Up reads one team with every member measured. It proposes no discipline.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

JOINER_DAYS = 30

RULES = [
    ("RX-PA-1", "Due", f"Everyone in the campaign attests by its due date. A person who joined after the campaign opened "
     f"attests within {JOINER_DAYS} days of starting. A person who has not started yet is left out."),
    ("RX-PA-2", "Not attested", "A person past their due date with no attestation has not attested, and a reminder is "
     "drafted for them."),
    ("RX-PA-3", "Exception", "A person on long leave on the due date is an exception: no reminder is drafted."),
    ("RX-PA-4", "No discipline", "The follow-up lists who has not attested. It proposes no discipline."),
]

# campaign, title, opened and due (days before the company date)
CAMPAIGNS = [("RXPC-1", "Code of conduct 2026", 45, 15)]

# attestation, campaign, employee, attested (days before the company date)
ATTESTATIONS = [
    ("RXAR-1", "RXPC-1", "EMP-3004", 40), ("RXAR-2", "RXPC-1", "EMP-3006", 8), ("RXAR-3", "RXPC-1", "EMP-3008", 30),
    ("RXAR-4", "RXPC-1", "EMP-3026", 41), ("RXAR-5", "RXPC-1", "EMP-3240", 33), ("RXAR-6", "RXPC-1", "EMP-3255", 20),
    ("RXAR-7", "RXPC-1", "EMP-3047", 44), ("RXAR-8", "RXPC-1", "EMP-3048", 39), ("RXAR-9", "RXPC-1", "EMP-3049", 36),
    ("RXAR-10", "RXPC-1", "EMP-3200", 25), ("RXAR-11", "RXPC-1", "EMP-3201", 18), ("RXAR-12", "RXPC-1", "EMP-3202", 42),
    ("RXAR-13", "RXPC-1", "EMP-3203", 31), ("RXAR-14", "RXPC-1", "EMP-3204", 29), ("RXAR-15", "RXPC-1", "EMP-3034", 35),
]

# leave, employee, from and to (days before the company date; negative: still to come)
LEAVE = [("RXLV-1", "EMP-3027", 60, -30), ("RXLV-2", "EMP-3035", 20, -40)]

# follow-up, campaign, manager
FOLLOW_UPS = [
    ("RXAF-9301", "RXPC-1", "EMP-3003"),
    ("RXAF-9302", "RXPC-1", "EMP-3025"),
    ("RXAF-9303", "RXPC-1", "EMP-3046"),
    ("RXAF-9304", "RXPC-1", "EMP-3034"),
    ("RXAF-9305", "RXPC-1", "EMP-3033"),
]
STATUS = "awaiting the compliance officer"
ARRIVALS = [0, 1]


def follow_up_record(today: date, fid, campaign, manager) -> dict:
    return {"id": fid, "campaign_id": campaign, "manager_id": manager, "opened_on": today.isoformat(), "status": STATUS}


def build(today: date) -> dict:
    return {
        "cp_attestation_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "cp_campaigns": {c: {"id": c, "title": t, "opened_on": d_ago(today, o), "due_on": d_ago(today, du)}
                         for c, t, o, du in CAMPAIGNS},
        "cp_attestations": {a: {"id": a, "campaign_id": c, "employee_id": e, "attested_on": d_ago(today, n)}
                            for a, c, e, n in ATTESTATIONS},
        "cp_long_leave": {lv: {"id": lv, "employee_id": e, "from": d_ago(today, f), "to": d_ago(today, t)}
                          for lv, e, f, t in LEAVE},
        "cp_attestation_follow_ups": {f[0]: follow_up_record(today, *f) for f in FOLLOW_UPS},
    }


def counts(d: dict) -> dict:
    return {"attestations": len(d.get("cp_attestations", {})),
            "attestation follow-ups": len(d.get("cp_attestation_follow_ups", {}))}


def _arrive(store, n: int):
    """A new follow-up: a manager's team on file, followed up again."""
    row = FOLLOW_UPS[ARRIVALS[n % len(ARRIVALS)]]
    fid = f"RXAF-{9901 + n}"
    store.data["cp_attestation_follow_ups"][fid] = follow_up_record(store.settings.company_today, fid, *row[1:])
    return fid, f"The attestation follow-up {fid} for the team of {row[2]} was opened. It awaits the compliance officer."


EVENTS = {"attestation-follow-up": _arrive}
