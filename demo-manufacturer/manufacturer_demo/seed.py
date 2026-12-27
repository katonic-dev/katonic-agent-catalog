"""Builds the whole starting data set. The same company date gives the same data."""

from __future__ import annotations

from datetime import date

from . import seed_cmms, seed_decisions, seed_ehs, seed_erp, seed_mes, seed_qms

# One seed module for each system, in the order the systems are listed. Each gives build_<system>(today) and counts(d).
SEEDS = {
    "erp": (seed_erp, seed_erp.build_erp),
    "qms": (seed_qms, seed_qms.build_qms),
    "cmms": (seed_cmms, seed_cmms.build_cmms),
    "mes": (seed_mes, seed_mes.build_mes),
    "ehs": (seed_ehs, seed_ehs.build_ehs),
}


def build_all(today: date) -> dict:
    data: dict = {}
    for _, build in SEEDS.values():
        part = build(today)
        clash = set(part) & set(data)
        if clash:
            raise ValueError(f"Two systems use the same record set name: {sorted(clash)}")
        data.update(part)
    data["decision_rules"] = seed_decisions.build_decision_rules()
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
