"""The guard of what reads: a tool or a route of a named door that is marked as reading changes nothing in the service.

The service keeps no record of what such a call changed (it skips the pass over the records), so a mark that is wrong
would hide a change. While a test of a named door runs, the guard looks before and after every handler that is marked as
reading, of every door, and the test in which one changed something fails. conftest.py switches it on for the test files
named test_named_*, so those files need no line of their own. NAMED_DOORS_GUARD=off switches it off.
"""

import marshal
import os
import threading

from company_demo.named.door import NamedDoor
from company_demo.store import digest

WATCHED = ("data", "counters", "simulated", "events", "subscriptions")
SAYS = {"data": "the records", "counters": "the counters", "simulated": "the simulated arrivals", "events": "the events",
        "subscriptions": "the subscriptions"}
ALLOWED = os.environ.get("NAMED_DOORS_GUARD", "on").strip().lower() != "off"
on = False           # set by conftest.py for the length of a test
answered: set = set()    # (door, tool or route) of each reading handler that answered while the guard was on
found: list = []     # one sentence for each reading handler that changed something
_here = threading.local()
_real_init = NamedDoor.__init__


def _picture(store) -> dict:
    """What the store holds, as bytes. marshal writes a value by its content alone and is the quickest way there is; a
    record it cannot write (a date, say) is written as the service itself does."""
    def written(value):
        try:
            return marshal.dumps(value, 2)
        except ValueError:
            return digest(value)

    return {name: written(getattr(store, name)) for name in WATCHED}


def _guarded(door: str, name: str, handler):
    def run(call):
        if not on or getattr(_here, "inside", False):  # what a reading handler asks is inside its own picture
            return handler(call)
        _here.inside, before = True, _picture(call.store)
        try:
            value = handler(call)
            answered.add((door, name))
            return value
        finally:
            _here.inside = False
            after = _picture(call.store)
            changed = [what for what in WATCHED if after[what] != before[what]]
            if changed:
                found.append(f"{name} of the door {door} is marked as reading and changed "
                             f"{' and '.join(SAYS[what] for what in changed)}.")

    return run


def _init(self, spec, handlers, routes=None, *more, **named):
    def reading(records, given):
        return {name: _guarded(spec.get("door", ""), name, handler)
                if (records.get(name) or {}).get("effect") == "read" else handler for name, handler in given.items()}

    if routes is not None:
        recorded = (spec.get("api") or {}).get("routes")
        routes = reading(recorded if isinstance(recorded, dict) else {}, routes)
    _real_init(self, spec, reading(spec.get("tools") or {}, handlers), routes, *more, **named)


def install() -> None:
    """Watch every door made from now on. The doors of the company are made when the service is first built."""
    if ALLOWED:
        NamedDoor.__init__ = _init


def taken() -> list:
    """What was found since it was last asked."""
    out = list(found)
    found.clear()
    return out
