"""Ledger: The chart of accounts, journals, bank statements and reconciliation, intercompany balances, the close checklist and the finance policy. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "ledger"
TITLE = "Ledger"
LINE = "The chart of accounts, journals, bank statements and reconciliation, intercompany balances, the close checklist and the finance policy."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
