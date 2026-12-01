"""Builds the whole starting data set. The same operator date gives the same data."""

from __future__ import annotations

from datetime import date

from . import (seed_assurance, seed_billing, seed_business, seed_care, seed_catalogue, seed_change, seed_compliance, seed_customer,
               seed_field, seed_fraud, seed_inventory, seed_orders, seed_performance)
from . import seed_wholesale

# One seed module for each system, in the order the systems are listed. Each gives build_<system>(today) and counts(d).
SEEDS = {
    "inventory": (seed_inventory, seed_inventory.build_inventory),
    "assurance": (seed_assurance, seed_assurance.build_assurance),
    "performance": (seed_performance, seed_performance.build_performance),
    "change": (seed_change, seed_change.build_change),
    "customer": (seed_customer, seed_customer.build_customer),
    "fraud": (seed_fraud, seed_fraud.build_fraud),
    "catalogue": (seed_catalogue, seed_catalogue.build_catalogue),
    "care": (seed_care, seed_care.build_care),
    "billing": (seed_billing, seed_billing.build_billing),
    "orders": (seed_orders, seed_orders.build_orders),
    "field": (seed_field, seed_field.build_field),
    "business": (seed_business, seed_business.build_business),
    "wholesale": (seed_wholesale, seed_wholesale.build_wholesale),
    "compliance": (seed_compliance, seed_compliance.build_compliance),
}


def build_all(today: date) -> dict:
    data: dict = {}
    for _, build in SEEDS.values():
        part = build(today)
        clash = set(part) & set(data)
        if clash:
            raise ValueError(f"Two systems use the same record set name: {sorted(clash)}")
        data.update(part)
    seed_compliance.add_to_other_systems(data, today)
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
