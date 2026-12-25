"""The hydrocarbons system's production deferment records: for each closed month of the Tolland Deep field, the planned
and actual oil production and the production loss records, each with its well, start, hours, barrels lost and cause
code; the cause code library with each code planned or unplanned; and the deferment rules PDR-1 to PDR-4.

Every date is built from the company date. The right answers in scenarios/hydrocarbons.*.md are written for 2026-11-30,
when the last closed month is October 2026.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_integrity import add_months

# The field's oil for each closed month, by months back: the fiscal export meter's total, which the allocations share out.
FIELD_OIL_BBL = {1: 300000, 2: 290000, 3: 310000, 4: 280000}
TOLERANCE_PERCENT = 2

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")

CAUSE_CODES = [
    ("PM", "planned maintenance", "planned"),
    ("SD", "planned shutdown", "planned"),
    ("EF", "equipment failure", "unplanned"),
    ("PU", "process upset", "unplanned"),
    ("EX", "export constraint", "unplanned"),
]

DEFERMENT_RULES = [
    ("PDR-1", "Losses by cause", "Every production loss record of the month is counted under its cause code, and the code "
                                 "library says whether the cause is planned or unplanned."),
    ("PDR-2", "Reconciliation", "The month's deferment is the planned production less the actual production. The loss "
                                "records explain it when their sum is within 2% of the planned production of it; exactly 2% "
                                "is within the tolerance."),
    ("PDR-3", "Uptime", "Facility uptime is the hours of the month less the hours of losses with no well named (the whole "
                        "installation down), as a share of the hours of the month."),
    ("PDR-4", "Cause codes", "A loss record with no cause code, or a code not in the library, cannot be counted as planned "
                             "or unplanned."),
]


def month(today: date, back: int) -> tuple[str, str, date, int]:
    first = add_months(today.replace(day=1), -back)
    days = (add_months(first, 1) - first).days
    return f"{first.year}-{first.month:02d}", f"{MONTHS[first.month - 1]} {first.year}", first, days


def deferments(today: date) -> dict:
    out = {}

    def add(back, plan, losses):
        pid, words, first, days = month(today, back)
        records = [{"loss": lid, "well": well, "started_at": (first + timedelta(days=day)).isoformat() + "T" + clock,
                    "hours": hours, "oil_bbl": bbl, "cause_code": code, "note": note}
                   for lid, well, day, clock, hours, bbl, code, note in losses]
        out[pid] = {"id": pid, "period": words, "field": "Tolland Deep", "days_in_month": days, "planned_oil_bbl": plan,
                    "actual_oil_bbl": FIELD_OIL_BBL[back], "losses": records}

    # No well loses more than its test rate gives in the hours it is down, and the installation no more than its wells.
    add(1, 310000,
        [("DFL-1501", "TA-07", 3, "04:20", 20, 1500, "EF", "the well tripped on a failed downhole safety valve signal"),
         ("DFL-1502", None, 11, "14:05", 6, 2300, "EF", "export pump P-201 seal failure stopped the export"),
         ("DFL-1503", "TA-03", 17, "07:00", 30, 5000, "PM", "wireline work on the well"),
         ("DFL-1504", "TA-05", 24, "22:40", 12, 1200, "PU", "separator level upset")])
    add(2, 300000,
        [("DFL-1511", "TA-09", 5, "09:00", 36, 1000, "PM", "scale treatment of the well"),
         ("DFL-1512", None, 19, "02:10", 8, 3000, "EX", "the export pipeline was held by the terminal")])
    add(3, 335000,
        [("DFL-1521", None, 9, "06:00", 48, 12000, "SD", "planned shutdown of the gas compressor train"),
         ("DFL-1522", "TA-07", 22, "15:30", 30, 2400, "EF", "the well's choke actuator failed")])
    add(4, 284000,
        [("DFL-1531", "TA-05", 7, "11:00", 16, 2000, "PU", "slugging in the flowline"),
         ("DFL-1532", "TA-03", 20, "08:30", 10, 2000, None, "the well was shut in; no cause was recorded")])
    return out


def build(today: date) -> dict:
    return {
        "hc_deferments": deferments(today),
        "hc_cause_codes": {c: {"code": c, "title": t, "class": k} for c, t, k in CAUSE_CODES},
        "hc_deferment_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in DEFERMENT_RULES},
    }
