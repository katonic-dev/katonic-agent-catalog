"""The Salesforce door of the sales system: the tools of the product's own hosted MCP servers, on the company's records.

README.md beside this file says what the door plays, what it leaves out and where it had to choose.
"""

from __future__ import annotations

from ..door import NamedDoor
from .changes import CHANGES
from .tools import READS

DOOR = NamedDoor.from_spec("salesforce", {**READS, **CHANGES})
