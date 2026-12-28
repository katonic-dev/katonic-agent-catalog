"""The Zendesk door of the support system: the tools of the product's own plugin and a part of its public API, on the
company's records.

README.md beside this file says what the door plays, what it leaves out and where it had to choose.
"""

from __future__ import annotations

from ..door import NamedDoor
from .routes import ROUTES
from .shared import accepts, refusal
from .tools import HANDLERS

DOOR = NamedDoor.from_spec("zendesk", handlers=HANDLERS, routes=ROUTES, refusal=refusal, accepts=accepts)
