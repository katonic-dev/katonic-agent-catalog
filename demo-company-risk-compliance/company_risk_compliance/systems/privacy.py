"""Privacy and AI governance system, the base. The privacy and AI governance system: the system inventory, each system
with its owner and whether it is in use. The base holds the systems; each agent's part registers its own operations on
the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_privacy import SET
from .shared import parts_of

KEY = "privacy"
TITLE = "Privacy and AI governance system"
LINE = (
    "The privacy and AI governance system: the system inventory, each system with its owner and whether "
    "it is in use.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The privacy and AI governance system of the simulated company. It holds the system inventory, each "
        "system with its owner and whether it is in use, and beside it the records each agent reads, under "
        "added_by_the_company with every rule measured. The laws it names are simulated. The saves are drafts "
        "for a named person. An impact assessment is concluded and an AI system classified only by an operation "
        "marked (change), in the name of a member of staff: get_privacy_authority_rules says who decides. No "
        "operation approves a record of processing."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/systems", "list_systems", "List the systems",
         "List the systems the privacy and AI governance system holds, each with these fields: id, name, owner_id, status. No filter. "
         "It reads only.")
    def list_systems():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} systems.")

    @reg(app, "get", "/systems/{system_id}", "get_system", "Get one system",
         "Read one system with these fields: id, name, owner_id, status. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_system(system_id: str = Path(..., description="The system id, for example RXS-1.")):
        record = d().get(SET, {}).get(system_id.strip().upper())
        if record is None:
            raise not_found("system", system_id.strip().upper(),
                            "The systems are RXS-1 to RXS-8.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
