"""Exposure management, the base. Exposure management: the asset inventory, each asset with its product, version,
criticality, exposure and owner. The base holds the assets; each agent's part registers its own operations on the same
app.
"""

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_exposure import SET
from .shared import parts_of

KEY = "exposure"
TITLE = "Exposure management"
LINE = (
    "Exposure management: the asset inventory, each asset with its product, version, criticality, "
    "exposure and owner.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The exposure management system of the simulated company. It holds the asset inventory, each asset "
        "with its product and version, its criticality, whether it faces the internet, and its owner. Beside "
        "it it holds the records each agent reads, under added_by_the_company with every rule measured. The "
        "saves are drafts for a named person. An exception is decided, a fix shortlist accepted and a retest "
        "result recorded only by an operation marked (change), in the name of a member of staff: "
        "get_exposure_authority_rules says who decides. No operation applies a fix, raises a ticket or runs a scan "
        "or a test."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/assets", "list_assets", "List the assets",
         "List the assets the exposure management system holds, each with these fields: id, name, kind, product, version, criticality, internet_facing, owner_id. No filter. "
         "It reads only.")
    def list_assets():
        items = list(d().get(SET, {}).values())
        return listing(items, sentence=f"The system holds {len(items)} assets.")

    @reg(app, "get", "/assets/{asset_id}", "get_asset", "Get one asset",
         "Read one asset with these fields: id, name, kind, product, version, criticality, internet_facing, owner_id. An id the system does not hold answers 404 with the id "
         "written out. It reads only.")
    def get_asset(asset_id: str = Path(..., description="The asset id, for example SEAS-1.")):
        record = d().get(SET, {}).get(asset_id.strip().upper())
        if record is None:
            raise not_found("asset", asset_id.strip().upper(),
                            "The assets are SEAS-1 to SEAS-16.")
        return dict(record)

    for part in parts_of(KEY):
        part.install(app, ctx)
    return app
