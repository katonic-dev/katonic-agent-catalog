"""Seed of the movements part of the reporting and metrics system: the breakdown rules DT-KM-1 to DT-KM-4, the monthly
series of net revenue and orders by region and channel for the three months before the company date's month, and the
movement requests DTKM-201 to DTKM-204, each a metric and two months to compare.

KPI Movement Breakdown reads one request with the change worked out: the total change, the share of it each region and
each channel contributed, and the members that moved against the total. It states contribution, not cause.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, period_of
from .seed_reporting_questions import CHANNELS, ORDER_SIZE, REGIONS

RULES = [
    ("DT-KM-1", "Change", "The total change of the metric from the first month to the second, as a figure and a "
     "percentage. A change of less than 0.5% either way is flat, and a change of exactly 0.5% is a movement."),
    ("DT-KM-2", "By region", "The change of each region and its share of the total change, largest share first. A "
     "region with half of the total change or more makes it concentrated; otherwise it is spread."),
    ("DT-KM-3", "By channel", "The change of each channel and its share of the total change, largest share first, "
     "concentrated or spread as for the regions."),
    ("DT-KM-4", "Offsets", "The regions and channels that moved against the total change."),
]
FLAT = 0.005
HALF = 0.5

# metric, month back, (region, channel) -> multiplier on the month before it in the list (the first is the base)
_REVENUE = {3: {}, 2: {("North", "key account"): 1.01, ("South", "key account"): 0.99},
            1: {("North", "online"): 1.18, ("North", "trade"): 1.25, ("East", "key account"): 1.02,
                ("West", "key account"): 1.05, ("South", "online"): 0.98}}
_ORDERS_STEP = {2: {("North", "online"): 45, ("South", "trade"): 40, ("East", "online"): 15},
                1: {("North", "online"): -240, ("South", "online"): -180, ("East", "online"): -120,
                    ("West", "online"): -40, ("West", "trade"): 110}}


def _base_revenue() -> dict:
    return {(r, c): round(base * share * 30, 2) for r, base in REGIONS.items() for c, share in CHANNELS.items()}


def _base_orders() -> dict:
    cells = {(r, c): round(base * share * 30 / ORDER_SIZE[c]) for r, base in REGIONS.items()
             for c, share in CHANNELS.items()}
    cells[("West", "trade")] += 20000 - sum(cells.values())  # the first month holds exactly 20,000 orders
    return cells


def series(today: date) -> dict:
    """metric -> month (YYYY-MM) -> (region, channel) -> value, for the three months before the company date's month."""
    out = {"DTL-1": {}, "DTL-2": {}}
    cells = _base_revenue()
    for back in (3, 2, 1):
        cells = {k: round(v * _REVENUE[back].get(k, 1.0), 2) for k, v in cells.items()}
        out["DTL-1"][period_of(today, back)] = cells
    cells = _base_orders()
    out["DTL-2"][period_of(today, 3)] = dict(cells)
    for back in (2, 1):
        cells = {k: v + _ORDERS_STEP[back].get(k, 0) for k, v in cells.items()}
        out["DTL-2"][period_of(today, back)] = dict(cells)
    return out


STATUS = "asked, not answered"
# request, asked by, metric, first month back, second month back
REQUESTS = [
    ("DTKM-201", "EMP-3350", "DTL-1", 2, 1),
    ("DTKM-202", "EMP-3350", "DTL-2", 2, 1),
    ("DTKM-203", "EMP-3721", "DTL-1", 3, 2),
    ("DTKM-204", "EMP-3721", "DTL-2", 3, 2),
]


def build(today: date) -> dict:
    s = series(today)
    return {
        "rp_movement_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rp_series": {f"DTMS-{n}": {"id": f"DTMS-{n}", "metric_id": m, "month": month, "region": r, "channel": c,
                                    "value": v}
                      for n, (m, month, (r, c), v) in enumerate(
                          ((m, month, k, v) for m, months in s.items() for month, cells in months.items()
                           for k, v in cells.items()), start=1)},
        "rp_movement_requests": {q: {"id": q, "asked_by": who, "metric_id": m, "first_month": period_of(today, a),
                                     "second_month": period_of(today, b), "asked_at": at(today, 0, "08:15"),
                                     "status": STATUS}
                                 for q, who, m, a, b in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"movement requests": len(d.get("rp_movement_requests", {}))}


def _arrive(store, n: int):
    """A new movement request, a copy of DTKM-201."""
    qid = f"DTKM-{901 + n}"
    source = store.data["rp_movement_requests"]["DTKM-201"]
    store.data["rp_movement_requests"][qid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                               "id": qid, "asked_at": at(store.settings.company_today, 0, "12:00")}
    return qid, f"A movement request, {qid}, was asked for DTL-1 Net revenue. It awaits the analyst."


EVENTS = {"movement-asked": _arrive}
