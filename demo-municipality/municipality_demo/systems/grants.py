"""Grants: The community and environment grant fund, its rounds, applications, criteria and grant reports owed. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "grants"
TITLE = "Grants"
LINE = "The community and environment grant fund, its rounds, applications, criteria and grant reports owed."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
