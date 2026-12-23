"""Builds the whole starting data set. The same company date gives the same data.

Each module seed_<name>.py of this package (but seed_common) is one part of the data: it gives build(today), a dict of
record sets, and may give counts(d) for the landing page and EVENTS, the arrivals it can simulate. A part is found by
its file name, so a new system adds its own seed module and changes no file here. A record set's name starts with the
letters of its system, and no two parts use the same name.
"""

from __future__ import annotations

import importlib
import pkgutil
from datetime import date
from pathlib import Path

NOT_A_PART = {"seed", "seed_common"}


def parts() -> dict:
    """name -> module, in the order of their names."""
    here = str(Path(__file__).resolve().parent)
    names = sorted(i.name for i in pkgutil.iter_modules([here]) if i.name.startswith("seed_") and i.name not in NOT_A_PART)
    return {name: importlib.import_module(f"{__package__}.{name}") for name in names}


def build_all(today: date) -> dict:
    data: dict = {}
    for name, module in parts().items():
        part = module.build(today)
        clash = set(part) & set(data)
        if clash:
            raise ValueError(f"{name} uses a record set name another part uses: {sorted(clash)}")
        data.update(part)
    return data


def counts_all(d: dict) -> dict:
    out: dict = {}
    for module in parts().values():
        if hasattr(module, "counts"):
            out.update(module.counts(d))
    return out


def event_makers() -> dict:
    """Every kind of arrival the company can simulate: kind -> (system, maker). A seed module lists its own in EVENTS,
    and names its system in SYSTEM."""
    out: dict = {}
    for module in parts().values():
        for kind, maker in getattr(module, "EVENTS", {}).items():
            out[kind] = (module.SYSTEM, maker)
    return out
