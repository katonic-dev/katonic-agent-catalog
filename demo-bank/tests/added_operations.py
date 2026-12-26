"""The changes made by named staff, counted where a test counts the operations of a system or of the bank.

The test file of a system's changes, tests/test_decisions_<system>.py, lists their operation ids in CHANGES. A test that
counts operations adds them from there, so a change is listed once, next to its own tests.
"""

import importlib
from pathlib import Path


def added(system: str) -> set:
    """The operation ids in CHANGES of the system's own test file, and an empty set where it has none."""
    name = f"test_decisions_{system}"
    if not (Path(__file__).parent / f"{name}.py").exists():
        return set()
    return set(importlib.import_module(name).CHANGES)


def added_count(systems) -> int:
    return sum(len(added(s)) for s in systems)
