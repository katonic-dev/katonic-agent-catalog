"""Seed of the ERP's late order list (Late Production Order List): released production orders PRO-7211 to PRO-7217 of
the planning groups PLG-6101 to PLG-6105 that have started, with their due days, the customer orders CSO-6201 to
CSO-6204 they serve and the operations confirmed on them.

The late order rules PJ-1 to PJ-5 are kept here as text; the ERP works them out in systems/erp_late.py. Every date is built
from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import add_working_days, d_ago, d_ahead, days_between, is_working_day

PJ_RULES = [
    ("PJ-1", "The orders in the list",
     "The list of a planning group holds its released production orders of the items it plans, at its plant, that started "
     "on or before the company date and are not complete. An order is complete when every operation of its routing is "
     "confirmed for the whole order quantity."),
    ("PJ-2", "The operation behind",
     "The operation behind is the first operation of the routing confirmed for less than the order quantity."),
    ("PJ-3", "The work left",
     "The hours left are, for each operation not complete, its setup hours where nothing is confirmed on it yet, and its run "
     "hours per unit times the quantity not yet confirmed. One shift of 8 hours a working day: the working days needed are "
     "the hours left divided by 8, rounded up."),
    ("PJ-4", "The standing of an order",
     "Late when its due day is before the company date. Likely late when the working days from the company date to the due "
     "day, both counted, are fewer than the working days needed; exactly enough is on time. On time otherwise. Cannot tell "
     "when the order has no due day or its routing is not held."),
    ("PJ-5", "The proposal",
     "Any order late or likely late: late orders to act on. Otherwise any order that cannot be told: records missing. "
     "Otherwise no order late or likely late. The production planner decides; the list changes no date and no priority."),
]

CUSTOMER_ORDERS = [
    # id, customer, item, quantity, promised days ahead
    ("CSO-6201", "CUS-5101", "ITM-2401", 40, 4),
    ("CSO-6202", "CUS-5104", "ITM-2402", 60, 3),
    ("CSO-6203", "CUS-5102", "ITM-2403", 30, 9),
    ("CSO-6204", "CUS-5103", "ITM-2404", 24, 7),
]


def _order(oid, item, qty, plant, started_ago, due_in, today, planner="EMP-401", customer_order=None, customer=None):
    return {"id": oid, "item_id": item, "quantity": qty, "bom_revision": "A", "routing_revision": "A", "plant_id": plant,
            "start_day": d_ago(today, started_ago), "shift": "day", "status": "released", "planner_id": planner,
            "customer_id": customer, "customer_order_id": customer_order,
            "due_day": d_ahead(today, due_in) if due_in is not None else None, "created_on": d_ago(today, started_ago + 7)}


def late_orders(today: date) -> list[dict]:
    # PRO-7216 needs three working days: its due day is the third, the company date counted when it is a working day
    third = add_working_days(today.isoformat(), 2 if is_working_day(today) else 3)
    exact = days_between(today.isoformat(), third)
    return [
        _order("PRO-7211", "ITM-2401", 40, "PLT-1", 10, -3, today, customer_order="CSO-6201", customer="CUS-5101"),
        _order("PRO-7212", "ITM-2401", 20, "PLT-1", 3, 7, today),
        _order("PRO-7213", "ITM-2402", 60, "PLT-1", 3, 0, today, customer_order="CSO-6202", customer="CUS-5104"),
        _order("PRO-7214", "ITM-2403", 12, "PLT-2", 4, 4, today, planner="EMP-402"),
        _order("PRO-7215", "ITM-2403", 10, "PLT-2", 14, 1, today, planner="EMP-402"),
        _order("PRO-7216", "ITM-2403", 30, "PLT-2", 3, exact, today, planner="EMP-402", customer_order="CSO-6203",
               customer="CUS-5102"),
        _order("PRO-7217", "ITM-2404", 24, "PLT-2", 4, None, today, planner="EMP-402", customer_order="CSO-6204",
               customer="CUS-5103"),
    ]


# id, order, operation, quantity confirmed, days ago
CONFIRMATIONS = [
    ("OPC-7211", "PRO-7211", "OP-10", 40, 6), ("OPC-7212", "PRO-7211", "OP-20", 25, 4),
    ("OPC-7221", "PRO-7212", "OP-10", 10, 0),
    ("OPC-7231", "PRO-7213", "OP-10", 10, 0),
    ("OPC-7241", "PRO-7214", "OP-10", 12, 3),
    ("OPC-7251", "PRO-7215", "OP-10", 10, 13), ("OPC-7252", "PRO-7215", "OP-20", 10, 11),
    ("OPC-7271", "PRO-7217", "OP-10", 6, 3),
]


def build_late(today: date) -> dict:
    return {
        "erp_pj_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in PJ_RULES},
        "erp_customer_orders": {c: {"id": c, "customer_id": cu, "item_id": item, "quantity": q,
                                    "promised_on": d_ahead(today, due)} for c, cu, item, q, due in CUSTOMER_ORDERS},
        "erp_production_orders": {o["id"]: o for o in late_orders(today)},
        "erp_confirmations": {c: {"id": c, "order_id": o, "operation": op, "quantity": q, "confirmed_on": d_ago(today, ago)}
                              for c, o, op, q, ago in CONFIRMATIONS},
    }
