"""Payables, part 5: the payment record PYI-63xx, each vendor invoice paid or proposed for payment, and the duplicate
payment rules DP-1 to DP-6 (Duplicate Payment Check).

The payment record holds, for each vendor invoice that was paid or is proposed for a payment, the vendor, the vendor's
own invoice number (none where the invoice gave none), the invoice date, the entity, the amount and the state: paid, with
the day it was paid, or proposed, with the day of the payment it is proposed for. It is the payables system's own record
for this check and is apart from the vendor invoices INV-73xx.

Cases (a proposed invoice each): PYI-6301 (nothing found, with the same amount 35 days apart that DP-5 does not reach),
PYI-6311 (a duplicate already paid), PYI-6321 (a likely duplicate by the same number written another way), PYI-6331 (a
likely duplicate by the same amount and date and one by the same amount 6 days apart), PYI-6341 (no vendor invoice
number: the number checks cannot be told). PYI-6399 is not held.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead

DP_RULES = [
    ("DP-1", "A vendor invoice proposed for payment is checked against every other invoice of the same vendor in the payment "
             "record, paid or proposed."),
    ("DP-2", "The same vendor invoice number and the same amount: a duplicate."),
    ("DP-3", "The same vendor invoice number once spaces, dashes, slashes, full stops and leading zeros are taken out, and "
             "the same amount: a likely duplicate."),
    ("DP-4", "The same amount and the same invoice date under a different number: a likely duplicate."),
    ("DP-5", "The same amount under a different number, with invoice dates no more than 7 calendar days apart: a likely "
             "duplicate. Dates 8 or more calendar days apart are not."),
    ("DP-6", "An invoice with no vendor invoice number cannot be checked by its number: DP-2 and DP-3 cannot be told, and "
             "DP-4 and DP-5 are applied."),
]

# id, vendor, vendor invoice number, invoice date (days before the company date), entity, amount,
# state, paid on (days before) or proposed for (days ahead)
ITEMS = [
    ("PYI-6301", "VEN-505", "PC-1188", 6, "ENT-1", 4180.00, "proposed", -1),
    ("PYI-6302", "VEN-505", "PC-1101", 41, "ENT-1", 4180.00, "paid", 10),
    ("PYI-6303", "VEN-505", "PC-1150", 25, "ENT-1", 2300.00, "paid", 3),
    ("PYI-6311", "VEN-502", "CF-88410", 12, "ENT-1", 6512.40, "proposed", -1),
    ("PYI-6312", "VEN-502", "CF-88410", 12, "ENT-1", 6512.40, "paid", 6),
    ("PYI-6313", "VEN-502", "CF-88377", 30, "ENT-1", 1200.00, "paid", 8),
    ("PYI-6321", "VEN-511", "VEW/00731", 15, "ENT-2", 1945.00, "proposed", -3),
    ("PYI-6322", "VEN-511", "VEW-731", 15, "ENT-2", 1945.00, "paid", 4),
    ("PYI-6331", "VEN-519", "FF-55102", 9, "ENT-2", 3860.00, "proposed", -1),
    ("PYI-6332", "VEN-519", "FF-55120", 9, "ENT-2", 3860.00, "paid", 2),
    ("PYI-6333", "VEN-519", "FF-55190", 3, "ENT-2", 3860.00, "proposed", -3),
    ("PYI-6334", "VEN-519", "FF-54980", 26, "ENT-2", 3860.00, "paid", 12),
    ("PYI-6341", "VEN-536", None, 5, "ENT-3", 720.00, "proposed", -1),
    ("PYI-6342", "VEN-536", "UVH-2231", 33, "ENT-3", 640.00, "paid", 9),
]


def build_duplicates(today: date) -> dict:
    out = {}
    for pid, ven, number, days, ent, amount, state, when in ITEMS:
        out[pid] = {"id": pid, "vendor_id": ven, "vendor_invoice_number": number, "invoice_date": d_ago(today, days),
                    "entity_id": ent, "amount": amount, "state": state,
                    "paid_on": d_ago(today, when) if state == "paid" else None,
                    "proposed_for": d_ahead(today, -when) if state == "proposed" else None}
    return {"ap_payment_items": out}
