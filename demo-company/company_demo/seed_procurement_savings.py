"""Procurement, part 7: the savings claims SAV-8601 upward of Savings Tracker Check, recorded in the four months before
the company's month (July, August, September and October 2026 on 30 Nov 2026) against purchase orders the payables records
hold, none raised after the claim's month, and the rules SK-1 to SK-6.
"""

from __future__ import annotations

from datetime import date

from .seed_ledger_days import month_back


RULES = [
    ("SK-1", "A saving is claimed in the month the buyer records it, against one purchase order line."),
    ("SK-2", "The saving an order supports is the baseline unit price less the order line's unit price, times the order "
             "line's quantity."),
    ("SK-3", "A claim at or under the saving its order supports is supported; a claim exactly equal to it is supported. A "
             "claim above it is overstated, by the difference."),
    ("SK-4", "A claim that names no purchase order, an order the system does not hold, or an order to a supplier other "
             "than the claim's has no order behind it."),
    ("SK-5", "A claim with no baseline price recorded cannot be told."),
    ("SK-6", "A month's savings are checked once the month has ended."),
]


# id, months before the company's month, claimed by, vendor, purchase order (None: none named), order line, baseline unit price (None: not
# recorded), where the baseline comes from, amount claimed
SAVINGS = [
    ("SAV-8601", 4, "EMP-3021", "VEN-504", "PO-7140", 1, 6.50, "the last price paid, 6.50 a casting in 2025",
     150.00),
    ("SAV-8602", 4, "EMP-3022", "VEN-501", "PO-7145", 3, 50.00, "the last price paid, 50.00 a sheet in 2025", 180.00),
    ("SAV-8603", 4, "EMP-3302", "VEN-507", "PO-7141", 1, 0.90, "the lowest other quote, 0.90 a carton", 100.00),
    ("SAV-8611", 3, "EMP-3021", "VEN-511", "PO-7142", 1, 40.00, "the last price paid, 40.00 a contactor", 120.00),
    ("SAV-8612", 3, "EMP-3302", "VEN-537", "PO-7143", 4, None, "a quote from another supplier, not kept", 90.00),
    ("SAV-8621", 2, "EMP-3022", "VEN-512", "PO-7103", 1, 16.00, "the last price paid, 16.00 a bracket", 200.00),
    ("SAV-8622", 2, "EMP-3021", "VEN-506", "PO-7121", 1, 50000.00, "the first quote, USD 50,000.00", 2500.00),
    ("SAV-8631", 1, "EMP-3021", "VEN-502", "PO-7160", 1, 0.45, "the last price paid, 0.45 a bolt", 600.00),
    ("SAV-8632", 1, "EMP-3302", "VEN-528", None, None, None, "a rate agreed by telephone for data lines", 1200.00),
    ("SAV-8633", 1, "EMP-3022", "VEN-510", "PO-7164", 1, 430.00, "the last price paid, 430.00 a tyre", 960.00),
]


def savings(today: date) -> dict:
    out = {}
    for sid, back, by, vendor, po, line, base, source, amount in SAVINGS:
        out[sid] = {"id": sid, "month": month_back(today, back), "claimed_by": by, "vendor_id": vendor, "po_id": po, "po_line": line,
                    "baseline_unit_price": base, "baseline_source": source, "claimed_amount": amount}
    return out


def build_savings(today: date) -> dict:
    return {"pc_rules": {rid: {"id": rid, "text": text} for rid, text in RULES}, "pc_savings_claims": savings(today),
            "pc_savings_checks": {}}


def counts(d: dict) -> dict:
    return {"savings claims held": len(d.get("pc_savings_claims", {}))}
