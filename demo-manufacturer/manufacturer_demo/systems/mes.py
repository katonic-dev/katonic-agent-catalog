"""MES: the company's manufacturing execution system. Each agent that works on MES records registers its operations from
a module of its own (mes_<part>.py), listed in PARTS."""

from __future__ import annotations

from ..common import Ctx, make_subapp
from . import mes_batch, mes_decisions, mes_downtime, mes_scrap, mes_shift, mes_trace

KEY = "mes"
TITLE = "MES"
LINE = ("Manufacturing execution: stoppages with their reason codes, production counts, scrap and rework, batch records, shifts and holds, and the other "
        "shop-floor records the agents read.")

PARTS: list = [mes_downtime, mes_scrap, mes_batch, mes_shift, mes_trace, mes_decisions]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The manufacturing execution system of the simulated manufacturer. It holds the stoppages of each line with their "
        "start, minutes, reason code and the operator's words, the units each work centre produced in a month with its scrap "
        "target, the scrap and rework entries, the master recipe with the batch records and raw material lots, the shifts with each line's plan and count and the "
        "quality holds on the lines, and the other shop-floor records the agents read. It reads "
        "the ERP's master data and changes none of it. For each case one read gives the whole case with every rule worked "
        "out under added_by_the_company. The saves are drafts. A change is made in the name of a member "
        "of staff: the reviewer's decision on a batch record. Nothing changes a stoppage, a count, a signature or a test result."))
    for part in PARTS:
        part.register(app, ctx)
    return app
