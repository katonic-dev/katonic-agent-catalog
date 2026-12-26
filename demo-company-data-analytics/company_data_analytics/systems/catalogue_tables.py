"""Data catalogue, the tables part: the tables of the warehouse with their owners, classifications, certification,
lineage and columns. Two reads, the list and one table. Nothing here certifies, classifies or changes a table.
"""

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_catalogue_tables import SET


def install(app, ctx: Ctx):
    st = ctx.store

    def d() -> dict:
        return st.data

    fields = ("id, name (schema and table), domain_id, layer (source, core, mart or sandbox), owner_id, steward_id, "
              "classification (internal, restricted or personal), certified (true or false), refresh, pipeline_id (the "
              "pipeline that loads or builds it, or null), built_from (the ids of the tables it is built from: its "
              "lineage), critical (true or false), and columns, each with its name, type and whether the classification "
              "register holds it as personal data; DTT-24, DTT-25 and every table whose description is published give "
              "description and described_on too, null where the catalogue holds no description; a published one gives "
              "column_descriptions, and a table certified by a member of staff gives certification, who signed and when")

    @reg(app, "get", "/tables", "list_tables", "List the tables of the warehouse",
         f"List the tables of the warehouse the data catalogue holds, each with these fields: {fields}. No filter. It "
         "reads only.")
    def list_tables():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The catalogue holds {len(items)} tables.")

    @reg(app, "get", "/tables/{table_id}", "get_table", "Get one table of the warehouse",
         f"Read one table of the warehouse with these fields: {fields}. An id the system does not hold answers 404 with "
         "the id written out. It reads only.")
    def get_table(table_id: str = Path(..., description="The table's id, for example DTT-11.")):
        record = d().get(SET, {}).get(table_id.strip().upper())
        if record is None:
            raise not_found("table", table_id.strip().upper(), "The data catalogue holds no table with that id.")
        return dict(record)
