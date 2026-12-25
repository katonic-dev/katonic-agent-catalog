"""Builds the whole starting data set. The same utility date gives the same data."""

from __future__ import annotations

from datetime import date

from . import seed_assets, seed_authority, seed_customer, seed_meter, seed_network, seed_outage

# One seed module for each system, in the order the systems are listed. Each gives build_<system>(today) and counts(d).
SEEDS = {
    "network": (seed_network, seed_network.build_network),
    "outage": (seed_outage, seed_outage.build_outage),
    "assets": (seed_assets, seed_assets.build_assets),
    "meter": (seed_meter, seed_meter.build_meter),
    "customer": (seed_customer, seed_customer.build_customer),
}

def build_all(today: date) -> dict:
    data: dict = {}
    # The staff and the rules for deciding belong to no one system, so they are not in SEEDS.
    for build in [build for _, build in SEEDS.values()] + [seed_authority.build_authority]:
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
    """Every kind of arrival the operator can simulate: kind -> (system, maker). A seed module lists its own in EVENTS."""
    out: dict = {}
    for system, (module, _) in SEEDS.items():
        for kind, maker in getattr(module, "EVENTS", {}).items():
            out[kind] = (system, maker)
    return out
