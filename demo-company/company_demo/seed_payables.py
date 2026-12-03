"""Seed of the payables system: purchase orders, goods receipts and vendor invoices with AP-1 to AP-9
(seed_payables_invoices), vendor bank details and bank change requests with VB-1 to VB-9 (seed_payables_bank), expense
claims with the expense policy EX-1 to EX-8 (seed_payables_expenses), and payment runs with RN-1 to RN-7
(seed_payables_runs), the payment record with DP-1 to DP-6 (seed_payables_duplicates), and the tax invoices with TX-1 to TX-6
(seed_payables_tax). This file joins the
parts."""

from __future__ import annotations

import json
from datetime import date

from . import seed_payables_bank as bank
from . import seed_payables_duplicates as duplicates
from . import seed_payables_expenses as expenses
from . import seed_payables_invoices as invoices
from . import seed_payables_procurement as procurement_orders
from . import seed_payables_runs as runs
from . import seed_payables_tax as tax


def build_payables(today: date) -> dict:
    data = {**invoices.build_invoices(today), **bank.build_bank(today), **expenses.build_expenses(today),
            **runs.build_runs(today), **duplicates.build_duplicates(today),
            **tax.build_tax(today)}
    for name, records in procurement_orders.build_orders(today).items():  # procurement's orders, receipts, invoices
        data.setdefault(name, {}).update(records)
    return json.loads(json.dumps(data))  # no record shares an object with another


def counts(d: dict) -> dict:
    return {"vendor invoices": len(d.get("ap_invoices", {})),
            "open bank change requests": sum(1 for r in d.get("ap_bank_change_requests", {}).values() if r.get("state") == "open"),
            "expense claims submitted": sum(1 for c in d.get("ap_expense_claims", {}).values() if c.get("state") == "submitted"),
            "payment runs proposed": sum(1 for r in d.get("ap_payment_runs", {}).values() if r.get("state") == "proposed")}


EVENTS = {"vendor-invoice": invoices.vendor_invoice, "bank-change-request": bank.bank_change_request,
          "expense-claim": expenses.expense_claim}
