"""Seed of the marketing system, record sets starting mk_. This file joins the parts:

- seed_marketing_brand: the brand guide, the brand names and web domains, the sources on file, the claims register and
  the product messaging.
- seed_marketing_market: the competitors, the market notes, the research rules and the research requests.
- seed_marketing_content: the content library, the editorial calendar, the content rules and the briefs.
- seed_marketing_campaigns: the campaigns with their spend and leads by month, the deals they are recorded as the source
  of and the campaign rules.
- seed_marketing_audience: the audience sources, the monthly web, advertising and panel figures, the segments with the
  profile grid behind them, what the sources hold about some customer companies and the audience rules.

Two parts may give the same record set (mk_rules); their records are merged by id, and an id held by two parts stops the
build. The marketing team's employees are in seed_registry.py (MARKETING_ROWS).
"""

from __future__ import annotations

import json
from datetime import date

from . import seed_marketing_audience as audience
from . import seed_marketing_brand as brand
from . import seed_marketing_campaigns as campaigns
from . import seed_marketing_content as content
from . import seed_marketing_market as market

PARTS = [(brand, brand.build_brand), (market, market.build_market), (content, content.build_content),
         (campaigns, campaigns.build_campaigns), (audience, audience.build_audience)]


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
