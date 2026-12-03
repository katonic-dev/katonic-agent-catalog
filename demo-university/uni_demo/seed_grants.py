"""Seed of the grants part of the finance system: the funders' terms with the grant rules GB-1 to GB-6, and the
research grants GRT-5901 to GRT-5906 with their approved budgets and the transactions charged to them.

A grant holds its budget by heading and its transactions as charged. The system works out the spend, the share over
budget and every finding; nothing here is a figure worked out by hand.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

HEADINGS = ("staff", "equipment", "travel", "consumables")
EXCLUDED = ("hospitality",)
TOLERANCE = 10.0

RULES = [
    ("GB-1", "Staff costs", "Spend on staff is within the approved budget for staff. Up to 10% over the heading is "
     "within the funder's tolerance; exactly 10% over is within it."),
    ("GB-2", "Equipment", "Spend on equipment is within the approved budget for equipment, with the same tolerance."),
    ("GB-3", "Travel", "Spend on travel is within the approved budget for travel, with the same tolerance."),
    ("GB-4", "Consumables", "Spend on consumables is within the approved budget for consumables, with the same "
     "tolerance."),
    ("GB-5", "Eligible costs", "Every transaction is of a cost category the funder's terms allow: staff, equipment, "
     "travel or consumables. The terms exclude hospitality. They say nothing of other categories: those cases are for "
     "the research finance officer. A transaction with no category cannot be told."),
    ("GB-6", "Grant period", "Every transaction is dated within the grant's period, its first and last days included."),
]


def _grt(today, gid, title, funder, pi, start_days_ago, end_days_ahead, budget, transactions):
    return {"id": gid, "title": title, "funder": funder, "principal_investigator_id": pi,
            "starts_on": d_ago(today, start_days_ago), "ends_on": d_ago(today, -end_days_ahead),
            "budget": dict(zip(HEADINGS, budget)),
            "transactions": [{"id": t, "dated": d_ago(today, n), "category": c, "amount": x, "description": desc}
                             for t, n, c, x, desc in transactions],
            "status": "active"}


def grant_records(today: date) -> list[dict]:
    return [
        _grt(today, "GRT-5901", "Low-carbon concrete in coastal structures", "Meridia Research Council", "STF-433",
             400, 330, (60000.0, 12000.0, 4000.0, 6000.0), [
                 ("TRN-59011", 200, "staff", 30000.0, "Research associate, first year"),
                 ("TRN-59012", 150, "equipment", 11500.0, "Salt-spray test chamber"),
                 ("TRN-59013", 60, "travel", 1800.0, "Site visits to the harbour wall"),
                 ("TRN-59014", 40, "consumables", 2600.0, "Concrete samples and moulds"),
             ]),
        _grt(today, "GRT-5902", "Sensor networks for bridge monitoring", "Meridia Research Council", "STF-431",
             300, 430, (40000.0, 10000.0, 3000.0, 5000.0), [
                 ("TRN-59021", 250, "staff", 20000.0, "Research assistant"),
                 ("TRN-59022", 120, "equipment", 10800.0, "Strain gauges and loggers"),
                 ("TRN-59023", 70, "travel", 3300.0, "Fieldwork on the river bridge"),
                 ("TRN-59024", 30, "consumables", 1200.0, "Cabling and fixings"),
             ]),
        _grt(today, "GRT-5903", "Flood modelling for upland catchments", "Halden Foundation", "STF-436",
             500, 230, (50000.0, 8000.0, 2500.0, 3000.0), [
                 ("TRN-59031", 400, "staff", 34500.0, "Postdoctoral researcher"),
                 ("TRN-59032", 300, "staff", 23000.0, "Research assistant, extended"),
                 ("TRN-59033", 100, "equipment", 6000.0, "Rain gauges"),
                 ("TRN-59034", 50, "travel", 900.0, "Catchment survey"),
             ]),
        _grt(today, "GRT-5904", "Machine learning for traffic forecasting", "Meridia Research Council", "STF-437",
             250, 480, (45000.0, 9000.0, 5000.0, 2000.0), [
                 ("TRN-59041", 200, "staff", 18000.0, "Research associate"),
                 ("TRN-59042", 90, "equipment", 7000.0, "GPU workstation"),
                 ("TRN-59043", 35, "hospitality", 640.0, "Dinner for the project advisory board"),
                 ("TRN-59044", 20, "travel", 1500.0, "Conference presentation"),
             ]),
        _grt(today, "GRT-5905", "Timber connections under fire", "Halden Foundation", "STF-433",
             350, 380, (30000.0, 15000.0, 2000.0, 4000.0), [
                 ("TRN-59051", 300, "staff", 15000.0, "Research assistant"),
                 ("TRN-59052", 200, "equipment", 9000.0, "Furnace instrumentation"),
                 ("TRN-59053", 25, "open-access publication", 2400.0, "Article processing charge"),
             ]),
        _grt(today, "GRT-5906", "Acoustic monitoring of tunnel linings", "Meridia Research Council", "STF-438",
             180, 550, (35000.0, 7000.0, 3000.0, 2500.0), [
                 ("TRN-59061", 150, "staff", 12000.0, "Research assistant"),
                 ("TRN-59062", 80, "equipment", 5200.0, "Acoustic sensors"),
                 ("TRN-59063", 15, None, 780.0, "Card payment, receipt not yet coded"),
             ]),
    ]


def build_grants(today: date) -> dict:
    return {"fn_grant_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
            "fn_grants": {g["id"]: g for g in grant_records(today)}}
