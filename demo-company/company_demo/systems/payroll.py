"""Payroll: Pay elements, payroll changes, payslips, variable pay and overtime. A stub until its group builds it."""

from __future__ import annotations

from ..common import Ctx, make_subapp

KEY = "payroll"
TITLE = "Payroll"
LINE = "Pay elements, payroll changes, payslips, variable pay and overtime."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=LINE)
    return app
