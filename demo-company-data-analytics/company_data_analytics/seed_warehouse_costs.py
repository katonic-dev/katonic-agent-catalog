"""Seed of the costs part of the data warehouse: the breakdown rules DT-CB-1 to DT-CB-5, the billing months DTC-307 to
DTC-310, the compute usage of the query history by month (DTU-*) and the scheduled dashboard refreshes by month (DTH-*).

The warehouse bills credits, at a price per credit. The query history puts each query's credits on the team of the
account that ran it, its workload and its pool; the credits a pool is billed while no query runs are its idle time,
with the pool's auto-suspend setting of the month. A billing month is opened for review when the month's bill is
closed. Data Platform Cost Breakdown reads one billing month with the breakdown measured against the month before.
"""

from __future__ import annotations

import calendar
from datetime import date

from .seed_common import at, period_of

PRICE = 3.00
STATUS = "closed, awaiting the data platform owner's review"

RULES = [
    ("DT-CB-1", "Spend by team", "The spend of each team is the cost of the credits its queries used in the month, at "
     "the month's price per credit, from the query history. Queries run by an account with no team on file are on a line "
     "of their own and are not attributed. The idle time of the pools is on a line of its own."),
    ("DT-CB-2", "Spend by workload", "The spend of each workload: pipeline load, dashboard refresh, ad hoc query and "
     "model training, and the idle time of the pools, billed while no query ran."),
    ("DT-CB-3", "The top cost drivers", "The three costliest lines of the month, each a team's workload on one pool or "
     "the idle time of one pool, with its share of the compute spend."),
    ("DT-CB-4", "The change from last month", "The compute spend of the month against the month before, and every line "
     "that rose by more than 25 percent and by more than USD 250; a line new in the month counts where it is above USD "
     "250. A rise of exactly 25 percent, or of exactly USD 250, does not count."),
    ("DT-CB-5", "The savings options", "A pool whose idle time cost more than 10 percent of the pool's cost: shorten its "
     "auto-suspend, saving up to the idle cost above 10 percent of the pool's cost. A dashboard refreshed more often than "
     "once an hour and opened fewer times in the month than it was refreshed: refresh it once an hour, saving its cost "
     "less the cost of refreshing it once an hour. An idle cost of exactly 10 percent does not count."),
]

# team (a department), account with no team (or None), workload, pool, credits for the months June to October as
# months back 5, 4, 3, 2, 1 from the company date
LINES = [
    ("DEP-13", None, "pipeline load", "DTW-2", [1400, 1420, 1450, 1460, 1480]),
    ("DEP-20", None, "dashboard refresh", "DTW-1", [300, 310, 305, 320, 330]),
    ("DEP-11", None, "dashboard refresh", "DTW-1", [400, 500, 500, 510, 505]),
    ("DEP-18", None, "dashboard refresh", "DTW-1", [200, 210, 205, 215, 220]),
    ("DEP-23", None, "dashboard refresh", "DTW-1", [590, 592, 600, 600, 720]),
    ("DEP-20", None, "ad hoc query", "DTW-1", [250, 235, 260, 255, 270]),
    ("DEP-11", None, "ad hoc query", "DTW-1", [150, 160, 155, 150, 165]),
    ("DEP-13", None, "model training", "DTW-3", [300, 310, 320, 800, 790]),
    (None, "legacy export", "ad hoc query", "DTW-1", [0, 0, 210, 0, 0]),
]
# pool, idle credits and auto-suspend minutes for the same five months
IDLE = [
    ("DTW-1", [180, 223, 190, 200, 640], [10, 10, 10, 10, 60]),
    ("DTW-2", [40, 42, 45, 44, 46], [5, 5, 5, 5, 5]),
    ("DTW-3", [20, 22, 25, 50, 52], [10, 10, 10, 10, 10]),
]
# dashboard, for the same five months (every so many minutes, times opened, credits)
REFRESHES = [
    ("DTB-1", [(60, 1850, 60)] * 5),
    ("DTB-6", [(60, 8, 40), (60, 9, 40), (60, 7, 40), (60, 8, 40), (15, 6, 160)]),
]
# billing month, months back
MONTHS = [("DTC-307", 4), ("DTC-308", 3), ("DTC-309", 2), ("DTC-310", 1)]


def _days(period: str) -> int:
    year, month = period.split("-")
    return calendar.monthrange(int(year), int(month))[1]


def build(today: date) -> dict:
    usage, refreshes = {}, {}
    n = 0
    for i, back in enumerate((5, 4, 3, 2, 1)):
        month = period_of(today, back)
        for team, account, workload, pool, credits in LINES:
            if credits[i]:
                n += 1
                usage[f"DTU-{n}"] = {"id": f"DTU-{n}", "month": month, "team_id": team, "account": account,
                                     "workload": workload, "pool_id": pool, "credits": credits[i],
                                     "auto_suspend_minutes": None}
        for pool, credits, minutes in IDLE:
            n += 1
            usage[f"DTU-{n}"] = {"id": f"DTU-{n}", "month": month, "team_id": None, "account": None,
                                 "workload": "idle time", "pool_id": pool, "credits": credits[i],
                                 "auto_suspend_minutes": minutes[i]}
        for board, by_month in REFRESHES:
            every, opens, credits = by_month[i]
            hid = f"DTH-{len(refreshes) + 1}"
            refreshes[hid] = {"id": hid, "month": month, "dashboard_id": board, "every_minutes": every,
                              "refreshes": _days(month) * 1440 // every, "opens": opens, "credits": credits}
    return {
        "wh_cost_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "wh_usage": usage,
        "wh_refreshes": refreshes,
        "wh_billing_months": {b: {"id": b, "month": period_of(today, back), "price_per_credit": PRICE,
                                  "closed_at": f"{period_of(today, back - 1)}-01T06:00", "status": STATUS}
                              for b, back in MONTHS},
    }


def counts(d: dict) -> dict:
    return {"billing months": len(d.get("wh_billing_months", {}))}


def _arrive(store, n: int):
    """A new billing month opened for the last full month, as when its bill is closed again after a correction."""
    bid = f"DTC-{901 + n}"
    today = store.settings.company_today
    store.data["wh_billing_months"][bid] = {"id": bid, "month": period_of(today, 1), "price_per_credit": PRICE,
                                            "closed_at": at(today, 0, "07:00"), "status": STATUS}
    return bid, f"A billing month, {bid}, was opened for review. It awaits the data platform owner."


EVENTS = {"cost-review": _arrive}
