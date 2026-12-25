"""Seed of the ERP's alternate component proposals (Alternate Component Substitution Check): the proposals ALT-8101 to
ALT-8106 (ALT-8199 is not held), the alternate items ITM-2471 to ITM-2473 added to the item master, and the engineering
and part approval standing of each alternate. Where each original is used, its open orders and its stock are the ERP's
own bills of materials, production orders, purchase orders and stock. The arrival alternate-component-proposed adds a
proposal from ALT-8170.

The substitution rules AS-1 to AS-5 are kept here as text; the ERP works them out in systems/erp_alternates.py. Every date
is built from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, first_free, long_date

AS_RULES = [
    ("AS-1", "The alternate's approvals",
     "The alternate is approved for use only when engineering has approved it and its part approval is approved. Pending, "
     "submitted or no part approval is not approved. Where the alternate is not in the item master, its approvals cannot be "
     "told."),
    ("AS-2", "Where the original is used",
     "Every released bill of materials that uses the original is an assembly the substitution touches, with the quantity "
     "per assembly."),
    ("AS-3", "Open orders",
     "Every production order not completed whose bill of materials uses the original, and every open purchase order for "
     "the original, is an order the substitution touches."),
    ("AS-4", "Stock",
     "The quantities on hand and allocated of the original and of the alternate are recorded; an item with no stock record "
     "is recorded as none held."),
    ("AS-5", "The proposal",
     "Any approval not given: approvals missing before substitution. Otherwise anything that cannot be told: records "
     "missing. Otherwise ready to decide, with what the substitution touches. The engineering change board decides; the "
     "check changes no bill of materials and no order."),
]

NEW_ITEMS = [
    ("ITM-2471", "Deep groove bearing, 6206, sealed", "bought", "each"),
    ("ITM-2472", "Housing bolt set, M12, stainless", "bought", "set"),
    ("ITM-2473", "Handwheel, 200 mm, composite", "bought", "each"),
]

# alternate, engineering, part approval, approved on (days ago, or None)
APPROVALS = [
    ("ITM-2208", "approved", "approved", 40),
    ("ITM-2215", "approved", "submitted", 12),
    ("ITM-2471", "pending", "none", None),
    ("ITM-2472", "approved", "approved", 25),
    ("ITM-2473", "approved", "approved", 18),
]

# id, original, alternate, proposed by, days ago, reason
PROPOSALS = [
    ("ALT-8101", "ITM-2207", "ITM-2208", "EMP-401", 3, "The fibre gasket is on allocation from its supplier."),
    ("ALT-8102", "ITM-2214", "ITM-2215", "EMP-402", 4, "The carbon seal face wears early in abrasive service."),
    ("ALT-8103", "ITM-2205", "ITM-2471", "EMP-401", 5, "A sealed bearing removes the grease point."),
    ("ALT-8104", "ITM-2206", "ITM-2472", "EMP-408", 6, "Stainless bolts for pumps sold to coastal sites."),
    ("ALT-8105", "ITM-2224", "ITM-2473", "EMP-402", 7, "A lighter handwheel for the GV-50."),
    ("ALT-8106", "ITM-2222", "ITM-2499", "EMP-402", 0, "A second source for the gate and stem."),
]


def _proposal(aid, orig, alt, by, ago, why, today):
    return {"id": aid, "original_id": orig, "alternate_id": alt, "proposed_by": by, "proposed_on": d_ago(today, ago),
            "reason": why, "status": "proposed"}


def build_alternates(today: date) -> dict:
    return {
        "erp_as_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in AS_RULES},
        "erp_items": {i: {"id": i, "name": n, "kind": k, "unit": u} for i, n, k, u in NEW_ITEMS},
        "erp_item_approvals": {f"IAP-{i[4:]}": {"id": f"IAP-{i[4:]}", "item_id": i, "engineering": e, "part_approval": p,
                                   "approved_on": d_ago(today, ago) if ago is not None else None}
                               for i, e, p, ago in APPROVALS},
        "erp_alternate_proposals": {p[0]: _proposal(*p, today) for p in PROPOSALS},
    }


ALTERNATE_TEMPLATES = [
    ("ITM-2207", "ITM-2208", "The fibre gasket is late from its supplier."),
    ("ITM-2224", "ITM-2473", "A lighter handwheel for the GV-50."),
]


def alternate_proposed(store, n: int):
    """An alternate component is proposed: ALT-8170 onward, from the two templates in turn, each alternate approved."""
    today = store.settings.plant_today
    orig, alt, why = ALTERNATE_TEMPLATES[n % len(ALTERNATE_TEMPLATES)]
    aid = f"ALT-{first_free(store.data['erp_alternate_proposals'], 'ALT-', 8170, passed_over=(8199,))}"
    store.data["erp_alternate_proposals"][aid] = _proposal(aid, orig, alt, "EMP-401", 0, why, today)
    return aid, f"Alternate {alt} for {orig} is proposed as {aid} on {long_date(d_ago(today, 0))}."
