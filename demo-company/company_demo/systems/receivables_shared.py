"""Small pieces the parts of the receivables system share: a date some months on, and the late payments of a customer
in the 12 months up to a day (CR-3, which the collections score counts as well)."""

from __future__ import annotations

from datetime import date

from ..seed_common import days_between


def add_months(iso: str, months: int) -> str:
    day = date.fromisoformat(iso[:10])
    y, m = day.year, day.month + months
    while m > 12:
        m -= 12
        y += 1
    last = [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return date(y, m, min(day.day, last)).isoformat()


def late_payments(d: dict, customer_id: str, day: str) -> list[dict]:
    """Invoices and payment history lines paid in the 12 months up to the day (paid on the day back to 364 days before it,
    before the day itself for a list of an earlier day) one day or more after their due date (CR-3)."""
    out = []
    for inv in d.get("ar_invoices", {}).values():
        if inv["customer_id"] != customer_id or inv.get("kind") != "invoice" or not inv.get("paid_on"):
            continue
        p = inv["paid_on"]
        if p <= day and days_between(p, day) <= 364 and p > inv["due_date"]:
            out.append({"record": inv["id"], "due_date": inv["due_date"], "paid_on": p,
                        "days_late": days_between(inv["due_date"], p)})
    for h in d.get("ar_history", {}).values():
        if h["customer_id"] != customer_id:
            continue
        p = h["paid_on"]
        if p <= day and days_between(p, day) <= 364 and p > h["due_date"]:
            out.append({"record": h["id"], "due_date": h["due_date"], "paid_on": p,
                        "days_late": days_between(h["due_date"], p)})
    return sorted(out, key=lambda x: x["paid_on"], reverse=True)
