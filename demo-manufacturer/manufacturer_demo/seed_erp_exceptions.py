"""Seed of the ERP's planning run exceptions (Material Planning Exception Review): the planning runs MPR-7701 to MPR-7706
(MPR-7799 is not held), each one planner's exception messages PEX-7711 onward from the night's planning run, with the
bought items ITM-2461 to ITM-2466, their stock and the purchase orders POR-6311 to POR-6319 the messages name.

The exception rules SY-1 to SY-5 are kept here as text; the ERP works them out in systems/erp_exceptions.py. Every date
is built from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ahead

SY_RULES = [
    ("SY-1", "The messages of a run",
     "A planning run holds one planner's exception messages from the night's run: reschedule in, reschedule out, cancel and "
     "past due, each naming an order. They are grouped by item, and within an item in the order of their ids."),
    ("SY-2", "Still standing",
     "A message still stands when the order it names is open and, for a reschedule, still due on the day the message moves "
     "it from. An order since closed or cancelled, or already moved, leaves the message settled. An order the ERP does not "
     "hold, or an item with no stock record, cannot be told."),
    ("SY-3", "Past due",
     "A past due message stands when the order's due day is before the company date. An order due on the company date is "
     "not past due."),
    ("SY-4", "The figures behind it",
     "Each standing message is given with the item's quantity on hand, the quantity allocated and the other open orders of "
     "the item, so the planner sees why the run asks."),
    ("SY-5", "The proposal",
     "Any message standing: actions to confirm. Otherwise any message that cannot be told: records missing. Otherwise "
     "nothing left to act on. The production planner firms, moves or cancels orders; the review does none of these."),
]

ITEMS = [
    ("ITM-2461", "Motor coupling, CP-40", "bought", "each"),
    ("ITM-2462", "Terminal box gasket", "bought", "each"),
    ("ITM-2463", "Impeller nut, M16", "bought", "each"),
    ("ITM-2464", "Drain plug, half inch", "bought", "each"),
    ("ITM-2465", "Name plate, CP-65", "bought", "each"),
    ("ITM-2466", "Lifting eye bolt, M12", "bought", "each"),
]

STOCK = [("ITM-2461", 6, 2, "PLT-1"), ("ITM-2462", 140, 20, "PLT-1"), ("ITM-2463", 90, 10, "PLT-2"),
         ("ITM-2464", 4, 4, "PLT-2"), ("ITM-2465", 12, 8, "PLT-1")]

# id, item, supplier, quantity, due in days, status
ORDERS = [
    ("POR-6311", "ITM-2461", "SUP-3101", 30, 10, "open"),
    ("POR-6312", "ITM-2462", "SUP-3104", 100, 3, "open"),
    ("POR-6313", "ITM-2463", "SUP-3104", 50, 9, "open"),
    ("POR-6314", "ITM-2464", "SUP-3104", 40, -4, "open"),
    ("POR-6315", "ITM-2461", "SUP-3101", 20, 7, "open"),
    ("POR-6316", "ITM-2463", "SUP-3104", 30, 16, "cancelled"),
    ("POR-6317", "ITM-2466", "SUP-3104", 25, 8, "open"),
    ("POR-6318", "ITM-2465", "SUP-3101", 15, 0, "open"),
    ("POR-6319", "ITM-2465", "SUP-3101", 20, 8, "open"),
]

# run, planner, plant
RUNS = [
    ("MPR-7701", "EMP-401", "PLT-1"), ("MPR-7702", "EMP-402", "PLT-2"), ("MPR-7703", "EMP-401", "PLT-1"),
    ("MPR-7704", "EMP-402", "PLT-2"), ("MPR-7705", "EMP-401", "PLT-1"), ("MPR-7706", "EMP-402", "PLT-2"),
]

# id, run, item, order, kind, from (days ahead), to (days ahead), quantity
MESSAGES = [
    ("PEX-7711", "MPR-7701", "ITM-2461", "POR-6311", "reschedule in", 10, 4, 30),
    ("PEX-7712", "MPR-7701", "ITM-2462", "POR-6312", "reschedule out", 3, 15, 100),
    ("PEX-7721", "MPR-7702", "ITM-2463", "POR-6313", "cancel", None, None, 50),
    ("PEX-7722", "MPR-7702", "ITM-2464", "POR-6314", "past due", None, None, 40),
    ("PEX-7731", "MPR-7703", "ITM-2461", "POR-6315", "reschedule in", 11, 7, 20),
    ("PEX-7732", "MPR-7703", "ITM-2463", "POR-6316", "cancel", None, None, 30),
    ("PEX-7741", "MPR-7704", "ITM-2463", "POR-6399", "reschedule out", 4, 11, 40),
    ("PEX-7742", "MPR-7704", "ITM-2466", "POR-6317", "reschedule in", 8, 3, 25),
    ("PEX-7751", "MPR-7705", "ITM-2465", "POR-6318", "past due", None, None, 15),
    ("PEX-7752", "MPR-7705", "ITM-2465", "POR-6319", "reschedule in", 8, 2, 20),
]


def build_exceptions(today: date) -> dict:
    return {
        "erp_sy_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in SY_RULES},
        "erp_items": {i: {"id": i, "name": n, "kind": k, "unit": u} for i, n, k, u in ITEMS},
        "erp_stock": {f"STK-{i[4:]}": {"id": f"STK-{i[4:]}", "item_id": i, "on_hand": oh, "allocated": al, "location": loc}
                      for i, oh, al, loc in STOCK},
        "erp_purchase_orders": {p: {"id": p, "item_id": i, "supplier_id": s, "quantity": q, "due": d_ahead(today, due),
                                    "status": st} for p, i, s, q, due, st in ORDERS},
        "erp_planning_runs": {r: {"id": r, "run_on": d_ahead(today, 0), "planner_id": who, "plant_id": plant,
                                  "message_ids": [m[0] for m in MESSAGES if m[1] == r]} for r, who, plant in RUNS},
        "erp_exception_messages": {m: {"id": m, "run_id": r, "item_id": i, "order_id": o, "kind": k,
                                       "from_day": d_ahead(today, f) if f is not None else None,
                                       "to_day": d_ahead(today, t) if t is not None else None, "quantity": q}
                                   for m, r, i, o, k, f, t, q in MESSAGES},
    }
