"""Builds the whole starting data set. The same authority date gives the same data."""

from __future__ import annotations

from datetime import date

from . import seed_benefits, seed_cases, seed_council, seed_finance, seed_grants, seed_housing, seed_licensing, seed_parking, seed_procurement, seed_records, seed_registry

# One seed module for each system, in the order the systems are listed. Each gives build_<system>(today) and counts(d).
SEEDS = {
    "registry": (seed_registry, seed_registry.build_registry),
    "licensing": (seed_licensing, seed_licensing.build_licensing),
    "cases": (seed_cases, seed_cases.build_cases),
    "benefits": (seed_benefits, seed_benefits.build_benefits),
    "grants": (seed_grants, seed_grants.build_grants),
    "procurement": (seed_procurement, seed_procurement.build_procurement),
    "council": (seed_council, seed_council.build_council),
    "parking": (seed_parking, seed_parking.build_parking),
    "housing": (seed_housing, seed_housing.build_housing),
    "finance": (seed_finance, seed_finance.build_finance),
    "records": (seed_records, seed_records.build_records),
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
    """Every kind of arrival the authority can simulate: kind -> (system, maker). A seed module lists its own in EVENTS."""
    out: dict = {}
    for system, (module, _) in SEEDS.items():
        for kind, maker in getattr(module, "EVENTS", {}).items():
            out[kind] = (system, maker)
    return out
