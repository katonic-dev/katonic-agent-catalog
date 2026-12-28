"""Control testing system, the base. The control testing system: the control library, each control with its owner and how
often it runs. The base holds the controls; each agent's part registers its own operations on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_controls import SET
from .shared import parts_of

KEY = "controls"
TITLE = "Control testing system"
LINE = (
    "The control testing system: the control library, each control with its owner and how often it runs.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The control testing system of the simulated company. It holds the control library, each control with "
        "its owner and how often it runs, and beside it the records each agent reads, under "
        "added_by_the_company with every rule measured. The saves are drafts for a named person. A "
        "remediation action is moved, closed or escalated and a control issue raised only by an operation marked "
        "(change), in the name of a member of staff: get_controls_authority_rules says who decides. No operation "
        "passes or fails a control, accepts evidence or sends a reminder."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/controls", "list_controls", "List the controls",
         "List the controls the control testing system holds, each with these fields: id, title, owner_id, frequency. No filter. "
         "It reads only.")
    def list_controls():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} controls.")

    @reg(app, "get", "/controls/{control_id}", "get_control", "Get one control",
         "Read one control with these fields: id, title, owner_id, frequency. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_control(control_id: str = Path(..., description="The control id, for example RXC-1.")):
        record = d().get(SET, {}).get(control_id.strip().upper())
        if record is None:
            raise not_found("control", control_id.strip().upper(),
                            "The controls are RXC-1 to RXC-17.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
