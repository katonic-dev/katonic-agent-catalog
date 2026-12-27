"""Compliance system, the base. The compliance system: the business lines of the company's profile, each with its entity
and its owner. The base holds the business lines; each agent's part registers its own operations on the same app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_compliance import SET
from .shared import parts_of

KEY = "compliance"
TITLE = "Compliance system"
LINE = (
    "The compliance system: the business lines of the company's profile, each with its entity and its "
    "owner.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The compliance system of the simulated company. It holds the business lines of the company's "
        "profile, each with its entity and its owner, and beside them the records each agent reads, under "
        "added_by_the_company with every rule measured. The laws and the regulators it names are simulated. "
        "The saves are drafts for a named person. A declaration is approved or refused and an ethics case opened "
        "only by an operation marked (change), in the name of a member of staff: get_compliance_authority_rules "
        "says who decides. No operation publishes a policy, decides that a rule applies or contacts a reporter."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/business-lines", "list_business_lines", "List the business lines",
         "List the business lines the compliance system holds, each with these fields: id, name, entity_id, owner_id. No filter. "
         "It reads only.")
    def list_business_lines():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} business lines.")

    @reg(app, "get", "/business-lines/{business_line_id}", "get_business_line", "Get one business line",
         "Read one business line with these fields: id, name, entity_id, owner_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_business_line(business_line_id: str = Path(..., description="The business line id, for example RXB-1.")):
        record = d().get(SET, {}).get(business_line_id.strip().upper())
        if record is None:
            raise not_found("business line", business_line_id.strip().upper(),
                            "The business lines are RXB-1 to RXB-4.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
