"""Seed of the lineage part of the data catalogue: the lineage rules DT-LG-1 to DT-LG-4, the lineage graph as the
catalogue harvested it from the jobs that ran (DTLE-*: each an edge from a table to the table it builds or the
dashboard that reads it, with the job that built it) and the lineage checks DTLC-801 to DTLC-803, one for each of three
domains.

The table inventory (what each table is built from and what each dashboard reads) and the job inventory (the
pipelines) are held elsewhere. Lineage Gap Check reads one check with each critical table of the domain, and each
dashboard that reads one, traced back to source.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-LG-1", "Traced to source", "A table or dashboard is traced where the lineage graph holds an edge for every table "
     "the inventory says it is built from or reads, each of those is traced in turn, and the chain ends in a source "
     "table loaded by a job the job inventory holds."),
    ("DT-LG-2", "Missing lineage", "Lineage is missing where the inventory says a table or dashboard is built from or "
     "reads a table but the lineage graph holds no edge for it, or where a table that is not a source table has nothing "
     "on file it is built from."),
    ("DT-LG-3", "Broken lineage", "Lineage is broken where an edge was built by a job the job inventory does not hold, "
     "or where a table or dashboard is built from or reads a table whose own lineage is missing or broken."),
    ("DT-LG-4", "In scope", "A check covers each critical table of its domain and each dashboard that reads one, each "
     "with its owner. The data steward investigates."),
]
# edge, from table, to table or dashboard, job (None where a dashboard reads a table)
EDGES = [
    ("DTLE-1", "DTT-1", "DTT-11", "DTP-1"), ("DTLE-2", "DTT-1", "DTT-12", "DTP-1"),
    ("DTLE-3", "DTT-5", "DTT-13", "DTP-9"), ("DTLE-4", "DTT-11", "DTT-14", "DTP-1"),
    ("DTLE-5", "DTT-14", "DTB-1", None), ("DTLE-6", "DTT-11", "DTB-1", None), ("DTLE-7", "DTT-14", "DTB-5", None),
    ("DTLE-8", "DTT-13", "DTB-9", None), ("DTLE-9", "DTT-13", "DTB-10", None),
    ("DTLE-10", "DTT-2", "DTT-15", "DTP-2"), ("DTLE-11", "DTT-16", "DTB-4", None),
    ("DTLE-12", "DTT-4", "DTT-19", "DTP-4"), ("DTLE-13", "DTT-19", "DTT-20", "DTP-4"),
    ("DTLE-14", "DTT-20", "DTB-3", None), ("DTLE-15", "DTT-20", "DTB-6", None),
    ("DTLE-16", "DTT-11", "DTB-5", None), ("DTLE-17", "DTT-14", "DTB-8", None),
]
STATUS = "open, awaiting the data steward"
CHECKS = [("DTLC-801", "DTD-1", "EMP-3724"), ("DTLC-802", "DTD-2", "EMP-3727"), ("DTLC-803", "DTD-5", "EMP-3726")]


def build(today: date) -> dict:
    return {
        "ca_lineage_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ca_lineage_edges": {e: {"id": e, "from_id": f, "to_id": t, "job_id": j} for e, f, t, j in EDGES},
        "ca_lineage_checks": {c: {"id": c, "domain_id": dom, "steward_id": who, "opened_at": at(today, 0, "07:05"),
                                  "status": STATUS}
                              for c, dom, who in CHECKS},
    }


def counts(d: dict) -> dict:
    return {"lineage checks": len(d.get("ca_lineage_checks", {}))}


def _arrive(store, n: int):
    """A new lineage check of the sales domain, a copy of DTLC-801."""
    cid = f"DTLC-{901 + n}"
    source = store.data["ca_lineage_checks"]["DTLC-801"]
    store.data["ca_lineage_checks"][cid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                            "id": cid, "opened_at": at(store.settings.company_today, 0, "07:35")}
    return cid, f"A lineage check, {cid}, was opened for the sales domain. It awaits the data steward."


EVENTS = {"lineage-check": _arrive}
