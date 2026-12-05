"""Procurement: the pack's own system, record sets starting pc_.

This file makes the app and lets each part register its operations on it:
- procurement_sourcing (group 1): purchase requisitions, requests for quotation and quotes with the award, sole-source
  requests and purchase order change requests, with the rules PU-, SO-, SS- and CO-, and the purchasing budgets.
- procurement_suppliers (group 2): the supplier desk.
- procurement_contracts and procurement_policy (group 3): the contracts desk and the procurement policy.
- the checks of group 4, one part each: procurement_receipts (goods receipt discrepancies), procurement_tenders (tender clarifications), procurement_certificates (supplier certificates), procurement_savings (savings claims), procurement_maverick (repeat buying outside the agreed routes), procurement_awards (contract award papers).
The rules of every part are listed by one read here. Nothing in this system approves, orders, awards without the category
manager, signs, pays or writes to a supplier.
"""

from __future__ import annotations

from fastapi import Query

from ..common import Ctx, make_subapp, reg
from . import procurement_contracts, procurement_policy, procurement_sourcing, procurement_suppliers
from . import procurement_receipts, procurement_tenders, procurement_certificates, procurement_savings, procurement_maverick, procurement_awards
from .procurement_shared import found, looked_for, any_word, upper

KEY = "procurement"
TITLE = "Procurement"
LINE = "Purchase requisitions, quotes and awards, sole-source requests, purchase order changes, suppliers and contracts."

PARTS = [procurement_sourcing, procurement_suppliers, procurement_contracts, procurement_policy, procurement_receipts, procurement_tenders, procurement_certificates, procurement_savings, procurement_maverick, procurement_awards]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The procurement system of the simulated Tarnwell Group. It holds the purchase requisitions with the purchasing "
        "budget of each cost centre, the catalogue and the contract price lines, the requests for quotation with their "
        "quotes, the sole-source requests and the purchase order change requests, the supplier desk's records, the "
        "contracts with their clauses and the standard clause library, the spend lines outside a purchase order with the "
        "purchasing cards, the procurement rules (PU-, SO-, SS-, CO-, OB-, SP-, SR-, CP-, CT-, OC-, CS-, GD-, TC-, CE-, SK-, MV- and AW-) and the "
        "procurement policy PP-1 to PP-40. It reads the register and the payables records. For each case one read works out every "
        "rule; each review is saved as a draft. One change, for a named person: the category manager's record of an "
        "award after approval. Nothing here approves a requisition, raises or changes a purchase order, signs, pays or "
        "writes to a supplier."))
    st = ctx.store

    @reg(app, "get", "/rules", "list_procurement_rules", "List the procurement rules",
         "List the procurement rules as held, each with its id and text: the requisition rules PU-1 to PU-9, the sourcing "
         "rules SO-1 to SO-9, the sole-source rules SS-1 to SS-9 and the purchase order change rules CO-1 to CO-9, the "
         "supplier desk's OB-, SP-, SR- and CP- rules, and the contracts desk's renewal rules CT-1 to CT-9, off-contract "
         "rules OC-1 to OC-9 and clause rules CS-1 to CS-9, and the receiving rules GD-1 to GD-6, the tender rules TC-1 to TC-6, the certificate rules CE-1 to CE-5, the savings "
         "rules SK-1 to SK-6, the off-route buying rules MV-1 to MV-6 and the award rules AW-1 to AW-7. Filters, all optional: a prefix (PU, SO, SS, CO and so on) and words "
         "(a rule matches when any word is in its text). These are the rules the reads work out. It reads only.")
    def list_procurement_rules(prefix: str | None = Query(None, description="Only the rules with this prefix, for example SO."),
                               words: str | None = Query(None, description="Words to look for; a rule matches when any word is found.")):
        items = [x for x in st.data.get("pc_rules", {}).values()
                 if (not prefix or x["id"].split("-")[0] == upper(prefix).rstrip("-"))
                 and any_word(words, x["text"])]
        return found(items, looked_for(words, prefix=prefix), "rule")

    for part in PARTS:
        part.register(app, ctx)
    return app


__all__ = ["build", "KEY", "TITLE", "LINE"]
