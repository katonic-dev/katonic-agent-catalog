"""Revenue: Coverage, prior authorisation requests and payer rules, claims and claim responses, coding queries, patient bills and letters. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "revenue"
TITLE = "Revenue"
LINE = "Coverage, prior authorisation requests and payer rules, claims and claim responses, coding queries, patient bills and letters."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
