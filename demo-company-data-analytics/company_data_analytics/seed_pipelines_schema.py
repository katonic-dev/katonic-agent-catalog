"""Seed of the schema changes part of the pipelines and data quality system: the impact rules DT-SI-1 to DT-SI-3 and the
schema changes DTS-601 to DTS-613, each to one column of one table: DTS-601 to DTS-604 and DTS-608 to DTS-610 proposed,
DTS-605 to DTS-607 and DTS-611 to DTS-613 approved. DTS-608 to DTS-613 are the records the decisions are tried on.

Schema Change Impact Report reads one proposed change with every downstream table, dashboard and model feature measured
by the column-level lineage of the data catalogue.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-SI-1", "Assets that read the column", "An asset breaks where it reads the changed column of the table. A table "
     "that reads the column carries it on under the same name, so an asset that reads that column of it breaks too."),
    ("DT-SI-2", "Assets downstream of a table that breaks", "A table that breaks stops refreshing, so every asset that "
     "reads it breaks too, whichever of its columns it reads."),
    ("DT-SI-3", "Owners and use", "Each asset is given with its owner and how often it was used over the last 30 days: "
     "queries for a table, views for a dashboard and scoring runs for a model feature. An asset that breaks with no "
     "owner on file is named for the change approver."),
]
STATUS = "proposed, awaiting the change approver"
APPROVED = "approved, notice to be sent"

# change, table, column, change, new name or type (or None), proposed by, days back, clock, and the status where it
# is not STATUS
CHANGES = [
    ("DTS-601", "DTT-11", "Channel", "drop the column", None, "EMP-3724", 1, "11:20"),
    ("DTS-602", "DTT-19", "Outcome", "rename the column", "VisitOutcome", "EMP-3726", 0, "09:05"),
    ("DTS-603", "DTT-15", "Amount", "change the type of the column", "text", "EMP-3727", 2, "14:40"),
    ("DTS-604", "DTT-13", "Name", "drop the column", None, "EMP-3724", 0, "10:15"),
    ("DTS-605", "DTT-14", "Orders", "rename the column", "OrderCount", "EMP-3724", 6, "10:40", APPROVED),
    ("DTS-606", "DTT-13", "Region", "drop the column", None, "EMP-3724", 5, "15:10", APPROVED),
    ("DTS-607", "DTT-20", "Week", "change the type of the column", "date", "EMP-3726", 4, "09:30", APPROVED),
    ("DTS-608", "DTT-14", "Channel", "rename the column", "SalesChannel", "EMP-3724", 0, "09:15"),
    ("DTS-609", "DTT-20", "FirstTimeFixRate", "rename the column", "FixRate", "EMP-3726", 0, "09:45"),
    ("DTS-610", "DTT-22", "Department", "rename the column", "DepartmentId", "EMP-3723", 1, "13:20"),
    ("DTS-611", "DTT-18", "Day", "rename the column", "CoverDate", "EMP-3727", 6, "11:10", APPROVED),
    ("DTS-612", "DTT-21", "Target", "rename the column", "TargetAmount", "EMP-3724", 5, "12:30", APPROVED),
    ("DTS-613", "DTT-20", "FirstTimeFixRate", "change the type of the column", "decimal(5,3)", "EMP-3726", 5, "10:05",
     APPROVED),
]


def build(today: date) -> dict:
    return {
        "pi_schema_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "pi_schema_changes": {c: {"id": c, "table_id": t, "column": col, "change": what, "to": to, "proposed_by": who,
                                  "proposed_at": at(today, back, clock), "status": (rest or [STATUS])[0]}
                              for c, t, col, what, to, who, back, clock, *rest in CHANGES},
    }


def counts(d: dict) -> dict:
    return {"schema changes": len(d.get("pi_schema_changes", {}))}


def _arrive(store, n: int):
    """A new proposed change: drop the column Status of sales.Orders."""
    cid = f"DTS-{901 + n}"
    store.data["pi_schema_changes"][cid] = {"id": cid, "table_id": "DTT-11", "column": "Status",
                                            "change": "drop the column", "to": None, "proposed_by": "EMP-3724",
                                            "proposed_at": at(store.settings.company_today, 0, "11:00"),
                                            "status": STATUS}
    return cid, f"A schema change, {cid}, was proposed to DTT-11 sales.Orders. It awaits the change approver."


EVENTS = {"schema-change": _arrive}
