"""Seed of the procurement system, record sets starting pc_. This file joins the three parts:

- seed_procurement_sourcing (group 1): requisitions, purchasing budgets, requests for quotation and quotes, sole-source
  requests, purchase order change requests, the catalogue and contract price lines they read, PU-, SO-, SS- and CO- rules.
- seed_procurement_suppliers (group 2): the supplier desk.
- seed_procurement_contracts (group 3): the contracts desk and the procurement policy.

Two parts may give the same record set (pc_rules, the catalogue, the contracts); their records are merged by id, and an
id held by two parts stops the build. The payables records the cases need are in seed_payables_procurement.
"""

from __future__ import annotations

import json
from datetime import date

from . import seed_procurement_contracts as contracts
from . import seed_procurement_sourcing as sourcing
from . import seed_procurement_suppliers as suppliers

PARTS = [(sourcing, sourcing.build_sourcing), (suppliers, suppliers.build_suppliers), (contracts, contracts.build_contracts)]


def build_procurement(today: date) -> dict:
    data: dict = {}
    for module, build in PARTS:
        for name, records in build(today).items():
            held = data.setdefault(name, {})
            twice = set(held) & set(records)
            if twice:
                raise ValueError(f"{module.__name__} gives ids another procurement part holds in {name}: {sorted(twice)}")
            held.update(records)
    return json.loads(json.dumps(data))  # no record shares an object with another


def counts(d: dict) -> dict:
    out: dict = {}
    for module, _ in PARTS:
        out.update(module.counts(d))
    return out


EVENTS: dict = {}
for _module, _ in PARTS:
    EVENTS.update(getattr(_module, "EVENTS", {}))
