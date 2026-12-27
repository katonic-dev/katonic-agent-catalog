"""Seed of the QMS gauge calibrations (Gauge Calibration Failure Impact): the gauges GAU-311 to GAU-316 beside those of
the non-conformance reports, their calibrations, the failed calibrations GCR-7401 to GCR-7406 (GCR-7499 is not held),
the inspections taken with the gauges and the lots those inspections passed, with what was shipped of each. The arrival
gauge-calibration-failed adds a failed calibration from GCR-7470.

The calibration rules GI-1 to GI-5 are kept here as text; the QMS works them out in systems/qms_gauges.py.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, first_free, long_date

GI_RULES = [
    ("GI-1", "The failed calibration",
     "A calibration that finds a gauge outside its tolerance has failed. Its as-found reading is recorded. A calibration "
     "that passed has nothing to trace."),
    ("GI-2", "The last good calibration",
     "The measurements to trace are those taken with the gauge from the day of its last good calibration before the "
     "failure to the day of the failure, both days included. With no good calibration held before the failure, the "
     "measurements to trace cannot be told."),
    ("GI-3", "The inspections",
     "Each inspection taken with the gauge in that time is listed with its result: passed or rejected. A lot passed on "
     "the gauge's word may hold parts outside the specification."),
    ("GI-4", "The lots and shipped units",
     "Each lot an inspection passed is listed with its quantity and what was shipped of it, to whom and when: shipped "
     "(all of it), partly shipped or in stock. A lot the system does not hold cannot be told."),
    ("GI-5", "The proposal",
     "Any lot shipped or partly shipped: shipped units to assess. Otherwise anything that cannot be told: cannot tell, "
     "records missing. Otherwise any lot in stock: lots in stock to assess. Otherwise nothing to trace. The quality "
     "engineer decides on any quarantine, recall or notice to a customer; the review does none of these."),
]

GAUGES = [
    ("GAU-311", "Bore gauge, 50 to 75 mm, cell 2"),
    ("GAU-312", "Outside micrometer, 50 to 75 mm"),
    ("GAU-313", "Depth micrometer, 0 to 50 mm"),
    ("GAU-314", "Thread plug gauge, M12"),
    ("GAU-315", "Height gauge, 600 mm"),
    ("GAU-316", "Bore gauge, 25 to 50 mm"),
]

# id, gauge, days ago, result, as found, by
CALIBRATIONS = [
    ("GCR-7391", "GAU-311", 119, "pass", "within 0.002 mm", "EMP-406"),
    ("GCR-7401", "GAU-311", 0, "fail", "reads 0.015 mm high across the range", "EMP-406"),
    ("GCR-7392", "GAU-312", 60, "pass", "within 0.001 mm", "EMP-406"),
    ("GCR-7402", "GAU-312", 3, "fail", "reads 0.008 mm low at 70 mm", "EMP-406"),
    ("GCR-7393", "GAU-313", 45, "pass", "within 0.002 mm", "EMP-407"),
    ("GCR-7403", "GAU-313", 0, "fail", "anvil worn, reads 0.010 mm short", "EMP-407"),
    ("GCR-7404", "GAU-314", 4, "fail", "go member worn below its limit", "EMP-406"),
    ("GCR-7395", "GAU-315", 31, "pass", "within 0.01 mm", "EMP-407"),
    ("GCR-7405", "GAU-315", 0, "fail", "reads 0.05 mm high above 300 mm", "EMP-407"),
    ("GCR-7396", "GAU-316", 52, "pass", "within 0.002 mm", "EMP-406"),
    ("GCR-7406", "GAU-316", 0, "fail", "reads 0.012 mm high", "EMP-406"),
]

# id, gauge, days ago, item, lot, characteristic, result, by
INSPECTIONS = [
    ("INS-7410", "GAU-311", 130, "ITM-2201", "LOT-7410", "bore diameter", "passed", "EMP-421"),
    ("INS-7411", "GAU-311", 90, "ITM-2201", "LOT-7411", "bore diameter", "passed", "EMP-421"),
    ("INS-7412", "GAU-311", 21, "ITM-2201", "LOT-7412", "bore diameter", "passed", "EMP-421"),
    ("INS-7413", "GAU-311", 10, "ITM-2201", "LOT-7413", "bore diameter", "rejected", "EMP-421"),
    ("INS-7421", "GAU-312", 31, "ITM-2213", "LOT-7421", "shaft diameter", "passed", "EMP-420"),
    ("INS-7431", "GAU-313", 46, "ITM-2211", "LOT-7431", "bore depth", "passed", "EMP-422"),
    ("INS-7441", "GAU-314", 17, "ITM-2211", "LOT-7441", "bolt thread", "passed", "EMP-422"),
    ("INS-7451", "GAU-315", 31, "ITM-2211", "LOT-7451", "face to face length", "passed", "EMP-422"),
    ("INS-7461", "GAU-316", 7, "ITM-2203", "LOT-7469", "bearing journal", "passed", "EMP-420"),
]

# id, item, quantity, days ago made, shipments (customer, quantity, days ago)
LOTS = [
    ("LOT-7410", "ITM-2201", 40, 131, [("CUS-5101", 40, 125)]),
    ("LOT-7411", "ITM-2201", 40, 91, [("CUS-5101", 25, 80), ("CUS-5102", 15, 74)]),
    ("LOT-7412", "ITM-2201", 40, 24, []),
    ("LOT-7413", "ITM-2201", 40, 11, []),
    ("LOT-7421", "ITM-2213", 30, 32, []),
    ("LOT-7431", "ITM-2211", 20, 47, [("CUS-5104", 20, 40)]),
    ("LOT-7441", "ITM-2211", 20, 18, [("CUS-5103", 20, 10)]),
    ("LOT-7451", "ITM-2211", 20, 32, [("CUS-5103", 8, 24)]),
]


def _due(today: date, gauge: str) -> str:
    """A year after the gauge's last good calibration, or the day of its failure where none is held."""
    passes = [ago for _, g, ago, res, _, _ in CALIBRATIONS if g == gauge and res == "pass"]
    fails = [ago for _, g, ago, res, _, _ in CALIBRATIONS if g == gauge and res == "fail"]
    return d_ago(today, min(passes) - 365) if passes else d_ago(today, min(fails))


def build_gauges(today: date) -> dict:
    return {
        "qms_gi_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in GI_RULES},
        "qms_gauges": {g: {"id": g, "name": n, "calibration_due": _due(today, g)} for g, n in GAUGES},
        "qms_calibrations": {c: {"id": c, "gauge_id": g, "calibrated_on": d_ago(today, ago), "result": res,
                                 "as_found": af, "calibrated_by": by}
                             for c, g, ago, res, af, by in CALIBRATIONS},
        "qms_inspections": {i: {"id": i, "gauge_id": g, "inspected_on": d_ago(today, ago), "item_id": item, "lot_id": lot,
                                "characteristic": ch, "result": res, "inspected_by": by}
                            for i, g, ago, item, lot, ch, res, by in INSPECTIONS},
        "qms_lots": {lot: {"id": lot, "item_id": item, "quantity": q, "made_on": d_ago(today, made),
                           "shipments": [{"customer_id": cu, "quantity": sq, "shipped_on": d_ago(today, sa)}
                                         for cu, sq, sa in ships]}
                     for lot, item, q, made, ships in LOTS},
    }


FAILURE_TEMPLATES = [
    ("GAU-312", "reads 0.006 mm low at 60 mm"),
    ("GAU-311", "reads 0.009 mm high at 70 mm"),
]


def calibration_failed(store, n: int):
    """A gauge fails its calibration: GCR-7470 onward, from the two templates in turn."""
    today = store.settings.plant_today
    gauge, as_found = FAILURE_TEMPLATES[n % len(FAILURE_TEMPLATES)]
    cid = f"GCR-{first_free(store.data['qms_calibrations'], 'GCR-', 7470, passed_over=(7499,))}"
    store.data["qms_calibrations"][cid] = {"id": cid, "gauge_id": gauge, "calibrated_on": d_ago(today, 0), "result": "fail",
                                           "as_found": as_found, "calibrated_by": "EMP-406"}
    return cid, f"Calibration {cid} of {gauge} failed on {long_date(d_ago(today, 0))}: {as_found}."
