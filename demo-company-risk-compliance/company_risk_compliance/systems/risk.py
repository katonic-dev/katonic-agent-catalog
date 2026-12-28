"""Risk system, the base. The risk system: the risk units of the company, each with its department and its head. The base
holds the risk units; each agent's part registers its own operations on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_risk import SET
from .shared import parts_of

KEY = "risk"
TITLE = "Risk system"
LINE = (
    "The risk system: the risk units of the company, each with its department and its head.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The risk system of the simulated company. It holds the risk units, each with its department and its "
        "head, and beside them the records each agent reads, under added_by_the_company with every rule "
        "measured. The saves are drafts for a named person. A regulator notification is decided and the ratings of "
        "a self-assessment set only by an operation marked (change), in the name of a member of staff: "
        "get_risk_authority_rules says who decides. No operation sends a notification to a regulator."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/risk-units", "list_risk_units", "List the risk units",
         "List the risk units the risk system holds, each with these fields: id, name, department_id, head_id. No filter. "
         "It reads only.")
    def list_risk_units():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} risk units.")

    @reg(app, "get", "/risk-units/{risk_unit_id}", "get_risk_unit", "Get one risk unit",
         "Read one risk unit with these fields: id, name, department_id, head_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_risk_unit(risk_unit_id: str = Path(..., description="The risk unit id, for example RXU-1.")):
        record = d().get(SET, {}).get(risk_unit_id.strip().upper())
        if record is None:
            raise not_found("risk unit", risk_unit_id.strip().upper(),
                            "The risk units are RXU-1 to RXU-6.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
