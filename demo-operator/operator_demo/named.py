"""The name of a member of staff in a request.

A change is made for a named person. A name that is empty or only spaces is no name, so a field of the type Name
refuses it as it refuses a missing one, and keeps the name without the spaces around it.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BeforeValidator


def a_name(value):
    """A name that is empty or only spaces is no name."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a name is needed: the name of the member of staff, not empty")
    return value.strip()


Name = Annotated[str, BeforeValidator(a_name)]
