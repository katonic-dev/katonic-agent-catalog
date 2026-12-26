"""Reporting and metrics, the decisions part: the changes a member of staff makes in this system, and the rules of who
decides. The helper of every change is decisions.py.
"""

from ..common import Ctx
from ..seed_reporting_decisions import SET
from .decisions import authority_read


def install(app, ctx: Ctx):
    st = ctx.store
    authority_read(app, st, "reporting", SET)
