"""Seed of the test coverage part of the pipelines and data quality system: the coverage rules DT-TC-1 to DT-TC-4, the
tests of the transformation models (DTTS-*, each on one model of the core or mart layer) and the pull requests to the
transformation code DTPR-201 to DTPR-203, each with the models it changes and the tests it adds and removes.

Transformation Test Coverage Check reads one pull request with each changed model and each critical model downstream
measured: tested, no tests, tests removed or critical downstream.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-TC-1", "Changed models", "Every model the pull request changes is listed with the tests it has once the pull "
     "request is merged: those it had, less those removed, with those added."),
    ("DT-TC-2", "No tests and tests removed", "A changed model left with no test is named. A changed model whose test "
     "the pull request removes is named with the test, even where other tests remain."),
    ("DT-TC-3", "Incident history", "Each changed model is given the quality incidents of the last 90 days on it."),
    ("DT-TC-4", "Critical models downstream", "Every critical model built from a changed model, near or far, that the "
     "pull request does not change itself is listed with its owner and its tests."),
]
# test, model, kind, columns
TESTS = [
    ("DTTS-1", "DTT-11", "unique", ["OrderId"]), ("DTTS-2", "DTT-11", "not null", ["OrderDate"]),
    ("DTTS-3", "DTT-11", "accepted values", ["Status"]), ("DTTS-4", "DTT-12", "unique", ["OrderId", "LineNo"]),
    ("DTTS-5", "DTT-12", "not null", ["ProductCode"]), ("DTTS-6", "DTT-13", "unique", ["CustomerId"]),
    ("DTTS-7", "DTT-14", "unique", ["Day", "Region", "Channel"]), ("DTTS-8", "DTT-14", "not null", ["Revenue"]),
    ("DTTS-9", "DTT-15", "unique", ["EntryId"]), ("DTTS-10", "DTT-15", "not null", ["CostCentre"]),
    ("DTTS-11", "DTT-16", "unique", ["Month", "AccountCode", "Entity"]), ("DTTS-12", "DTT-17", "unique", ["MovementId"]),
    ("DTTS-13", "DTT-19", "unique", ["VisitId"]), ("DTTS-14", "DTT-19", "not null", ["FinishedAt"]),
    ("DTTS-15", "DTT-20", "unique", ["Week", "Region"]),
]
# pull request, title, author, days back and clock, changed models, tests added as (model, kind, columns), removed
PULL_REQUESTS = [
    ("DTPR-201", "Read order status from the new status table", "EMP-3726", 0, "10:05", ["DTT-11"], [], ["DTTS-3"]),
    ("DTPR-202", "Add site to stock movements and recompute stock cover", "EMP-3735", 0, "11:20", ["DTT-17", "DTT-18"],
     [("DTT-17", "not null", ["Site"])], []),
    ("DTPR-203", "Record the visit outcome code", "EMP-3726", 1, "16:40", ["DTT-19"],
     [("DTT-19", "accepted values", ["Outcome"])], []),
]
STATUS = "open, awaiting review"
REVIEWER = "EMP-3722"


def build(today: date) -> dict:
    return {
        "pi_coverage_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "pi_model_tests": {t: {"id": t, "table_id": m, "kind": k, "columns": list(c)} for t, m, k, c in TESTS},
        "pi_pull_requests": {p: {"id": p, "title": title, "author_id": who, "opened_at": at(today, back, clock),
                                 "changed": list(changed),
                                 "tests_added": [{"table_id": m, "kind": k, "columns": list(c)} for m, k, c in added],
                                 "tests_removed": list(removed), "reviewer_id": REVIEWER, "status": STATUS}
                             for p, title, who, back, clock, changed, added, removed in PULL_REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"transformation pull requests": len(d.get("pi_pull_requests", {}))}


def _arrive(store, n: int):
    """A new pull request to the transformation code, a copy of DTPR-201."""
    pid = f"DTPR-{901 + n}"
    source = store.data["pi_pull_requests"]["DTPR-201"]
    store.data["pi_pull_requests"][pid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                           "id": pid, "opened_at": at(store.settings.company_today, 0, "11:45")}
    return pid, f"A pull request to the transformation code, {pid}, was opened. It awaits review."


EVENTS = {"transformation-pull-request": _arrive}
