"""Data catalogue, the base. The data catalogue: the company's data domains and who owns each, the tables and columns of
the warehouse with their owners, classifications and certification, the lineage from source to report, and the data
policies, standards and glossary. The base holds the data domains; each agent's part registers its own operations on
the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_catalogue import SET
from .shared import parts_of

KEY = "catalogue"
TITLE = "Data catalogue"
LINE = (
    "The data catalogue: the company's data domains and who owns each, the tables and columns of the "
    "warehouse with their owners, classifications and certification, the lineage from source to report, "
    "and the data policies, standards and glossary.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The data catalogue of the simulated company. It holds the data domains, each with its owner, and beside "
        "them the tables, columns, lineage, glossary and data policies each agent reads, under "
        "added_by_the_company with every rule measured. The saves are drafts for a named person. The description "
        "of a table is published and a table certified only by an operation marked (change), in the name of a "
        "member of staff: get_catalogue_authority_rules says who decides. No operation deletes a table or reads "
        "its rows."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/data-domains", "list_data_domains", "List the data domains",
         "List the data domains the data catalogue system holds, each with these fields: id, name, owner_id. No filter. "
         "It reads only.")
    def list_data_domains():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} data domains.")

    @reg(app, "get", "/data-domains/{data_domain_id}", "get_data_domain", "Get one data domain",
         "Read one data domain with these fields: id, name, owner_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_data_domain(data_domain_id: str = Path(..., description="The data domain id, for example DTD-1.")):
        record = d().get(SET, {}).get(data_domain_id.strip().upper())
        if record is None:
            raise not_found("data domain", data_domain_id.strip().upper(),
                            "The data domains are DTD-1 to DTD-6.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
