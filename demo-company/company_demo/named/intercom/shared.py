"""What the parts of the Intercom door share: a refusal and the teammate of a call. The times, the text as HTML and the
card numbers come from support_records.py, which every door on the support records uses."""

from __future__ import annotations

from ..door import Call, DoorError
from ..support_records import (DEPARTMENT, as_html, as_text, card_endings, clean, masked, moment,  # noqa: F401
                               plain_text, spaced, stamp, still_ahead, teammates, unix)

API = "2.19"                 # the version of the product's public API whose layouts the answers follow
DEFAULT_USER = "EMP-3384"    # the teammate the door acts as when the address names none


def refuse(code: str, message: str, reason: str | None = None) -> DoorError:
    """A refusal in the product's error layout: raise what this gives.

    code is one of the product's error codes. message is ours. request_id is null: the product gives a random
    one, and nothing here is random.
    """
    return DoorError({"type": "error.list", "request_id": None, "errors": [{"code": code, "message": message}]},
                     reason or message)


def acting(call: Call) -> str:
    """The employee key of the teammate a call acts as. Anyone who is not a teammate is refused."""
    user = call.option("user") or DEFAULT_USER
    if user not in teammates(call.store):
        raise refuse("unauthorized",
                     f"{user} is not a teammate of this workspace. The address names the teammate as ?user=EMP-..., "
                     f"an employee of the company's customer service. Without it the door acts as {DEFAULT_USER}.")
    return user
