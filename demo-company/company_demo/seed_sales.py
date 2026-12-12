"""Seed of the sales system, record sets starting sl_. This file joins the parts:

- seed_sales_leads (group 1): leads, accounts, contacts, partners and deal registrations, QL-, RT-, DU- and PD- rules.
- seed_sales_deals (group 2): products and the price book, opportunities, quotes, order forms, RC-, QC-, DA-, OFC- rules.
- seed_sales_pipeline (group 3): activities, quotas and calls, subscriptions, SD-, FO-, RW- rules and the sales policy.
- seed_sales_accounts (group 4): account plans, discount approvals, commission statements, wins and losses, territories
  and customer references, AN-, DQ-, CMN-, WL-, TC- and RU- rules.
- seed_sales_proposals (part 5): the opportunities a proposal deck is drafted for, with their quotes, orders, notes of
  customer meetings, request documents and the proposal rules PRP-1 to PRP-10.

Two parts may give the same record set (sl_rules, sl_accounts, sl_opportunities, sl_activities, sl_contacts); their records
are merged by id, and an id held by two parts stops the build. The employees sales needs are in seed_registry.py.
"""

from __future__ import annotations

import json
from datetime import date

from . import seed_sales_deals as deals
from . import seed_sales_leads as leads
from . import seed_sales_accounts as accounts
from . import seed_sales_pipeline as pipeline
from . import seed_sales_proposals as proposals

PARTS = [(leads, leads.build_leads), (deals, deals.build_deals), (pipeline, pipeline.build_pipeline),
         (accounts, accounts.build_accounts), (proposals, proposals.build_proposals)]


def build_sales(today: date) -> dict:
    data: dict = {}
    for module, build in PARTS:
        for name, records in build(today).items():
            held = data.setdefault(name, {})
            twice = set(held) & set(records)
            if twice:
                raise ValueError(f"{module.__name__} gives ids another sales part holds in {name}: {sorted(twice)}")
            held.update(records)
    return json.loads(json.dumps(data))


def counts(d: dict) -> dict:
    out: dict = {}
    for module, _ in PARTS:
        out.update(module.counts(d))
    return out


EVENTS: dict = {}
for _module, _ in PARTS:
    EVENTS.update(getattr(_module, "EVENTS", {}))
