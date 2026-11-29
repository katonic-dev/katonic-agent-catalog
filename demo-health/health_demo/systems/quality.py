"""Quality: Incident reports, audit samples and standards, credentialing files and privileges rules, and the patient and staff guide. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "quality"
TITLE = "Quality"
LINE = "Incident reports, audit samples and standards, credentialing files and privileges rules, and the patient and staff guide."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
