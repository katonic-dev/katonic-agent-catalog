"""Ledger, part 7: the capital invoices CAP-41xx, each line with the account it is coded to, and the capitalisation rules
FA-1 to FA-6 (Fixed Asset Addition Check).

A capital invoice is a vendor invoice whose lines the requester has coded either to the fixed asset account 1700 (plant
and equipment) or to an expense account, before it is posted. Each line gives what it is (an item, a repair or an
upgrade), its cost before tax, the useful life the requester gave in years where one is given, and an asset reference
where several lines make one asset.

Cases: CAP-4101 (coded rightly, with a cost of exactly the threshold), CAP-4102 (two lines of one asset, each below the
threshold and together above it, expensed: should be capitalised), CAP-4103 (a repair capitalised and an item below the
threshold capitalised: should be expensed), CAP-4104 (a line with no useful life given: cannot tell). CAP-4199 is not held.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

FA_RULES = [
    ("FA-1", "An item is capitalised, to 1700 plant and equipment, when its cost before tax is USD 5,000.00 or more and its "
             "useful life is more than one year. A cost of exactly USD 5,000.00 is capitalised."),
    ("FA-2", "An item that costs less than USD 5,000.00, or whose useful life is one year or less, is expensed."),
    ("FA-3", "Lines that make one asset, named by the same asset reference on the invoice, count as one item: their costs "
             "are added before FA-1 and FA-2 are applied, and each line follows the result."),
    ("FA-4", "A repair that keeps an asset working as it was is expensed, whatever it costs. An upgrade that adds to an "
             "asset's capacity or life is an item under FA-1 and FA-2."),
    ("FA-5", "The useful life is the one the requester gives for the line. A line with no useful life given cannot be told "
             "under FA-1 and FA-2."),
    ("FA-6", "The check names how each line should be coded. The financial accountant recodes a line before the invoice is "
             "posted; the check moves nothing."),
]

# id, vendor, vendor invoice number, days before the company date, entity, requester,
# lines: (description, nature, amount, useful life in years or None, asset reference or None, coded to)
CASES = [
    ("CAP-4101", "VEN-526", "IIT-6120", 18, "ENT-1", "EMP-3018", [
        ("rack server for the plant network", "item", 5000.00, 5, None, "1700"),
        ("support call-out to the server room", "repair", 650.00, None, None, "6400"),
        ("network design software, one-year licence", "item", 5400.00, 1, None, "6550"),
    ]),
    ("CAP-4102", "VEN-538", "ALG-3307", 14, "ENT-2", "EMP-3032", [
        ("hoist frame", "item", 3400.00, 10, "bay 4 hoist", "6400"),
        ("hoist motor and controls", "item", 2900.00, 10, "bay 4 hoist", "6400"),
        ("lifting slings", "item", 180.00, 2, None, "6400"),
    ]),
    ("CAP-4103", "VEN-509", "TMS-44260", 11, "ENT-1", "EMP-3030", [
        ("repair of the press 3 hydraulic pump", "repair", 8200.00, None, None, "1700"),
        ("new control unit for press 3, adding a second shift pattern", "upgrade", 12500.00, 7, None, "1700"),
        ("forklift battery", "item", 4600.00, 4, None, "1700"),
    ]),
    ("CAP-4104", "VEN-540", "CI-20871", 7, "ENT-1", "EMP-3028", [
        ("pressure test bench", "item", 7800.00, None, None, "1700"),
        ("calibration of the test gauges", "repair", 350.00, None, None, "6400"),
    ]),
]


def build_assets(today: date) -> dict:
    out = {}
    for cid, ven, number, days, ent, requester, lines in CASES:
        out[cid] = {"id": cid, "vendor_id": ven, "vendor_invoice_number": number, "invoice_date": d_ago(today, days),
                    "entity_id": ent, "requester_id": requester, "state": "awaiting coding check",
                    "lines": [{"line": n, "description": desc, "nature": nature, "amount": amount,
                               "useful_life_years": life, "asset_reference": ref, "coded_to": acct}
                              for n, (desc, nature, amount, life, ref, acct) in enumerate(lines, start=1)],
                    "net": round(sum(x[2] for x in lines), 2)}
    return {"gl_capital_invoices": out}
