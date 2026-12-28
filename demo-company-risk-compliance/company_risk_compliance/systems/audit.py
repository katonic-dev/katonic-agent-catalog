"""Internal audit system, the base. The internal audit system: the audit universe, each auditable area with its owner.
The base holds the auditable areas; each agent's part registers its own operations on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_audit import SET
from .shared import parts_of

KEY = "audit"
TITLE = "Internal audit system"
LINE = (
    "The internal audit system: the audit universe, each auditable area with its owner.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The internal audit system of the simulated company. It holds the audit universe, each auditable area "
        "with its owner, and beside it the records each agent reads, under added_by_the_company with every "
        "rule measured. The saves are drafts for a named person. A finding is closed and a workpaper signed off "
        "only by an operation marked (change), in the name of a member of staff: get_audit_authority_rules says "
        "who decides. No operation issues a report or sets a sample."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/auditable-areas", "list_auditable_areas", "List the auditable areas",
         "List the auditable areas the internal audit system holds, each with these fields: id, name, owner_id. No filter. "
         "It reads only.")
    def list_auditable_areas():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} auditable areas.")

    @reg(app, "get", "/auditable-areas/{auditable_area_id}", "get_auditable_area", "Get one auditable area",
         "Read one auditable area with these fields: id, name, owner_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_auditable_area(auditable_area_id: str = Path(..., description="The auditable area id, for example RXA-1.")):
        record = d().get(SET, {}).get(auditable_area_id.strip().upper())
        if record is None:
            raise not_found("auditable area", auditable_area_id.strip().upper(),
                            "The auditable areas are RXA-1 to RXA-9.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
