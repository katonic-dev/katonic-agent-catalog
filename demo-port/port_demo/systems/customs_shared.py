"""Small pieces the parts of the customs system share: money and percentages worked out the way the area file fixes them
(to the cent and to two decimals, rounded half up; a limit compared exactly, never after rounding), the country list, and
figures written out. The words, proposals and measures are the terminal's (terminal_shared), read the same way."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from ..seed_common import long_date
from .terminal_shared import flat


def dec(value) -> Decimal:
    return Decimal(str(value))


def cents(value) -> float:
    """An amount in USD to the cent, rounded half up."""
    return float(dec(value).quantize(Decimal("0.01"), ROUND_HALF_UP))


def per_cent(part, whole) -> float | None:
    """The size of part in per cent of whole, to two decimals, rounded half up. None when whole is nothing."""
    if not whole:
        return None
    return float((abs(dec(part)) * 100 / dec(whole)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def within(part, whole, limit: str) -> bool:
    """Whether the size of part is at most limit per cent of whole, compared exactly: a value on the limit is within it."""
    return abs(dec(part)) * 100 <= dec(whole) * dec(limit)


def usd(amount) -> str:
    return f"USD {cents(amount):,.2f}"


def pct_text(value: float | None) -> str:
    return "cannot be told" if value is None else f"{value:.2f} per cent"


def n(value) -> str:
    """A count or a weight as written: 24,600 or 1.5."""
    if value is None:
        return "blank"
    value = float(value)
    return f"{int(value):,}" if value.is_integer() else f"{value:,.2f}".rstrip("0").rstrip(".")


def rate_text(rate) -> str:
    return "none" if rate is None else f"{rate:g}%"


def date_text(iso: str | None) -> str:
    return long_date(iso) if iso else "no date"


def letters(text) -> str:
    """A name or a text with case, spacing and punctuation taken out: what DR-3 and the country list compare."""
    return " ".join("".join(c.lower() if c.isalnum() else " " for c in str(text or "")).split())


def country_by_the_list(d: dict, written: str | None) -> str | None:
    """The country the list makes of a name as written, or None when the list holds no such name. The list is the
    register's simulated countries with the names each is also written as."""
    want = letters(written)
    if not want:
        return None
    for c in d.get("rg_countries", {}).values():
        names = [c.get("name", "")] + list(c.get("also_written", []))
        if any(letters(x) == want for x in names):
            return c.get("name")
    return None


def is_blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, dict):
        return any(is_blank(v) for v in value.values())
    return False


def same_word(a, b) -> bool:
    return flat(a) == flat(b)
