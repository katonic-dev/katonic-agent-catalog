"""Ledger, part 8: the cash forecast inputs CFW-<Monday>, one for each Monday a forecast was asked for, and the cash
forecast rules FC-1 to FC-7 (Cash Forecast Preparation).

A forecast input holds the Monday it starts, the cash held across the group's bank accounts at its start, the minimum
cash balance, each customer's average days late as the receivables system gave it, and the items: the open customer
invoices (with any dispute), the open vendor invoices and the payment calendar's dated payments (payroll, tax, rent and
the loan), each with its id, who it is with, its due date (or none) and its amount.

Cases, for the Monday of the company date's week and the three Mondays before it: the company's week (every week above
the minimum, a disputed invoice left out), one week before (a tax payment takes week 3 below the minimum), two weeks before
(a customer invoice with no due date: cannot tell) and three weeks before (a week closing exactly at the minimum, which is
not below it). No other Monday's input is held.
"""

from __future__ import annotations

from datetime import date, timedelta

FC_RULES = [
    ("FC-1", "The cash forecast runs 13 weeks of seven days from the day it starts, the first day of a working week. "
             "Week 1 opens with the cash held across the group's bank accounts at the start; each week opens with the week "
             "before's closing balance. An item due after week 13 is left out."),
    ("FC-2", "A customer invoice is counted in the week of its due date plus the customer's average days late, as the "
             "receivables system gives them."),
    ("FC-3", "A customer invoice the customer disputes is left out of every week."),
    ("FC-4", "A vendor invoice is counted in the week of its due date."),
    ("FC-5", "Payroll, tax, rent and loan payments are counted in the week of the date the payment calendar gives."),
    ("FC-6", "A week whose closing balance is below the minimum cash balance of USD 250,000.00 is named. A closing balance of "
             "exactly USD 250,000.00 is not below it."),
    ("FC-7", "An item with no due date cannot be placed in a week: it is listed apart and left out of every week, and the "
             "forecast cannot tell that week's cash."),
]

DAYS_LATE = {"CUS-601": 4, "CUS-602": 9, "CUS-604": 0, "CUS-605": 12, "CUS-609": 6, "CUS-610": 3}
CUSTOMERS = ["CUS-601", "CUS-602", "CUS-604", "CUS-605", "CUS-609"]
VENDORS = ["VEN-501", "VEN-503", "VEN-504", "VEN-511", "VEN-519"]


def monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _items(k: int) -> list[tuple]:
    """The base items of the forecast that starts k weeks before the company's week: (id, kind, with, day offset or None,
    amount, disputed). The day offset counts days from the Monday it starts."""
    out = []
    n = 1
    for w in range(13):
        cus = CUSTOMERS[w % len(CUSTOMERS)]
        due = 7 * w + 2 - DAYS_LATE[cus]
        out.append((f"CFI-{k}{n:03d}", "customer invoice", cus, due, 182000.00 + 1500.00 * w, False))
        n += 1
        ven = VENDORS[w % len(VENDORS)]
        out.append((f"CFI-{k}{n:03d}", "vendor invoice", ven, 7 * w + 3, 118000.00 + 800.00 * w, False))
        n += 1
        if w % 4 == 0:
            out.append((f"CFI-{k}{n:03d}", "rent", "VEN-522", 7 * w + 1, 45000.00, False))
            n += 1
        if w % 4 == 3:
            out.append((f"CFI-{k}{n:03d}", "payroll", None, 7 * w + 4, 96000.00, False))
            n += 1
    return out


# k -> (opening, extra items)
CASES = {
    0: (410000.00, [("CFI-0901", "customer invoice", "CUS-603", 9, 22400.00, True)]),
    1: (395000.00, [("CFI-1901", "tax", None, 16, 335000.00, False)]),
    2: (402000.00, [("CFI-2901", "customer invoice", "CUS-610", None, 48000.00, False)]),
    3: (310000.00, [("CFI-3901", "loan", None, 3, 79000.00, False)]),
}


def build_cash(today: date) -> dict:
    out = {}
    this_monday = monday_of(today)
    for k, (opening, extra) in CASES.items():
        start = this_monday - timedelta(weeks=k)
        items = []
        for iid, kind, who, offset, amount, disputed in _items(k) + extra:
            items.append({"id": iid, "kind": kind, "with": who,
                          "due_date": (start + timedelta(days=offset)).isoformat() if offset is not None else None,
                          "amount": amount, "disputed": disputed})
        fid = f"CFW-{start.isoformat()}"
        out[fid] = {"id": fid, "week_starting": start.isoformat(), "opening_cash": opening,
                    "minimum_cash": 250000.00, "average_days_late": dict(DAYS_LATE), "items": items}
    return {"gl_cash_forecasts": out}
