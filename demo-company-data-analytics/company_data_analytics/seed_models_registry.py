"""Seed of the registry part of the model registry system: the registry entries DTRG-1 to DTRG-9 (one for each model
version, with its owner, intended use, limits, training data set, evaluation segments and when its model record was
signed), the training data sets DTDS-1 to DTDS-6, the evaluation results DTEV-*, the validations DTVA-* and the
deployments DTDP-*.

These are shared records: Model Record Draft, Model Registry Gap Review and Training Data Datasheet each read them
through their own requests. A field the registry lacks is None. DTRG-7 to DTRG-9 are deployed
nowhere: sign_model_record is tried on them.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# entry, model, version, owner, intended use, limits, training set, segments, record signed days back (None: none)
ENTRIES = [
    ("DTRG-1", "DTM-1", "v4", "EMP-3730",
     "Forecast weekly demand by product and site, for the replenishment planners.",
     "Not for products with fewer than 8 weeks of sales, nor for promotions planned outside the price file.",
     "DTDS-1", ["Northgate", "Riverside", "Eastfield"], 80),
    ("DTRG-2", "DTM-2", "v2", "EMP-3736",
     "Score each open order for the risk that it is delivered late, for the dispatch team.",
     None, "DTDS-2", ["key account", "online", "trade"], None),
    ("DTRG-3", "DTM-3", "v1", "EMP-3730", None,
     "Not for visits under a contract type it was not trained on.", "DTDS-3", ["North", "South"], None),
    ("DTRG-4", "DTM-4", "v3", None,
     "Flag products at risk of running out at a site within 14 days, for the stock controllers.",
     "Not for sites with fewer than 13 weeks of stock history.", "DTDS-4", ["Northgate", "Riverside"], 70),
    ("DTRG-5", "DTM-2", "v1", "EMP-3736",
     "Score each open order for the risk that it is delivered late, for the dispatch team.",
     "Not for orders shipped by a carrier it was not trained on.", "DTDS-5", ["key account", "online"], 300),
    ("DTRG-6", "DTM-3", "v2", "EMP-3730",
     "Estimate how long a service visit will take, for the visit schedulers.",
     "Not for visits under a contract type it was not trained on.", "DTDS-3", ["North", "South"], 20),
    ("DTRG-7", "DTM-1", "v5", "EMP-3730",
     "Forecast weekly demand by product and site, for the replenishment planners.",
     "Not for products with fewer than 6 weeks of sales.", "DTDS-1", ["Northgate", "Riverside"], None),
    ("DTRG-8", "DTM-2", "v3", "EMP-3736",
     "Score each open order for the risk that it is delivered late, for the dispatch team.",
     None, "DTDS-6", ["online"], None),
    ("DTRG-9", "DTM-4", "v4", "EMP-3736",
     "Flag products at risk of running out at a site within 7 days, for the stock controllers.",
     "Not for sites with fewer than 13 weeks of stock history.", "DTDS-1", ["Northgate", "Eastfield"], None),
]
# training data set, name, owner, tables, columns, from and to days back, rows, how collected, known gaps,
# permitted uses (None where the records are silent)
SETS = [
    ("DTDS-1", "Weekly demand history", "EMP-3033", ["DTT-11", "DTT-17", "DTT-18"],
     ["OrderDate", "ProductCode", "Site", "Quantity", "DaysOfCover"], 730, 91, 98400,
     "Loaded nightly from the order and stock movement systems by DTP-1 and DTP-3, and summed by week.",
     "The Eastfield site opened partway through the period, so its first 26 weeks are missing.",
     "Demand forecasting and replenishment planning."),
    ("DTDS-2", "Delivered orders with customer details", "EMP-3350", ["DTT-11", "DTT-13"],
     ["OrderId", "OrderDate", "Channel", "CustomerId", "Region", "Email"], 850, 120, 412000,
     "Loaded from the order system by DTP-1 and joined to the customer records loaded by DTP-5.", None, None),
    ("DTDS-3", "Service visits with technician", "EMP-3054", ["DTT-19"],
     ["VisitId", "TechnicianId", "ArrivedAt", "FinishedAt", "Outcome"], 540, 60, 31200, None,
     "Visits before the field service system was upgraded hold no Outcome.",
     "Visit duration estimates for scheduling."),
    ("DTDS-4", "Stock cover history", "EMP-3033", ["DTT-18"], ["Day", "ProductCode", "Site", "DaysOfCover"],
     600, 75, 220500, "Built nightly from the stock movements by DTP-3.", "None known.",
     "Stock-out risk scoring for the stock controllers."),
    ("DTDS-5", "Delivered orders of the first late delivery model", "EMP-3350", ["DTT-11", "DTT-13"],
     ["OrderId", "OrderDate", "Channel", "CustomerId", "Region"], 1060, 330, 366000,
     "Loaded from the order system by DTP-1 and joined to the customer records loaded by DTP-5.",
     "It holds no trade orders.", "Late delivery risk scoring."),
    ("DTDS-6", "Delivered orders without customer details", "EMP-3350", ["DTT-11"],
     ["OrderId", "OrderDate", "Region", "Channel"], 700, 60, 431000,
     "Loaded from the order system by DTP-1.", "None known.", "Late delivery risk scoring."),
]
# evaluation: entry, segment, measure, value, rows
EVALUATIONS = [
    ("DTEV-1", "DTRG-1", "Northgate", "mean absolute percentage error", 8.7, 5200),
    ("DTEV-2", "DTRG-1", "Riverside", "mean absolute percentage error", 9.4, 4800),
    ("DTEV-3", "DTRG-1", "Eastfield", "mean absolute percentage error", 10.2, 2100),
    ("DTEV-4", "DTRG-2", "key account", "area under the curve", 0.82, 61000),
    ("DTEV-5", "DTRG-2", "online", "area under the curve", 0.79, 140000),
    ("DTEV-6", "DTRG-3", "North", "mean absolute error in minutes", 13.2, 1900),
    ("DTEV-7", "DTRG-3", "South", "mean absolute error in minutes", 14.8, 1700),
    ("DTEV-8", "DTRG-4", "Northgate", "area under the curve", 0.85, 30100),
    ("DTEV-9", "DTRG-4", "Riverside", "area under the curve", 0.83, 28400),
    ("DTEV-10", "DTRG-7", "Northgate", "mean absolute percentage error", 8.1, 5300),
    ("DTEV-11", "DTRG-7", "Riverside", "mean absolute percentage error", 8.8, 4900),
    ("DTEV-12", "DTRG-8", "online", "area under the curve", 0.81, 151000),
    ("DTEV-13", "DTRG-9", "Northgate", "area under the curve", 0.86, 31200),
]
# validation: entry, by, days back
VALIDATIONS = [("DTVA-1", "DTRG-1", "EMP-3729", 85), ("DTVA-2", "DTRG-2", "EMP-3729", 110),
               ("DTVA-3", "DTRG-4", "EMP-3729", 72), ("DTVA-4", "DTRG-5", "EMP-3729", 310)]
# deployment: entry, environment, days back
DEPLOYMENTS = [("DTDP-1", "DTRG-1", "production", 84), ("DTDP-2", "DTRG-2", "production", 105),
               ("DTDP-3", "DTRG-3", "production", 55), ("DTDP-4", "DTRG-4", "production", 70),
               ("DTDP-5", "DTRG-5", "pilot", 300), ("DTDP-6", "DTRG-1", "pilot", 84),
               ("DTDP-7", "DTRG-6", "staging", 12)]


def build(today: date) -> dict:
    return {
        "mo_registry": {e: {"id": e, "model_id": m, "version": v, "owner_id": owner, "intended_use": use,
                            "limits": limits, "training_set_id": ts, "segments": list(segs),
                            "record_signed_on": d_ago(today, signed) if signed is not None else None}
                        for e, m, v, owner, use, limits, ts, segs, signed in ENTRIES},
        "mo_training_sets": {s: {"id": s, "name": n, "owner_id": o, "tables": list(t), "columns": list(c),
                                 "period_from": d_ago(today, f), "period_to": d_ago(today, to), "rows": rows,
                                 "collection": how, "known_gaps": gaps, "permitted_uses": uses}
                             for s, n, o, t, c, f, to, rows, how, gaps, uses in SETS},
        "mo_evaluations": {e: {"id": e, "entry_id": r, "segment": seg, "measure": m, "value": v, "rows": rows}
                           for e, r, seg, m, v, rows in EVALUATIONS},
        "mo_validations": {v: {"id": v, "entry_id": r, "by": who, "on": d_ago(today, back)}
                           for v, r, who, back in VALIDATIONS},
        "mo_deployments": {p: {"id": p, "entry_id": r, "environment": env, "since": d_ago(today, back)}
                           for p, r, env, back in DEPLOYMENTS},
    }


def counts(d: dict) -> dict:
    return {"registry entries": len(d.get("mo_registry", {})), "deployments": len(d.get("mo_deployments", {}))}


EVENTS: dict = {}
