"""Master data hub, the base. The master data hub: the company's master data entities (customers, suppliers and
products), each with its steward, their golden records, the candidate match pairs and match rules, and the internal
and external reference code lists. The base holds the master data entities; each agent's part registers its own
operations on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_masterdata import SET
from .shared import parts_of

KEY = "masterdata"
TITLE = "Master data hub"
LINE = (
    "The master data hub: the company's master data entities (customers, suppliers and products), each "
    "with its steward, their golden records, the candidate match pairs and match rules, and the internal "
    "and external reference code lists.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The master data hub of the simulated company. It holds the master data entities, each with its steward. "
        "Beside them it holds the records each agent reads, under added_by_the_company with every rule measured. "
        "The saves are drafts for a named person. A pair of records is merged and a new version of a code list "
        "taken only by an operation marked (change), in the name of a member of staff: "
        "get_masterdata_authority_rules says who decides. No operation splits or deletes a record."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/master-data-entities", "list_master_data_entities", "List the master data entities",
         "List the master data entities the master data hub system holds, each with these fields: id, name, steward_id. No filter. "
         "It reads only.")
    def list_master_data_entities():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} master data entities.")

    @reg(app, "get", "/master-data-entities/{master_data_entity_id}", "get_master_data_entity", "Get one master data entity",
         "Read one master data entity with these fields: id, name, steward_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_master_data_entity(master_data_entity_id: str = Path(..., description="The master data entity id, for example DTE-1.")):
        record = d().get(SET, {}).get(master_data_entity_id.strip().upper())
        if record is None:
            raise not_found("master data entity", master_data_entity_id.strip().upper(),
                            "The master data entities are DTE-1 to DTE-3.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
