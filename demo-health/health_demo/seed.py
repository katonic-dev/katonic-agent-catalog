"""Builds the whole starting data set. The same organisation date gives the same data."""

from __future__ import annotations

from datetime import date

from . import seed_access, seed_inpatient, seed_quality, seed_registry, seed_revenue

# One seed module for each system, in the order the systems are listed. Each gives build_<system>(today) and counts(d).
SEEDS = {
    "registry": (seed_registry, seed_registry.build_registry),
    "access": (seed_access, seed_access.build_access),
    "inpatient": (seed_inpatient, seed_inpatient.build_inpatient),
    "revenue": (seed_revenue, seed_revenue.build_revenue),
    "quality": (seed_quality, seed_quality.build_quality),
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
    """Every kind of arrival the organisation can simulate: kind -> (system, maker). A seed module lists its own in EVENTS."""
    out: dict = {}
    for system, (module, _) in SEEDS.items():
        for kind, maker in getattr(module, "EVENTS", {}).items():
            out[kind] = (system, maker)
    return out
