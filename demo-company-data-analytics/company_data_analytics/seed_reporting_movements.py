"""Seed of the movements part of the reporting and metrics system: the breakdown rules DT-KM-1 to DT-KM-4, the monthly
series of net revenue and orders by region and channel for the three months before the company date's month, and the
movement requests DTKM-201 to DTKM-204, each a metric and two months to compare.

KPI Movement Breakdown reads one request with the change worked out: the total change, the share of it each region and
each channel contributed, and the members that moved against the total. It states contribution, not cause.
"""

from __future__ import annotations

from datetime import date
from fractions import Fraction

from .seed_common import at, period_of
from .seed_reporting_questions import CHANNELS, REGIONS, rows_of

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

# The last full month is the daily revenue table's own total. Each month before it is worked back by its size against the
# month after it, and the difference is shared among a few cells by these weights: (region, channel) -> weight.
_REVENUE_BACK = {2: (Fraction(391891575, 402901008), {("North", "online"): 609, ("North", "trade"): 564,
                                                      ("West", "key account"): 191, ("East", "key account"): 97,
                                                      ("South", "online"): -59}),
                 3: (Fraction(391800000, 391891575), {("North", "key account"): 689700,
                                                      ("South", "key account"): -598125})}
_ORDERS_BACK = {2: (Fraction(20100, 19630), {("North", "online"): 240, ("South", "online"): 180,
                                             ("East", "online"): 120, ("West", "online"): 40, ("West", "trade"): -110}),
                3: (Fraction(200, 201), {("North", "online"): 45, ("South", "trade"): 40, ("East", "online"): 15})}


def _worked_back(cells: dict, total: int, weights: dict) -> dict:
    """The month before, holding `total`: the difference shared by the weights, in whole units, what rounding leaves on
    the first of them."""
    change, whole = total - sum(cells.values()), sum(weights.values())
    parts = {k: round(Fraction(change * w, whole)) for k, w in weights.items()}
    parts[next(iter(weights))] += change - sum(parts.values())
    return {k: v + parts.get(k, 0) for k, v in cells.items()}


def series(today: date) -> dict:
    """metric -> month (YYYY-MM) -> (region, channel) -> value, for the three months before the company date's month.
    The last of them is the sum of the rows of DTT-14 sales.DailyRevenue."""
    last = period_of(today, 1)
    rows = [r for r in rows_of("DTT-14", today) if r["Day"][:7] == last]
    revenue = {(r, c): 0 for r in REGIONS for c in CHANNELS}  # in cents
    orders = dict(revenue)
    for row in rows:
        cell = (row["Region"], row["Channel"])
        revenue[cell] += round(row["Revenue"] * 100)
        orders[cell] += row["Orders"]
    months = {"DTL-1": {1: revenue}, "DTL-2": {1: orders}}
    for back in (2, 3):
        size, weights = _REVENUE_BACK[back]
        before = months["DTL-1"][back - 1]
        months["DTL-1"][back] = _worked_back(before, round(sum(before.values()) * size), weights)
        size, weights = _ORDERS_BACK[back]
        before = months["DTL-2"][back - 1]
        # a multiple of 201, so that the month before it is exactly 0.5% smaller on every company date
        total = 201 * round(sum(before.values()) * size / 201) if back == 2 else round(sum(before.values()) * size)
        months["DTL-2"][back] = _worked_back(before, total, weights)
    return {"DTL-1": {period_of(today, b): {k: v / 100 for k, v in months["DTL-1"][b].items()} for b in (3, 2, 1)},
            "DTL-2": {period_of(today, b): months["DTL-2"][b] for b in (3, 2, 1)}}


def month_total(today: date, months_back: int) -> float:
    """The net revenue of one month of the series, in USD."""
    return round(sum(series(today)["DTL-1"][period_of(today, months_back)].values()), 2)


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
