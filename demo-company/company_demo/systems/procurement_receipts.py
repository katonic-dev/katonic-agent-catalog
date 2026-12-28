"""Procurement, part 4: Goods Receipt Discrepancy Review (GD-1 to GD-6).

A goods receipt note (GRN-) read against the purchase order it names, line by line, with every receiving rule worked out,
and the review saved as a draft for the buyer. Nothing here returns goods, changes an order or writes to a supplier.

register(app, ctx) adds the operations to the procurement app.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_procurement_receipts import OVER_LIMIT
from ..seed_registry import cost_centre_of, named, vendor_of
from .procurement_checks_shared import (AUTHOR, NOTE, SUMMARY, cents, helpers, mark_validator, proposal_validator, qty,
                                        result, sentences_of, vendor_name)
from .procurement_contracts import read_review_month, review_line
from .procurement_shared import (Author, NeededText,
                                 amt, c, days_between, dec, flat, found, join, long_date, long_time, looked_for, measure,
                                 money, money_c, plural, received_only, standings_sentence, two, upper)
from .procurement_suppliers import month_words

# ------------------------------------------------------------------ words of the area file
GRN_MARK = Literal["matched", "within", "short", "over", "wrong item", "cannot tell"]
GRN_CANNOT = "for the buyer, the receipt cannot tell"
GRN_WRONG = "for the buyer, a wrong item to settle with the supplier"
GRN_QUANTITY = "for the buyer, quantities to settle with the supplier"
GRN_MATCHES = "for the buyer, the receipt matches the order"
GRN_PROPOSAL = Literal["for the buyer, the receipt cannot tell", "for the buyer, a wrong item to settle with the supplier",
                       "for the buyer, quantities to settle with the supplier", "for the buyer, the receipt matches the order"]
GRN_ORDER = [(("cannot tell",), GRN_CANNOT), (("wrong item",), GRN_WRONG), (("short", "over"), GRN_QUANTITY)]


# ------------------------------------------------------------------ request body
class ReceiptRow(ForgivingModel):
    order_line: NeededText = Field(..., min_length=1, description=(
        "The order line the row is about (PO-7146 line 1, copier paper A4, box), or a delivered line booked against no "
        "order line. Never a hyphen."))
    ordered_and_counted: NeededText = Field(..., min_length=1, description=(
        "The quantity ordered and the quantity counted, with the difference and its value, as the system gave them."))
    rule: str = Field("-", description="The rule, GD-1 to GD-6.")
    mark: GRN_MARK = Field(..., description="One of: matched, within, short, over, wrong item, cannot tell.")
    check_mark = mark_validator(GRN_MARK.__args__)


class ReceiptReview(ForgivingModel):
    rows: list[ReceiptRow] = Field(..., min_length=1, description="One row per order line in the order's order.")
    proposal: GRN_PROPOSAL = Field(..., description=(
        "The first that applies: for the buyer, the receipt cannot tell; for the buyer, a wrong item to settle with the "
        "supplier; for the buyer, quantities to settle with the supplier; for the buyer, the receipt matches the order."))
    summary: str = SUMMARY
    drafted_by: Author = AUTHOR
    check_proposal = proposal_validator(GRN_PROPOSAL.__args__)



# ------------------------------------------------------------------ the rules worked out
def receipt_review(d: dict, grn: dict) -> dict:
    po = d.get("ap_purchase_orders", {}).get(grn["po_id"]) or {}
    lines = po.get("lines") or []
    booked: dict = {}
    for gl in grn["lines"]:
        booked.setdefault(gl.get("po_line"), []).append(gl)
    rows = []
    for ln in lines:
        n, ordered, price = ln["line"], dec(ln["quantity"]), ln["unit_price"]
        item = f"{grn['po_id']} line {n}, {ln['item']}"
        head = f"{qty(ordered)} ordered at {money(price)}"
        got = booked.get(n, [])
        same = [g for g in got if flat(g.get("item_as_delivered")) == flat(ln["item"])]
        other = [g for g in got if g not in same]
        if other:
            g = other[0]
            text = (f"{head}; booked against it on {grn['id']}, {qty(g['quantity_counted']) if g['quantity_counted'] is not None else 'an uncounted quantity'} "
                    f"of \"{g['item_as_delivered']}\", which is not the item ordered; nothing of the item ordered is counted "
                    f"against the line (GD-4).")
            rows.append(measure(item, "GD-4", "wrong item", text, "the receipt and the order", po_line=n,
                                item_delivered=g["item_as_delivered"]))
            continue
        if not got:
            text = (f"{head}; nothing booked against it on {grn['id']}: {qty(ordered)} short, {money(amt(cents(ordered, price)))} "
                    f"at the order's price (GD-2).")
            rows.append(measure(item, "GD-2", "short", text, "the receipt and the order", po_line=n, short=float(ordered)))
            continue
        if any(g.get("quantity_counted") is None for g in same):
            note = grn.get("note") or "none"
            text = (f"{head}; no count recorded on {grn['id']}. The receipt's note: \"{note}\" Whether the line matches, "
                    f"is short or is over cannot be told (GD-5).")
            rows.append(measure(item, "GD-5", "cannot tell", text, "the receipt", po_line=n))
            continue
        counted = sum(dec(g["quantity_counted"]) for g in same)
        diff = counted - ordered
        if diff == 0:
            rows.append(measure(item, "GD-6", "matched", f"{head}; {qty(counted)} counted on {grn['id']}, matched (GD-6).",
                                "the receipt and the order", po_line=n, counted=float(counted)))
        elif diff < 0:
            rows.append(measure(item, "GD-2", "short",
                                f"{head}; {qty(counted)} counted on {grn['id']}, {qty(-diff)} short, "
                                f"{money(amt(cents(-diff, price)))} at the order's price (GD-2).",
                                "the receipt and the order", po_line=n, counted=float(counted), short=float(-diff)))
        else:
            share = (diff * 100 / ordered).quantize(Decimal("0.1"))
            if diff * 100 == ordered * OVER_LIMIT:
                tail, mark = f"{share}% of the quantity ordered, exactly the limit of {OVER_LIMIT}.0%, within (GD-3)", "within"
            elif diff * 100 < ordered * OVER_LIMIT:
                tail, mark = f"{share}% of the quantity ordered, within {OVER_LIMIT}.0% (GD-3)", "within"
            else:
                tail, mark = (f"{share}% of the quantity ordered, more than {OVER_LIMIT}.0%, "
                              f"{money(amt(cents(diff, price)))} at the order's price (GD-3)"), "over"
            rows.append(measure(item, "GD-3", mark, f"{head}; {qty(counted)} counted on {grn['id']}, {qty(diff)} over, {tail}.",
                                "the receipt and the order", po_line=n, counted=float(counted), over=float(diff)))
    known = {ln["line"] for ln in lines}
    for g in grn["lines"]:
        if g.get("po_line") not in known:
            rows.append(measure(f"{grn['id']} line {g['grn_line']}, not on the order", "GD-4", "wrong item",
                                f"{qty(g['quantity_counted']) if g['quantity_counted'] is not None else 'An uncounted quantity'} "
                                f"of \"{g['item_as_delivered']}\" booked against no line of {grn['po_id']} (GD-4).",
                                "the receipt", item_delivered=g["item_as_delivered"]))
    return result(rows, GRN_ORDER, GRN_MATCHES)



# ================================================================== the operations
def register(app, ctx: Ctx) -> None:
    st = ctx.store
    d, today, held, closed, versions = helpers(st)

    # ---------------------------------------------------------------- agent 1
    grn_p = Path(..., description="The goods receipt note's id, for example GRN-8901.")
    GRN_DRAFTS = {"review_drafts": "receipt_discrepancy_reviews"}

    @reg(app, "get", "/receipt-discrepancy-reviews/{receipt_id}", "get_receipt_discrepancy_review",
         "Get a goods receipt note against its purchase order, with every receiving rule worked out",
         "Read one goods receipt note whole, in one call: the receipt (GRN-) with its site, who received it, the buyer, "
         "the supplier's delivery note number, each line counted with the order line it is booked against and the item as "
         "delivered, and the receipt's note; the purchase order it names with its supplier and lines. Then under "
         "added_by_the_company: rule_measures, one row per order line in the order's order and a row for a delivered line "
         "booked against no order line, each with a standing in the words of the marks (matched, within, short, over, "
         "wrong item, cannot tell) and a sentence with the quantities, the difference and its value at the order's price "
         "(GD-1 to GD-6: more than ordered by at most 2.0% of the quantity ordered is within, exactly 2.0% is within; "
         "an item whose words are not the order line's is a wrong item; a line with no count recorded cannot be told), "
         "then proposal_the_rules_give. A receipt not held answers 404 with the id written out. It returns nothing to a "
         "supplier, changes no order and writes to no one.")
    def get_receipt_discrepancy_review(receipt_id: str = grn_p):
        grn = held("pc_goods_receipt_notes", "goods receipt note", receipt_id)
        po = d().get("ap_purchase_orders", {}).get(grn["po_id"]) or {}
        r = receipt_review(d(), grn)
        return {**received_only(grn, GRN_DRAFTS),
                "received_on_written_out": long_date(grn["received_on"]),
                "received_by_name": named(d(), grn["received_by"]), "buyer_name": named(d(), grn["buyer_id"]),
                "purchase_order": {k: po.get(k) for k in ("id", "vendor_id", "entity_id", "raised_on", "lines", "total")},
                "supplier_name": vendor_name(d(), po.get("vendor_id")),
                "added_by_the_company": {"rule_measures": r["rows"], "standings_sentence": r["standings_sentence"],
                                         "proposal_the_rules_give": r["proposal_the_rules_give"],
                                         "note": NOTE + " It returns nothing to a supplier and changes no order. The buyer "
                                                        "decides."}}

    @reg(app, "get", "/receipt-discrepancy-reviews/{receipt_id}/reviews", "list_receipt_discrepancy_reviews",
         "List the discrepancy reviews saved on a goods receipt note",
         "Read every discrepancy review saved on one goods receipt note, oldest first, each with its version number, who "
         "wrote it and when, its rows, its proposal and its summary. A saved review changes nothing. With none saved the "
         "list is empty and a sentence says so. A receipt not held answers 404. It reads only.")
    def list_receipt_discrepancy_reviews(receipt_id: str = grn_p):
        grn = held("pc_goods_receipt_notes", "goods receipt note", receipt_id)
        return {"count": len(grn["review_drafts"]), "items": grn["review_drafts"], "id": grn["id"],
                "sentence": (f"{plural(len(grn['review_drafts']), 'discrepancy review')} saved on {grn['id']}."
                             if grn["review_drafts"] else f"No discrepancy review is saved on {grn['id']}.")}

    @reg(app, "post", "/receipt-discrepancy-reviews/{receipt_id}/reviews", "save_receipt_discrepancy_review",
         "Save a goods receipt discrepancy review for the buyer (draft)",
         "Save the discrepancy review of one goods receipt note: one row per order line in the order's order, each with the "
         "order line, the quantities ordered and counted, the rule and a mark (matched, within, short, over, wrong item, "
         "cannot tell), then the proposal (for the buyer, the receipt cannot tell; a wrong item to settle with the "
         "supplier; quantities to settle with the supplier; the receipt matches the order) and an optional summary. This "
         "is a draft, kept on the receipt with who wrote it, a time and a version number, earlier versions kept. It returns "
         "nothing, changes no order and writes to no supplier. Refused with 422, and nothing saved, when a mark or the "
         "proposal is not one of the words above, no row is sent, or a "
         "text a row needs is blank; 404 for a receipt not held.")
    def save_receipt_discrepancy_review(body: ReceiptReview, receipt_id: str = grn_p):
        grn = held("pc_goods_receipt_notes", "goods receipt note", receipt_id)
        ver = st.add_draft(grn, "review_drafts", {"receipt_id": grn["id"], "rows": [x.model_dump() for x in body.rows],
                                                  "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "receipt_id": grn["id"], "draft": ver,
                "message": f"Discrepancy review version {ver['version']} is saved on {grn['id']}. Nothing was returned and "
                           "no supplier was written to."}
