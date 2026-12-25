"""What the systems share: the text types of their bodies and the check of a date."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from pydantic import AfterValidator


def has_words(text: str) -> bool:
    """A blank is any text with no letter and no digit: spaces, a tab, or a character that shows nothing."""
    return any(c.isalnum() for c in text)


def _filled(text: str) -> str:
    if not has_words(text):
        raise ValueError("it needs at least one letter or digit. Nothing was saved or changed")
    return text


Filled = Annotated[str, AfterValidator(_filled)]  # the name of a person, or the words a change rests on
Drafter = Annotated[str, AfterValidator(lambda text: text if has_words(text) else "agent")]  # who wrote a draft


def is_date(text: str) -> bool:
    """True for a day that exists, written as YYYY-MM-DD."""
    try:
        return date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False
