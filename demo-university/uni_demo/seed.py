"""Builds the whole starting data set. The same university date gives the same data."""

from __future__ import annotations

from datetime import date

from . import seed_admissions, seed_finance, seed_records, seed_timetabling, seed_welfare

# One seed module for each system, in the order the systems are listed. Each gives build_<system>(today) and counts(d).
SEEDS = {
    "records": (seed_records, seed_records.build_records),
    "admissions": (seed_admissions, seed_admissions.build_admissions),
    "timetabling": (seed_timetabling, seed_timetabling.build_timetabling),
    "finance": (seed_finance, seed_finance.build_finance),
    "welfare": (seed_welfare, seed_welfare.build_welfare),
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
    """Every kind of arrival the university can simulate: kind -> (system, maker). A seed module lists its own in EVENTS."""
    out: dict = {}
    for system, (module, _) in SEEDS.items():
        for kind, maker in getattr(module, "EVENTS", {}).items():
            out[kind] = (system, maker)
    return out
