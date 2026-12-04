"""The retail system's starting data: the fuel retail sites, their weekly wet stock reconciliations (tank dips, deliveries
and pump sales), the depot's dispatch notes and the wet stock rules WS-1 to WS-4.

Every date is built from the company date. The right answers in scenarios/retail.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from . import seed_retail_prices, seed_retail_replenishment
from .seed_common import d_ago

PRODUCTS = ("unleaded", "super unleaded", "diesel")
TOLERANCE_PERCENT = "0.5"
WET_STOCK_RULES = [
    ("WS-1", "Dips", "Each tank has an opening and a closing dip for the week."),
    ("WS-2", "Deliveries", "Each delivery received at a site matches a dispatch note of the depot for the same site, product "
                           "and litres."),
    ("WS-3", "Tolerance", "For each tank, the closing dip differs from the book stock (the opening dip, plus deliveries, less "
                          "pump sales) by no more than 0.5% of the week's pump sales. Exactly 0.5% is within it."),
    ("WS-4", "Products", "The tolerance covers unleaded, super unleaded and diesel, and no other product."),
]

SITES = {
    "SIT-8001": {"id": "SIT-8001", "name": "Calder Road service station", "area": "North", "area_manager": "Isla Venn"},
    "SIT-8002": {"id": "SIT-8002", "name": "Harl Bridge service station", "area": "North", "area_manager": "Isla Venn"},
    "SIT-8003": {"id": "SIT-8003", "name": "Ostra Quay service station", "area": "Coast", "area_manager": "Owen Garth"},
    "SIT-8004": {"id": "SIT-8004", "name": "Morven Cross service station", "area": "Coast", "area_manager": "Owen Garth"},
}


def dispatches(today: date) -> dict:
    def dsp(did, site, product, litres, days):
        return {"id": did, "site_id": site, "product": product, "litres": litres, "dispatched_on": d_ago(today, days),
                "depot": "Brackwater depot"}

    return {x["id"]: x for x in [
        dsp("DSP-8301", "SIT-8001", "unleaded", 36000, 4),
        dsp("DSP-8302", "SIT-8001", "diesel", 20000, 3),
        dsp("DSP-8311", "SIT-8002", "unleaded", 30000, 5),
        dsp("DSP-8321", "SIT-8003", "unleaded", 24000, 5),
        dsp("DSP-8322", "SIT-8003", "diesel", 18000, 2),
        dsp("DSP-8331", "SIT-8004", "unleaded", 30000, 4),
    ]}


def reconciliations(today: date) -> dict:
    week_from, week_to = d_ago(today, 7), d_ago(today, 1)

    def rec(rid, site, tanks, deliveries):
        return {"id": rid, "site_id": site, "site": SITES[site]["name"], "week_from": week_from, "week_to": week_to,
                "area_manager": SITES[site]["area_manager"],
                "tanks": [{"tank": t, "product": p, "opening_dip": o, "closing_dip": c, "pump_sales": s}
                          for t, p, o, c, s in tanks],
                "deliveries": [{"delivery": dl, "tank": t, "litres": n, "dispatch_note": note, "received_on": d_ago(today, days)}
                               for dl, t, n, note, days in deliveries]}

    return {r["id"]: r for r in [
        # Clean: unleaded 200 L short on 40,000 L of sales, exactly 0.5%; diesel 40 L over on 22,000 L.
        rec("FRS-8101", "SIT-8001",
            [("T1", "unleaded", 30000, 25800, 40000), ("T2", "diesel", 18000, 16040, 22000)],
            [("DEL-8401", "T1", 36000, "DSP-8301", 4), ("DEL-8402", "T2", 20000, "DSP-8302", 3)]),
        # A closing dip missing on the diesel tank.
        rec("FRS-8102", "SIT-8002",
            [("T1", "unleaded", 25000, 24900, 30000), ("T2", "diesel", 15000, None, 12000)],
            [("DEL-8411", "T1", 30000, "DSP-8311", 5)]),
        # Unleaded 600 L short on 40,000 L, and a diesel delivery the depot has no dispatch note for.
        rec("FRS-8103", "SIT-8003",
            [("T1", "unleaded", 26000, 9400, 40000), ("T2", "diesel", 10000, 11950, 16000)],
            [("DEL-8421", "T1", 24000, "DSP-8321", 5), ("DEL-8422", "T2", 18000, "DSP-8329", 2)]),
        # An AdBlue tank, a product the tolerance does not cover.
        rec("FRS-8104", "SIT-8004",
            [("T1", "unleaded", 20000, 19990, 30000), ("T4", "AdBlue", 3000, 2820, 150)],
            [("DEL-8431", "T1", 30000, "DSP-8331", 4)]),
    ]}


def build_retail(today: date) -> dict:
    return {
        "rt_sites": dict(SITES),
        "rt_dispatches": dispatches(today),
        "rt_reconciliations": reconciliations(today),
        "rt_wet_stock_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in WET_STOCK_RULES},
        **seed_retail_replenishment.build(today),
        **seed_retail_prices.build(today),
    }


def counts(d: dict) -> dict:
    return {"retail sites": len(d.get("rt_sites", {})), "site reconciliations": len(d.get("rt_reconciliations", {}))}
