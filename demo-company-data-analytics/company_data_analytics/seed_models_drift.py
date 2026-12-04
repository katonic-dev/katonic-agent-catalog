"""Seed of the drift part of the model operations system: the drift rules DT-DF-1 to DT-DF-3 and the monitoring weeks
DTO-101 to DTO-104, one for each deployed model.

A monitoring week holds, for each input the model monitors, the population stability index of the week's values
against the training baseline, and the model's measure of performance for the week against its baseline, with the
tolerance the model owner set. Model Drift Brief reads one monitoring week with the drift, the performance and the
retrain-or-hold note measured.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

RULES = [
    ("DT-DF-1", "Input drift", "An input has drifted where the population stability index of the week's values against "
     "the training baseline is above 0.2. An index of exactly 0.2 has not drifted."),
    ("DT-DF-2", "Performance", "Performance is degraded where the week's measure is worse than the training baseline by "
     "more than the tolerance the model owner set. Where the outcomes of the week are not yet on file, performance is not "
     "measured."),
    ("DT-DF-3", "Retrain or hold", "The note is retrain to consider where performance is degraded, or where an input has "
     "drifted and performance is not measured; it is hold otherwise."),
]
STATUS = "closed, awaiting the model owner"

# week, model, measure, better (higher or lower), baseline, value (None: not measured), tolerance, rows scored,
# inputs as (feature, index), trained days back
WEEKS = [
    ("DTO-101", "DTM-1", "mean absolute percentage error", "lower", 9.1, 9.8, 5.0, 1240,
     [("orders by channel", 0.04), ("week of year", 0.07), ("price changes", 0.11)], 91),
    ("DTO-102", "DTM-2", "area under the curve", "higher", 0.80, 0.71, 0.05, 3820,
     [("carrier", 0.31), ("distance", 0.20), ("order size", 0.09)], 120),
    ("DTO-103", "DTM-3", "mean absolute error in minutes", "lower", 14.0, None, 3.0, 214,
     [("visit length", 0.12), ("technician region", 0.05)], 60),
    ("DTO-104", "DTM-4", "area under the curve", "higher", 0.84, 0.83, 0.05, 5610,
     [("days of cover", 0.26), ("supplier lead time", 0.08)], 75),
]


def build(today: date) -> dict:
    return {
        "mo_drift_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_weeks": {w: {"id": w, "model_id": m, "week_from": d_ago(today, 7), "week_to": d_ago(today, 1),
                         "measure": name, "better": better, "baseline": base, "value": value, "tolerance": tol,
                         "rows_scored": rows, "inputs": [{"feature": f, "index": i} for f, i in inputs],
                         "trained_on": d_ago(today, trained), "closed_at": at(today, 0, "06:00"), "status": STATUS}
                     for w, m, name, better, base, value, tol, rows, inputs, trained in WEEKS},
    }


def counts(d: dict) -> dict:
    return {"monitoring weeks": len(d.get("mo_weeks", {}))}


def _arrive(store, n: int):
    """A new monitoring week of the late delivery risk model, a copy of the week on file."""
    wid = f"DTO-{901 + n}"
    source = store.data["mo_weeks"]["DTO-102"]
    store.data["mo_weeks"][wid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")}, "id": wid,
                                   "closed_at": at(store.settings.company_today, 0, "07:00")}
    return wid, f"A monitoring week, {wid}, was closed for DTM-2 Late delivery risk. It awaits the model owner."


EVENTS = {"monitoring-week": _arrive}
