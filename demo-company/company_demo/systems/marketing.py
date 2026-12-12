"""Marketing: the marketing team's own system, record sets starting mk_.

This file makes the app and lets each part register its operations on it:
- marketing_brand: the brand guide, the brand names and web domains, the product messaging, the claims register and the
  text check every marketing agent uses.
- marketing_market: the competitors, the market notes, the wins and losses from sales, the survey themes from support,
  the research requests, the report check and the research report drafts.
- marketing_content: the content library, the editorial calendar, the briefs and the content drafts.
- marketing_campaigns: the campaigns with their spend, leads and deals, the totals and the campaign summary drafts.
- marketing_audience: the audience sources with their freshness, the audience figures, the segments, the cohort counts
  and cohort drafts, the content trends and the profile of a customer company.
The rules of every part are listed by one read here. Nothing in this system publishes, posts, schedules or sends anything,
changes a budget or a consent record; every save is a draft, and there is no change operation.
"""

from __future__ import annotations

from fastapi import Query

from ..common import Ctx, make_subapp, reg
from . import marketing_audience, marketing_brand, marketing_campaigns, marketing_content, marketing_market
from .marketing_shared import any_word, found, looked_for, upper

KEY = "marketing"
TITLE = "Marketing"
LINE = ("The brand guide, brand names and domains, product messaging, the claims register and the text check; the "
        "competitors, market notes and research requests; the content library, calendar, briefs and drafts; the "
        "campaigns with their spend, leads and deals; the audience sources, figures, segments, cohorts, content "
        "trends and company profiles.")

PARTS = [marketing_brand, marketing_market, marketing_content, marketing_campaigns, marketing_audience]
PREFIXES = ("BRW", "RSR", "CNR", "CPR", "AUD")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The marketing system of the simulated Tarnwell Group: the records its marketing team works from. It holds the "
        "brand guide (the wording and voice rules BRW-1 to BRW-12, the colours, the logo files as file names and the "
        "channels with their limits), the register of brand names and web domains, the messaging of each product of the "
        "price book and the claims register with the sources on file, and a check of any piece of text against them; the "
        "competitors, the market notes, the research requests with every record bearing on each, a check of a research "
        "report and its drafts; the content library with six months of views and enquiries, the editorial calendar, the "
        "content briefs with everything each bears on, and the content drafts; the campaigns with their spend and "
        "leads by month, the opportunities of the sales system each is recorded as the source of, the figures worked "
        "out from them, and the campaign summary drafts; the six audience sources with how fresh each is, the monthly "
        "figures of web analytics and the advertising server, the segments of the customer data platform with the "
        "profile grid behind them, cohorts counted from the grid and saved as drafts for a content brief, the content "
        "trends by section of the website and by piece, and the profile of a customer company joined across the "
        "sources. A cohort is a count and never a list of people, and a profile is of a company. It reads the "
        "register, the sales system's products, accounts, customer references and opportunities, the support system's "
        "tickets and survey comments and the legal system's IP register through the store, and changes none of them. "
        "Nothing here publishes, posts, schedules, sends or exports anything, and nothing changes a budget or a consent "
        "record. Every save is a draft; there is no change operation."))
    st = ctx.store

    @reg(app, "get", "/rules", "list_marketing_rules", "List the marketing rules",
         "List the marketing rules as held, each with its id and text: the brand guide's wording and voice rules BRW-1 to "
         "BRW-12, the research rules RSR-1 to RSR-8, the content rules CNR-1 to CNR-8, the campaign rules CPR-1 to CPR-6 "
         "and the audience rules AUD-1 to AUD-7. Filters, all optional: a prefix (BRW, RSR, CNR, CPR or AUD) and words "
         "(a rule matches when any word is in its text). It reads only.")
    def list_marketing_rules(prefix: str | None = Query(None, description="Only the rules with this prefix: BRW, RSR, "
                                                                           "CNR, CPR or AUD."),
                             words: str | None = Query(None, description="Words to look for; any word matches.")):
        items = sorted((x for x in st.data.get("mk_rules", {}).values()
                        if (not prefix or x["id"].split("-")[0] == upper(prefix).rstrip("-")) and any_word(words, x["text"])),
                       key=lambda x: (PREFIXES.index(x["id"].split("-")[0]) if x["id"].split("-")[0] in PREFIXES else 99,
                                      int(x["id"].split("-")[1])))
        return found(items, looked_for(words, prefix=prefix), "rule")

    for part in PARTS:
        part.register(app, ctx)
    return app


__all__ = ["build", "KEY", "TITLE", "LINE"]
