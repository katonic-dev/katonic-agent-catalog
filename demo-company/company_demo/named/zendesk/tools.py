"""The three tools of the Zendesk door that are no route and have a handler of their own. The other 31 are routes."""

from __future__ import annotations

from . import pending

HANDLERS = {**pending.HANDLERS}
