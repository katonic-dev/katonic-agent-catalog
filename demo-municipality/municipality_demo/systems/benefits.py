"""Benefits: Hardship assistance applications, the eligibility rules and the assistance already paid. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "benefits"
TITLE = "Benefits"
LINE = "Hardship assistance applications, the eligibility rules and the assistance already paid."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
