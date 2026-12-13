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
- marketing_launch: the draft assets with the pre-launch check and the check drafts, the campaign requests with the brief
  template and the campaign brief drafts, and the launches with their product facts and the messaging pack drafts.
- marketing_competitive: the tracked buyer questions, their captures in the answer engines, the answer visibility figures
  and the visibility report drafts, and the battlecards with the competitor change notes and the battlecard update drafts.
- marketing_channels: the campaigns that buy advertising with their ad groups, search terms, pace and review drafts,
  the variant channels and source assets with the variant set drafts, and the lifecycle stages and sequence requests
  with the sequence drafts.
- marketing_demand: the search queries with the pages shown for each, the search content review and the plan drafts,
  and the target accounts with their weekly signals and the digest drafts.
- marketing_enablement: the proposal requests with the library of approved answers and the proposal drafts, the case
  study requests with their interview notes, outcome figures and quotes and the case study drafts, and the FAQ requests
  with their buyer questions and the answer drafts.
- marketing_reach: the markets with their glossaries and claim rules, the localisation requests and the localised
  drafts, and the events of the event calendar with their abstracts, attendance counts and the event pack drafts.
The rules of every part are listed by one read here. Nothing in this system publishes, posts, schedules or sends anything,
submits anything to a customer, or changes a bid, a budget or a consent record; every save is a draft, and there is no
change operation.
"""

from __future__ import annotations

from fastapi import Query

from ..common import Ctx, make_subapp, reg
from . import (marketing_audience, marketing_brand, marketing_campaigns, marketing_channels, marketing_competitive,
               marketing_content, marketing_demand, marketing_enablement, marketing_launch, marketing_market,
               marketing_reach)
from .marketing_shared import any_word, found, looked_for, upper

KEY = "marketing"
TITLE = "Marketing"
LINE = ("The brand guide, brand names and domains, product messaging, the claims register and the text check; the "
        "competitors, market notes and research requests; the content library, calendar, briefs and drafts; the "
        "campaigns with their spend, leads and deals; the audience sources, figures, segments, cohorts, content "
        "trends and company profiles; the draft assets with the pre-launch check, the campaign requests and briefs, "
        "the launches with their facts and messaging packs; the tracked questions with their answer visibility, and "
        "the battlecards; the paid campaigns with their ad groups, search terms and pace, the source assets with "
        "their channel variants, and the lifecycle email sequence requests; the search queries with the pages to "
        "refresh and the briefs to write, and the target accounts with their weekly signals; the proposal requests "
        "with the approved answers, the case study requests with their material, and the FAQ requests with their "
        "buyer questions; the markets with their glossaries and the localisation requests, and the events with "
        "their abstracts and attendance counts.")

PARTS = [marketing_brand, marketing_market, marketing_content, marketing_campaigns, marketing_audience, marketing_launch,
         marketing_competitive, marketing_channels, marketing_demand, marketing_enablement, marketing_reach]
PREFIXES = ("BRW", "RSR", "CNR", "CPR", "AUD", "PLC", "CBR", "LNC", "ASV", "BTC", "PDM", "VAR", "LSQ", "SCP", "ACS", "PRA",
            "CSY", "FAQ", "LCL", "EPK")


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
        "sources; the draft assets waiting for a check, each checked in code against the brand guide and the "
        "pre-launch rules, the campaign requests with the brief template and everything a brief is written from, and "
        "the launches with their product facts, each with its source and its standing; the buyer questions tracked in "
        "three simulated answer engines with, for each month, whether an answer names or cites the company and its "
        "competitors, and the battlecards with whether each is stale and what has changed since its last review; the "
        "campaigns that buy advertising on a simulated search network and a simulated social network, with their ad "
        "groups, search terms, negative terms, pace and wasted spend; the approved source assets and the channels a "
        "variant can be written for, each with its limit; the lifecycle stages of customer companies, the requests "
        "for an email sequence with the consent each rests on and the sequences on file; the search queries with "
        "the pages of ours shown for each, the pages to refresh, the pages that compete and the briefs to write; "
        "the target accounts with their signals week by week and what changed in the newest four weeks; the "
        "requests for proposal from customer companies with the library of approved answers, each current, stale or "
        "withdrawn; the case study requests with their interview notes, outcome figures and quotes, each quote with "
        "its consent status; the FAQ requests with their buyer questions and the claims that bear on each; the "
        "markets with their language variant, units, date format, glossary and claim rules, and the requests to "
        "localise a source asset for one; and the events of the event calendar with their session abstracts, the "
        "topics of their speakers by role and their attendance counts by segment. A "
        "cohort is a count and never a list of people, and a profile is of a company. It reads the "
        "register, the sales system's products, accounts, customer references and opportunities, the support system's "
        "tickets and survey comments and the legal system's IP register through the store, and changes none of them. "
        "Nothing here publishes, posts, schedules, sends or exports anything, and nothing changes a bid, a budget or a "
        "consent record. Every save is a draft; there is no change operation."))
    st = ctx.store

    @reg(app, "get", "/rules", "list_marketing_rules", "List the marketing rules",
         "List the marketing rules as held, each with its id and text: the brand guide's wording and voice rules BRW-1 to "
         "BRW-12, the research rules RSR-1 to RSR-8, the content rules CNR-1 to CNR-8, the campaign rules CPR-1 to CPR-6, "
         "the audience rules AUD-1 to AUD-7, the pre-launch rules PLC-1 to PLC-6, the campaign brief rules CBR-1 to "
         "CBR-6, the launch rules LNC-1 to LNC-6, the answer visibility rules ASV-1 to ASV-6, the battlecard rules "
         "BTC-1 to BTC-6, the paid media rules PDM-1 to PDM-6, the variant rules VAR-1 to VAR-6, the lifecycle sequence "
         "rules LSQ-1 to LSQ-6, the search content rules SCP-1 to SCP-6, the account signal rules ACS-1 to ACS-6, the "
         "proposal answer rules PRA-1 to PRA-6, the case study rules CSY-1 to CSY-6, the FAQ rules FAQ-1 to FAQ-6, the "
         "localisation rules LCL-1 to LCL-6 and the event pack rules EPK-1 to EPK-6. Filters, all optional: a prefix "
         "(BRW, RSR, CNR, CPR, AUD, PLC, CBR, LNC, ASV, BTC, PDM, VAR, LSQ, SCP, ACS, PRA, CSY, FAQ, LCL or EPK) and "
         "words (a rule matches when any word is in its text). It reads only.")
    def list_marketing_rules(prefix: str | None = Query(None, description="Only the rules with this prefix: BRW, RSR, "
                                                                           "CNR, CPR, AUD, PLC, CBR, LNC, ASV, BTC, PDM, "
                                                                           "VAR, LSQ, SCP, ACS, PRA, CSY, FAQ, LCL or "
                                                                           "EPK."),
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
