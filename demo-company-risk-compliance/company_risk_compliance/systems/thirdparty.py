"""Third-party risk system, the base. The third-party risk system: the register of third parties, each with its tier and
its relationship owner. The base holds the third parties; each agent's part registers its own operations on the same
app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_thirdparty import SET
from .shared import parts_of

KEY = "thirdparty"
TITLE = "Third-party risk system"
LINE = (
    "The third-party risk system: the register of third parties, each with its tier and its relationship "
    "owner.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The third-party risk system of the simulated company. It holds the register of third parties, each "
        "with its tier and its relationship owner, and beside it the records each agent reads, under "
        "added_by_the_company with every rule measured. The saves are drafts for a named person. A "
        "third party is taken on or rated only by an operation marked (change), in the name of a member of staff: "
        "get_thirdparty_authority_rules says who decides. No operation submits a register or changes a contract."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/third-parties", "list_third_parties", "List the third parties",
         "List the third parties the third-party risk system holds, each with these fields: id, name, tier, owner_id and "
         "company_number, its number in the company registry, and intake_request_id for one taken on by an accepted "
         "request. The register is the vendor master of the "
         "third-party risk system. No filter. It reads only.")
    def list_third_parties():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} third parties.")

    @reg(app, "get", "/third-parties/{third_party_id}", "get_third_party", "Get one third party",
         "Read one third party with these fields: id, name, tier, owner_id, company_number, and intake_request_id for one "
         "taken on by an accepted request. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_third_party(third_party_id: str = Path(..., description="The third party id, for example RXV-1.")):
        record = d().get(SET, {}).get(third_party_id.strip().upper())
        if record is None:
            raise not_found("third party", third_party_id.strip().upper(),
                            f"The third parties are RXV-1 to RXV-{max(int(i.split('-')[1]) for i in d()[SET])}.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
