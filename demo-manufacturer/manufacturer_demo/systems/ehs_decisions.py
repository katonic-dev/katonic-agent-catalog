"""EHS system, the changes named staff make, and the rules they are held to. Registered on the EHS app by ehs.build."""

from __future__ import annotations

from ..common import Ctx
from .decisions import register_rules


def register(app, ctx: Ctx) -> None:
    register_rules(app, ctx, "ehs", "EHS system")
