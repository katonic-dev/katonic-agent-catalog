"""Procurement: Tenders with lots and award criteria, bids, evaluators' marks, suppliers, the debarment list and contracts. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "procurement"
TITLE = "Procurement"
LINE = "Tenders with lots and award criteria, bids, evaluators' marks, suppliers, the debarment list and contracts."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
