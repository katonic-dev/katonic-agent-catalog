"""Security assurance, the base. Security assurance: the security policy library, each policy with its owner. The base
holds the policies; each agent's part registers its own operations on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_assurance import SET
from .shared import parts_of

KEY = "assurance"
TITLE = "Security assurance"
LINE = (
    "Security assurance: the security policy library, each policy with its owner.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The security assurance system of the simulated company. It holds the security policy library, each "
        "policy with its owner. Beside it it holds the records each agent reads, under added_by_the_company "
        "with every rule measured. The saves are drafts for a named person. The answers to a customer are "
        "released and the evidence of a supplier accepted only by an operation marked (change), in the name of a "
        "member of staff: get_assurance_authority_rules says who decides. No operation sends a real message, "
        "approves a report or changes a policy."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/policies", "list_policies", "List the policies",
         "List the policies the security assurance system holds, each with these fields: id, title, owner_id. No filter. "
         "It reads only.")
    def list_policies():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} policies.")

    @reg(app, "get", "/policies/{policy_id}", "get_policy", "Get one policy",
         "Read one policy with these fields: id, title, owner_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_policy(policy_id: str = Path(..., description="The policy id, for example SEPL-1.")):
        record = d().get(SET, {}).get(policy_id.strip().upper())
        if record is None:
            raise not_found("policy", policy_id.strip().upper(),
                            "The policies are SEPL-1 to SEPL-8.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
