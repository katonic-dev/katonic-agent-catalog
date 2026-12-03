"""Network, part 3: the monthly water balance of each district metered area, and the loss rules LL-1 to LL-4.

A district metered area (DMA) is a part of a water supply zone fed through one district meter. For each month the
balance holds what the district meter recorded into the district, the volume billed to the usage points in it, and the
unbilled use the utility authorised (mains flushing, firefighting). The system works out the allowance for meter
under-registration, the unexplained loss and its share of the inflow, and the one loss rule that applies. Nothing here
raises a leak job or changes a bill.

The months are counted back from the utility date: the four whole months before the month of the utility date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import MONTHS

RULES = [  # id, title, standing
    ("LL-1", "Unexplained loss of 15.0% of the inflow or less", "within allowance"),
    ("LL-2", "Unexplained loss of more than 15.0% of the inflow", "unexplained loss"),
    ("LL-3", "Billed and unbilled use more than the inflow", "meter to check"),
    ("LL-4", "District meter data missing on more than 3 days", "cannot be told"),
]
ALLOWANCE_PERCENT = 2       # meter under-registration, as a share of the volume billed
LOSS_LIMIT_PERCENT = 15     # LL-1 and LL-2
GAP_LIMIT_DAYS = 3          # LL-4: up to this many days the system estimates the missing days

DISTRICTS = [  # id, name, zone, zone name, district meter, properties
    ("DMA-2101", "Mill Cross district", "WZ-21", "Marlow Reach high zone", "FM-2101", 420),
    ("DMA-2102", "Kiln Street district", "WZ-21", "Marlow Reach high zone", "FM-2102", 310),
    ("DMA-2103", "Tanner Row district", "WZ-21", "Marlow Reach high zone", "FM-2103", 510),
    ("DMA-2104", "Orchard Gate district", "WZ-22", "Tallowby zone", "FM-2104", 480),
    ("DMA-2105", "Brook End district", "WZ-22", "Tallowby zone", "FM-2105", 380),
]

# district: inflow m3, billed m3, unbilled authorised m3, what the unbilled use was
BASE = {"DMA-2101": (42000, 36500, 400, "mains flushing"), "DMA-2102": (18600, 15900, 150, "mains flushing"),
        "DMA-2103": (25300, 21800, 200, "a hydrant test"), "DMA-2104": (31200, 27400, 300, "mains flushing"),
        "DMA-2105": (14800, 12300, 120, "mains flushing")}

# months back from the month of the utility date: the changes from BASE that make each month's case
CASES = {
    4: {"DMA-2104": {"days_missing": 6, "gap_reason": "the data logger's battery failed"}},
    3: {"DMA-2105": {"inflow": 15000, "billed": 12380, "unbilled": 122},
        "DMA-2103": {"days_estimated": 2, "gap_reason": "the logger lost its signal for two days"}},
    2: {"DMA-2102": {"inflow": 24100, "billed": 15800, "unbilled": 160}},
    1: {"DMA-2101": {"inflow": 35200, "billed": 36900, "unbilled": 420}},
}


def month_of(today: date, back: int) -> tuple[str, str, int]:
    """The month a number of months before the month of the utility date: (YYYY-MM, Mon YYYY, days in it)."""
    y, m = divmod(today.year * 12 + today.month - 1 - back, 12)
    m += 1
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return f"{y:04d}-{m:02d}", f"{MONTHS[m - 1]} {y}", (nxt - date(y, m, 1)).days


def build_network_water_balance(today: date) -> dict:
    balances = {}
    for back in sorted(CASES, reverse=True):
        period, label, days = month_of(today, back)
        rows = []
        for did, name, zone, zone_name, meter, props in DISTRICTS:
            inflow, billed, unbilled, what = BASE[did]
            case = CASES[back].get(did, {})
            missing = case.get("days_missing", 0)
            rows.append({"district_id": did, "name": name, "zone_id": zone, "zone_name": zone_name, "district_meter_id": meter,
                         "properties": props, "days_in_month": days, "days_recorded": days - missing - case.get("days_estimated", 0),
                         "days_estimated": case.get("days_estimated", 0), "days_missing": missing, "gap_reason": case.get("gap_reason", ""),
                         "inflow_m3": None if missing > GAP_LIMIT_DAYS else case.get("inflow", inflow),
                         "billed_m3": case.get("billed", billed), "unbilled_authorised_m3": case.get("unbilled", unbilled),
                         "unbilled_was": what})
        bid = f"WBL-{period[2:4]}{period[5:7]}"
        balances[period] = {"id": bid, "period": period, "period_written_out": label, "status": "closed", "districts": rows}
    rules = {i: {"id": i, "title": t, "gives": g} for i, t, g in RULES}
    return {"nw_water_balances": balances, "nw_loss_rules": rules}


def counts(d: dict) -> dict:
    return {"water balances closed": len(d.get("nw_water_balances", {}))}
