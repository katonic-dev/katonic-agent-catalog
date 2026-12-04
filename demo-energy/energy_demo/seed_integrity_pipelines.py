"""The integrity system's inline inspection runs: for each pipeline run, the pipeline's design data, the day of the run and
the day the vendor's report was received, and every anomaly reported with its feature, position and size; with the
anomaly response rules PIA-1 to PIA-4.

Every date is built from the company date. The right answers in scenarios/integrity.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

IMMEDIATE_PERCENT = 80
SCHEDULED_PERCENT = 50
DENT_PERCENT = 6
IMMEDIATE_DAYS = 5
SCHEDULED_DAYS = 180
FEATURES = ("metal loss", "dent")

ANOMALY_RULES = [
    ("PIA-1", "Immediate response", "Metal loss of 80% of the wall or more, or a dent with metal loss, needs an immediate "
                                    "response, due within 5 days of the report being received. Exactly 80% is immediate."),
    ("PIA-2", "Scheduled response", "Metal loss of 50% of the wall or more and under 80%, or a dent of 6% of the diameter or "
                                    "more, needs a scheduled response, due within 180 days of the report being received. "
                                    "Exactly 50%, or exactly 6%, is scheduled."),
    ("PIA-3", "Monitoring", "Any other metal loss or dent is monitored at the next run."),
    ("PIA-4", "Features covered", "These rules cover metal loss and dents, and no other feature."),
]


def runs(today: date) -> dict:
    def anm(aid, feature, km, size, metal_loss=False):
        key = "depth_percent_wall" if feature == "metal loss" else "size_percent"
        return {"id": aid, "feature": feature, "km": km, key: size, "with_metal_loss": metal_loss}

    def run(rid, pipeline, length, diameter, wall, maop, run_ago, report_ago, anomalies):
        return {"id": rid, "pipeline": pipeline, "length_km": length, "diameter_mm": diameter, "wall_mm": wall,
                "maop_bar": maop, "run_on": d_ago(today, run_ago), "report_received_on": d_ago(today, report_ago),
                "anomalies": anomalies}

    return {r["id"]: r for r in [
        run("ILR-2001", "oil export pipeline, Tolland Alpha to Brackwater terminal", 42.0, 508, 15.9, 120, 40, 3, [
            anm("ANM-2011", "metal loss", 7.42, 82), anm("ANM-2012", "metal loss", 18.05, 50),
            anm("ANM-2013", "metal loss", 30.88, 23)]),
        run("ILR-2002", "infield flowline from well TA-07", 3.1, 219, 12.7, 150, 25, 6, [
            anm("ANM-2021", "dent", 0.84, 7), anm("ANM-2022", "dent", 2.30, 3)]),
        run("ILR-2003", "gas export pipeline, Tolland Alpha to Brackwater terminal", 41.6, 406, 14.3, 140, 30, 2, [
            anm("ANM-2031", "dent", 12.70, 4, True), anm("ANM-2032", "metal loss", 25.15, 31)]),
        run("ILR-2004", "water injection line to well TA-09", 2.4, 168, 11.0, 200, 20, 4, [
            anm("ANM-2041", "crack-like feature", 1.12, None), anm("ANM-2042", "metal loss", 1.90, 18)]),
    ]}


def build(today: date) -> dict:
    return {
        "in_ili_runs": runs(today),
        "in_anomaly_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in ANOMALY_RULES},
    }
