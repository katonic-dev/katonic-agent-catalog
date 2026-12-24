"""Seed of the ERP's completed production orders (Production Order Completion Variance): the completed orders PRO-7231 to
PRO-7236 (PRO-7299 is not held), with the materials issued to them, the labour booked against each operation, and the
quantity completed and scrapped. The arrival production-order-completed adds a completed order from PRO-7270.

The variance rules FV-1 to FV-5 are kept here as text; the ERP works them out in systems/erp_variance.py. Every date is
built from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, first_free, long_date

FV_RULES = [
    ("FV-1", "Materials",
     "Each component of the bill of materials is held to its standard: the quantity per times the order quantity. A "
     "component issued within 5 per cent of its standard, either way, is within tolerance; exactly 5 per cent is within. "
     "A component with nothing issued is missing."),
    ("FV-2", "Labour",
     "Each operation of the routing is held to its standard hours: the setup hours and the run hours per unit times the "
     "order quantity. Hours booked within 10 per cent of the standard, either way, are within tolerance; exactly 10 per cent "
     "is within. An operation with no hours booked is a missing confirmation."),
    ("FV-3", "Yield",
     "The quantity completed and the quantity scrapped together account for the order quantity; any quantity not accounted "
     "for is missing. Scrap of up to 2 per cent of the order quantity is within tolerance."),
    ("FV-4", "Records",
     "Where the bill of materials or the routing the order names is not held, its rows cannot be told."),
    ("FV-5", "The proposal",
     "Anything missing: confirmations missing before closing. Otherwise anything outside tolerance: variances to explain "
     "before closing. Otherwise anything that cannot be told: records missing. Otherwise ready to close within tolerance. "
     "The production manager closes the order; the check closes nothing and posts no correction."),
]

# id, item, quantity, routing revision, days ago completed, completed, scrapped
ORDERS = [
    ("PRO-7231", "ITM-2401", 20, "A", 3, 20, 0),
    ("PRO-7232", "ITM-2402", 30, "A", 4, 29, 1),
    ("PRO-7233", "ITM-2403", 10, "A", 3, 10, 0),
    ("PRO-7234", "ITM-2404", 20, "A", 0, 20, 0),
    ("PRO-7235", "ITM-2405", 4, "A", 0, 3, 0),
    ("PRO-7236", "ITM-2405", 6, "B", 4, 6, 0),
]

# order, component, quantity issued
ISSUES = [
    ("PRO-7231", "ITM-2451", 20), ("PRO-7231", "ITM-2452", 40),
    ("PRO-7232", "ITM-2453", 33), ("PRO-7232", "ITM-2454", 30),
    ("PRO-7233", "ITM-2455", 10), ("PRO-7233", "ITM-2456", 10),
    ("PRO-7234", "ITM-2457", 31.5), ("PRO-7234", "ITM-2458", 20),
    ("PRO-7235", "ITM-2459", 4),
    ("PRO-7236", "ITM-2459", 6), ("PRO-7236", "ITM-2460", 6),
]

# order, operation, hours, by
LABOUR = [
    ("PRO-7231", "OP-10", 6.0, "EMP-422"), ("PRO-7231", "OP-20", 1.0, "EMP-423"),
    ("PRO-7232", "OP-10", 6.5, "EMP-423"),
    ("PRO-7233", "OP-10", 5.5, "EMP-430"),
    ("PRO-7234", "OP-10", 3.85, "EMP-431"),
    ("PRO-7235", "OP-10", 5.0, "EMP-421"),
    ("PRO-7236", "OP-10", 6.5, "EMP-421"),
]


def _order(oid, item, q, rev, ago, done, scrap, today):
    return {"id": oid, "item_id": item, "quantity": q, "bom_revision": "A", "routing_revision": rev, "plant_id": "PLT-1",
            "start_day": d_ago(today, ago + 3), "shift": "day", "status": "completed", "planner_id": "EMP-401",
            "customer_id": None, "customer_order_id": None, "completed_on": d_ago(today, ago),
            "quantity_completed": done, "quantity_scrapped": scrap, "created_on": d_ago(today, ago + 10)}


def build_variance(today: date) -> dict:
    orders = {o[0]: _order(*o, today) for o in ORDERS}
    done = {o[0]: o[4] for o in ORDERS}
    return {
        "erp_fv_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in FV_RULES},
        "erp_production_orders": orders,
        "erp_material_issues": {f"MIS-{7000 + n}": {"id": f"MIS-{7000 + n}", "order_id": o, "component_id": c,
                                                    "quantity": q, "issued_on": d_ago(today, done[o] + 3)}
                                for n, (o, c, q) in enumerate(ISSUES, start=301)},
        "erp_labour_bookings": {f"LAB-{7000 + n}": {"id": f"LAB-{7000 + n}", "order_id": o, "operation": op, "hours": h,
                                                    "booked_by": by, "booked_on": d_ago(today, done[o])}
                                for n, (o, op, h, by) in enumerate(LABOUR, start=301)},
    }


COMPLETION_TEMPLATES = [
    ("ITM-2401", 10, [("ITM-2451", 10), ("ITM-2452", 20)], [("OP-10", 3.5), ("OP-20", 0.5)]),
    ("ITM-2402", 12, [("ITM-2453", 12), ("ITM-2454", 12)], [("OP-10", 2.9)]),
]


def order_completed(store, n: int):
    """A production order is completed: PRO-7270 onward, from the two templates in turn, all its records within tolerance."""
    today = store.settings.plant_today
    item, q, issues, labour = COMPLETION_TEMPLATES[n % len(COMPLETION_TEMPLATES)]
    d = store.data
    oid = f"PRO-{first_free(d['erp_production_orders'], 'PRO-', 7270, passed_over=(7299,))}"
    d["erp_production_orders"][oid] = _order(oid, item, q, "A", 0, q, 0, today)
    for k, (c, qty) in enumerate(issues):
        mid = f"MIS-{7400 + 10 * n + k}"
        d["erp_material_issues"][mid] = {"id": mid, "order_id": oid, "component_id": c, "quantity": qty,
                                         "issued_on": d_ago(today, 3)}
    for k, (op, h) in enumerate(labour):
        lid = f"LAB-{7400 + 10 * n + k}"
        d["erp_labour_bookings"][lid] = {"id": lid, "order_id": oid, "operation": op, "hours": h, "booked_by": "EMP-422",
                                         "booked_on": d_ago(today, 0)}
    return oid, f"Production order {oid} of {q} {item} is completed on {long_date(d_ago(today, 0))}."
