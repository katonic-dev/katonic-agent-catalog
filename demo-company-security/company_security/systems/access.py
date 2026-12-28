"""Access security, the base. Access security: the privileged roles of the company's directory, servers and cloud, each
with what it covers and its owner. The base holds the privileged roles; each agent's part registers its own operations
on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_access import SET
from .shared import parts_of

KEY = "access"
TITLE = "Access security"
LINE = (
    "Access security: the privileged roles of the company's directory, servers and cloud, each with what "
    "it covers and its owner.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The access security system of the simulated company. It holds the privileged roles of the company's "
        "directory, servers and cloud, each with what it covers and its owner. Beside them it holds the "
        "records each agent reads, under added_by_the_company with every rule measured. The saves are drafts "
        "for a named person. An assignment is removed, an account disabled and a group change let stand or ordered "
        "reversed only by an operation marked (change), in the name of a member of staff: "
        "get_access_authority_rules says who decides. No operation revokes a token, resets a password or changes a "
        "group."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/privileged-roles", "list_privileged_roles", "List the privileged roles",
         "List the privileged roles the access security system holds, each with these fields: id, name, scope, owner_id. No filter. "
         "It reads only.")
    def list_privileged_roles():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} privileged roles.")

    @reg(app, "get", "/privileged-roles/{privileged_role_id}", "get_privileged_role", "Get one privileged role",
         "Read one privileged role with these fields: id, name, scope, owner_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_privileged_role(privileged_role_id: str = Path(..., description="The privileged role id, for example SEPR-1.")):
        record = d().get(SET, {}).get(privileged_role_id.strip().upper())
        if record is None:
            raise not_found("privileged role", privileged_role_id.strip().upper(),
                            "The privileged roles are SEPR-1 to SEPR-8.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
