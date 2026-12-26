"""Seed of the grants part of the data warehouse: the recertification rules DT-RA-1 to DT-RA-4, the grants of read
access on restricted and personal tables (DTGR-*: each with its holder, the department the holder was in when it was
granted, when it was granted and when it was last used) and the recertifications DTRT-501 to DTRT-504, one for each of
four data owners.

The holder's department now is the company register's. Sensitive Data Access Recertification reads one
recertification with each grant on the owner's sensitive tables measured: in use, unused for 90 days, or role changed.
DTRT-504 and its grants DTGR-10 to DTGR-14 are the ones a named member of staff decides on
(systems/warehouse_decisions.py).
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-RA-1", "In scope", "A recertification covers every grant of read access on the restricted and personal tables "
     "of one data owner."),
    ("DT-RA-2", "Unused", "A grant is unused where it was last used 90 days or more before the recertification, exactly "
     "90 included, or was never used and was granted 90 days or more before it."),
    ("DT-RA-3", "Role changed", "A grant's role has changed where the holder's department now differs from the "
     "department the holder was in when it was granted. The sentence says whether the access policy lists the new "
     "department for the table's classification."),
    ("DT-RA-4", "Decision", "The data owner revokes or keeps each grant. The recertification changes no grant."),
]
WINDOW = 90
# grant, holder, table, department when granted, granted days back, last used days back (None for never)
GRANTS = [
    ("DTGR-1", "EMP-3002", "DTT-15", "DEP-11", 400, 2),
    ("DTGR-2", "EMP-3003", "DTT-16", "DEP-11", 300, 90),
    ("DTGR-3", "EMP-3021", "DTT-15", "DEP-11", 250, 12),
    ("DTGR-4", "EMP-3058", "DTT-16", "DEP-25", 200, 89),
    ("DTGR-5", "EMP-3043", "DTT-13", "DEP-21", 380, 1),
    ("DTGR-6", "EMP-3044", "DTT-13", "DEP-21", 140, None),
    ("DTGR-7", "EMP-3040", "DTT-13", "DEP-20", 220, 5),
    ("DTGR-8", "EMP-3017", "DTT-22", "DEP-12", 500, 3),
    ("DTGR-9", "EMP-3016", "DTT-22", "DEP-12", 160, 20),
    ("DTGR-10", "EMP-3044", "DTT-24", "DEP-21", 150, 4),
    ("DTGR-11", "EMP-3039", "DTT-24", "DEP-20", 170, 90),
    ("DTGR-12", "EMP-3034", "DTT-24", "DEP-21", 175, 8),
    ("DTGR-13", "EMP-3016", "DTT-24", "DEP-20", 120, 6),
    ("DTGR-14", "EMP-3043", "DTT-24", "DEP-21", 160, 2),
]
STATUS = "open, awaiting the data owner"
RECERTIFICATIONS = [("DTRT-501", "EMP-3151"), ("DTRT-502", "EMP-3350"), ("DTRT-503", "EMP-3015"), ("DTRT-504", "EMP-3043")]


def build(today: date) -> dict:
    return {
        "wh_recert_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "wh_grants": {g: {"id": g, "holder_id": who, "table_id": t, "department_at_grant": dep,
                          "granted_at": at(today, granted, "10:00"),
                          "last_used_at": at(today, used, "14:30") if used is not None else None}
                      for g, who, t, dep, granted, used in GRANTS},
        "wh_recertifications": {r: {"id": r, "owner_id": owner, "opened_at": at(today, 0, "06:50"), "status": STATUS}
                                for r, owner in RECERTIFICATIONS},
    }


def counts(d: dict) -> dict:
    return {"access recertifications": len(d.get("wh_recertifications", {}))}


def _arrive(store, n: int):
    """A new recertification for the finance data owner, a copy of DTRT-501."""
    rid = f"DTRT-{901 + n}"
    source = build(store.settings.company_today)["wh_recertifications"]["DTRT-501"]  # as at the start, undecided
    store.data["wh_recertifications"][rid] = {**source,
                                              "id": rid, "opened_at": at(store.settings.company_today, 0, "07:10")}
    return rid, f"An access recertification, {rid}, was opened. It awaits the data owner."


EVENTS = {"access-recertification": _arrive}
