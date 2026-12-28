"""Procurement, part 4: the goods receipt notes GRN-8901 to GRN-8905 of Goods Receipt Discrepancy Review, each against
a purchase order the payables records hold that no goods receipt of payables names (PO-7146, PO-7148, PO-7149, PO-7150,
PO-7106), and the rules GD-1 to GD-6. No payables record is changed.

Every date is built from the company date: the date written here is moved by the same number of days as the company
date is from 30 Nov 2026 (`on`, which the other parts of group 4 take from here). GRN-8901 to GRN-8904 are received on the
written day of the company's month, as their orders are approved in it, or on the company date before that day comes.
"""

from __future__ import annotations

from datetime import date, datetime

from .seed_common import d_ago
from .seed_procurement_days import DESIGN_DATE, in_this_month


def on(today: date, written: str | None) -> str | None:
    """A date or a time written here, moved by the same number of days as the company date is from 30 Nov 2026."""
    if written is None:
        return None
    shift = today - DESIGN_DATE
    if "T" in written:
        return (datetime.fromisoformat(written) + shift).isoformat(timespec="minutes")
    return (date.fromisoformat(written) + shift).isoformat()


RULES = [
    ("GD-1", "A goods receipt is checked line by line against the purchase order it names: the quantity counted on the "
             "receipt against the quantity ordered on the order line, in the order's unit."),
    ("GD-2", "A line counted at fewer than ordered is short by the difference. An order line with nothing booked against "
             "it on the receipt is short by its whole quantity."),
    ("GD-3", "A line counted at more than ordered by at most 2.0% of the quantity ordered is within; exactly 2.0% is "
             "within. More than 2.0% is over, by the difference."),
    ("GD-4", "A delivered item whose words are not the words of the order line it is booked against is a wrong item: "
             "nothing of the item ordered is counted against that line, and the item delivered is named."),
    ("GD-5", "A line with no count recorded cannot be told; the receipt's note is given in the receiver's words."),
    ("GD-6", "A line counted at exactly the quantity ordered matches."),
]
OVER_LIMIT = 2            # GD-3, percent of the quantity ordered


# id, purchase order, received on, received by, buyer, the supplier's delivery note, lines (order line, item as
# delivered, quantity counted or None), the receipt's note
RECEIPTS = [
    ("GRN-8901", "PO-7146", "2026-11-24", "EMP-3029", "EMP-3021", "HOS-DN-5512",
     [(1, "copier paper A4, box", 40), (2, "toner cartridge, black", 6), (3, "ring binders", 51)], None),
    ("GRN-8902", "PO-7148", "2026-11-25", "EMP-3029", "EMP-3022", "CI-DN-2207",
     [(1, "digital caliper 150 mm", 4), (2, "thread gauge set", 1), (3, "micrometer 25 mm", 3)], None),
    ("GRN-8903", "PO-7149", "2026-11-26", "EMP-3029", "EMP-3302", "WS-DN-6631",
     [(1, "valve seals", 220), (2, "mounting brackets", 100)], None),
    ("GRN-8904", "PO-7150", "2026-11-23", "EMP-3029", "EMP-3022", "EFH-DN-0419",
     [(1, "forklift hire, reach truck 1.6 t, per week", 4)], None),
    ("GRN-8905", "PO-7106", "2026-11-27", "EMP-3029", "EMP-3021", "QT-DN-3390",
     [(1, "progressive press die", None)],
     "Crate left sealed for the toolroom to open; no count recorded."),
]


def receipts(today: date) -> dict:
    out = {}
    for gid, po, day, by, buyer, note_no, lines, note in RECEIPTS:
        received = on(today, day) if po == "PO-7106" else d_ago(today, in_this_month(today, int(day[8:])))
        out[gid] = {"id": gid, "po_id": po, "received_on": received, "site": "Northgate" if po != "PO-7150" else "Ferry Row",
                    "received_by": by, "buyer_id": buyer, "delivery_note_number": note_no,
                    "lines": [{"grn_line": n, "po_line": pl, "item_as_delivered": item, "quantity_counted": qty}
                              for n, (pl, item, qty) in enumerate(lines, start=1)],
                    "note": note, "review_drafts": []}
    return out


def build_receipts(today: date) -> dict:
    return {"pc_rules": {rid: {"id": rid, "text": text} for rid, text in RULES},
            "pc_goods_receipt_notes": receipts(today)}


def counts(d: dict) -> dict:
    return {"goods receipt notes held": len(d.get("pc_goods_receipt_notes", {}))}
