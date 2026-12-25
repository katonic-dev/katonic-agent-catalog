"""Seed of the MES lot genealogy (Lot Trace and Recall Scope): the suspect component and material lots LOT-7501 to
LOT-7506 (LOT-7599 is not held), the lots made from them, the stock of each lot by location, what each lot was used in,
and the pump serial numbers built from them with the customer each was shipped to. The arrival lot-held-as-suspect
holds a lot as suspect from LOT-7570.

The trace rules RY-1 to RY-5 are kept here as text; the MES works them out in systems/mes_trace.py.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, first_free, long_date

RY_RULES = [
    ("RY-1", "The suspect lot",
     "The lot held as suspect, with its item, supplier, quantity received and the reason it is held."),
    ("RY-2", "Stock",
     "Each location still holding the suspect lot, or a lot made from it, with the quantity left there."),
    ("RY-3", "Lots made from it",
     "Each lot made with the suspect lot is traced in turn, to the end of the genealogy."),
    ("RY-4", "Units built and where they are",
     "The serial numbers built with the suspect lot, or with a lot made from it, are counted in the plant where not yet "
     "shipped, and by customer where shipped, with the day each was shipped. A use that names a serial number the MES "
     "does not hold cannot be told."),
    ("RY-5", "The proposal",
     "Any unit shipped: containment and recall scope, units with customers. Otherwise anything that cannot be told: cannot "
     "tell, records missing. Otherwise anything in stock or in the plant: containment scope inside the plants. Otherwise "
     "nothing to contain. The quality manager decides on containment and any recall; the trace contacts no customer."),
]

# id, item, supplier (None for a lot made in the plant), quantity, days ago received or made, reason held
LOTS = [
    ("LOT-7501", "ITM-2204", "SUP-3103", 12, 66, "Supplier notice: seal faces lapped out of flatness on one shift."),
    ("LOT-7502", "ITM-2311", "SUP-3106", 24, 52, "Mill certificate gives a chromium content below the grade."),
    ("LOT-7512", "ITM-2203", None, 20, 45, None),
    ("LOT-7503", "ITM-2205", "SUP-3102", 40, 17, "Bearings found with corrosion on the outer race at goods in."),
    ("LOT-7504", "ITM-2207", "SUP-3104", 50, 38, "Gasket thickness out of tolerance on a sample."),
    ("LOT-7505", "ITM-2212", "SUP-3105", 3, 94, "Impeller vane cracking reported from the field."),
    ("LOT-7506", "ITM-2209", "SUP-3104", 25, 24, "Sleeve bore found undersize at goods in."),
]
SUSPECT = ["LOT-7501", "LOT-7502", "LOT-7503", "LOT-7504", "LOT-7505", "LOT-7506"]

# lot, location, quantity left
STOCK = [
    ("LOT-7501", "PLT-1", 6),
    ("LOT-7502", "PLT-1", 4),
    ("LOT-7512", "PLT-1", 16),
    ("LOT-7503", "PLT-1", 32),
    ("LOT-7503", "LN-12", 8),
    ("LOT-7504", "PLT-1", 46),
]

# id, lot used, used in (a lot or a serial number), quantity, days ago
USES = [
    ("USE-7501", "LOT-7501", "SN-40-26101", 1, 60), ("USE-7502", "LOT-7501", "SN-40-26102", 1, 60),
    ("USE-7503", "LOT-7501", "SN-40-26103", 1, 59), ("USE-7504", "LOT-7501", "SN-40-26104", 1, 59),
    ("USE-7505", "LOT-7501", "SN-40-26105", 1, 46), ("USE-7506", "LOT-7501", "SN-40-26106", 1, 46),
    ("USE-7511", "LOT-7502", "LOT-7512", 20, 45),
    ("USE-7512", "LOT-7512", "SN-40-26111", 1, 25), ("USE-7513", "LOT-7512", "SN-40-26112", 1, 25),
    ("USE-7514", "LOT-7512", "SN-40-26113", 1, 24), ("USE-7515", "LOT-7512", "SN-40-26114", 1, 24),
    ("USE-7521", "LOT-7504", "SN-40-26121", 2, 31), ("USE-7522", "LOT-7504", "SN-40-26129", 2, 31),
    ("USE-7531", "LOT-7505", "SN-65-26131", 1, 88), ("USE-7532", "LOT-7505", "SN-65-26132", 1, 88),
    ("USE-7533", "LOT-7505", "SN-65-26133", 1, 87),
]

# serial, item, days ago built, customer shipped to (None in the plant), days ago shipped, plant
SERIALS = [
    ("SN-40-26101", "ITM-1001", 59, "CUS-5101", 52, "PLT-1"),
    ("SN-40-26102", "ITM-1001", 59, "CUS-5101", 52, "PLT-1"),
    ("SN-40-26103", "ITM-1001", 56, "CUS-5102", 45, "PLT-1"),
    ("SN-40-26104", "ITM-1001", 56, "CUS-5102", 45, "PLT-1"),
    ("SN-40-26105", "ITM-1001", 45, None, None, "PLT-1"),
    ("SN-40-26106", "ITM-1001", 45, None, None, "PLT-1"),
    ("SN-40-26111", "ITM-1001", 24, None, None, "PLT-1"),
    ("SN-40-26112", "ITM-1001", 24, None, None, "PLT-1"),
    ("SN-40-26113", "ITM-1001", 21, None, None, "PLT-1"),
    ("SN-40-26114", "ITM-1001", 21, None, None, "PLT-1"),
    ("SN-40-26121", "ITM-1001", 28, None, None, "PLT-1"),
    ("SN-65-26131", "ITM-1002", 87, "CUS-5103", 80, "PLT-1"),
    ("SN-65-26132", "ITM-1002", 87, "CUS-5103", 80, "PLT-1"),
    ("SN-65-26133", "ITM-1002", 84, "CUS-5103", 73, "PLT-1"),
]


def build_trace(today: date) -> dict:
    return {
        "mes_ry_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in RY_RULES},
        "mes_trace_lots": {lot: {"id": lot, "item_id": item, "supplier_id": sup, "quantity": q,
                                 "received_on": d_ago(today, ago), "status": "suspect" if lot in SUSPECT else "released",
                                 "reason_held": reason,
                                 "stock": [{"location_id": loc, "quantity": n} for x, loc, n in STOCK if x == lot]}
                           for lot, item, sup, q, ago, reason in LOTS},
        "mes_lot_uses": {u: {"id": u, "lot_id": lot, "used_in": into, "quantity": q, "used_on": d_ago(today, ago)}
                         for u, lot, into, q, ago in USES},
        "mes_serials": {s: {"id": s, "item_id": item, "built_on": d_ago(today, built), "plant_id": plant,
                            "customer_id": cus, "shipped_on": d_ago(today, shipped) if shipped is not None else None}
                        for s, item, built, cus, shipped, plant in SERIALS},
    }


HOLD_TEMPLATES = [
    ("ITM-2204", "SUP-3103", 20, "Seal spring rate below the drawing on a sample."),
    ("ITM-2205", "SUP-3102", 30, "Bearing cage marks found at goods in."),
]


def lot_held(store, n: int):
    """A lot is held as suspect: LOT-7570 onward, received the same day, from the two templates in turn."""
    today = store.settings.plant_today
    item, sup, q, reason = HOLD_TEMPLATES[n % len(HOLD_TEMPLATES)]
    lot = f"LOT-{first_free(store.data['mes_trace_lots'], 'LOT-', 7570, passed_over=(7599,))}"
    store.data["mes_trace_lots"][lot] = {"id": lot, "item_id": item, "supplier_id": sup, "quantity": q,
                                         "received_on": d_ago(today, 0), "status": "suspect", "reason_held": reason,
                                         "stock": [{"location_id": "PLT-1", "quantity": q}]}
    return lot, f"Lot {lot} is held as suspect on {long_date(d_ago(today, 0))}: {reason}"
