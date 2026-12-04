"""Seed of the run log and the change log of the pipelines and data quality system: the runs of the pipelines and the
changes made to them or to their sources.

A run is one run of one pipeline: when it started, whether it succeeded, the rows it loaded, its steps with their
status and error, and its log. A change is one change the change log holds for a pipeline: a change to the
transformation code, merged by a person, or a change to the schema of a source system, which the pipeline's own schema
reader records when it sees it. The quality incidents and the failed run briefs read both.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RUNS_SET = "pi_runs"
CHANGES_SET = "pi_changes"

# run, pipeline, days back, clock, status, rows loaded, steps as (name, status, error), log lines
RUNS = [
    # Order lines load, every hour, on the company date
    ("DTR-101", "DTP-1", 0, "03:00", "succeeded", 455, [], []),
    ("DTR-102", "DTP-1", 0, "04:00", "succeeded", 431, [], []),
    ("DTR-103", "DTP-1", 0, "05:00", "succeeded", 498, [], []),
    ("DTR-104", "DTP-1", 0, "06:00", "succeeded", 512, [], []),
    ("DTR-105", "DTP-1", 0, "07:00", "succeeded", 0, [], []),
    ("DTR-106", "DTP-1", 0, "08:00", "succeeded", 0, [], []),
    # Ledger load, every night
    ("DTR-111", "DTP-2", 4, "02:00", "succeeded", 18420, [], []),
    ("DTR-112", "DTP-2", 3, "02:00", "succeeded", 18677, [], []),
    ("DTR-113", "DTP-2", 2, "02:00", "succeeded", 18512, [], []),
    ("DTR-114", "DTP-2", 1, "02:00", "succeeded", 18604, [], []),
    ("DTR-115", "DTP-2", 0, "02:00", "succeeded", 18590, [], []),
    # Stock movements load, every hour
    ("DTR-121", "DTP-3", 0, "05:00", "succeeded", 1210, [], []),
    ("DTR-122", "DTP-3", 0, "06:00", "succeeded", 1188, [], []),
    ("DTR-123", "DTP-3", 0, "07:00", "succeeded", 1243, [], []),
    ("DTR-124", "DTP-3", 0, "08:00", "succeeded", 1197, [], []),
    # Service visits load, every night
    ("DTR-131", "DTP-4", 3, "02:00", "succeeded", 212, [], []),
    ("DTR-132", "DTP-4", 2, "02:00", "succeeded", 198, [], []),
    ("DTR-133", "DTP-4", 1, "02:00", "succeeded", 41, [], []),
    ("DTR-134", "DTP-4", 0, "02:00", "succeeded", 38, [], []),
]

# change, pipeline, kind, days back, clock, who made it (None: the pipeline's schema reader saw it in the source), what
CHANGES = [
    ("DTK-1", "DTP-1", "source schema change", 0, "06:40", None,
     "The column OrderDate of the order system's order lines changed type from date to text."),
    ("DTK-2", "DTP-4", "code change", 2, "15:10", "EMP-3735",
     "The model service.Visits now keeps only visits that have an Outcome, where before it kept every visit."),
]


def build(today: date) -> dict:
    return {
        RUNS_SET: {r: {"id": r, "pipeline_id": p, "started_at": at(today, back, clock), "status": status,
                       "rows_loaded": rows, "steps": [{"name": n, "status": s, "error": e} for n, s, e in steps],
                       "log": list(log)}
                   for r, p, back, clock, status, rows, steps, log in RUNS},
        CHANGES_SET: {c: {"id": c, "pipeline_id": p, "kind": kind, "at": at(today, back, clock), "made_by": who,
                          "what": what}
                      for c, p, kind, back, clock, who, what in CHANGES},
    }


def counts(d: dict) -> dict:
    return {"pipeline runs": len(d.get(RUNS_SET, {})), "changes": len(d.get(CHANGES_SET, {}))}


def runs_of(d: dict, pipeline_id) -> list:
    """The runs of a pipeline, oldest first."""
    return sorted((r for r in d.get(RUNS_SET, {}).values() if r["pipeline_id"] == pipeline_id),
                  key=lambda r: r["started_at"])


def changes_between(d: dict, pipeline_id, after: str, until: str) -> list:
    """The changes to a pipeline made after one time and up to another, oldest first."""
    return sorted((c for c in d.get(CHANGES_SET, {}).values()
                   if c["pipeline_id"] == pipeline_id and after < c["at"] <= until), key=lambda c: c["at"])
