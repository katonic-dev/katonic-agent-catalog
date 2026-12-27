"""Operations: the monitoring and backup system. The base holds what is monitored and the maintenance windows. Each
agent's part registers its own operations on the same app: alerts, availability, backup jobs, runs and restore tests.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from .shared import parts_of

KEY = "operations"
TITLE = "Operations"
LINE = ("The monitoring and backup system: what is monitored, the maintenance windows, and the alerts, availability, "
        "backup runs and restore tests the agents read.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The monitoring and backup system of the simulated company. It holds what is monitored on each configuration item "
        "and the maintenance windows with their next dates. Beside them it holds the records each agent reads, under "
        "added_by_the_company with every rule measured. The saves are drafts for a named person. A ticket is "
        "opened from an alert only by an operation marked (change), in the name of a member of staff: "
        "get_operations_authority_rules says who decides. No operation silences an alert, starts a backup or restores "
        "anything."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/maintenance-windows", "list_maintenance_windows", "List the maintenance windows",
         "List the maintenance windows: id, name, hours, the next four dates, the services each is for and what it may be "
         "used for. No filter. It reads only.")
    def list_maintenance_windows():
        items = list(d().get("op_windows", {}).values())
        return listing(items, sentence=f"The company keeps {len(items)} maintenance windows.")

    @reg(app, "get", "/maintenance-windows/{window_id}", "get_maintenance_window", "Get one maintenance window",
         "Read one maintenance window: id, name, hours, the next four dates, the services it is for and what it may be used "
         "for. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_maintenance_window(window_id: str = Path(..., description="The window id, for example MW-1.")):
        w = d().get("op_windows", {}).get(window_id.strip().upper())
        if w is None:
            raise not_found("maintenance window", window_id.strip().upper(), "The windows are MW-1 to MW-4.")
        return dict(w)

    @reg(app, "get", "/monitored", "list_monitored_items", "List what is monitored",
         "List the configuration items that are monitored, each with what it is watched for. The configuration items "
         "themselves are in the service desk system. No filter. It reads only.")
    def list_monitored_items():
        items = list(d().get("op_monitored", []))
        return listing(items, sentence=f"{len(items)} configuration items are monitored.")

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
