"""Payables records the supplier desk needs (procurement group 2), in group 2's ranges:
the purchase orders PO-7140 to PO-7151, the goods receipts GR-7240 to GR-7253 and the vendor invoices INV-7346 to INV-7359.
seed_payables_procurement merges them into the payables seed. Every order is approved the day after it is raised; every
invoice is at the order's prices with 12% tax worked out by the payables rules, and approved for payment by EMP-3004 three
days after its date unless a return is named. The promised dates, the quantities rejected on receipt and the returns are
procurement's own records (seed_procurement_suppliers).

Every day is written as it is counted back from 30 Nov 2026. PO-7140 to PO-7145, which the scorecards read, are placed in the
last complete quarter; PO-7146 to PO-7151, which the price checks read, in the company's month, none after the company date.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import d_ago
from .seed_payables_invoices import gr, invoice, line, po
from .seed_procurement_days import DESIGN_DATE, in_last_quarter, in_month, in_this_month

SITES = {"ENT-1": "Northgate", "ENT-2": "Ferry Row", "ENT-3": "Port Ilvane"}

# order, entity, vendor, requester, raised day, approver, lines (item, quantity, unit price)
ORDERS = [
    ("PO-7140", "ENT-1", "VEN-504", "EMP-3021", 150, "EMP-3020",
     [("brass valve body castings 40 mm", 500, 6.20), ("brass valve body castings 50 mm", 500, 7.40),
      ("iron flange castings 150 mm", 300, 9.80), ("iron flange castings 200 mm", 200, 14.50)]),
    ("PO-7141", "ENT-2", "VEN-507", "EMP-3034", 140, "EMP-3033",
     [("cartons, small", 2000, 0.85), ("cartons, large", 1000, 1.60), ("pallet wrap rolls", 200, 9.00),
      ("corner boards", 1000, 0.40)]),
    ("PO-7142", "ENT-1", "VEN-511", "EMP-3022", 145, "EMP-3020",
     [("contactors 25 A", 60, 38.00), ("cable glands 20 mm", 100, 2.40), ("control relays", 50, 21.00),
      ("terminal blocks", 40, 6.50)]),
    ("PO-7143", "ENT-3", "VEN-537", "EMP-3047", 135, "EMP-3046",
     [("mounting brackets", 120, 4.75), ("anchor bolt sets", 300, 1.20), ("valve seals", 80, 3.50),
      ("gauge kits", 10, 42.00)]),
    ("PO-7144", "ENT-1", "VEN-512", "EMP-3022", 150, "EMP-3020",
     [("forged brackets", 100, 15.50), ("forged blanks", 100, 22.00), ("forged brackets", 100, 15.50),
      ("forged blanks", 100, 22.00)]),
    ("PO-7145", "ENT-1", "VEN-501", "EMP-3021", 148, "EMP-3020",
     [("steel bar 20 mm", 150, 12.00), ("steel bar 30 mm", 150, 16.00), ("steel sheet 2 mm", 100, 48.00),
      ("steel sheet 3 mm", 100, 61.00)]),
    ("PO-7146", "ENT-1", "VEN-525", "EMP-3057", 13, "EMP-3020",
     [("copier paper A4, box", 40, 25.25), ("toner cartridge, black", 6, 61.20), ("ring binders", 50, 1.80)]),
    ("PO-7147", "ENT-3", "VEN-538", "EMP-3048", 21, "EMP-3046",
     [("chain sling 2 t", 10, 86.00), ("shackle 3.25 t", 40, 7.35)]),
    ("PO-7148", "ENT-1", "VEN-540", "EMP-3029", 16, "EMP-3028",
     [("digital caliper 150 mm", 4, 118.00), ("thread gauge set", 2, 95.00), ("micrometer 25 mm", 3, 140.00)]),
    ("PO-7149", "ENT-3", "VEN-537", "EMP-3048", 19, "EMP-3046",
     [("valve seals", 200, 3.85), ("mounting brackets", 100, 4.75)]),
    ("PO-7150", "ENT-2", "VEN-518", "EMP-3034", 13, "EMP-3033",
     [("forklift hire, counterbalance 2.5 t, per week", 4, 410.00)]),
    ("PO-7151", "ENT-1", "VEN-512", "EMP-3022", 23, "EMP-3020", [("forged brackets", 300, 15.50)]),
]

# receipt, order, day, recorded by, (order line, quantity received)
RECEIPTS = [
    ("GR-7240", "PO-7140", 121, "EMP-3029", [(1, 500), (2, 500)]),
    ("GR-7241", "PO-7140", 90, "EMP-3029", [(3, 300), (4, 200)]),
    ("GR-7242", "PO-7141", 126, "EMP-3035", [(1, 2000), (2, 1000)]),
    ("GR-7243", "PO-7141", 96, "EMP-3035", [(3, 200), (4, 1000)]),
    ("GR-7244", "PO-7142", 131, "EMP-3029", [(1, 60), (2, 100)]),
    ("GR-7245", "PO-7142", 94, "EMP-3029", [(3, 50), (4, 40)]),
    ("GR-7246", "PO-7143", 112, "EMP-3047", [(1, 120), (2, 300)]),
    ("GR-7247", "PO-7143", 82, "EMP-3055", [(3, 80), (4, 10)]),
    ("GR-7248", "PO-7144", 122, "EMP-3029", [(1, 100), (2, 100)]),
    ("GR-7249", "PO-7144", 88, "EMP-3029", [(3, 100), (4, 100)]),
    ("GR-7250", "PO-7145", 126, "EMP-3029", [(1, 150), (2, 150)]),
    ("GR-7251", "PO-7145", 92, "EMP-3029", [(3, 100), (4, 100)]),
    ("GR-7252", "PO-7147", 14, "EMP-3055", [(1, 10), (2, 40)]),
    ("GR-7253", "PO-7151", 7, "EMP-3029", [(1, 300)]),
]

# invoice, order, vendor invoice number, day, (order line, quantity), approved day or None (not yet approved)
INVOICES = [
    ("INV-7346", "PO-7140", "OC-58102", 119, [(1, 488), (2, 492)], 116),
    ("INV-7347", "PO-7140", "OC-58377", 88, [(3, 290), (4, 200)], 85),
    ("INV-7348", "PO-7141", "RP-2148", 124, [(1, 2000), (2, 1000)], 121),
    ("INV-7349", "PO-7141", "RP-2187", 94, [(3, 200), (4, 1000)], 85),
    ("INV-7350", "PO-7142", "VE-50312", 129, [(1, 56), (2, 100)], 126),
    ("INV-7351", "PO-7142", "VE-50877", 92, [(3, 44), (4, 40)], 79),
    ("INV-7352", "PO-7143", "WS-7710", 110, [(1, 120), (2, 300)], 107),
    ("INV-7353", "PO-7143", "WS-7794", 80, [(3, 80), (4, 10)], 77),
    ("INV-7354", "PO-7144", "WF-10211", 118, [(1, 100), (2, 92)], 115),
    ("INV-7355", "PO-7144", "WF-10307", 86, [(3, 88), (4, 100)], 83),
    ("INV-7356", "PO-7145", "BW-86120", 124, [(1, 145), (2, 150)], 121),
    ("INV-7357", "PO-7145", "BW-86544", 90, [(3, 100), (4, 100)], 87),
    ("INV-7358", "PO-7147", "AX-2291", 8, [(1, 10), (2, 40)], None),
    ("INV-7359", "PO-7151", "WF-10655", 6, [(1, 300)], None),
]
SURCHARGE = ("steel surcharge, 4% of line 1, as the supplier's notice", 186.00)
# orders a savings claim of the month four months back names: none is raised after that month
CLAIMED_FOUR_MONTHS_BACK = ("PO-7140", "PO-7141", "PO-7145")


def days_back(today: date, pid: str, written: int) -> int:
    """The days before the company date of a day written for an order, its receipts and its invoices."""
    return in_last_quarter(today, written) if pid <= "PO-7145" else in_this_month(today, DESIGN_DATE.day - written)


def approved_back(today: date, pid: str, raised: int) -> int:
    """The days before the company date an order is approved on, the day after it is raised."""
    approved = days_back(today, pid, raised - 1)
    if pid in CLAIMED_FOUR_MONTHS_BACK:
        written = DESIGN_DATE - timedelta(days=raised - 1)
        approved = max(approved, (today - date.fromisoformat(in_month(today, 4, written.day))).days)
    if pid == "PO-7149" and today.day > 1:  # its price line is created after it, so it is approved before the company date
        approved = max(approved, 1)
    return approved


def build_group_2(today: date) -> dict:
    pos, grs, invs = {}, {}, {}
    for pid, ent, vendor, requester, written, approver, lines in ORDERS:
        raised = approved_back(today, pid, written) + 1
        pos[pid] = po(today, pid, ent, vendor, requester, raised, approver, raised - 1,
                      [line(i + 1, item, qty, price) for i, (item, qty, price) in enumerate(lines)])
    for gid, pid, day, by, lines in RECEIPTS:
        grs[gid] = gr(today, gid, pid, days_back(today, pid, day), SITES[pos[pid]["entity_id"]], lines, by)
    for iid, pid, number, day, lines, approved in INVOICES:
        order = pos[pid]
        by_line = {x["line"]: x for x in order["lines"]}
        inv_lines = [line(i + 1, by_line[n]["item"], qty, by_line[n]["unit_price"], n) for i, (n, qty) in enumerate(lines)]
        if iid == "INV-7359":
            inv_lines.append(line(len(inv_lines) + 1, SURCHARGE[0], 1, SURCHARGE[1], None))
        notes = None
        if iid == "INV-7355":
            notes = [{"id": "WF-DN-3318", "signed_for": "the Northgate store",
                      "signed_on": d_ago(today, days_back(today, pid, 90)), "site": "Northgate", "lines": [{"po_line": 3, "item": "forged brackets", "quantity": 100},
                                                     {"po_line": 4, "item": "forged blanks", "quantity": 100}]}]
        if approved is not None:
            approved = days_back(today, pid, approved)
        invs[iid] = invoice(today, iid, order["vendor_id"], number, days_back(today, pid, day), order["entity_id"], pid,
                            inv_lines,
                            state="approved" if approved is not None else "received",
                            approved_by="EMP-3004" if approved is not None else None, approved_day=approved,
                            delivery_notes=notes)
    return {"ap_purchase_orders": pos, "ap_goods_receipts": grs, "ap_invoices": invs}
