"""Seed of the failed runs part of the pipelines and data quality system: the brief rules DT-PF-1 to DT-PF-4 and the
known errors list DTF-1 to DTF-5. The failed runs themselves are runs of the run log, in seed_pipelines_runs.py.

A known error is one kind of error a step of a pipeline can record, with the fix the data engineering lead wrote for it.
Failed Pipeline Run Brief reads one failed run with its failing step, the changes since the last good run and the fix
the list gives for the error, measured.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-PF-1", "The failing step", "The failing step is the first step of the failed run whose status is failed, with "
     "the kind of error it recorded and the error as the log gives it. Where no step recorded an error, the failing step "
     "is not found."),
    ("DT-PF-2", "Code changes since the last good run", "The code changes are the changes to the pipeline's code the "
     "change log holds after the last good run started and up to the start of the failed run. Where no run of the log "
     "succeeded, the last good run is earlier than the log and the changes since it are not known."),
    ("DT-PF-3", "Source schema changes since the last good run", "The source schema changes are the changes to the "
     "schema of the pipeline's source that its schema reader recorded after the last good run started and up to the "
     "start of the failed run. Where no run of the log succeeded, the changes since the last good run are not known."),
    ("DT-PF-4", "The suggested fix", "The suggested fix is the fix the known errors list gives for the kind of error the "
     "failing step recorded. Where the list holds no fix for that kind, or the failing step is not found, no fix is on "
     "file."),
]

# known error, kind, fix, written by
KNOWN_ERRORS = [
    ("DTF-1", "type mismatch", "Cast the column back to its old type in the stage step, or ask the owner of the source "
     "system to restore the type, then rerun from the failing step."),
    ("DTF-2", "missing column", "Map the column to its new name in the stage step, after checking the change with the "
     "owner of the source system, then rerun from the failing step."),
    ("DTF-3", "permission denied", "Ask the data platform owner to restore the read grant of the load's account on the "
     "source schema, then rerun from the failing step."),
    ("DTF-4", "duplicate key", "Find the duplicate keys in the source extract and ask the owner of the source system to "
     "correct them. Do not drop rows to pass the test."),
    ("DTF-5", "out of memory", "Split the step's input by day and run it in parts. Ask the data platform owner before "
     "running it on a larger pool."),
]
WRITTEN_BY = "EMP-3722"


def build(today: date) -> dict:
    return {
        "pi_failed_run_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "pi_known_errors": {k: {"id": k, "kind": kind, "fix": fix, "written_by": WRITTEN_BY}
                            for k, kind, fix in KNOWN_ERRORS},
    }


def counts(d: dict) -> dict:
    return {"failed runs": sum(1 for r in d.get("pi_runs", {}).values() if r["status"] == "failed")}


def _arrive(store, n: int):
    """A new failed run of the customer records load, refused at its stage step for the renamed column."""
    rid = f"DTR-{901 + n}"
    store.data["pi_runs"][rid] = {
        "id": rid, "pipeline_id": "DTP-5", "started_at": at(store.settings.company_today, 0, "03:00"),
        "status": "failed", "rows_loaded": 0,
        "steps": [{"name": "extract", "status": "succeeded", "error": None},
                  {"name": "stage", "status": "failed",
                   "error": {"kind": "missing column",
                             "message": "Column Phone was not found in the source table customers."}},
                  {"name": "transform", "status": "skipped", "error": None},
                  {"name": "load", "status": "skipped", "error": None}],
        "log": ["03:00 extract started", "03:04 extract read 6141 rows from the customer system", "03:04 stage started",
                "03:04 stage failed: Column Phone was not found in the source table customers.",
                "03:04 the run ended with status failed"]}
    return rid, f"A run of DTP-5 Customer records load, {rid}, failed. It awaits the data engineer."


EVENTS = {"failed-run": _arrive}
