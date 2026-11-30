"""Freight: Shipments and exceptions, carrier contracts and invoices, proofs of delivery and disputes, driver duty and vehicle checks. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "freight"
TITLE = "Freight"
LINE = "Shipments and exceptions, carrier contracts and invoices, proofs of delivery and disputes, driver duty and vehicle checks."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
