"""Seed of the quality incidents part of the pipelines and data quality system: the brief rules DT-QI-1 to DT-QI-4, the
monitors DTN-1 to DTN-7 with their readings, and the quality incidents DTI-401 to DTI-407. DTI-406 and DTI-407, from
DTN-6 and DTN-7, are the records the closing is tried on.

A monitor watches one measure of one table on each run of the pipeline that builds it, against a limit: at least so
many rows loaded, or at most so much of a column left empty. Its readings are the measure as each run left it. A
quality incident is opened from a monitor's alert. Data Quality Incident Brief reads one incident with the first bad
run, the likely cause, and the tables and dashboards it reaches, measured.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-QI-1", "The first bad run", "The first bad run is the first run of the unbroken stretch of runs, up to the "
     "latest, whose reading breaks the monitor's limit. A reading exactly on the limit does not break it. Where every run "
     "of the run log breaks the limit, the first bad run is earlier than the log and is not found."),
    ("DT-QI-2", "The likely cause", "The likely cause is a change the change log holds for the pipeline after the last "
     "good run started and up to the start of the first bad run: a source schema change or a code change. Where the log "
     "holds none, or the first bad run is not found, the cause is not on file."),
    ("DT-QI-3", "The affected tables", "The affected tables are every table built from the monitored table, near or "
     "far, by the lineage of the data catalogue, each with its owner."),
    ("DT-QI-4", "The affected dashboards", "The affected dashboards are every dashboard that reads the monitored table "
     "or an affected table, each with its owner. A table or a dashboard with no owner on file is named for the data "
     "governance lead."),
]

# monitor, table, pipeline, measure (the reading stands at {}), kind of limit, limit, unit, readings as (run, value)
MONITORS = [
    ("DTN-1", "DTT-11", "DTP-1", "{} rows loaded", "at least", 400, "rows",
     [("DTR-101", 455), ("DTR-102", 431), ("DTR-103", 498), ("DTR-104", 512), ("DTR-105", 0), ("DTR-106", 0)]),
    ("DTN-2", "DTT-15", "DTP-2", "{} of CostCentre values left empty", "at most", 2.0, "%",
     [("DTR-111", 0.4), ("DTR-112", 0.5), ("DTR-113", 2.0), ("DTR-114", 6.8), ("DTR-115", 7.1)]),
    ("DTN-3", "DTT-17", "DTP-3", "{} of movements with no Site", "at most", 1.0, "%",
     [("DTR-121", 3.2), ("DTR-122", 3.4), ("DTR-123", 3.1), ("DTR-124", 3.3)]),
    ("DTN-4", "DTT-19", "DTP-4", "{} rows loaded", "at least", 150, "rows",
     [("DTR-131", 212), ("DTR-132", 198), ("DTR-133", 41), ("DTR-134", 38)]),
    ("DTN-5", "DTT-24", "DTP-5", "{} of Phone values left empty", "at most", 1.0, "%", [("DTR-141", 0.1), ("DTR-142", 0.3)]),
    ("DTN-6", "DTT-2", "DTP-2", "{} of PostingDate values left empty", "at most", 1.0, "%",
     [("DTR-111", 0.2), ("DTR-112", 0.1), ("DTR-113", 4.0), ("DTR-114", 3.6), ("DTR-115", 1.0)]),
    ("DTN-7", "DTT-4", "DTP-4", "{} of Outcome values left empty", "at most", 2.0, "%",
     [("DTR-131", 0.5), ("DTR-132", 0.4), ("DTR-133", 0.6), ("DTR-134", 2.1)]),
]

# the column a monitor watches, where it watches one
COLUMNS = {"DTN-2": "CostCentre", "DTN-3": "Site", "DTN-5": "Phone", "DTN-6": "PostingDate", "DTN-7": "Outcome"}

# incident, monitor, days back and clock it was opened
INCIDENTS = [("DTI-401", "DTN-1", 0, "08:20"), ("DTI-402", "DTN-2", 0, "02:40"), ("DTI-403", "DTN-3", 0, "08:15"),
             ("DTI-404", "DTN-4", 0, "02:35"), ("DTI-405", "DTN-3", 38, "03:10"),
             ("DTI-406", "DTN-6", 2, "02:45"), ("DTI-407", "DTN-7", 0, "02:50")]
STATUS = "open, awaiting the data engineer"


def build(today: date) -> dict:
    return {
        "pi_quality_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "pi_monitors": {m: {"id": m, "table_id": table, "pipeline_id": pipe, "measure": measure, "limit_kind": kind,
                            "limit": limit, "unit": unit, "readings": [{"run_id": r, "value": v} for r, v in readings],
                            "column": COLUMNS.get(m)}
                        for m, table, pipe, measure, kind, limit, unit, readings in MONITORS},
        "pi_quality_incidents": {i: {"id": i, "monitor_id": m, "opened_at": at(today, back, clock), "status": STATUS}
                                 for i, m, back, clock in INCIDENTS},
    }


def counts(d: dict) -> dict:
    return {"quality incidents": len(d.get("pi_quality_incidents", {}))}


def _arrive(store, n: int):
    """A new quality incident, opened from the alert of the rows monitor of sales.Orders."""
    iid = f"DTI-{901 + n}"
    store.data["pi_quality_incidents"][iid] = {"id": iid, "monitor_id": "DTN-1",
                                               "opened_at": at(store.settings.company_today, 0, "08:30"),
                                               "status": STATUS}
    return iid, f"A quality incident, {iid}, was opened from an alert of monitor DTN-1. It awaits the data engineer."


EVENTS = {"quality-incident": _arrive}
