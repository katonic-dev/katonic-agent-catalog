"""Builds the whole starting data set. The same company date gives the same data."""

from __future__ import annotations

from datetime import date

from . import seed_hse, seed_hydrocarbons, seed_integrity, seed_operations, seed_retail

# One seed module for each system, in the order the systems are listed. Each gives build_<system>(today) and counts(d).
SEEDS = {
    "operations": (seed_operations, seed_operations.build_operations),
    "integrity": (seed_integrity, seed_integrity.build_integrity),
    "hydrocarbons": (seed_hydrocarbons, seed_hydrocarbons.build_hydrocarbons),
    "hse": (seed_hse, seed_hse.build_hse),
    "retail": (seed_retail, seed_retail.build_retail),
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
