"""Customs: Import declarations with their documents, the tariff and origin rules, free zone stock, and the customer service guide. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "customs"
TITLE = "Customs"
LINE = "Import declarations with their documents, the tariff and origin rules, free zone stock, and the customer service guide."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
