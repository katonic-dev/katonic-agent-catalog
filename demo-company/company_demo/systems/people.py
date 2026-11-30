"""People: Requisitions, candidates, offers, onboarding, leave, time sheets, probation reviews, grievances, leavers and the employee handbook. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "people"
TITLE = "People"
LINE = "Requisitions, candidates, offers, onboarding, leave, time sheets, probation reviews, grievances, leavers and the employee handbook."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
