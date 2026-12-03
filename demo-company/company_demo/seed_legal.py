"""Seed of the legal system, record sets starting lg_ (legal/spec/00-company-and-rules.md). This file joins the three parts:

- seed_legal_contracts (group 1): the playbook, NDAs, customer agreements and markups, signature packets, obligations.
- seed_legal_matters (group 2): matters with their files and budgets, review batches, engagements and law firm invoices.
- seed_legal_front (group 3): requests to legal, requests for personal data, the IP register and the legal policy.
- group 4, one part for each agent: seed_legal_notices (term contracts), seed_legal_holds (hold notices),
  seed_legal_boards (decisions requested and the boards), seed_legal_regulatory (rule changes and the policy register),
  seed_legal_powers (powers of attorney and their register) and seed_legal_vendor_terms (vendors' data terms and the
  required data clauses).

The rules of every part are kept in one set, lg_rules, under keys starting LG- (LG-NR-3 holds NR-3), so no key of the legal
system meets an id another system holds. An id held by two parts in one record set stops the build. The legal team and the
law firms are rows of the register (seed_registry.py, LEGAL_ROWS and LEGAL_VENDORS).
"""

from __future__ import annotations

import json
from datetime import date

from . import seed_legal_contracts as contracts
from . import seed_legal_front as front
from . import seed_legal_boards as boards
from . import seed_legal_holds as holds
from . import seed_legal_notices as notices
from . import seed_legal_powers as powers
from . import seed_legal_regulatory as regulatory
from . import seed_legal_vendor_terms as vendor_terms
from . import seed_legal_matters as matters
from .seed_legal_common import rules_table

PARTS = [(contracts, contracts.build_contracts), (matters, matters.build_matters), (front, front.build_front), (notices,
         notices.build_notices), (holds, holds.build_holds), (boards, boards.build_boards), (regulatory,
         regulatory.build_regulatory), (powers, powers.build_powers), (vendor_terms, vendor_terms.build_vendor_terms)]


def build_legal(today: date) -> dict:
    data: dict = {"lg_rules": rules_table([rule for module, _ in PARTS for rule in module.RULES])}
    for module, build in PARTS:
        for name, records in build(today).items():
            held = data.setdefault(name, {})
            twice = set(held) & set(records)
            if twice:
                raise ValueError(f"{module.__name__} gives ids another legal part holds in {name}: {sorted(twice)}")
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
