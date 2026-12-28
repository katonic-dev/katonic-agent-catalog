"""Receivables, part 3: the budget lines BUD-<cost centre>-<period> with their account lines, actuals at the month's close,
explanation parts, stop overrides and revision memos, and the budget rules BV-1 to BV-7.

Cases (agent 3): CC-115, CC-117, CC-109, CC-123 and CC-105 for the last month closed: the month
before the company's month, or the one before that while its close is still open (the first five working days).
Plain: the budget line of every other cost centre, CC-101 to CC-130, for that month, each line
within the threshold and no explanation held. No other month's budget line is held. The budget holder recorded on a line is
the manager the cost centre's commentary goes to.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at
from .seed_ledger_close import period_whose_window_holds
from .seed_ledger_intercompany import month_back
from .seed_ledger_journals import month_name
from .seed_registry import DEPARTMENTS

# cost centre -> budget holder, lines: (account, budget, action, actual, parts, override), unbudgeted actuals, memos
# a part: (kind, amount, what it says, the record it rests on, who recorded it); in what it says, {month} is the line's
# month, {mon} its first three letters and {next} the month after it
CASES = {
    "CC-115": ("EMP-3033", [
        ("6100", 84000.00, "warn", 86100.00, [], None),
        ("6150", 12000.00, "warn", 19800.00, [
            ("volume", 4800.00, "160 extra agency hours at USD 30.00 for a rush order", "agency hours report AH-1031", "EMP-3033"),
            ("price", 1800.00, "agency rate from USD 28.50 to USD 30.00 an hour on 1,200 hours",
             "Radley Recruitment rate letter RR-2026-09", "EMP-3033")], None),
        ("6200", 40000.00, "warn", 40000.00, [], None),
        ("6300", 9500.00, "warn", 9120.00, [], None),
        ("6400", 30000.00, "warn", 33000.00, [], None),
        ("6450", 18000.00, "warn", 14940.00, [
            ("accrual", -3060.00, "{month} loads not accrued before the lock",
             "Fenwick Freight statement of loads FF-SL-1031", "EMP-3013")], None),
    ], [], []),
    "CC-117": ("EMP-3036", [
        ("6100", 41000.00, "warn", 40180.00, [], None),
        ("6150", 5000.00, "warn", 7000.00, [], None),
        ("6350", 26000.00, "warn", 31240.00, [
            ("price", 2640.00, "diesel from USD 1.30 to USD 1.42 a litre on 22,000 litres", "Cleeve Fuel Cards statement CFC-1026",
             "EMP-3036"),
            ("volume", 2600.00, "2,000 litres over the 20,000 budgeted at USD 1.30", "Cleeve Fuel Cards statement CFC-1026",
             "EMP-3036")], None),
        ("6400", 8000.00, "warn", 11350.00, [
            ("timing", 2400.00, "six tyres brought forward from {next}", "Barrowfield Tyres invoice BT-8812", "EMP-3036"),
            ("price", 950.00, "labour rate rise", "Tolland Machine Services rate notice TMS-2026-10", "EMP-3036")], None),
        ("6500", 22500.00, "ignore", 25100.00, [], None),
    ], [], []),
    "CC-109": ("EMP-3024", [
        ("5000", 210000.00, "warn", 228900.00, [], None),
        ("6300", 22000.00, "warn", 24860.00, [
            ("price", 1540.00, "tariff rise from 1 {mon}", "Northgate Power and Water notice NPW-T26", "EMP-3024")], None),
        ("6400", 15000.00, "stop", 21600.00, [
            ("volume", 6600.00, "emergency repair of the press 3 hydraulic unit", "Tolland Machine Services invoice TMS-44102",
             "EMP-3024")], {"recorded_by": "EMP-3024", "days_ago": 41, "time": "09:15", "reference": "OVR-109-6400"}),
        ("6800", 15204.10, "warn", 15204.10, [], None),
    ], [], []),
    "CC-123": ("EMP-3046", [
        ("5000", 40000.00, "warn", 58800.00, [
            ("volume", 6800.00, "two extra school installations", "job sheets IJ-2210 and IJ-2211", "EMP-3046")], None),
        ("6100", 96000.00, "warn", 97440.00, [], None),
        ("6350", 7500.00, "warn", 6600.00, [], None),
        ("6500", 9000.00, "warn", 9000.00, [], None),
    ], [], [{"id": "RM-CC123-1016", "account": "5000", "new_budget": 52000.00, "approved_by": "EMP-3002", "days_ago": 45,
             "entered_on_the_budget_line": False}]),
    "CC-105": ("EMP-3018", [
        ("6100", 38000.00, "warn", 38950.00, [], None),
        ("6400", 4000.00, "warn", 6200.00, [
            ("volume", 2200.00, "two failed server disks replaced", "Ingleby IT Services invoice IIT-5530", "EMP-3018")], None),
        ("6550", 118640.00, "warn", 118640.00, [], None),
    ], [("6900", 1480.00)], []),
}


def build_budgets(today: date) -> dict:
    back = 2 if period_whose_window_holds(today) == month_back(today, 1) else 1
    period = month_back(today, back)
    month = month_name(period)
    said = {"month": month, "mon": month[:3], "next": month_name(month_back(today, back - 1))}
    heads = {}
    for dep, _, _, cc1, cc2, head in DEPARTMENTS:
        heads[cc1[0]] = head
        heads[cc2[0]] = head
    out = {}
    for n in range(101, 131):
        cc = f"CC-{n}"
        bid = f"BUD-{cc}-{period}"
        if cc in CASES:
            holder, lines, unbudgeted, memos = CASES[cc]
        else:
            holder = heads.get(cc)
            base = 20000.00 + (n - 100) * 1250.00
            lines = [("6100", base, "warn", round(base * (1 + ((n % 5) - 2) / 100), 2), [], None),
                     ("6300", 4000.00 + (n % 4) * 500.00, "warn", 4000.00 + (n % 4) * 500.00 - (n % 3) * 120.00, [], None),
                     ("6400", 6000.00, "warn", round(6000.00 * (1 + ((n % 7) - 3) / 100), 2), [], None)]
            unbudgeted, memos = [], []
        rec_lines = []
        for acct, budget, action, actual, parts, override in lines:
            rec_lines.append({
                "account": acct, "budget": budget, "action": action, "actual": actual,
                "parts": [{"kind": k, "amount": a, "what_it_says": w.format(**said), "record": r, "recorded_by": by}
                          for k, a, w, r, by in parts],
                "stop_override": ({"reference": override["reference"], "recorded_by": override["recorded_by"],
                                   "recorded_at": at(today, override["days_ago"], override["time"])} if override else None)})
        out[bid] = {"id": bid, "cost_centre_id": cc, "period": period, "budget_holder_id": holder, "lines": rec_lines,
                    "unbudgeted_actuals": [{"account": a, "actual": x} for a, x in unbudgeted],
                    "revision_memos": [{"id": m["id"], "account": m["account"], "new_budget": m["new_budget"],
                                        "approved_by": m["approved_by"], "approved_at": at(today, m["days_ago"], "14:30"),
                                        "entered_on_the_budget_line": m["entered_on_the_budget_line"]} for m in memos]}
    return {"ar_budgets": out}
