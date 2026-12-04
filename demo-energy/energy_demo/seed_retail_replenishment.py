"""The retail system's tank stock positions: for a service station on one day, each tank's capacity, safety stock, latest
dip and the sales of the last seven days, and the deliveries already booked from the depot; with the replenishment rules
FRP-1 to FRP-4.

Every date is built from the company date. The right answers in scenarios/retail.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ahead

WINDOW_DAYS = 3
FILL_PERCENT = 95
SALES_DAYS = 7

REPLENISHMENT_RULES = [
    ("FRP-1", "Days of cover", "A tank's days of cover are its latest dip less its safety stock, divided by its average daily "
                               "sales over the last 7 days, in whole days. Its run-out date is the day of the position plus "
                               "its days of cover."),
    ("FRP-2", "Order", "A tank with 3 days of cover or fewer, and no booked delivery that takes it past 3 days, is proposed an "
                       "order for delivery the next day: the tank filled to 95% of its capacity, in whole 1,000 litres. "
                       "Exactly 3 days of cover is within the window."),
    ("FRP-3", "Booked deliveries", "A booked delivery counts at its due day. A booked delivery that would take the tank over "
                                   "95% of its capacity on its due day is to be checked before it is sent."),
    ("FRP-4", "Sales history", "A tank with fewer than 7 days of sales recorded has no average daily sales, and the rules give "
                               "no days of cover for it."),
]


def positions(today: date) -> dict:
    def tank(tid, product, capacity, safety, dip, sales):
        return {"tank": tid, "product": product, "capacity_litres": capacity, "safety_litres": safety, "dip_litres": dip,
                "sales_litres_by_day": sales}

    def booked(bid, tid, litres, days_ahead):
        return {"delivery": bid, "tank": tid, "litres": litres, "due_on": d_ahead(today, days_ahead)}

    def pos(pid, site, tanks, bookings=()):
        return {"id": pid, "site_id": site, "as_of": today.isoformat(), "tanks": tanks, "booked_deliveries": list(bookings)}

    return {p["id"]: p for p in [
        pos("TSP-8501", "SIT-8001", [tank("T1", "unleaded", 40000, 3000, 30000, [4100, 3900, 4000, 4200, 3800, 4000, 4000]),
                                     tank("T2", "diesel", 30000, 2000, 20000, [3000, 3100, 2900, 3000, 3000, 3000, 3000])]),
        pos("TSP-8502", "SIT-8002", [tank("T1", "unleaded", 40000, 3000, 15000, [4000, 4200, 3800, 4000, 4100, 3900, 4000]),
                                     tank("T2", "diesel", 30000, 2000, 8000, [3000, 2800, 3200, 3000, 3000, 3100, 2900])],
            [booked("BKD-8611", "T2", 15000, 1)]),
        pos("TSP-8503", "SIT-8003", [tank("T1", "unleaded", 30000, 2000, 20000, [2500, 2400, 2600, 2500, 2500, 2500, 2500]),
                                     tank("T2", "diesel", 30000, 2000, 25000, [2000, 2100, 1900, 2000, 2000, 2000, 2000])],
            [booked("BKD-8621", "T1", 14000, 1)]),
        pos("TSP-8504", "SIT-8004", [tank("T1", "unleaded", 40000, 3000, 32000, [3500, 3500, 3400, 3600, 3500, 3500, 3500]),
                                     tank("T3", "super unleaded", 20000, 1500, 9000, [900, 1100, 1000, 1000])]),
    ]}


def build(today: date) -> dict:
    return {
        "rt_stock_positions": positions(today),
        "rt_replenishment_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in REPLENISHMENT_RULES},
    }
