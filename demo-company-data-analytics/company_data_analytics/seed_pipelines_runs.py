"""Seed of the run log and the change log of the pipelines and data quality system: the runs of the pipelines and the
changes made to them or to their sources.

A run is one run of one pipeline: when it started, whether it succeeded or failed, the rows it loaded, its steps with
their status and the error a step recorded, and its log. A change is one change the change log holds for a pipeline: a
change to the transformation code, merged by a person, or a change to the schema of a source system, which the
pipeline's own schema reader records when it sees it. The quality incidents and the failed run briefs read both.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RUNS_SET = "pi_runs"
CHANGES_SET = "pi_changes"

STEPS_LOAD = ("extract", "stage", "transform", "load")


def _ok(*names) -> list:
    return [(n, "succeeded", None, None) for n in names]


REFUSED = "Access to the schema purchasing was refused for the load's account."


def _refused() -> tuple:
    """The steps and the log of a run of the supplier records load whose extract step is refused."""
    return ([("extract", "failed", "permission denied", REFUSED), ("stage", "skipped", None, None),
             ("load", "skipped", None, None)],
            ["01:30 extract started", f"01:31 extract failed: {REFUSED}", "01:31 stage skipped", "01:31 load skipped",
             "01:31 the run ended with status failed"])


def _cover_built() -> tuple:
    """The steps and the log of a run of the stock movements load that builds the stock cover table too."""
    return (_ok("extract", "load", "build stock cover"),
            ["05:00 extract started", "05:03 load wrote 1210 rows to ops.StockMovements",
             "05:04 build stock cover replaced the rows of ops.StockCover",
             "05:04 the run ended with status succeeded; its lock on ops.StockCover was not released"])


def _cover_skipped(hour: str, rows: int) -> tuple:
    """The same of a run that loads the movements and leaves the stock cover table as it was."""
    return (_ok("extract", "load") + [("build stock cover", "skipped", None, None)],
            [f"{hour}:00 extract started", f"{hour}:03 load wrote {rows} rows to ops.StockMovements",
             f"{hour}:04 build stock cover skipped: the lock of the 05:00 run is still on ops.StockCover",
             f"{hour}:04 the run ended with status succeeded"])


# run, pipeline, days back, clock, status, rows loaded, steps as (name, status, kind of error, error), log lines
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
    ("DTR-121", "DTP-3", 0, "05:00", "succeeded", 1210, *_cover_built()),
    ("DTR-122", "DTP-3", 0, "06:00", "succeeded", 1188, *_cover_skipped("06", 1188)),
    ("DTR-123", "DTP-3", 0, "07:00", "succeeded", 1243, *_cover_skipped("07", 1243)),
    ("DTR-124", "DTP-3", 0, "08:00", "succeeded", 1197, *_cover_skipped("08", 1197)),
    # Service visits load, every night
    ("DTR-131", "DTP-4", 3, "02:00", "succeeded", 212, [], []),
    ("DTR-132", "DTP-4", 2, "02:00", "succeeded", 198, [], []),
    ("DTR-133", "DTP-4", 1, "02:00", "succeeded", 41, [], []),
    ("DTR-134", "DTP-4", 0, "02:00", "succeeded", 38, [], []),
    # Customer records load, every night: the run of the company date fails at its stage step
    ("DTR-141", "DTP-5", 2, "02:00", "succeeded", 6120, _ok(*STEPS_LOAD), []),
    ("DTR-142", "DTP-5", 1, "02:00", "succeeded", 6134, _ok(*STEPS_LOAD), []),
    ("DTR-201", "DTP-5", 0, "02:00", "failed", 0,
     _ok("extract") + [("stage", "failed", "missing column",
                        "Column Phone was not found in the source table customers."),
                       ("transform", "skipped", None, None), ("load", "skipped", None, None)],
     ["02:00 extract started", "02:04 extract read 6141 rows from the customer system", "02:04 stage started",
      "02:04 stage failed: Column Phone was not found in the source table customers.",
      "02:04 transform skipped", "02:04 load skipped", "02:04 the run ended with status failed"]),
    # Supplier records load, every night: every run of the log fails at its extract step
    ("DTR-161", "DTP-6", 2, "01:30", "failed", 0, *_refused()),
    ("DTR-162", "DTP-6", 1, "01:30", "failed", 0, *_refused()),
    ("DTR-203", "DTP-6", 0, "01:30", "failed", 0, *_refused()),
    # Forecast features build, every night: the run of the company date fails at its transform step
    ("DTR-151", "DTP-7", 2, "03:00", "succeeded", 2140, _ok("read", "transform", "write"), []),
    ("DTR-152", "DTP-7", 1, "03:00", "succeeded", 2152, _ok("read", "transform", "write"), []),
    ("DTR-202", "DTP-7", 0, "03:00", "failed", 0,
     _ok("read") + [("transform", "failed", "division by zero",
                     "Division by zero in the model features.DemandWeekly, column GrowthRate."),
                    ("write", "skipped", None, None)],
     ["03:00 read started", "03:02 read took 2163 rows from sales.DailyRevenue", "03:02 transform started",
      "03:03 transform failed: Division by zero in the model features.DemandWeekly, column GrowthRate.",
      "03:03 write skipped", "03:03 the run ended with status failed"]),
    # Price list load, every night: the run of the company date fails with no step recording an error
    ("DTR-171", "DTP-8", 1, "04:00", "succeeded", 3310, _ok("extract", "stage", "load"), []),
    ("DTR-204", "DTP-8", 0, "04:00", "failed", 3305, _ok("extract", "stage", "load"),
     ["04:00 extract started", "04:01 extract read 3305 rows from the pricing system", "04:01 stage started",
      "04:02 load started", "04:03 load wrote 3305 rows", "04:03 the run ended with status failed"]),
]

# change, pipeline, kind, days back, clock, who made it (None: the pipeline's schema reader saw it in the source), what
CHANGES = [
    ("DTK-1", "DTP-1", "source schema change", 0, "06:40", None,
     "The column OrderDate of the order system's order lines changed type from date to text."),
    ("DTK-2", "DTP-4", "code change", 2, "15:10", "EMP-3735",
     "The model service.Visits now keeps only visits that have an Outcome, where before it kept every visit."),
    ("DTK-3", "DTP-5", "source schema change", 0, "01:10", None,
     "The column Phone of the customer system's customers was renamed to MobilePhone."),
    ("DTK-4", "DTP-7", "code change", 1, "16:20", "EMP-3730",
     "The model features.DemandWeekly now gives GrowthRate as the change in revenue divided by the revenue of the week "
     "before, where before it gave the change alone."),
    ("DTK-5", "DTP-5", "code change", 3, "11:00", "EMP-3727",
     "The model sales.Customers now trims spaces from Email."),
]


def build(today: date) -> dict:
    return {
        RUNS_SET: {r: {"id": r, "pipeline_id": p, "started_at": at(today, back, clock), "status": status,
                       "rows_loaded": rows,
                       "steps": [{"name": n, "status": s, "error": ({"kind": k, "message": m} if k else None)}
                                 for n, s, k, m in steps],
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


def last_good_before(d: dict, run: dict):
    """The latest run of the same pipeline that succeeded and started before this run, or None."""
    good = [r for r in runs_of(d, run["pipeline_id"])
            if r["status"] == "succeeded" and r["started_at"] < run["started_at"]]
    return good[-1] if good else None


def changes_between(d: dict, pipeline_id, after: str, until: str, kind: str | None = None) -> list:
    """The changes to a pipeline made after one time and up to another, oldest first, of one kind if given."""
    return sorted((c for c in d.get(CHANGES_SET, {}).values()
                   if c["pipeline_id"] == pipeline_id and after < c["at"] <= until
                   and (kind is None or c["kind"] == kind)), key=lambda c: c["at"])
