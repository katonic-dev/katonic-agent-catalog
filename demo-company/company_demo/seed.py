"""Builds the whole starting data set. The same company date gives the same data."""

from __future__ import annotations

from datetime import date

from . import seed_ledger, seed_legal, seed_marketing, seed_payables, seed_payroll, seed_people, seed_procurement, seed_receivables, seed_registry, seed_sales, seed_support

# One seed module for each system, in the order the systems are listed. Each gives build_<system>(today) and counts(d).
SEEDS = {
    "registry": (seed_registry, seed_registry.build_registry),
    "payables": (seed_payables, seed_payables.build_payables),
    "ledger": (seed_ledger, seed_ledger.build_ledger),
    "receivables": (seed_receivables, seed_receivables.build_receivables),
    "people": (seed_people, seed_people.build_people),
    "payroll": (seed_payroll, seed_payroll.build_payroll),
    "procurement": (seed_procurement, seed_procurement.build_procurement),
    "sales": (seed_sales, seed_sales.build_sales),
    "support": (seed_support, seed_support.build_support),
    "marketing": (seed_marketing, seed_marketing.build_marketing),
    "legal": (seed_legal, seed_legal.build_legal),
}

def build_all(today: date) -> dict:
    data: dict = {}
    for _, build in SEEDS.values():
        part = build(today)
        clash = set(part) & set(data)
        if clash:
            raise ValueError(f"Two systems use the same record set name: {sorted(clash)}")
        data.update(part)
    return data


def counts_all(d: dict) -> dict:
    out: dict = {}
    for module, _ in SEEDS.values():
        out.update(module.counts(d))
    return out


def event_makers() -> dict:
    """Every kind of arrival the company can simulate: kind -> (system, maker). A seed module lists its own in EVENTS."""
    out: dict = {}
    for system, (module, _) in SEEDS.items():
        for kind, maker in getattr(module, "EVENTS", {}).items():
            out[kind] = (system, maker)
    return out
