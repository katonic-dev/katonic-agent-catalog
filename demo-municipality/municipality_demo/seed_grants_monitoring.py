"""Seed of the grants system, the monitoring part: the progress reports recipients of running grants have sent (GPR-), each
with the grant agreement it reports against (its milestones, its budget lines and the payments made). Merged in
seed_grants.build_grants.

A progress report keeps what the recipient sent: the day each milestone was done, as the recipient says, and the amount
spent on each budget line by the end of the period. The agreement keeps what the grants panel agreed. Nothing here makes,
holds back or claws back a payment.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago


def _agreement(today, aid, title, recipient, awarded, milestones, lines, payments):
    return {"id": aid, "round_id": "GRD-82", "title": title, "recipient_organisation_id": recipient,
            "amount_awarded_usd": awarded,
            "milestones": [{"id": f"M{n}", "what": what, "due_on": d_ago(today, due)}
                           for n, (what, due) in enumerate(milestones, start=1)],
            "budget_lines": [{"line": line, "agreed_usd": amount} for line, amount in lines],
            "payments": [{"instalment": n, "paid_on": d_ago(today, paid), "amount_usd": amount}
                         for n, (paid, amount) in enumerate(payments, start=1)]}


def _report(today, rid, agreement, received, period_end, done, spent):
    return {"id": rid, "received_on": d_ago(today, received), "period_end": d_ago(today, period_end),
            "agreement": agreement,
            "milestones_reported": [{"milestone": m, "done_on": d_ago(today, n)} for m, n in done],
            "spent": [{"line": line, "spent_usd": amount} for line, amount in spent]}


def report_records(today: date) -> list[dict]:
    a = lambda *x: _agreement(today, *x)  # noqa: E731
    r = lambda *x: _report(today, *x)  # noqa: E731
    return [
        # Two milestones met, the third not yet due; every line within what was agreed.
        r("GPR-8401", a("GAG-8301", "Saltmarsh dune boardwalk", "BUS-2111", 20000.0,
                        [("boardwalk route surveyed", 150), ("boardwalk built", 60), ("opening walk held", -38)],
                        [("timber and fixings", 11000.0), ("labour", 7000.0), ("signs", 2000.0)],
                        [(200, 10000.0), (55, 6000.0)]),
          12, 14, [("M1", 160), ("M2", 65)], [("timber and fixings", 10850.0), ("labour", 5200.0), ("signs", 0.0)]),
        # The second milestone is not reported though it fell due in the period; one line is spent over what was agreed.
        r("GPR-8402", a("GAG-8302", "Kiln Quarter pocket park", "BUS-2150", 16000.0,
                        [("site cleared", 120), ("planting done", 45), ("benches fitted", -30)],
                        [("site clearance", 3500.0), ("planting", 8500.0), ("benches", 4000.0)],
                        [(180, 8000.0)]),
          10, 14, [("M1", 125)], [("site clearance", 4200.0), ("planting", 2600.0), ("benches", 0.0)]),
        # The first milestone was met 12 days after it was due.
        r("GPR-8403", a("GAG-8303", "Ferry Row repair cafe tool bank", "BUS-2151", 9000.0,
                        [("tool bank fitted out", 90), ("first repair day held", 30)],
                        [("tools", 6000.0), ("shelving", 3000.0)],
                        [(150, 4500.0), (40, 3000.0)]),
          8, 14, [("M1", 78), ("M2", 32)], [("tools", 5900.0), ("shelving", 2800.0)]),
        # The second milestone is reported done on a day after the report was received.
        r("GPR-8404", a("GAG-8304", "Old Harbour heritage audio trail", "BUS-2167", 12000.0,
                        [("stories recorded", 100), ("trail published", 25)],
                        [("recording", 7000.0), ("trail app and signs", 5000.0)],
                        [(160, 6000.0), (90, 3000.0)]),
          9, 14, [("M1", 104), ("M2", 4)], [("recording", 6900.0), ("trail app and signs", 4100.0)]),
    ]


def build_monitoring(today: date) -> dict:
    return {"gr_progress_reports": {r["id"]: r for r in report_records(today)}}
