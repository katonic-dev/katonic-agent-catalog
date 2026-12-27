"""Seed of the conflicts part of the reporting and metrics system: the conflict rules DT-MC-1 to DT-MC-3, every place a
metric is worked out (DTMU-*: the semantic layer, a dashboard's calculation or a transformation's metric, each with
the name it is shown under, its logic and its owner) and the conflict scans DTMC-601 to DTMC-603, one for each domain.

Conflicting Metric Check reads one scan with each metric name and each logic of its domain measured: consistent, a
name clash (the same name with different logic) or duplicate logic (the same logic under different names).
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-MC-1", "Same name", "Names are compared without regard to capitals or spaces. Where one name is worked out with "
     "more than one logic, it is a name clash."),
    ("DT-MC-2", "Same logic", "Logic is the expression, the table and the filters together. Where one logic is shown "
     "under more than one name, it is duplicate logic."),
    ("DT-MC-3", "Owners", "Every use is listed with its owner, so the governance office knows whom a ruling touches."),
]
# use, domain, where (semantic layer, dashboard or transformation) and its id, name, expression, table, filter, owner
USES = [
    ("DTMU-1", "sales", "semantic layer", "DTL-1", "Net revenue", "SUM(Revenue)", "DTT-14", "", "EMP-3724"),
    ("DTMU-2", "sales", "dashboard", "DTB-1", "Net revenue", "SUM(Revenue)", "DTT-14", "", "EMP-3350"),
    ("DTMU-3", "sales", "dashboard", "DTB-5", "Net Revenue", "SUM(NetAmount)", "DTT-11",
     "Status IN ('invoiced', 'shipped')", "EMP-3350"),
    ("DTMU-4", "sales", "dashboard", "DTB-8", "Sales", "SUM(Revenue)", "DTT-14", "", "EMP-3350"),
    ("DTMU-5", "sales", "semantic layer", "DTL-2", "Orders", "SUM(Orders)", "DTT-14", "", "EMP-3724"),
    ("DTMU-6", "sales", "transformation", "DTP-1", "orders", "SUM(Orders)", "DTT-14", "", "EMP-3726"),
    ("DTMU-7", "service", "semantic layer", "DTL-3", "First-time fix rate",
     "SUM(FirstTimeFixRate * Visits) / SUM(Visits)", "DTT-20", "", "EMP-3724"),
    ("DTMU-8", "service", "dashboard", "DTB-3", "First-time fix rate",
     "SUM(FirstTimeFixRate * Visits) / SUM(Visits)", "DTT-20", "", "EMP-3054"),
    ("DTMU-9", "service", "dashboard", "DTB-6", "First-time fix rate", "AVG(FirstTimeFixRate)", "DTT-20", "", None),
    ("DTMU-10", "service", "transformation", "DTP-4", "Fix rate", "SUM(FirstTimeFixRate * Visits) / SUM(Visits)",
     "DTT-20", "", "EMP-3726"),
    ("DTMU-11", "operations", "semantic layer", "DTL-4", "Days of cover", "AVG(DaysOfCover)", "DTT-18", "", "EMP-3724"),
    ("DTMU-12", "operations", "dashboard", "DTB-2", "Days of cover", "AVG(DaysOfCover)", "DTT-18", "", "EMP-3033"),
    ("DTMU-13", "operations", "dashboard", "DTB-7", "Days Of Cover", "AVG(DaysOfCover)", "DTT-18", "", "EMP-3034"),
]
STATUS = "open, awaiting the governance office"
SCANS = [("DTMC-601", "sales"), ("DTMC-602", "service"), ("DTMC-603", "operations")]


def build(today: date) -> dict:
    return {
        "rp_conflict_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rp_metric_uses": {u: {"id": u, "domain": dom, "where": where, "source_id": src, "name": name,
                               "expression": expr, "table_id": table, "filter": flt, "owner_id": owner}
                           for u, dom, where, src, name, expr, table, flt, owner in USES},
        "rp_conflict_scans": {s: {"id": s, "domain": dom, "opened_at": at(today, 0, "07:15"), "status": STATUS}
                              for s, dom in SCANS},
    }


def counts(d: dict) -> dict:
    return {"metric conflict scans": len(d.get("rp_conflict_scans", {}))}


def _arrive(store, n: int):
    """A new monthly conflict scan of the sales domain, a copy of DTMC-601."""
    sid = f"DTMC-{901 + n}"
    source = store.data["rp_conflict_scans"]["DTMC-601"]
    store.data["rp_conflict_scans"][sid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                            "id": sid, "opened_at": at(store.settings.company_today, 0, "07:45")}
    return sid, f"A metric conflict scan, {sid}, was opened for the sales domain. It awaits the governance office."


EVENTS = {"conflict-scan": _arrive}
