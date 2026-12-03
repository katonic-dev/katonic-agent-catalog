"""Seed of the freight arm's cycle counts (Warehouse Cycle Count Review): a count of part of a distribution centre's stock,
each line with its book quantity, the quantity counted, any recount and the unit value. The rules WC-1 to WC-6. CYC-7601 to
CYC-7605 are the cases; CYC-7699 is never held.

Every date is counted from the operator date: each count was taken the day before it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

WAREHOUSE_MANAGER = "the warehouse manager"
TOLERANCE_UNITS = 1
TOLERANCE_PER_CENT = 2

COUNT_RULES = [
    ("WC-1", "A line's variance is the quantity counted minus the book quantity, both ways, and its value is the variance "
             "times the unit value."),
    ("WC-2", f"A line's tolerance is the higher of {TOLERANCE_UNITS} unit and {TOLERANCE_PER_CENT}% of its book quantity. A "
             "variance exactly at the tolerance is within it."),
    ("WC-3", "Where a line was recounted, the recount stands in place of the first count."),
    ("WC-4", "A line short or over by more than its tolerance is a variance over tolerance, short or surplus."),
    ("WC-5", "An item counted that the book stock does not hold has no book quantity to compare: it is not on the book."),
    ("WC-6", "A line with no quantity counted cannot be compared: the records give no answer."),
]


def _line(sku, description, bin_, unit, book, counted, unit_value, recount=None):
    return {"sku": sku, "description": description, "bin": bin_, "unit": unit, "book_quantity": book,
            "counted_quantity": counted, "recount_quantity": recount, "unit_value": unit_value}


def _count(t, cid, area, team, lines):
    return {"id": cid, "state": "counted", "site_id": "DEP-59", "area": area, "counted_on": d_ago(t, 1), "counted_by": team,
            "lines": lines}


def cycle_counts(t: date) -> dict:
    out = [
        _count(t, "CYC-7601", "aisle B", "the night shift count team", [
            _line("SKU-30411", "garden hose reels", "B-01-2", "cartons", 60, 60, 18.5),
            _line("SKU-30412", "patio heaters", "B-02-1", "cartons", 50, 49, 64.0),
            _line("SKU-30415", "outdoor lanterns", "B-03-4", "cartons", 120, 112, 9.25, recount=119),
            _line("SKU-30418", "plant pots, large", "B-04-1", "pallets", 200, 197, 31.0),
        ]),
        _count(t, "CYC-7602", "aisle C", "the night shift count team", [
            _line("SKU-30520", "bathroom tiles", "C-01-1", "boxes", 80, 72, 22.0),
            _line("SKU-30521", "tile adhesive", "C-01-3", "tubs", 150, 149, 7.5),
        ]),
        _count(t, "CYC-7603", "aisle D", "the day shift count team", [
            _line("SKU-30610", "desk lamps", "D-02-2", "cartons", 40, 46, 15.0),
            _line("SKU-30611", "office chairs", "D-03-1", "cartons", 25, 25, 89.0),
        ]),
        _count(t, "CYC-7604", "aisle E", "the day shift count team", [
            _line("SKU-30705", "cordless drills", "E-01-1", "cartons", 30, 30, 54.0),
            _line("SKU-30799", "drill bit sets", "E-01-5", "cartons", None, 12, 11.0),
        ]),
        _count(t, "CYC-7605", "aisle F", "the night shift count team", [
            _line("SKU-30810", "kitchen scales", "F-02-1", "cartons", 45, 45, 12.0),
            _line("SKU-30812", "toasters", "F-02-3", "cartons", 70, None, 19.0),
        ]),
    ]
    return {x["id"]: x for x in out}


def build_counts(t: date) -> dict:
    return {"fr_cycle_counts": cycle_counts(t),
            "fr_count_rules": {rid: {"id": rid, "text": text} for rid, text in COUNT_RULES}}
