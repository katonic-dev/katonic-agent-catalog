"""Payables, part 4: payment runs with their payments, the treasury's cash records, and the run rules RN-1 to RN-7.

Cases (finance/spec/01-payables.md, agent 4): the runs PR-<date> for the days 11, 6 and 4 before the company date
(released) and 1 and 3 days after it (proposed). A date with no run proposed is not held. The invoices of the runs are in
seed_payables_invoices. Payment Run Review starts on the clock; there is no arrival.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

RN_RULES = [
    ("RN-1", "A payment pays approved invoices only, each with its due date. The payment's amount is its invoices' gross less "
             "any discount taken. A due date is not moved for a weekend."),
    ("RN-2", "Where the vendor's terms give a discount, it is taken when the run date is on or before the last discount date "
             "(the invoice date plus 10 calendar days). A run on the last discount date takes it. A run after it misses it, "
             "and the amount missed is named."),
    ("RN-3", "A vendor with a bank detail change applied in the 30 days up to and including the run date, or with a change "
             "request submitted on or before the run date and not yet decided, is named as a control point. A change applied "
             "30 days before the run counts; 31 days does not."),
    ("RN-4", "Each payment is at most USD 250,000.00 under the finance controller's AL-7. A payment above also needs the chief "
             "financial officer (AL-6); the amount over is named. A payment of exactly USD 250,000.00 is within."),
    ("RN-5", "A vendor invoice number that appears twice in the run for the same vendor, or on an invoice of the same vendor "
             "paid in a run in the 90 days before, is a duplicate, named as a control point."),
    ("RN-6", "The run total is at most the cash available on the run date. Equal meets the rule. Where both the treasury's "
             "forecast and the bank's balance are held and they fall on different sides of the run total, both stand."),
    ("RN-7", "These rules cover payments of approved invoices. An open credit note from a vendor in the run: the rules hold "
             "nothing on setting it against a payment, and the system gives the figures both ways."),
]

# run date (days before today; negative is ahead), proposed (day, time), released (day, time) or None, payments
# (vendor, invoices), the treasury's forecast, the bank's balance at 08:00 on the run date or None
RUNS = [
    (-1, (0, "08:00"), None, [("VEN-501", ["INV-7321"]), ("VEN-511", ["INV-7322"]), ("VEN-519", ["INV-7323"]),
                             ("VEN-504", ["INV-7324"]), ("VEN-514", ["INV-7326", "INV-7327"])], 600000.00, None),
    (-3, (0, "08:15"), None, [("VEN-503", ["INV-7328"]), ("VEN-506", ["INV-7331"]), ("VEN-520", ["INV-7332"]),
                             ("VEN-508", ["INV-7333"]), ("VEN-523", ["INV-7334"])], 150000.00, None),
    (4, (5, "08:00"), (4, "11:20"), [("VEN-526", ["INV-7335"]), ("VEN-513", ["INV-7336"]), ("VEN-525", ["INV-7337"])],
     400000.00, None),
    (6, (7, "08:00"), (6, "10:45"), [("VEN-512", ["INV-7311"]), ("VEN-521", ["INV-7314"]), ("VEN-502", ["INV-7338"]),
                                    ("VEN-522", ["INV-7339"])], 180000.00, 158000.00),
    (11, (12, "08:00"), (11, "10:30"), [("VEN-515", ["INV-7342"]), ("VEN-510", ["INV-7344"]), ("VEN-528", ["INV-7345"])],
     95000.00, None),
]


def build_runs(today: date) -> dict:
    runs = {}
    for day, proposed, released, payments, forecast, balance in RUNS:
        rid = f"PR-{d_ago(today, day)}"
        runs[rid] = {
            "id": rid, "run_date": d_ago(today, day), "proposed_by": "EMP-3003", "proposed_at": at(today, *proposed),
            "state": "released" if released else "proposed",
            "released_by": "EMP-3002" if released else None, "released_at": at(today, *released) if released else None,
            "payments": [{"vendor_id": v, "invoice_ids": list(ids)} for v, ids in payments],
            "cash_forecast": {"amount": forecast, "account": "the payments account", "recorded_by": "EMP-3010",
                              "for_date": d_ago(today, day)},
            "bank_balance": ({"amount": balance, "account": "the payments account", "at": at(today, day, "08:00"),
                              "recorded_by": "EMP-3010"} if balance is not None else None),
        }
    return {"ap_payment_runs": runs, "ap_run_rules": {rid: {"id": rid, "text": text} for rid, text in RN_RULES}}
