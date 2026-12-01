"""Pieces the three parts of the legal seed share: a written date moved with the company date, the rule table, and the
words the legal records use. Every date of the legal data is written as it reads for 30 Nov 2026 and built the same
number of days from the company date, so the data moves with the company date."""

from __future__ import annotations

from datetime import date

from .seed_common import long_date
from .seed_registry import written_to_date

ENTITY_NAMES = {"ENT-1": "Tarnwell Manufacturing", "ENT-2": "Tarnwell Distribution", "ENT-3": "Tarnwell Services"}
COMMERCIAL, GENERAL, DISPUTES, PRIVACY, LEGAL_OPS, PARALEGAL, IP_COUNSEL = (
    "EMP-3441", "EMP-3440", "EMP-3442", "EMP-3443", "EMP-3444", "EMP-3445", "EMP-3446")


def w(today: date, written: str) -> str:
    """'27 Nov 2026' -> the date as many days from the company date as 27 Nov 2026 is from 30 Nov 2026."""
    return written_to_date(today, written)


def wt(today: date, written: str, clock: str) -> str:
    return f"{w(today, written)}T{clock}"


def day_month(iso: str) -> str:
    """2026-12-30 -> 30 Dec (a yearly date in a clause's words)."""
    return " ".join(long_date(iso).split()[:2])


def rules_table(rules: list[tuple[str, str]]) -> dict:
    """Legal rules are kept under keys starting LG- so no key meets an id another system holds; each keeps its own id."""
    return {f"LG-{rid}": {"id": rid, "text": text} for rid, text in rules}
