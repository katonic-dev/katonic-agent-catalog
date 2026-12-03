"""Ledger, part 6: the month-end accrual worksheets ACW-<period> with their open purchase order lines, and the accrual
rules AC-1 to AC-6 (Accrual Review).

A worksheet holds, for one month, each purchase order line that was still open at the month's last day: the order and its
line, the vendor, the entity, the item, whether it is goods or services, the quantity ordered and the order's price, the
requester and whether the requester recorded it as received by the month's end, the goods receipts or service
confirmations held on it with their dates, and the quantity invoiced by the month's end. The worksheet is the ledger's own
copy of these lines: its orders, receipts and confirmations are numbered PO-78xx, GR-78xx and SCF-78xx and are not part
of the payables system's purchase orders.

Cases, for the months before the company's month: the month before (clean), two months before (lines with no support),
three months before (a receipt over the order) and four months before (an order line with no price, so the accrual cannot
be told). No other month's worksheet is held.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_ledger_intercompany import month_back

AC_RULES = [
    ("AC-1", "At each month's end an accrual is booked for each open purchase order line on which goods or services were "
             "received by the month's last day and not invoiced by it: the quantity received by that day less the quantity "
             "invoiced by it, at the purchase order's price."),
    ("AC-2", "Goods are supported by a goods receipt dated on or before the month's last day. Services are supported by a "
             "service confirmation signed by the requester and dated on or before the month's last day. A line the "
             "requester recorded as received with neither is not accrued: it is listed as having no support, with its value "
             "at the order's price."),
    ("AC-3", "A goods receipt or a service confirmation dated after the month's last day counts for the next month and is "
             "left out of the month's accrual."),
    ("AC-4", "An accrual is never more than the order. Where more was received than was ordered, the accrual stops at the "
             "quantity ordered less the quantity invoiced, and the quantity over the order is named for the buyer."),
    ("AC-5", "A line invoiced in full by the month's last day takes no accrual."),
    ("AC-6", "The accruals are listed for the management accountant, who books them. The worksheet books nothing."),
]

# (line id, order, order line, vendor, entity, item, kind, ordered, price, requester, requester says received,
#  receipts [(id, days before the month's end, a negative number is after it, quantity)],
#  confirmations [(id, days before the month's end, signed by or None)], invoiced)
CASES = {
    1: [
        ("ACL-6101", "PO-7801", 1, "VEN-501", "ENT-1", "steel bar lengths", "goods", 400, 18.50, "EMP-3025", True,
         [("GR-7801", 17, 250)], [], 0),
        ("ACL-6102", "PO-7802", 1, "VEN-509", "ENT-1", "gearbox service on press 2", "services", 1, 3200.00, "EMP-3030", True,
         [], [("SCF-7801", 3, "EMP-3030")], 0),
        ("ACL-6103", "PO-7803", 1, "VEN-507", "ENT-2", "shipping cartons", "goods", 300, 2.40, "EMP-3032", True,
         [("GR-7803", 12, 300)], [], 300),
        ("ACL-6104", "PO-7804", 1, "VEN-513", "ENT-1", "hydraulic oil drums", "goods", 120, 41.00, "EMP-3031", False,
         [("GR-7804", -3, 120)], [], 0),
    ],
    2: [
        ("ACL-6111", "PO-7811", 1, "VEN-502", "ENT-1", "boxes of hex bolts", "goods", 200, 12.75, "EMP-3025", True,
         [("GR-7811", 9, 200)], [], 80),
        ("ACL-6112", "PO-7812", 1, "VEN-517", "ENT-2", "racking bays", "goods", 6, 400.00, "EMP-3032", True,
         [], [], 0),
        ("ACL-6113", "PO-7813", 1, "VEN-529", "ENT-3", "depot deep clean", "services", 1, 1850.00, "EMP-3045", True,
         [], [("SCF-7813", 2, None)], 0),
    ],
    3: [
        ("ACL-6121", "PO-7821", 1, "VEN-520", "ENT-2", "wooden pallets", "goods", 500, 6.20, "EMP-3032", True,
         [("GR-7821", 20, 300), ("GR-7822", 6, 240)], [], 0),
        ("ACL-6122", "PO-7823", 1, "VEN-531", "ENT-1", "forklift safety course", "services", 1, 2750.00, "EMP-3030", True,
         [], [("SCF-7823", 8, "EMP-3030")], 0),
    ],
    4: [
        ("ACL-6131", "PO-7831", 1, "VEN-511", "ENT-1", "cable reels", "goods", 40, 95.00, "EMP-3031", True,
         [("GR-7831", 15, 40)], [], 0),
        ("ACL-6132", "PO-7832", 1, "VEN-508", "ENT-1", "welding gas cylinders on call-off", "goods", 60, None, "EMP-3025",
         True, [("GR-7832", 10, 60)], [], 0),
    ],
}


def last_day(period: str) -> date:
    y, m = int(period[:4]), int(period[5:7])
    first_next = date(y + (m == 12), m % 12 + 1, 1)
    return first_next - timedelta(days=1)


def build_accruals(today: date) -> dict:
    out = {}
    for k, lines in CASES.items():
        period = month_back(today, k)
        end = last_day(period)
        wid = f"ACW-{period}"
        rec_lines = []
        for (lid, po, po_line, ven, ent, item, kind, ordered, price, requester, says, receipts, confirmations,
             invoiced) in lines:
            rec_lines.append({
                "id": lid, "po_id": po, "po_line": po_line, "vendor_id": ven, "entity_id": ent, "item": item,
                "kind": kind, "quantity_ordered": ordered, "unit_price": price, "requester_id": requester,
                "requester_recorded_as_received": says,
                "goods_receipts": [{"id": g, "received_on": (end - timedelta(days=n)).isoformat(), "quantity": q}
                                   for g, n, q in receipts],
                "service_confirmations": [{"id": s, "confirmed_on": (end - timedelta(days=n)).isoformat(), "signed_by": by}
                                          for s, n, by in confirmations],
                "quantity_invoiced_by_the_month_end": invoiced})
        out[wid] = {"id": wid, "period": period, "month_end": end.isoformat(), "lines": rec_lines}
    return {"gl_accrual_worksheets": out}
