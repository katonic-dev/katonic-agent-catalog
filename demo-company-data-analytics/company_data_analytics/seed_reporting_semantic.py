"""Seed of the semantic part of the reporting and metrics system: the semantic model rules DT-SM-1 to DT-SM-4, the
query log of the warehouse over the last 90 days (DTQL-*: each a query shape with its joins, measures and grouped
columns, and how often it ran), the glossary's synonyms, and the semantic model requests DTSM-701 to DTSM-703, one for
each domain.

Semantic Model Draft reads one request with each join, measure and dimension seen in use measured: a join whose
columns cover the whole key of the table joined to, a join that may multiply rows, a measure or a dimension.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-SM-1", "Joins seen in use", "The draft holds only the joins the query log of the last 90 days shows, each with "
     "how often it ran."),
    ("DT-SM-2", "Joins that may multiply rows", "A join is safe only where its columns cover the whole key of the table "
     "joined to. Where they do not, or the table has no key on file, the join may multiply rows and is flagged."),
    ("DT-SM-3", "Measures and dimensions", "A measure is an aggregate the log shows; a dimension is a column the log "
     "groups by. Each takes the glossary term of its column, with the term's synonyms, where one is on file."),
    ("DT-SM-4", "Review", "The analytics engineer reviews and merges the draft. Nothing is merged or published by the "
     "draft."),
]
# the glossary term of a column, and the synonyms of a term
COLUMN_TERMS = {"NetAmount": "DTG-2", "OrderId": "DTG-1", "CustomerId": "DTG-8",
                "DaysOfCover": "DTG-5", "Balance": "DTG-6"}
SYNONYMS = {"DTG-1": ["order count"], "DTG-2": ["sales", "net sales"], "DTG-5": ["days of cover", "cover"],
            "DTG-6": ["closing balance"], "DTG-8": ["client"]}
# query, domain, joins as (from, to, [(column of from, column of to)]), measures as (expression, table),
# grouped columns as (table, column), runs, days ago of the last run
LOG = [
    ("DTQL-1", "sales", [("DTT-11", "DTT-13", [("CustomerId", "CustomerId")])], [("SUM(NetAmount)", "DTT-11")],
     [("DTT-13", "Segment"), ("DTT-11", "Region")], 41, 1),
    ("DTQL-2", "sales", [], [("SUM(NetAmount)", "DTT-11"), ("COUNT(OrderId)", "DTT-11")],
     [("DTT-11", "Channel"), ("DTT-11", "OrderDate")], 64, 0),
    ("DTQL-3", "sales", [("DTT-11", "DTT-12", [("OrderId", "OrderId")])],
     [("SUM(NetAmount)", "DTT-11"), ("SUM(Quantity)", "DTT-12")], [("DTT-12", "ProductCode")], 17, 2),
    ("DTQL-4", "sales", [("DTT-11", "DTT-23", [("OrderId", "OrderId")])], [("COUNT(OrderId)", "DTT-11")],
     [("DTT-11", "Region")], 3, 9),
    ("DTQL-5", "finance", [], [("SUM(Balance)", "DTT-16")], [("DTT-16", "Entity"), ("DTT-16", "AccountCode")], 22, 1),
    ("DTQL-6", "finance", [("DTT-16", "DTT-15", [("AccountCode", "AccountCode"), ("Entity", "Entity")])],
     [("SUM(Balance)", "DTT-16"), ("SUM(Amount)", "DTT-15")], [("DTT-15", "CostCentre")], 12, 3),
    ("DTQL-7", "operations",
     [("DTT-17", "DTT-18", [("CAST(MovedAt AS date)", "Day"), ("ProductCode", "ProductCode"), ("Site", "Site")])],
     [("SUM(Quantity)", "DTT-17"), ("AVG(DaysOfCover)", "DTT-18")], [("DTT-17", "Site")], 26, 1),
    ("DTQL-8", "operations", [], [("AVG(DaysOfCover)", "DTT-18")], [("DTT-18", "ProductCode"), ("DTT-18", "Day")], 38,
     0),
]
STATUS = "open, awaiting the analytics engineer"
REQUESTS = [("DTSM-701", "sales", "EMP-3724"), ("DTSM-702", "finance", "EMP-3727"), ("DTSM-703", "operations", "EMP-3735")]


def build(today: date) -> dict:
    return {
        "rp_semantic_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rp_query_log": {q: {"id": q, "domain": dom,
                             "joins": [{"from": f, "to": t, "on": [list(p) for p in on]} for f, t, on in joins],
                             "measures": [{"expression": e, "table_id": t} for e, t in measures],
                             "grouped": [{"table_id": t, "column": c} for t, c in grouped],
                             "runs": runs, "last_run_at": at(today, ago, "09:40")}
                         for q, dom, joins, measures, grouped, runs, ago in LOG},
        "rp_semantic_requests": {r: {"id": r, "domain": dom, "asked_by": who, "asked_at": at(today, 0, "08:20"),
                                     "window_days": 90, "status": STATUS}
                                 for r, dom, who in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"semantic model requests": len(d.get("rp_semantic_requests", {}))}


def _arrive(store, n: int):
    """A new semantic model request for the sales domain, a copy of DTSM-701."""
    rid = f"DTSM-{901 + n}"
    source = store.data["rp_semantic_requests"]["DTSM-701"]
    store.data["rp_semantic_requests"][rid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                               "id": rid, "asked_at": at(store.settings.company_today, 0, "08:50")}
    return rid, f"A semantic model request, {rid}, was raised for the sales domain. It awaits the analytics engineer."


EVENTS = {"semantic-request": _arrive}
