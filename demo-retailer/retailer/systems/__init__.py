"""What the systems share: the text types of their bodies, the limit of a figure, and the check of a date and a month."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from pydantic import AfterValidator, Field


MOST = 1_000_000_000  # the largest figure a call takes, either way, so that no sum or product of figures runs over
PERIOD_RE = r"^[1-9][0-9]{3}-(0[1-9]|1[0-2])$"  # a month as YYYY-MM. \d would take the digits of any script

# characters that Unicode counts as letters and that show nothing: the Hangul fillers and the blank hieroglyphs
FILLERS = frozenset("\u115f\u1160\u3164\uffa0\U00013441\U00013442")


def has_words(text: str) -> bool:
    """True when a reader can see a letter or a digit. Spaces, a tab and a character that shows nothing are a blank."""
    return any(c.isalnum() and c not in FILLERS for c in text)


def _filled(text: str) -> str:
    if not has_words(text):
        raise ValueError("it needs at least one letter or digit. Nothing was saved or changed")
    return text


def _can_be_written(text: str) -> str:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("it holds half of a character, which no answer can carry. Nothing was saved or changed") from None
    return text


Filled = Annotated[str, AfterValidator(_can_be_written), AfterValidator(_filled)]  # a person, or words that are needed
Text = Annotated[str, AfterValidator(_can_be_written)]  # a text that may be empty: a note, a summary, a date, an id
Drafter = Annotated[str, AfterValidator(_can_be_written),
                    AfterValidator(lambda text: text if has_words(text) else "agent")]  # who wrote a draft
Count = Annotated[int, Field(ge=0, le=MOST)]  # one of a set of counts


def as_given(text: str) -> str:
    """A value in the words of a refusal: a blank would show as a gap."""
    return text if text.strip() else "(empty)"


def is_date(text: str) -> bool:
    """True for a day that exists, written as YYYY-MM-DD."""
    try:
        return date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False
