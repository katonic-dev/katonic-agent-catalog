"""CMMS, the changes named staff make, and the rules they are held to. Registered on the CMMS app by cmms.build."""

from __future__ import annotations

from ..common import Ctx
from .decisions import register_rules


def register(app, ctx: Ctx) -> None:
    register_rules(app, ctx, "cmms", "CMMS")
