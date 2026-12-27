"""Seed of the column reads part of the data catalogue: which columns of which table each table, dashboard and model
feature reads (column-level lineage), with how often it was used over the last 30 days.

A table is used by queries, a dashboard by views and a model feature by the model's scoring runs. The schema change
impact report and the lineage checks read these.
"""

from __future__ import annotations

from datetime import date

SET = "ca_column_reads"

# read, asset, kind of asset, feature (for a model), table read, columns read, uses over 30 days
READS = [
    ("DTV-1", "DTT-14", "table", None, "DTT-11", ["OrderDate", "Region", "Channel", "NetAmount"], 410),
    ("DTV-2", "DTT-23", "table", None, "DTT-11", ["OrderId", "OrderDate", "Region", "NetAmount"], 3),
    ("DTV-3", "DTB-1", "dashboard", None, "DTT-11", ["OrderDate", "Status"], 1850),
    ("DTV-4", "DTB-1", "dashboard", None, "DTT-14", ["Day", "Revenue", "Orders"], 1850),
    ("DTV-5", "DTB-5", "dashboard", None, "DTT-14", ["Region", "Channel", "Revenue"], 240),
    ("DTV-6", "DTB-5", "dashboard", None, "DTT-21", ["Month", "Region", "Target"], 240),
    ("DTV-7", "DTM-1", "model feature", "orders by channel", "DTT-11", ["OrderDate", "Channel"], 4),
    ("DTV-8", "DTT-20", "table", None, "DTT-19", ["VisitId", "Outcome", "ArrivedAt", "FinishedAt"], 30),
    ("DTV-9", "DTB-3", "dashboard", None, "DTT-20", ["Week", "Region", "Visits", "FirstTimeFixRate"], 312),
    ("DTV-10", "DTB-6", "dashboard", None, "DTT-20", ["Week", "FirstTimeFixRate"], 6),
    ("DTV-11", "DTM-3", "model feature", "visit length", "DTT-19", ["ArrivedAt", "FinishedAt"], 30),
    ("DTV-12", "DTT-16", "table", None, "DTT-15", ["AccountCode", "Entity", "Amount", "PostingDate"], 30),
    ("DTV-13", "DTB-4", "dashboard", None, "DTT-16", ["Month", "AccountCode", "Entity", "Balance"], 96),
    ("DTV-14", "DTM-2", "model feature", "customer region", "DTT-13", ["CustomerId", "Region"], 30),
    ("DTV-15", "DTT-18", "table", None, "DTT-17", ["ProductCode", "Site", "Quantity", "MovedAt"], 720),
    ("DTV-16", "DTB-2", "dashboard", None, "DTT-18", ["Day", "ProductCode", "Site", "DaysOfCover"], 520),
    ("DTV-17", "DTB-7", "dashboard", None, "DTT-18", ["Site", "DaysOfCover"], 75),
    ("DTV-18", "DTM-4", "model feature", "days of cover", "DTT-18", ["DaysOfCover"], 30),
    ("DTV-19", "DTB-5", "dashboard", None, "DTT-11", ["OrderDate", "Region", "NetAmount", "Status"], 240),
    ("DTV-20", "DTB-8", "dashboard", None, "DTT-14", ["Day", "Region", "Revenue"], 0),
    ("DTV-21", "DTB-8", "dashboard", None, "DTT-21", ["Month", "Region", "Target"], 0),
    ("DTV-22", "DTB-9", "dashboard", None, "DTT-13", ["CustomerId", "Segment"], 0),
    ("DTV-23", "DTB-10", "dashboard", None, "DTT-13", ["CustomerId", "Email"], 0),
    ("DTV-24", "DTB-11", "dashboard", None, "DTT-22", ["Grade"], 0),
]


def build(today: date) -> dict:
    return {SET: {r: {"id": r, "asset_id": a, "asset_kind": k, "feature": f, "table_id": t, "columns": list(c),
                      "uses_30_days": u}
                  for r, a, k, f, t, c, u in READS}}


def counts(d: dict) -> dict:
    return {"column reads": len(d.get(SET, {}))}


def reads_of(d: dict, table_id: str) -> list:
    """The reads of a table's columns, in id order."""
    return [r for r in d.get(SET, {}).values() if r["table_id"] == table_id]
