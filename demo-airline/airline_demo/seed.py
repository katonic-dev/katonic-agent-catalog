"""Builds the whole starting data set. The same company date gives the same data."""

from __future__ import annotations

from datetime import date

from . import seed_airport, seed_crew, seed_engineering, seed_operations, seed_passenger

# One seed module for each system, in the order the systems are listed. Each gives build_<system>(today) and counts(d).
SEEDS = {
    "operations": (seed_operations, seed_operations.build_operations),
    "passenger": (seed_passenger, seed_passenger.build_passenger),
    "crew": (seed_crew, seed_crew.build_crew),
    "engineering": (seed_engineering, seed_engineering.build_engineering),
    "airport": (seed_airport, seed_airport.build_airport),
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
