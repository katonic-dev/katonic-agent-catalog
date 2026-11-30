"""Receivables: Customer invoices and payments, credit limits, dunning letters, and budgets against actuals. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "receivables"
TITLE = "Receivables"
LINE = "Customer invoices and payments, credit limits, dunning letters, and budgets against actuals."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
