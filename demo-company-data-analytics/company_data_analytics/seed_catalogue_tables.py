"""Seed of the tables part of the data catalogue: the tables of the warehouse DTT-1 to DTT-25, each with its schema, its
domain, its layer, its owner and steward, its classification, whether it is certified, how often it is refreshed, the
pipeline that loads or builds it, the tables it is built from (its lineage) and its columns.

The tables are the company's shared map of its data: the agents of every system name a table by its id, and the system
parts read its owner, its lineage and its columns from here. A table of the source layer is loaded by a pipeline from a
business system; a table of the core and mart layers is built from other tables. A column marked personal is one the
classification register holds as personal data. DTT-24 and DTT-25 give the description the catalogue holds too, or None.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

SET = "ca_tables"

# table, name, domain, layer, owner, steward, classification, certified, refresh, pipeline, built from, critical,
# columns as (name, type, personal)
TABLES = [
    ("DTT-1", "raw.OrderLines", "DTD-1", "source", "EMP-3350", "EMP-3726", "internal", False, "every hour", "DTP-1", [],
     False, [("OrderId", "integer", False), ("LineNo", "integer", False), ("ProductCode", "text", False),
             ("Quantity", "integer", False), ("UnitPrice", "decimal", False), ("NetAmount", "decimal", False),
             ("OrderDate", "date", False), ("CustomerId", "integer", False), ("Region", "text", False)]),
    ("DTT-2", "raw.LedgerEntries", "DTD-2", "source", "EMP-3151", "EMP-3727", "restricted", False, "every night", "DTP-2",
     [], False, [("EntryId", "integer", False), ("AccountCode", "text", False), ("Amount", "decimal", False),
                 ("PostingDate", "date", False), ("CostCentre", "text", False), ("Entity", "text", False)]),
    ("DTT-3", "raw.StockMovements", "DTD-3", "source", "EMP-3033", "EMP-3735", "internal", False, "every hour", "DTP-3",
     [], False, [("MovementId", "integer", False), ("ProductCode", "text", False), ("Site", "text", False),
                 ("Quantity", "integer", False), ("MovedAt", "timestamp", False), ("MovementType", "text", False)]),
    ("DTT-4", "raw.ServiceVisits", "DTD-5", "source", "EMP-3054", "EMP-3726", "internal", False, "every night", "DTP-4",
     [], False, [("VisitId", "integer", False), ("ContractId", "text", False), ("TechnicianId", "text", False),
                 ("ArrivedAt", "timestamp", False), ("FinishedAt", "timestamp", False), ("Outcome", "text", False)]),
    ("DTT-5", "raw.Customers", "DTD-1", "source", "EMP-3350", "EMP-3727", "personal", False, "every night", "DTP-5", [],
     False, [("CustomerId", "integer", False), ("Name", "text", True), ("Email", "text", True), ("Phone", "text", True),
             ("Region", "text", False), ("CreatedOn", "date", False)]),
    ("DTT-11", "sales.Orders", "DTD-1", "core", "EMP-3350", "EMP-3724", "internal", True, "every hour", "DTP-1",
     ["DTT-1"], True, [("OrderId", "integer", False), ("OrderDate", "date", False), ("CustomerId", "integer", False),
                       ("Region", "text", False), ("Channel", "text", False), ("NetAmount", "decimal", False),
                       ("Status", "text", False)]),
    ("DTT-12", "sales.OrderLines", "DTD-1", "core", "EMP-3350", "EMP-3724", "internal", True, "every hour", "DTP-1",
     ["DTT-1"], True, [("OrderId", "integer", False), ("LineNo", "integer", False), ("ProductCode", "text", False),
                       ("Quantity", "integer", False), ("NetAmount", "decimal", False)]),
    ("DTT-13", "sales.Customers", "DTD-1", "core", "EMP-3350", "EMP-3724", "personal", True, "every night", "DTP-5",
     ["DTT-5"], True, [("CustomerId", "integer", False), ("Name", "text", True), ("Email", "text", True),
                       ("Region", "text", False), ("Segment", "text", False)]),
    ("DTT-14", "sales.DailyRevenue", "DTD-1", "mart", "EMP-3350", "EMP-3724", "internal", True, "every hour", "DTP-1",
     ["DTT-11"], True, [("Day", "date", False), ("Region", "text", False), ("Channel", "text", False),
                        ("Revenue", "decimal", False), ("Orders", "integer", False)]),
    ("DTT-15", "finance.LedgerEntries", "DTD-2", "core", "EMP-3151", "EMP-3727", "restricted", True, "every night", "DTP-2",
     ["DTT-2"], True, [("EntryId", "integer", False), ("AccountCode", "text", False), ("Amount", "decimal", False),
                       ("PostingDate", "date", False), ("CostCentre", "text", False), ("Entity", "text", False)]),
    ("DTT-16", "finance.MonthEndBalances", "DTD-2", "mart", "EMP-3151", "EMP-3727", "restricted", True, "every night",
     "DTP-2", ["DTT-15"], True, [("Month", "text", False), ("AccountCode", "text", False), ("Entity", "text", False),
                                 ("Balance", "decimal", False)]),
    ("DTT-17", "ops.StockMovements", "DTD-3", "core", "EMP-3033", "EMP-3735", "internal", True, "every hour", "DTP-3",
     ["DTT-3"], False, [("MovementId", "integer", False), ("ProductCode", "text", False), ("Site", "text", False),
                        ("Quantity", "integer", False), ("MovedAt", "timestamp", False)]),
    ("DTT-18", "ops.StockCover", "DTD-3", "mart", "EMP-3033", "EMP-3735", "internal", True, "every hour", "DTP-3",
     ["DTT-17"], True, [("Day", "date", False), ("ProductCode", "text", False), ("Site", "text", False),
                        ("DaysOfCover", "decimal", False)]),
    ("DTT-19", "service.Visits", "DTD-5", "core", "EMP-3054", "EMP-3726", "internal", True, "every night", "DTP-4",
     ["DTT-4"], False, [("VisitId", "integer", False), ("ContractId", "text", False), ("TechnicianId", "text", False),
                        ("ArrivedAt", "timestamp", False), ("FinishedAt", "timestamp", False),
                        ("Outcome", "text", False)]),
    ("DTT-20", "service.VisitPerformance", "DTD-5", "mart", "EMP-3054", "EMP-3726", "internal", True, "every night",
     "DTP-4", ["DTT-19"], True, [("Week", "text", False), ("Region", "text", False), ("Visits", "integer", False),
                                 ("FirstTimeFixRate", "decimal", False)]),
    ("DTT-21", "sales.RegionTargets", "DTD-1", "mart", "EMP-3350", "EMP-3725", "internal", False, "every month", None, [],
     False, [("Month", "text", False), ("Region", "text", False), ("Target", "decimal", False)]),
    ("DTT-22", "people.Headcount", "DTD-6", "mart", "EMP-3015", "EMP-3737", "personal", True, "every night", None, [],
     False, [("Month", "text", False), ("Department", "text", False), ("EmployeeId", "text", True),
             ("Grade", "text", False)]),
    ("DTT-23", "sandbox.OrdersCopy", "DTD-1", "sandbox", "EMP-3725", "EMP-3725", "internal", False, "by hand", None,
     ["DTT-11"], False, [("OrderId", "integer", False), ("OrderDate", "date", False), ("Region", "text", False),
                         ("NetAmount", "decimal", False)]),
    ("DTT-24", "support.CaseContacts", "DTD-4", "core", "EMP-3043", "EMP-3737", "personal", False, "every night", "DTP-5",
     [], False, [("CaseId", "integer", False), ("Name", "text", True), ("Phone", "text", True),
                 ("Topic", "text", False)]),
    ("DTT-25", "support.CallbackRequests", "DTD-4", "core", "EMP-3043", "EMP-3737", "internal", False, "every night",
     "DTP-5", [], False, [("CallbackId", "integer", False), ("ContactName", "text", False),
                          ("ContactPhone", "text", False), ("RequestedDate", "date", False),
                          ("Region", "text", False)]),
]
# table: the description the catalogue holds and the days back it was written, or None where it holds none
DESCRIBED = {"DTT-24": ("One row for each support case, with the person to call back and what the case is about.", 30),
             "DTT-25": None}


def _described(table: str, today: date) -> dict:
    if table not in DESCRIBED:
        return {}
    text, back = DESCRIBED[table] or (None, None)
    return {"description": text, "described_on": d_ago(today, back) if text else None}


def build(today: date) -> dict:
    return {SET: {t: {"id": t, "name": name, "domain_id": domain, "layer": layer, "owner_id": owner, "steward_id": steward,
                      "classification": cls, "certified": certified, "refresh": refresh, "pipeline_id": pipeline,
                      "built_from": list(built), "critical": critical,
                      "columns": [{"name": c, "type": ty, "personal": p} for c, ty, p in cols],
                      **_described(t, today)}
                  for t, name, domain, layer, owner, steward, cls, certified, refresh, pipeline, built, critical, cols
                  in TABLES}}


def counts(d: dict) -> dict:
    return {"tables": len(d.get(SET, {}))}


# ---------------------------------------------------------------- helpers the system parts import

def table_of(d: dict, table_id) -> dict | None:
    return d.get(SET, {}).get(str(table_id or "").strip().upper())


def table_words(d: dict, table_id) -> str:
    """'DTT-11 sales.Orders', or the id alone when the catalogue holds no such table."""
    t = table_of(d, table_id)
    return f"{t['id']} {t['name']}" if t else str(table_id)


def downstream(d: dict, table_id) -> list:
    """Every table built from the table, near or far, in id order of discovery: the lineage read forward."""
    found, queue = [], [table_id]
    while queue:
        current = queue.pop(0)
        for t in d.get(SET, {}).values():
            if current in t["built_from"] and t["id"] not in found and t["id"] != table_id:
                found.append(t["id"])
                queue.append(t["id"])
    return found
