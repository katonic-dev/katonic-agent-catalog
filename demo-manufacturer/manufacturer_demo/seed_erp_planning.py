"""Seed of the ERP's planning groups: the planning groups PLG-6101 to PLG-6105 (PLG-6199 is not held), each a planner's
share of the plan at one plant, with the made items each plans, their bills of materials and routings, the stock and
the open purchase orders of their components, and the production orders PRO-7201 onward.

Component Shortage Outlook reads them against the rules KS-1 to KS-5, worked out in systems/erp_planning.py.
Every date is built from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ahead

KS_RULES = [
    ("KS-1", "The orders in the outlook",
     "The outlook of a planning group holds its open production orders (planned or released) of the items it plans, at its "
     "plant, that start on a day from the company date to the tenth working day after it, both counted."),
    ("KS-2", "What each order needs",
     "Each component of an order's bill of materials is needed in the order quantity times the quantity per. The orders "
     "take what they need in the order they start, and two orders that start on one day in the order of their ids."),
    ("KS-3", "What can be had",
     "The quantity available is the quantity on hand less the quantity allocated to other work. An open purchase order "
     "adds its quantity on the day it is due. A component is covered for an order when what is available, with the "
     "purchase orders due on or before the order's start day, is at least what that order and the orders before it need."),
    ("KS-4", "The standing of a component",
     "Covered when stock alone covers every order; covered by a purchase order when every order is covered but only with a "
     "purchase order; short when an order is not covered, with the orders it holds up and the earliest supply after the "
     "start of the first of them, or none on order; cannot tell when the ERP holds no stock record for the component."),
    ("KS-5", "The proposal",
     "Any component short: shortages to act on. Otherwise any component that cannot be told: records missing. Otherwise no "
     "shortage in the ten working days. The production planner decides; the outlook reschedules no order and expedites "
     "no purchase."),
]

GROUPS = [
    # id, name, plant, planner, items
    ("PLG-6101", "Bearing brackets, Ostler Lane", "PLT-1", "EMP-401", ["ITM-2401"]),
    ("PLG-6102", "Coupling guards, Ostler Lane", "PLT-1", "EMP-401", ["ITM-2402"]),
    ("PLG-6103", "Valve bonnets, Fenmarch", "PLT-2", "EMP-402", ["ITM-2403"]),
    ("PLG-6104", "Stuffing boxes, Fenmarch", "PLT-2", "EMP-402", ["ITM-2404"]),
    ("PLG-6105", "Base plates, Ostler Lane", "PLT-1", "EMP-401", ["ITM-2405"]),
]

ITEMS = [
    # id, name, kind, unit
    ("ITM-2401", "Bearing bracket, CP-40", "made", "each"),
    ("ITM-2402", "Coupling guard, CP-65", "made", "each"),
    ("ITM-2403", "Bonnet, GV-50", "made", "each"),
    ("ITM-2404", "Stuffing box, GV-50", "made", "each"),
    ("ITM-2405", "Base plate, CP-40", "made", "each"),
    ("ITM-2451", "Bracket casting, grey iron", "bought", "each"),
    ("ITM-2452", "Grease nipple, M8", "bought", "each"),
    ("ITM-2453", "Guard mesh panel", "bought", "each"),
    ("ITM-2454", "Guard fixing kit", "bought", "set"),
    ("ITM-2455", "Bonnet forging, carbon steel", "bought", "each"),
    ("ITM-2456", "Bonnet stud set, M16", "bought", "set"),
    ("ITM-2457", "Gland packing, braided, 12 mm", "bought", "m"),
    ("ITM-2458", "Gland follower, GV-50", "bought", "each"),
    ("ITM-2459", "Base plate blank, steel, 10 mm", "bought", "each"),
    ("ITM-2460", "Anchor bolt set, M20", "bought", "set"),
]

BOMS = {
    # (parent item, revision): (status, [(component, quantity per)])
    ("ITM-2401", "A"): ("released", [("ITM-2451", 1), ("ITM-2452", 2)]),
    ("ITM-2402", "A"): ("released", [("ITM-2453", 1), ("ITM-2454", 1)]),
    ("ITM-2403", "A"): ("released", [("ITM-2455", 1), ("ITM-2456", 1)]),
    ("ITM-2404", "A"): ("released", [("ITM-2457", 1.5), ("ITM-2458", 1)]),
    ("ITM-2405", "A"): ("released", [("ITM-2459", 1), ("ITM-2460", 1)]),
}

ROUTINGS = {
    # (item, revision): (status, [(operation, name, work centre, skill, tools, set-up hours, run hours per unit)])
    ("ITM-2401", "A"): ("released", [("OP-10", "machine the bearing bores", "WC-112", "milling", [], 1.0, 0.25),
                                     ("OP-20", "fit the grease nipples", "WC-121", "pump assembly", [], 0.0, 0.05)]),
    ("ITM-2402", "A"): ("released", [("OP-10", "assemble the guard", "WC-121", "pump assembly", [], 0.5, 0.2)]),
    ("ITM-2403", "A"): ("released", [("OP-10", "machine the bonnet", "WC-221", "valve assembly", [], 1.5, 0.4),
                                     ("OP-20", "fit the studs", "WC-221", "valve assembly", [], 0.0, 0.1)]),
    ("ITM-2404", "A"): ("released", [("OP-10", "pack the stuffing box", "WC-221", "valve assembly", [], 0.5, 0.15)]),
    ("ITM-2405", "A"): ("released", [("OP-10", "cut and drill the base plate", "WC-112", "milling", [], 2.0, 0.75)]),
}

STOCK = [
    # item, on hand, allocated, location
    ("ITM-2451", 60, 10, "PLT-1"), ("ITM-2452", 100, 20, "PLT-1"),
    ("ITM-2453", 22, 4, "PLT-1"), ("ITM-2454", 40, 0, "PLT-1"),
    ("ITM-2455", 8, 3, "PLT-2"), ("ITM-2456", 30, 0, "PLT-2"),
    ("ITM-2457", 70, 10, "PLT-2"), ("ITM-2458", 80, 0, "PLT-2"),
    ("ITM-2459", 12, 0, "PLT-1"),
]


def purchase_orders(today: date) -> list[dict]:
    def p(pid, item, supplier, qty, due_in, status="open"):
        return {"id": pid, "item_id": item, "supplier_id": supplier, "quantity": qty, "due": d_ahead(today, due_in),
                "status": status}
    return [
        p("POR-6301", "ITM-2453", "SUP-3101", 30, 4),
        p("POR-6302", "ITM-2455", "SUP-3101", 20, 8),
        p("POR-6303", "ITM-2458", "SUP-3103", 40, 3),
        p("POR-6304", "ITM-2451", "SUP-3101", 40, 21),
    ]


def _order(oid, item, qty, plant, start_in, today, status="planned", planner="EMP-401", customer_order=None):
    return {"id": oid, "item_id": item, "quantity": qty, "bom_revision": "A", "routing_revision": "A",
            "plant_id": plant, "start_day": d_ahead(today, start_in), "shift": "day", "status": status,
            "planner_id": planner, "customer_id": None, "customer_order_id": customer_order,
            "created_on": d_ahead(today, -8)}


def production_orders(today: date) -> list[dict]:
    return [
        _order("PRO-7201", "ITM-2401", 20, "PLT-1", 3, today),
        _order("PRO-7202", "ITM-2402", 15, "PLT-1", 2, today),
        _order("PRO-7203", "ITM-2402", 10, "PLT-1", 7, today),
        _order("PRO-7204", "ITM-2403", 12, "PLT-2", 3, today, planner="EMP-402"),
        _order("PRO-7205", "ITM-2404", 30, "PLT-2", 4, today, planner="EMP-402"),
        _order("PRO-7206", "ITM-2404", 20, "PLT-2", 9, today, planner="EMP-402"),
        _order("PRO-7207", "ITM-2405", 6, "PLT-1", 4, today),
        _order("PRO-7208", "ITM-2401", 25, "PLT-1", 16, today),
    ]


def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def build_planning(today: date) -> dict:
    return {
        "erp_ks_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in KS_RULES},
        "erp_planning_groups": {g: {"id": g, "name": n, "plant_id": p, "planner_id": who, "item_ids": list(items)}
                                for g, n, p, who, items in GROUPS},
        "erp_items": {i: {"id": i, "name": n, "kind": k, "unit": u} for i, n, k, u in ITEMS},
        "erp_boms": {f"{p}/{rev}": {"item_id": p, "revision": rev, "status": st, "lines": [
            {"component_id": c, "quantity_per": q} for c, q in lines]} for (p, rev), (st, lines) in BOMS.items()},
        "erp_routings": {f"{p}/{rev}": {"item_id": p, "revision": rev, "status": st, "operations": [
            {"operation": op, "name": n, "work_centre_id": wc, "skill": sk, "tools": tl, "setup_hours": su,
             "run_hours_per_unit": rh} for op, n, wc, sk, tl, su, rh in ops]} for (p, rev), (st, ops) in ROUTINGS.items()},
        "erp_stock": {f"STK-{i[4:]}": {"id": f"STK-{i[4:]}", "item_id": i, "on_hand": oh, "allocated": al, "location": loc}
                      for i, oh, al, loc in STOCK},
        "erp_purchase_orders": _keyed(purchase_orders(today)),
        "erp_production_orders": _keyed(production_orders(today)),
    }
