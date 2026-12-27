"""Cloud: the cloud cost management system. The base holds the cloud accounts and the price list. Each agent's part
registers its own operations on the same app: resources and their use, daily costs, showback, anomalies and
commitments.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_register import named
from .shared import parts_of

KEY = "cloud"
TITLE = "Cloud costs"
LINE = ("The cloud cost management system: the cloud accounts, the price list, and the resources, daily costs, tags and "
        "commitments the agents read.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The cloud cost management system of the simulated company. The cloud provider is simulated, and so is every price. "
        "It holds the company's cloud accounts with their environment, owner and default cost centre, and the price of "
        "each size it runs. Beside them it holds the records each agent reads, under added_by_the_company with every rule "
        "measured. The saves are drafts for a named person. A commitment is bought and a showback run signed off only by an "
        "operation marked (change), in the name of a member of staff: get_cloud_authority_rules says who decides. No "
        "operation resizes, stops or deletes anything."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/accounts", "list_cloud_accounts", "List the cloud accounts",
         "List the company's cloud accounts: id, name, environment, owner_id and default_cost_centre_id. No filter. It "
         "reads only.")
    def list_cloud_accounts():
        items = list(d().get("cl_accounts", {}).values())
        return listing(items, sentence=f"The company holds {len(items)} cloud accounts.")

    @reg(app, "get", "/accounts/{cloud_account_id}", "get_cloud_account", "Get one cloud account",
         "Read one cloud account: id, name, environment, owner_id and default_cost_centre_id, and under "
         "added_by_the_company the owner by name. An id the system does not hold answers 404 with the id written out. It "
         "reads only.")
    def get_cloud_account(cloud_account_id: str = Path(..., description="The cloud account id, for example CLA-1.")):
        a = d().get("cl_accounts", {}).get(cloud_account_id.strip().upper())
        if a is None:
            raise not_found("cloud account", cloud_account_id.strip().upper(), "The cloud accounts are CLA-1 to CLA-4.")
        return {**a, "added_by_the_company": {"owner": named(d(), a["owner_id"])}}

    @reg(app, "get", "/prices", "list_cloud_prices", "List the price of each size",
         "List the price list: each size with its virtual processors, memory in GB and price per hour in USD. No filter. "
         "It reads only.")
    def list_cloud_prices():
        items = list(d().get("cl_prices", {}).values())
        return listing(items, sentence=f"The price list holds {len(items)} sizes.")

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
