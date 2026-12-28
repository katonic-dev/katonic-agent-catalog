"""Security incident register, the base. The security incident register: the severity levels an incident is given, each
with what it means. The base holds the severity levels; each agent's part registers its own operations on the same
app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_incidents import SET
from .shared import parts_of

KEY = "incidents"
TITLE = "Security incident register"
LINE = (
    "The security incident register: the severity levels an incident is given, each with what it means.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The security incident register of the simulated company. It holds the severity levels an incident is "
        "given. Beside them it holds the incidents each agent reads, under added_by_the_company with every "
        "rule measured. The saves are drafts for a named person. A severity is set and an incident closed "
        "only by an operation marked (change), in the name of a member of staff: get_incidents_authority_rules says "
        "who decides. No operation writes to anyone."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/severity-levels", "list_severity_levels", "List the severity levels",
         "List the severity levels the security incident register system holds, each with these fields: id, name, meaning. No filter. "
         "It reads only.")
    def list_severity_levels():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} severity levels.")

    @reg(app, "get", "/severity-levels/{severity_level_id}", "get_severity_level", "Get one severity level",
         "Read one severity level with these fields: id, name, meaning. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_severity_level(severity_level_id: str = Path(..., description="The severity level id, for example SESV-1.")):
        record = d().get(SET, {}).get(severity_level_id.strip().upper())
        if record is None:
            raise not_found("severity level", severity_level_id.strip().upper(),
                            "The severity levels are SESV-1 to SESV-4.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
