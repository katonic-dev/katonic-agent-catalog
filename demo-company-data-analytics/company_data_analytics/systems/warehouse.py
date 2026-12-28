"""Data warehouse, the base. The data warehouse: the compute pools that run the company's queries, each with its size and
owner, the query history and the billing by team and workload, the grants on data sets and the access requests, and
the profiles of tables and sources. The base holds the compute pools; each agent's part registers its own operations
on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_warehouse import SET
from .shared import parts_of

KEY = "warehouse"
TITLE = "Data warehouse"
LINE = (
    "The data warehouse: the compute pools that run the company's queries, each with its size and owner, "
    "the query history and the billing by team and workload, the grants on data sets and the access "
    "requests, and the profiles of tables and sources.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The data warehouse of the simulated company. It holds the compute pools, each with its size and owner. "
        "Beside them it holds the records each agent reads, under added_by_the_company with every rule measured. "
        "The saves are drafts for a named person. Access is granted or revoked and a column classified only by an "
        "operation marked (change), in the name of a member of staff: get_warehouse_authority_rules says who "
        "decides. No operation resizes or suspends a pool, or runs a query on real data."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/compute-pools", "list_compute_pools", "List the compute pools",
         "List the compute pools the data warehouse system holds, each with these fields: id, name, size, owner_id. No filter. "
         "It reads only.")
    def list_compute_pools():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} compute pools.")

    @reg(app, "get", "/compute-pools/{compute_pool_id}", "get_compute_pool", "Get one compute pool",
         "Read one compute pool with these fields: id, name, size, owner_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_compute_pool(compute_pool_id: str = Path(..., description="The compute pool id, for example DTW-1.")):
        record = d().get(SET, {}).get(compute_pool_id.strip().upper())
        if record is None:
            raise not_found("compute pool", compute_pool_id.strip().upper(),
                            "The compute pools are DTW-1 to DTW-3.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
