"""Seed of the ERP for Bill of Materials Change Review: the engineering changes ECN-6101 to ECN-6105 (ECN-6199 is not
held), the open purchase orders, and two production orders beside those of the readiness check (PRO-7110 in progress
and PRO-7111 planned) that a change reaches.

The change rules BC-1 to BC-6 are kept here as text; the ERP works them out in systems/erp_bom.py.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead, first_free
from .seed_erp_readiness import _order

BC_RULES = [
    ("BC-1", "The change lines",
     "Each line of the change is given as the change records it: a component replaced, added or removed, or a quantity "
     "per changed."),
    ("BC-2", "Open production orders",
     "Each production order of the parent item that is planned, released or in progress is read against the effectivity "
     "date. An order not started whose start day is on or after the effectivity date is affected: it would build to the "
     "new revision. An order that starts before it is not affected. An order in progress is in progress: what it builds to "
     "is for the change board. With no open order, one row says so."),
    ("BC-3", "Stock of what goes out",
     "For each component the change replaces or removes, the quantity on hand: stock left when above nought, no stock "
     "otherwise."),
    ("BC-4", "Open purchase orders",
     "Each open purchase order for a component the change replaces or removes is affected."),
    ("BC-5", "No effectivity date",
     "A change with no effectivity date recorded cannot be read against the orders: each order row cannot be told."),
    ("BC-6", "The proposal",
     "Any row that cannot be told: effectivity missing. Otherwise any order or purchase order affected, an order in "
     "progress or stock left: orders and stock affected, to decide. Otherwise no open order or stock affected. The change "
     "board decides; the review approves no change."),
]


def _line(action, component, new=None, q_from=None, q_to=None) -> dict:
    return {"action": action, "component_id": component, "new_component_id": new, "quantity_from": q_from, "quantity_to": q_to}


def change_records(today: date) -> list[dict]:
    def e(eid, parent, rev_from, rev_to, eff_in, lines, reason, raised_ago=4, by="EMP-406"):
        return {"id": eid, "parent_item_id": parent, "from_revision": rev_from, "to_revision": rev_to,
                "effective_from": d_ahead(today, eff_in) if eff_in is not None else None, "lines": lines, "reason": reason,
                "raised_by": by, "raised_on": d_ago(today, raised_ago), "status": "awaiting the change board"}
    return [
        e("ECN-6101", "ITM-1001", "C", "D", 5, [_line("replace", "ITM-2207", "ITM-2208", 1, 1)],
          "A graphite casing gasket for pumps sold for hot water service."),
        e("ECN-6102", "ITM-2203", "B", "C", 7, [_line("quantity", "ITM-2311", None, 0.5, 0.52)],
          "A longer bar cut to leave a clean-up allowance at both ends."),
        e("ECN-6103", "ITM-1003", "A", "C", 2, [_line("quantity", "ITM-2223", None, 2, 3)],
          "A third stem seal ring for valves sold for higher pressures."),
        e("ECN-6104", "ITM-1002", "B", "C", 20, [_line("replace", "ITM-2214", "ITM-2215", 1, 1)],
          "A silicon carbide seal face in place of carbon on the CP-65."),
        e("ECN-6105", "ITM-1001", "C", "E", None, [_line("add", "ITM-2209", None, None, 1)],
          "A shaft sleeve on the CP-40.", raised_ago=1),
    ]


def purchase_records(today: date) -> list[dict]:
    return [
        {"id": "POR-6201", "item_id": "ITM-2207", "supplier_id": "SUP-3103", "quantity": 100, "due": d_ahead(today, 7),
         "status": "open"},
        {"id": "POR-6202", "item_id": "ITM-2205", "supplier_id": "SUP-3102", "quantity": 200, "due": d_ahead(today, 10),
         "status": "open"},
    ]


def extra_orders(today: date) -> list[dict]:
    started = _order("PRO-7110", "ITM-1001", 15, "C", "C", "PLT-1", -1, "day", today, status="in progress")
    return [started, _order("PRO-7111", "ITM-1003", 10, "A", "A", "PLT-2", 12, "day", today, planner="EMP-402")]


def build_bom(today: date) -> dict:
    return {
        "erp_bc_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in BC_RULES},
        "erp_changes": {r["id"]: r for r in change_records(today)},
        "erp_purchase_orders": {r["id"]: r for r in purchase_records(today)},
    }


CHANGE_TEMPLATES = [
    # parent, from, to, days to effectivity, line, reason
    ("ITM-1002", "B", "C", 15, ("replace", "ITM-2214", "ITM-2215", 1, 1), "A silicon carbide seal face on the CP-65."),
    ("ITM-2203", "B", "C", 10, ("quantity", "ITM-2311", None, 0.5, 0.52), "A longer bar cut on the CP-40 shaft."),
]


def engineering_change_raised(store, n: int):
    """An engineering change is raised: ECN-6170 onward, from the two templates in turn."""
    today = store.settings.plant_today
    parent, rev_from, rev_to, eff, line, reason = CHANGE_TEMPLATES[n % len(CHANGE_TEMPLATES)]
    eid = f"ECN-{first_free(store.data['erp_changes'], 'ECN-', 6170, passed_over=(6199,))}"
    store.data["erp_changes"][eid] = {
        "id": eid, "parent_item_id": parent, "from_revision": rev_from, "to_revision": rev_to,
        "effective_from": d_ahead(today, eff), "lines": [_line(*line)], "reason": reason, "raised_by": "EMP-406",
        "raised_on": d_ago(today, 0), "status": "awaiting the change board"}
    return eid, f"Engineering change {eid} is raised on {parent}: {reason}"
