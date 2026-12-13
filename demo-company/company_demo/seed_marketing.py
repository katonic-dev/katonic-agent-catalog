"""Seed of the marketing system, record sets starting mk_. This file joins the parts:

- seed_marketing_brand: the brand guide, the brand names and web domains, the sources on file, the claims register and
  the product messaging.
- seed_marketing_market: the competitors, the market notes, the research rules and the research requests.
- seed_marketing_content: the content library, the editorial calendar, the content rules and the briefs.
- seed_marketing_campaigns: the campaigns with their spend and leads by month, the deals they are recorded as the source
  of and the campaign rules.
- seed_marketing_audience: the audience sources, the monthly web, advertising and panel figures, the segments with the
  profile grid behind them, what the sources hold about some customer companies and the audience rules.
- seed_marketing_launch: the draft assets waiting for a check with the pre-launch rules, the campaign requests with the
  brief template and the campaign brief rules, and the launches with their product facts and the launch rules.
- seed_marketing_competitive: the answer engines, the tracked buyer questions and their captures with the answer
  visibility rules, and the battlecards with the competitor change notes and the battlecard rules.
- seed_marketing_channels: the ad groups, search terms and negative terms of the campaigns that buy advertising with
  the paid media rules, the variant channels and the source assets with the variant rules, and the lifecycle stages,
  sequence requests, sequences on file and suppression rules with the lifecycle sequence rules.
- seed_marketing_demand: the search queries with the pages shown for each and the search content rules, and the target
  accounts with their weekly signal rows and the account signal rules.
- seed_marketing_enablement: the proposal requests and the library of approved answers with the proposal answer rules,
  the case study requests with their interview notes, outcome figures and quotes and the case study rules, and the FAQ
  requests with their buyer questions and the FAQ rules.
- seed_marketing_reach: the markets with their glossaries, the market claim rules and the localisation requests with
  the localisation rules, and the events with their abstracts and attendance counts and the event pack rules.

Two parts may give the same record set (mk_rules); their records are merged by id, and an id held by two parts stops the
build. The marketing team's employees are in seed_registry.py (MARKETING_ROWS).
"""

from __future__ import annotations

import json
from datetime import date

from . import seed_marketing_audience as audience
from . import seed_marketing_brand as brand
from . import seed_marketing_campaigns as campaigns
from . import seed_marketing_channels as channels
from . import seed_marketing_competitive as competitive
from . import seed_marketing_content as content
from . import seed_marketing_demand as demand
from . import seed_marketing_enablement as enablement
from . import seed_marketing_launch as launch
from . import seed_marketing_market as market
from . import seed_marketing_reach as reach

PARTS = [(brand, brand.build_brand), (market, market.build_market), (content, content.build_content),
         (campaigns, campaigns.build_campaigns), (audience, audience.build_audience), (launch, launch.build_launch),
         (competitive, competitive.build_competitive), (channels, channels.build_channels),
         (demand, demand.build_demand), (enablement, enablement.build_enablement), (reach, reach.build_reach)]


def build_marketing(today: date) -> dict:
    data: dict = {}
    for module, build in PARTS:
        for name, records in build(today).items():
            held = data.setdefault(name, {})
            twice = set(held) & set(records)
            if twice:
                raise ValueError(f"{module.__name__} gives ids another marketing part holds in {name}: {sorted(twice)}")
            held.update(records)
    return json.loads(json.dumps(data))


def counts(d: dict) -> dict:
    out: dict = {}
    for module, _ in PARTS:
        out.update(module.counts(d))
    return out


EVENTS: dict = {}
