"""The systems of the company. Each module of this folder that sets KEY is one system, mounted at /<KEY>; a module
whose name ends in _shared holds pieces two systems share and is not a system.

A system module gives KEY, TITLE, LINE, ORDER (its place on the landing page and in the tests), SAMPLE_READ (one read
the MCP test makes: operation, arguments, a field of the answer and its value) and build(ctx). A new system is a new
module here and a seed module seed_<KEY>.py beside the package's other seeds: no list names either.
"""

from __future__ import annotations

import importlib
import pkgutil


def discovered() -> list:
    found = []
    for info in pkgutil.iter_modules(__path__):
        if info.name.endswith("_shared"):
            continue
        module = importlib.import_module(f"{__name__}.{info.name}")
        if getattr(module, "KEY", None):
            found.append(module)
    return sorted(found, key=lambda m: (m.ORDER, m.KEY))
