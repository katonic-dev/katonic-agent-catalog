"""Procurement, part 8: the spend lines outside a purchase order in the third to fifth month before the company's
(June, July and August 2026 on 30 Nov 2026; SPL-8851 upward) that Maverick Buyer Report reads beside the contracts desk's
lines of the month before, and the rules MV-1 to MV-6. The lines join the contracts desk's set (pc_spend_lines) in months it
holds no line for; the second month before stays empty.
"""

from __future__ import annotations

from datetime import date

from .seed_procurement_days import DESIGN_DATE, in_month, month_name

RULES = [
    ("MV-1", "A spend line outside a purchase order follows the agreed route when an active contract covers its category "
             "for the cost centre's entity on its date and the line's supplier is that contract's (OC-1). A line off "
             "contract, or with no contract, is outside the agreed routes."),
    ("MV-2", "The lines outside the agreed routes are grouped by cost centre, supplier and category. Three or more lines of "
             "one group in the month are repeat buying; two lines are not."),
    ("MV-3", "A repeat group off contract names the contract and its supplier that were available; a repeat group with no "
             "contract names the category."),
    ("MV-4", "A line whose coverage the records give two ways (OC-8), or that the rules hold nothing on (OC-9), cannot be "
             "told, and neither can the group it is in."),
    ("MV-5", "The company's month is follow up when any group is repeat buying, and within when none is; it cannot be told "
             "when any group cannot be told."),
    ("MV-6", "A month is reported once it has ended."),
]
REPEAT_LINES = 3          # MV-2


def invoice(number):
    return {"how": "direct invoice", "supplier_invoice_number": number}


def card(holder):
    return {"how": "purchasing card", "card_id": f"CARD-{holder}", "card_holder_id": holder}


# id, date, cost centre, vendor, category, item, quantity, unit price, amount, bought, contract named
SPEND = [
    # June 2026: repeat buying off contract (CC-115 from Coldharbour Lift Trucks, while CTR-8601 covers industrial gases)
    ("SPL-8851", "2026-06-03", "CC-115", "VEN-563", "industrial gases", "LPG cylinder 18 kg, forklift", 10, 47.50, 475.00,
     card("EMP-3034"), None),
    ("SPL-8852", "2026-06-10", "CC-115", "VEN-508", "industrial gases", "LPG cylinder 18 kg, forklift", 40, 42.00, 1680.00,
     invoice("SIG-76811"), "CTR-8601"),
    ("SPL-8853", "2026-06-14", "CC-115", "VEN-563", "industrial gases", "LPG cylinder 18 kg, forklift", 8, 47.50, 380.00,
     card("EMP-3034"), None),
    ("SPL-8854", "2026-06-24", "CC-115", "VEN-563", "industrial gases", "LPG cylinder 18 kg, forklift", 12, 47.50, 570.00,
     card("EMP-3034"), None),
    ("SPL-8855", "2026-06-18", "CC-113", "VEN-513", "oils and greases", "hydraulic oil ISO 46, 20 litre drum", 5, 86.00,
     430.00, invoice("YL-30122"), "CTR-8640"),
    # July 2026: repeat buying with no contract (CC-123 from Axholme Lifting Gear; no contract covers lifting gear)
    ("SPL-8861", "2026-07-06", "CC-123", "VEN-538", "lifting gear", "chain slings 2 t", None, None, 380.00,
     invoice("AX-10931"), None),
    ("SPL-8862", "2026-07-15", "CC-123", "VEN-538", "lifting gear", "shackles and eyebolts", None, None, 245.00,
     invoice("AX-10958"), None),
    ("SPL-8863", "2026-07-27", "CC-123", "VEN-538", "lifting gear", "lifting beam slings and inspection tags", None, None,
     512.00, invoice("AX-11002"), None),
    ("SPL-8864", "2026-07-09", "CC-123", "VEN-528", "telecoms", "data lines for crew tablets, {month}", None, None, 410.00,
     invoice("LT-88720"), "CTR-8602"),
    ("SPL-8865", "2026-07-20", "CC-105", "VEN-528", "telecoms", "office phone lines, {month}", None, None, 610.00,
     invoice("LT-88790"), "CTR-8602"),
    # August 2026: no repeat (CC-110 buys office supplies twice, two lines and not three)
    ("SPL-8871", "2026-08-05", "CC-110", "VEN-525", "office supplies", "copier paper and pens", None, None, 88.00,
     card("EMP-3027"), None),
    ("SPL-8872", "2026-08-19", "CC-110", "VEN-525", "office supplies", "ring binders", None, None, 64.00,
     card("EMP-3027"), None),
    ("SPL-8873", "2026-08-07", "CC-116", "VEN-520", "wooden pallets", "wooden pallets", 160, 12.50, 2000.00,
     invoice("GP-3201"), "CTR-8604"),
    ("SPL-8874", "2026-08-21", "CC-116", "VEN-520", "wooden pallets", "wooden pallets", 120, 12.50, 1500.00,
     invoice("GP-3240"), "CTR-8604"),
    ("SPL-8875", "2026-08-14", "CC-118", "VEN-519", "road freight", "trunking, first half of {month}", None, None, 6900.00,
     invoice("FF-11804"), "CTR-8603"),
]


def spend_lines(today: date) -> dict:
    out = {}
    for sid, day, cc, vendor, cat, item, qty, price, amount, bought, ctr in SPEND:
        written = date.fromisoformat(day)
        back = DESIGN_DATE.month - written.month
        out[sid] = {"id": sid, "date": in_month(today, back, written.day), "cost_centre_id": cc, "vendor_id": vendor,
                    "item": item.format(month=month_name(today, back)),
                    "quantity": qty, "unit_price": price, "amount": amount, "bought": bought, "contract_named": ctr,
                    "category": cat}
    return out


def build_maverick(today: date) -> dict:
    return {"pc_rules": {rid: {"id": rid, "text": text} for rid, text in RULES}, "pc_spend_lines": spend_lines(today),
            "pc_maverick_reports": {}}


def counts(d: dict) -> dict:
    return {}
