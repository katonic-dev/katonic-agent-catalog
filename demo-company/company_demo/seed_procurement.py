"""Seed of the procurement system, record sets starting pc_. This file joins the three parts:

- seed_procurement_sourcing (group 1): requisitions, purchasing budgets, requests for quotation and quotes, sole-source
  requests, purchase order change requests, the catalogue and contract price lines they read, PU-, SO-, SS- and CO- rules.
- seed_procurement_suppliers (group 2): the supplier desk.
- seed_procurement_contracts (group 3): the contracts desk and the procurement policy.
- group 4, one part for each check beside the desks: seed_procurement_receipts (goods receipt notes), seed_procurement_tenders (tender clarifications), seed_procurement_certificates (supplier certificates), seed_procurement_savings (savings claims), seed_procurement_maverick (repeat buying outside the agreed routes), seed_procurement_awards (contract award papers).

Two parts may give the same record set (pc_rules, the catalogue, the contracts); their records are merged by id, and an
id held by two parts stops the build. A part may also add fields to another part's records (`fields_added(today)`, as
group 3 does to group 1's CTR-8640 and CTR-8641); a field the record already holds stops the build. The payables records the cases need are in seed_payables_procurement.
"""

from __future__ import annotations

import json
from datetime import date

from . import seed_procurement_receipts as receipts
from . import seed_procurement_awards as awards
from . import seed_procurement_maverick as maverick
from . import seed_procurement_savings as savings
from . import seed_procurement_certificates as certificates
from . import seed_procurement_tenders as tenders
from . import seed_procurement_contracts as contracts
from . import seed_procurement_sourcing as sourcing
from . import seed_procurement_suppliers as suppliers

PARTS = [(sourcing, sourcing.build_sourcing), (suppliers, suppliers.build_suppliers), (contracts, contracts.build_contracts),
         (receipts, receipts.build_receipts),
         (tenders, tenders.build_tenders),
         (certificates, certificates.build_certificates),
         (savings, savings.build_savings),
         (maverick, maverick.build_maverick),
         (awards, awards.build_awards)]


def build_procurement(today: date) -> dict:
    data: dict = {}
    for module, build in PARTS:
        for name, records in build(today).items():
            held = data.setdefault(name, {})
            twice = set(held) & set(records)
            if twice:
                raise ValueError(f"{module.__name__} gives ids another procurement part holds in {name}: {sorted(twice)}")
            held.update(records)
    for module, _ in PARTS:  # fields a part adds to another part's records; a field already given stops the build
        for name, records in getattr(module, "fields_added", lambda t: {})(today).items():
            for rid, fields in records.items():
                rec = data.get(name, {}).get(rid)
                if rec is None or set(rec) & set(fields):
                    raise ValueError(f"{module.__name__} adds fields to {rid} in {name} that is not held or that hold "
                                     f"them already: {sorted(set(rec or {}) & set(fields))}")
                rec.update(json.loads(json.dumps(fields)))
    return json.loads(json.dumps(data))  # no record shares an object with another


def counts(d: dict) -> dict:
    out: dict = {}
    for module, _ in PARTS:
        out.update(module.counts(d))
    return out


EVENTS: dict = {}
for _module, _ in PARTS:
    EVENTS.update(getattr(_module, "EVENTS", {}))
