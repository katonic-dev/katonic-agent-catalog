"""Seed of the ERP's planning records for Production Order Readiness Check: bills of materials, routings with their
operations and tools, the tool register with calibration dates, stock with its allocations, the shift rosters and the
production orders PRO-7101 to PRO-7106 (PRO-7199 is not held). The arrival order-planned adds one from PRO-7170.

The readiness rules RD-1 to RD-5 are kept here as text; the ERP works them out in systems/erp_readiness.py.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead, first_free, long_date

READINESS_RULES = [
    ("RD-1", "Materials",
     "Each component of the order's bill of materials is needed in the order quantity times the quantity per. The quantity "
     "available is the quantity on hand less the quantity allocated to other orders. A component is ready when the quantity "
     "available is at least the quantity needed; exactly the quantity needed is ready. A component with no stock record "
     "cannot be told."),
    ("RD-2", "Tooling",
     "Each tool an operation of the routing names is ready when its status is available and its calibration is due on or "
     "after the day the order starts. A tool in calibration, out for repair, or due for calibration before the start is "
     "not ready."),
    ("RD-3", "Routing",
     "The routing revision the order names must be held and released. A routing in draft, or not held, is not ready."),
    ("RD-4", "Labour",
     "For each operation of the routing, the people on the roster of the order's plant, start day and shift who are qualified "
     "for that operation are counted. One or more is ready; none is not ready. Where no roster is published for that day "
     "and shift, it cannot be told."),
    ("RD-5", "The proposal",
     "Any row not ready or short: hold the order. Otherwise any row that cannot be told: the records are missing. Otherwise "
     "the order is ready to release. The production planner decides; the check releases nothing."),
]

BOMS = {
    # (parent item, revision): (status, [(component, quantity per)])
    ("ITM-1001", "C"): ("released", [("ITM-2201", 1), ("ITM-2202", 1), ("ITM-2203", 1), ("ITM-2204", 1), ("ITM-2205", 2),
                                     ("ITM-2206", 1), ("ITM-2207", 1)]),
    ("ITM-1002", "B"): ("released", [("ITM-2211", 1), ("ITM-2212", 1), ("ITM-2213", 1), ("ITM-2214", 1), ("ITM-2205", 2),
                                     ("ITM-2206", 1)]),
    ("ITM-1003", "A"): ("released", [("ITM-2221", 1), ("ITM-2222", 1), ("ITM-2223", 2), ("ITM-2224", 1)]),
    ("ITM-2201", "D"): ("released", [("ITM-2312", 1)]),
    ("ITM-2203", "B"): ("released", [("ITM-2311", 0.5)]),
}

ROUTINGS = {
    # (item, revision): (status, [(operation, name, work centre, skill, tools)])
    ("ITM-1001", "C"): ("released", [("OP-10", "assemble the pump", "WC-121", "pump assembly", ["TL-601"]),
                                     ("OP-20", "run the performance test", "WC-122", "pump testing", ["TL-602"]),
                                     ("OP-30", "paint and label", "WC-131", "painting", [])]),
    ("ITM-1002", "B"): ("released", [("OP-10", "assemble the pump", "WC-121", "pump assembly", ["TL-601"]),
                                     ("OP-20", "run the performance test", "WC-122", "pump testing", ["TL-603"]),
                                     ("OP-30", "paint and label", "WC-131", "painting", [])]),
    ("ITM-1003", "A"): ("released", [("OP-10", "assemble the valve", "WC-221", "valve assembly", ["TL-606"])]),
    ("ITM-1003", "B"): ("draft", [("OP-10", "assemble the valve with the new stem press", "WC-221", "valve assembly",
                                   ["TL-607"])]),
    ("ITM-2201", "D"): ("released", [("OP-10", "turn the bore and faces", "WC-111", "turning", ["TL-604"]),
                                     ("OP-20", "mill the flange and drill", "WC-112", "milling", ["TL-605"])]),
}


def tool_records(today: date) -> list[dict]:
    def t(tid, name, status, due_in):
        return {"id": tid, "name": name, "status": status, "calibration_due": d_ahead(today, due_in)}
    return [
        t("TL-601", "Torque wrench, 20 to 100 Nm", "available", 120),
        t("TL-602", "CP-40 test rig adaptor", "available", 75),
        t("TL-603", "CP-65 test rig adaptor", "available", 40),
        t("TL-604", "Soft chuck jaws, CP-40 housing", "available", 200),
        t("TL-605", "Milling fixture, CP-40 housing", "available", -2),
        t("TL-606", "Stem press, GV-50", "available", 90),
        t("TL-607", "Stem press, GV-50, second generation", "available", 30),
    ]


def stock_records(today: date) -> list[dict]:
    def s(item, on_hand, allocated, location):
        return {"id": f"STK-{item[4:]}", "item_id": item, "on_hand": on_hand, "allocated": allocated, "location": location}
    return [
        s("ITM-2201", 60, 10, "PLT-1"), s("ITM-2202", 45, 5, "PLT-1"), s("ITM-2203", 52, 12, "PLT-1"),
        s("ITM-2204", 40, 0, "PLT-1"), s("ITM-2205", 120, 30, "PLT-1"), s("ITM-2206", 70, 0, "PLT-1"),
        s("ITM-2207", 35, 15, "PLT-1"), s("ITM-2208", 0, 0, "PLT-1"),
        s("ITM-2211", 20, 4, "PLT-1"), s("ITM-2212", 18, 2, "PLT-1"), s("ITM-2213", 16, 0, "PLT-1"),
        s("ITM-2214", 8, 0, "PLT-1"),
        s("ITM-2221", 40, 0, "PLT-2"), s("ITM-2222", 40, 0, "PLT-2"), s("ITM-2223", 90, 10, "PLT-2"),
        s("ITM-2224", 30, 0, "PLT-2"), s("ITM-2301", 640, 120, "PLT-2"),
        s("ITM-2311", 85, 20, "PLT-1"), s("ITM-2312", 50, 0, "PLT-1"), s("ITM-2313", 22, 0, "PLT-1"),
    ]


def roster_records(today: date) -> list[dict]:
    def r(rid, plant, day_ahead, shift, people):
        return {"id": rid, "plant_id": plant, "day": d_ahead(today, day_ahead), "shift": shift, "people": people}
    return [
        r("ROS-8101", "PLT-1", 1, "night", ["EMP-423", "EMP-426", "EMP-420"]),
        r("ROS-8102", "PLT-1", 2, "day", ["EMP-421", "EMP-422", "EMP-423", "EMP-424", "EMP-425", "EMP-426"]),
        r("ROS-8103", "PLT-1", 3, "day", ["EMP-420", "EMP-422", "EMP-423", "EMP-424", "EMP-426"]),
        r("ROS-8104", "PLT-2", 3, "day", ["EMP-427", "EMP-430", "EMP-431"]),
        r("ROS-8105", "PLT-1", 4, "day", ["EMP-421", "EMP-423", "EMP-425"]),
        r("ROS-8106", "PLT-2", 7, "day", ["EMP-428", "EMP-430"]),
    ]


def _order(oid, item, qty, bom_rev, routing_rev, plant, start_in, shift, today, planner="EMP-401", status="planned",
           customer=None):
    return {"id": oid, "item_id": item, "quantity": qty, "bom_revision": bom_rev, "routing_revision": routing_rev,
            "plant_id": plant, "start_day": d_ahead(today, start_in), "shift": shift, "status": status,
            "planner_id": planner, "customer_id": customer, "created_on": d_ago(today, 6)}


def order_records(today: date) -> list[dict]:
    return [
        _order("PRO-7101", "ITM-1001", 20, "C", "C", "PLT-1", 2, "day", today, customer="CUS-5101"),
        _order("PRO-7102", "ITM-1002", 12, "B", "B", "PLT-1", 3, "day", today, customer="CUS-5102"),
        _order("PRO-7103", "ITM-2201", 30, "D", "D", "PLT-1", 2, "day", today),
        _order("PRO-7104", "ITM-1003", 15, "A", "B", "PLT-2", 3, "day", today, planner="EMP-402", customer="CUS-5103"),
        _order("PRO-7105", "ITM-1001", 8, "C", "C", "PLT-1", 1, "night", today, customer="CUS-5104"),
        _order("PRO-7106", "ITM-1001", 5, "C", "C", "PLT-1", 10, "day", today),
    ]


def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def build_readiness(today: date) -> dict:
    return {
        "erp_readiness_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in READINESS_RULES},
        "erp_boms": {f"{p}/{rev}": {"item_id": p, "revision": rev, "status": st, "lines": [
            {"component_id": c, "quantity_per": q} for c, q in lines]} for (p, rev), (st, lines) in BOMS.items()},
        "erp_routings": {f"{p}/{rev}": {"item_id": p, "revision": rev, "status": st, "operations": [
            {"operation": op, "name": n, "work_centre_id": wc, "skill": sk, "tools": tl} for op, n, wc, sk, tl in ops]}
            for (p, rev), (st, ops) in ROUTINGS.items()},
        "erp_tools": _keyed(tool_records(today)),
        "erp_stock": _keyed(stock_records(today)),
        "erp_rosters": _keyed(roster_records(today)),
        "erp_production_orders": _keyed(order_records(today)),
    }


ORDER_TEMPLATES = [
    # item, quantity, bom revision, routing revision, plant, days ahead, shift
    ("ITM-1001", 10, "C", "C", "PLT-1", 2, "day"),
    ("ITM-1002", 6, "B", "B", "PLT-1", 3, "day"),
]


def order_planned(store, n: int):
    """A production order arrives in the plan: PRO-7170 onward, from the two templates in turn."""
    today = store.settings.plant_today
    item, qty, bom, rout, plant, ahead, shift = ORDER_TEMPLATES[n % len(ORDER_TEMPLATES)]
    oid = f"PRO-{first_free(store.data['erp_production_orders'], 'PRO-', 7170, passed_over=(7199, 7299))}"
    store.data["erp_production_orders"][oid] = _order(oid, item, qty, bom, rout, plant, ahead, shift, today)
    return oid, (f"Production order {oid} is planned: {qty} of {item} at {plant}, starting on the {shift} shift of "
                 f"{long_date(d_ahead(today, ahead))}.")
