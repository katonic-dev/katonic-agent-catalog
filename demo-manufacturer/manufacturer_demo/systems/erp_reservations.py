"""ERP, the reservations: the components a released production order holds until it uses them (DR-12), one record for each
component, kept in a table of their own. The allocated quantity of a stock record is left as it is. The checks that read
the stock count the reservations of every order but their own through reserved_for.
"""

from __future__ import annotations

from fastapi import Query

from ..common import Ctx, listing, reg
from .checks import figure, join, plural


def reserved_for(d: dict, item_id: str, but_not=()) -> tuple:
    """How much of an item is reserved for released orders, and the words that say so after the quantity allocated, with
    the rule. An order named in but_not is left out: its own reservation is not counted against it. Nothing reserved: 0
    and no words."""
    held = sorted((r for r in d.get("erp_reservations", {}).values()
                   if r["item_id"] == item_id and r["order_id"] not in but_not), key=lambda r: r["id"])
    if not held:
        return 0, ""
    quantity = sum(r["quantity"] for r in held)
    return quantity, f", {figure(quantity)} reserved for {join(dict.fromkeys(r['order_id'] for r in held))} (DR-12)"


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/reservations", "list_reservations", "List the components reserved for released orders",
         "List the reservations as held, one for each component of a production order released through "
         "release_production_order: id, order_id, item_id, quantity, by (who released the order) and on (the day). Filters, "
         "both optional: an order and an item. The checks count a reservation beside the quantity allocated in the stock "
         "record, for every order but the one it is held for. A list that finds nothing answers 200 with an empty list and a "
         "sentence. It reads only.")
    def list_reservations(order_id: str | None = Query(None, description="Only this order, for example PRO-7101."),
                          item_id: str | None = Query(None, description="Only this item, for example ITM-2207.")):
        oid, iid = (order_id or "").strip().upper(), (item_id or "").strip().upper()
        items = [r for r in st.data.get("erp_reservations", {}).values()
                 if (not oid or r["order_id"] == oid) and (not iid or r["item_id"] == iid)]
        what = (f" for {oid}" if oid else "") + (f" of {iid}" if iid else "")
        return listing(items, sentence=f"{plural(len(items), 'reservation')}{what}." if items
                       else f"No component is reserved{what}.")
