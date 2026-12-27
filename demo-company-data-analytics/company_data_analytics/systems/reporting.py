"""Reporting and metrics, the base. The reporting and metrics system: the dashboards and reports of the company with
their owners and view logs, the semantic model and the metric definitions, the metric time series, and the analytics
request queue. The base holds the dashboards; each agent's part registers its own operations on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_reporting import SET
from .shared import parts_of

KEY = "reporting"
TITLE = "Reporting and metrics"
LINE = (
    "The reporting and metrics system: the dashboards and reports of the company with their owners and "
    "view logs, the semantic model and the metric definitions, the metric time series, and the analytics "
    "request queue.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The reporting and metrics system of the simulated company. It holds the dashboards and reports, each "
        "with its owner. Beside them it holds the records each agent reads, under added_by_the_company with every "
        "rule measured. The saves are drafts for a named person. A dashboard is retired only by an operation "
        "marked (change), in the name of a member of staff: get_reporting_authority_rules says who decides. No "
        "operation publishes or certifies a metric, sends a report or deletes a dashboard."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/dashboards", "list_dashboards", "List the dashboards",
         "List the dashboards the reporting and metrics system holds, the company's inventory of BI assets, each with these "
         "fields: id, name, owner_id (null where the inventory names no owner), reads (the ids of the tables of the "
         "warehouse it reads) and, on a dashboard that is retired, retired_on. No filter. It reads only.")
    def list_dashboards():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} dashboards.")

    @reg(app, "get", "/dashboards/{dashboard_id}", "get_dashboard", "Get one dashboard",
         "Read one dashboard with these fields: id, name, owner_id (null where the inventory names no owner), reads (the "
         "ids of the tables of the warehouse it reads) and, on a dashboard that is retired, retired_on. "
         "An id the system does not hold answers 404 with the id written "
         "out. It reads only.")
    def get_dashboard(dashboard_id: str = Path(..., description="The dashboard id, for example DTB-1.")):
        record = d().get(SET, {}).get(dashboard_id.strip().upper())
        if record is None:
            raise not_found("dashboard", dashboard_id.strip().upper(),
                            "The reporting and metrics system holds no dashboard with that id.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
