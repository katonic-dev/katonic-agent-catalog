"""Sales: the pack's own system, record sets starting sl_ (sales/spec/00-company-and-rules.md).

This file makes the app and lets each part register its operations on it:
- sales_leads (group 1): leads, routing, duplicate accounts and partner deal registrations.
- sales_deals (group 2): opportunity records, quotes, deal approvals with the one change, and order forms.
- sales_pipeline (group 3): stalled deals, forecasts and renewals.
- sales_policy (group 3): the sales policy SLP-1 to SLP-40.
- sales_accounts (group 4): account plans, discount approvals, commission statements, wins and losses, territories and
  customer references.
- sales_proposals (part 5): the plain reads, the figures and the draft of a proposal deck.
The rules of every part are listed by one read here. Nothing in this system sends to a customer, assigns a lead, merges a
record, approves a discount without the approver the matrix names, signs, books or renews.
"""

from __future__ import annotations

from fastapi import Query

from ..common import Ctx, make_subapp, reg
from . import sales_accounts, sales_deals, sales_leads, sales_pipeline, sales_policy, sales_proposals
from .sales_shared import any_word, found, looked_for, upper

KEY = "sales"
TITLE = "Sales"
LINE = "Leads, accounts, opportunities, quotes, deal approvals, order forms, partners, forecasts and renewals."

PARTS = [sales_leads, sales_deals, sales_pipeline, sales_policy, sales_accounts, sales_proposals]


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The sales system of the simulated Tarnwell Group: the customer relationship records of its sales team. It holds the "
        "leads, the accounts with their contacts, the opportunities with their stage history and activities, the products "
        "and the price book, the quotes and the discount matrix, deal approvals, order forms, partners and their deal "
        "registrations, quotas and forecast calls, maintenance subscriptions with their usage, the sales rules (QL-, RT-, "
        "DU-, PD-, RC-, QC-, DA-, OFC-, SD-, FO-, RW-, AN-, DQ-, CMN-, WL-, TC- and RU-) and the sales policy SLP-1 to "
        "SLP-40, with the booked orders, commission statements, territories and customer references. It reads the register. For "
        "each case one read works out every rule; each check is saved as a draft. One change, for a named person: the "
        "approver's record of a deal approval after approval. Nothing here sends to a customer, assigns a lead, merges a "
        "record, signs, books or renews."))
    st = ctx.store

    @reg(app, "get", "/rules", "list_sales_rules", "List the sales rules",
         "List the sales rules as held, each with its id and text: the inbound lead rules QL-1 to QL-9, the routing rules "
         "RT-1 to RT-9, the duplicate rules DU-1 to DU-9, the partner registration rules PD-1 to PD-9, the record rules "
         "RC-1 to RC-9, the quote rules QC-1 to QC-9, the deal approval rules DA-1 to DA-9, the order form rules OFC-1 to "
         "OFC-9, the stalled deal rules SD-1 to SD-9, the forecast rules FO-1 to FO-9, the renewal rules RW-1 to RW-9, the "
         "account plan rules AN-1 to AN-9, the discount approval rules DQ-1 to DQ-7, the commission rules CMN-1 to CMN-8, "
         "the win and loss rules WL-1 to WL-8, the territory rules TC-1 to TC-8 and the reference rules RU-1 to RU-8. "
         "Filters, all optional: a prefix (QL, RT and so on) and words (a rule matches when any word is in its text). It "
         "reads only.")
    def list_sales_rules(prefix: str | None = Query(None, description="Only the rules with this prefix, for example QC."),
                         words: str | None = Query(None, description="Words to look for; any word matches.")):
        items = sorted((x for x in st.data.get("sl_rules", {}).values()
                        if (not prefix or x["id"].split("-")[0] == upper(prefix).rstrip("-")) and any_word(words, x["text"])),
                       key=lambda x: (x["id"].split("-")[0], int(x["id"].split("-")[1])))
        return found(items, looked_for(words, prefix=prefix), "rule")

    for part in PARTS:
        part.register(app, ctx)
    return app


__all__ = ["build", "KEY", "TITLE", "LINE"]
