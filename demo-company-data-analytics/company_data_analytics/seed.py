"""Builds the whole starting data set. The same company date gives the same data.

Each system has a base seed module, seed_<system>.py, and parts, seed_<system>_<part>.py. A part is found by its file
name, in name order, so a new part is added without touching a shared file. Each module gives build(today) -> the record
sets it holds, and may give counts(d) for the landing page and EVENTS for the arrivals it can simulate.
"""

from __future__ import annotations

import importlib
import pkgutil
from datetime import date

SYSTEMS = ["catalogue", "warehouse", "pipelines", "reporting", "models", "masterdata"]


def seed_modules() -> dict:
    """system -> [base module, part modules in name order]."""
    package = importlib.import_module(__package__ or "company_data_analytics")
    names = sorted(m.name for m in pkgutil.iter_modules(package.__path__))
    out: dict = {}
    for system in SYSTEMS:
        found = [f"seed_{system}"] + [n for n in names if n.startswith(f"seed_{system}_")]
        out[system] = [importlib.import_module(f"{package.__name__}.{n}") for n in found if n in names]
    return out


def build_all(today: date) -> dict:
    data: dict = {}
    for modules in seed_modules().values():
        for module in modules:
            part = module.build(today)
            clash = set(part) & set(data)
            if clash:
                raise ValueError(f"Two seed modules use the same record set name: {sorted(clash)}")
            data.update(part)
    return data


def counts_all(d: dict) -> dict:
    out: dict = {}
    for modules in seed_modules().values():
        for module in modules:
            if hasattr(module, "counts"):
                out.update(module.counts(d))
    return out


def event_makers() -> dict:
    """Every kind of arrival the company can simulate: kind -> (system, maker). A seed module lists its own in EVENTS."""
    out: dict = {}
    for system, modules in seed_modules().items():
        for module in modules:
            for kind, maker in getattr(module, "EVENTS", {}).items():
                if kind in out:
                    raise ValueError(f"Two seed modules simulate the same kind of arrival: {kind}")
                out[kind] = (system, maker)
    return out
