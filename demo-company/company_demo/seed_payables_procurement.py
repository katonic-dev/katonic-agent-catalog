"""Payables records the procurement cases need, in procurement's ranges, merged into the payables seed.

Procurement group 1 (procurement/spec/01-requisitions-and-sourcing.md, agent 4): the purchase orders PO-7160 to PO-7165
behind the change requests POC-8001 to POC-8006, with the goods receipts GR-7260 to GR-7265 and the vendor invoices
INV-7360 to INV-7363 and INV-7365 (PO-7164 is not invoiced yet); and the plain orders PO-7166 to PO-7169, nothing
received or invoiced, for the change request arrival. Each order also names its buyer (buyer_id), which the payables
records of finance do not hold. Every date is a day counted back from the company date.

Procurement group 2 adds its own builder to PARTS (PO-7140 to PO-7159, GR-7240 to GR-7259, INV-7346 to INV-7359).
"""

from __future__ import annotations

from datetime import date

from .seed_payables_invoices import gr, invoice, line, po

SITES = {"ENT-1": "Northgate", "ENT-2": "Ferry Row", "ENT-3": "Port Ilvane"}

# order, entity, vendor, requester, buyer, approver, approved (days before today), cost centre, lines (item, quantity, price)
GROUP_1_ORDERS = [
    ("PO-7160", "ENT-1", "VEN-502", "EMP-3031", "EMP-3021", "EMP-3030", 40, "CC-113",
     [("hex bolts M16", 20000, 0.42), ("nuts M16", 20000, 0.18)]),
    ("PO-7161", "ENT-1", "VEN-505", "EMP-3025", "EMP-3022", "EMP-3024", 59, "CC-109",
     [("zinc plating of brackets", 40000, 0.35)]),
    ("PO-7162", "ENT-3", "VEN-539", "EMP-3047", "EMP-3302", "EMP-3046", 24, "CC-123",
     [("torque wrenches", 30, 140.00), ("socket sets", 30, 85.00)]),
    ("PO-7163", "ENT-1", "VEN-503", "EMP-3025", "EMP-3021", "EMP-3024", 57, "CC-109",
     [("pipe blanks 80 mm", 2000, 31.00)]),
    ("PO-7164", "ENT-2", "VEN-515", "EMP-3037", "EMP-3022", "EMP-3036", 30, "CC-117",
     [("truck tyres 315/80", 48, 410.00)]),
    ("PO-7165", "ENT-3", "VEN-529", "EMP-3054", "EMP-3302", "EMP-3045", 150, "CC-127",
     [("cleaning of the Port Ilvane depot, a month", 12, 2150.00)]),
    # plain orders for the change request arrival: nothing received or invoiced, no change held
    ("PO-7166", "ENT-1", "VEN-502", "EMP-3031", "EMP-3021", "EMP-3030", 9, "CC-113", [("flange bolts M20", 5000, 0.80)]),
    ("PO-7167", "ENT-1", "VEN-508", "EMP-3025", "EMP-3022", "EMP-3024", 11, "CC-109", [("argon cylinders", 40, 95.00)]),
    ("PO-7168", "ENT-1", "VEN-513", "EMP-3031", "EMP-3021", "EMP-3030", 6, "CC-113",
     [("cutting oil, 20 litre drum", 50, 64.00)]),
    ("PO-7169", "ENT-2", "VEN-510", "EMP-3034", "EMP-3302", "EMP-3033", 5, "CC-115", [("safety boots", 60, 48.00)]),
]

# receipt, order, day, received by, (order line, quantity)
GROUP_1_RECEIPTS = [
    ("GR-7260", "PO-7160", 20, "EMP-3029", [(1, 10000), (2, 10000)]),
    ("GR-7261", "PO-7161", 15, "EMP-3029", [(1, 20000)]),
    ("GR-7262", "PO-7162", 10, "EMP-3055", [(1, 30), (2, 30)]),
    ("GR-7263", "PO-7163", 20, "EMP-3029", [(1, 800)]),
    ("GR-7264", "PO-7164", 12, "EMP-3034", [(1, 24)]),
    ("GR-7265", "PO-7165", 3, "EMP-3055", [(1, 8)]),
]

# invoice, order, vendor invoice number, invoice day, (order line, quantity), state, approved day or None
GROUP_1_INVOICES = [
    ("INV-7360", "PO-7160", "CF-78102", 18, [(1, 10000), (2, 10000)], "approved", 15),
    ("INV-7361", "PO-7161", "PC-31077", 13, [(1, 20000)], "approved", 10),
    ("INV-7362", "PO-7162", "BHT-5520", 7, [(1, 30), (2, 30)], "approved", 4),
    ("INV-7363", "PO-7163", "HP-40388", 18, [(1, 800)], "approved", 15),
    ("INV-7365", "PO-7165", "MCS-8812", 2, [(1, 8)], "received", None),
]


def build_group_1(today: date) -> dict:
    pos, grs, invs = {}, {}, {}
    for pid, ent, vendor, requester, buyer, approver, approved, cc, lines in GROUP_1_ORDERS:
        rec = po(today, pid, ent, vendor, requester, approved + 1, approver, approved,
                 [line(i + 1, item, qty, price) for i, (item, qty, price) in enumerate(lines)], cost_centre=cc)
        rec["buyer_id"] = buyer
        pos[pid] = rec
    for gid, pid, day, by, lines in GROUP_1_RECEIPTS:
        grs[gid] = gr(today, gid, pid, day, SITES[pos[pid]["entity_id"]], lines, by)
    for iid, pid, number, day, lines, state, approved in GROUP_1_INVOICES:
        order = pos[pid]
        by_line = {x["line"]: x for x in order["lines"]}
        inv_lines = [line(i + 1, by_line[n]["item"], qty, by_line[n]["unit_price"], n) for i, (n, qty) in enumerate(lines)]
        invs[iid] = invoice(today, iid, order["vendor_id"], number, day, order["entity_id"], pid, inv_lines, state=state,
                            approved_by="EMP-3004" if approved is not None else None, approved_day=approved)
    return {"ap_purchase_orders": pos, "ap_goods_receipts": grs, "ap_invoices": invs}


# Each part gives ap_purchase_orders, ap_goods_receipts and ap_invoices records in its own ranges.
from .seed_payables_procurement_suppliers import build_group_2  # noqa: E402  (group 2, the supplier desk)

PARTS = [build_group_1, build_group_2]


def build_orders(today: date) -> dict:
    out: dict = {}
    for part in PARTS:
        for name, records in part(today).items():
            out.setdefault(name, {}).update(records)
    return out
