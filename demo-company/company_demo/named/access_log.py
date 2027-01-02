"""The company's key in the server's own log.

uvicorn writes the address of every request into its access log, and a key that was sent in an address by mistake would
stand there. One filter on that logger writes it as ***, for the keys of every service of this process.
"""

from __future__ import annotations

import logging
from urllib.parse import unquote

from .checks import SHORTEST_KEY, key_out_of

LOGGER = "uvicorn.access"


class KeyFilter(logging.Filter):
    """Writes the keys it knows as ***, plain or percent encoded, in any case of letters. It drops no line."""

    def __init__(self):
        super().__init__()
        self.keys: list[str] = []

    def add(self, key: str) -> None:
        """uvicorn writes a path with its percent signs read. So a key that holds an escape is also looked for so."""
        read = unquote(key)
        for one in (key, read if len(read) >= SHORTEST_KEY else ""):
            if one and one not in self.keys:
                self.keys = sorted([*self.keys, one], key=len, reverse=True)  # the longest first: one may hold another

    def _without(self, value):
        if isinstance(value, str):
            for key in self.keys:
                value = key_out_of(value, key)
        return value

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple) and record.args:
            record.args = tuple(self._without(value) for value in record.args)
        else:
            record.msg = self._without(record.msg)
        return True


def keep_out_of_the_log(key: str) -> None:
    """Keep this key out of the access log. The logger holds one filter, however many services one process builds."""
    logger = logging.getLogger(LOGGER)
    held = next((one for one in logger.filters if isinstance(one, KeyFilter)), None)
    if held is None:
        held = KeyFilter()
        logger.addFilter(held)
    held.add(key)
