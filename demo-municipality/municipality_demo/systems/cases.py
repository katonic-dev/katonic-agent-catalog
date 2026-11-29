"""Cases: Residents' service requests and complaints, routing rules, service levels, replies and the service guide. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "cases"
TITLE = "Cases"
LINE = "Residents' service requests and complaints, routing rules, service levels, replies and the service guide."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
