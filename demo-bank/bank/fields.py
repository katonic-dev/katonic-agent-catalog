"""Kinds of field the systems share: the name of a person, the name of a person or a company, the name of whoever wrote a draft, a text with words in it, any other text, the version of a draft, and a figure. Also a date of a query."""

from __future__ import annotations

import math
import unicodedata
from datetime import date
from typing import Annotated, Any

from fastapi import HTTPException
from pydantic import AfterValidator, Field
from pydantic_core import PydanticCustomError

EMPTY_LETTERS = "\u115f\u1160\u2800\u3164\uffa0\U00013441\U00013442\U0001d159"  # characters Unicode counts as letters or signs and that show nothing
SMALLEST_AMOUNT, LARGEST_AMOUNT = 0.01, 1e12


def shows_a_name(text: str) -> bool:
    """Whether a text holds a character a reader can see: not only spaces, control, format or combining characters."""
    return any(unicodedata.category(ch)[0] not in "CZM" and ch not in EMPTY_LETTERS for ch in text)


def _named(text: str) -> str:
    if not shows_a_name(text):
        raise PydanticCustomError("blank_name", "It needs the name of a person, and it holds no visible character. Nothing was changed.")
    return text


def _party(text: str) -> str:
    if not shows_a_name(text):
        raise PydanticCustomError("blank_name", "It needs the name of a person or a company, and it holds no visible character. Nothing was changed.")
    return text


def _stored(text: str) -> str:
    """A text that can be kept and sent: half of a pair of characters (a lone surrogate) stands for nothing in any answer."""
    if any("\ud800" <= ch <= "\udfff" for ch in text):
        raise PydanticCustomError("not_a_text", "It holds half of a pair of characters, which cannot be stored. Nothing was changed.")
    return text


def _worded(text: str) -> str:
    if not shows_a_name(text):
        raise PydanticCustomError("blank_text", "It needs words, and it holds no visible character. Nothing was changed.")
    return text


def _finite(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        raise PydanticCustomError("finite_number", "Input should be a finite number")
    for inner in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
        _finite(inner)
    return value


def a_date(text: str | None, name: str) -> str:
    """A date of a query as YYYY-MM-DD, and an empty text where none is given. The records are compared with it as text, so
    every read that filters by a date reads the date first."""
    text = (text or "").strip()
    try:
        return date.fromisoformat(text).isoformat() if text else ""
    except ValueError:
        raise HTTPException(422, f"{name} {text!r} is not a date written YYYY-MM-DD. Nothing was read.")


PersonName = Annotated[str, Field(min_length=1), AfterValidator(_named)]
PartyName = Annotated[str, Field(min_length=1), AfterValidator(_party)]  # who a record is about, not who acts
DraftVersion = Annotated[int, Field(ge=1)]  # the version number of a saved draft, as the save returned it
ReadableText = Annotated[str, Field(min_length=1), AfterValidator(_worded)]  # a reason, or any other text a record must be able to show
PlainText = Annotated[str, AfterValidator(_stored)]  # an optional text
NameOrAgent = Annotated[str, AfterValidator(_stored), AfterValidator(lambda text: text if shows_a_name(text) else "agent")]
FiniteNumber = Annotated[float, Field(allow_inf_nan=False)]  # JSON has no NaN and no Infinity, so neither is a figure
FieldValues = Annotated[dict[str, Any], AfterValidator(_finite)]


def is_an_amount(value: float) -> bool:
    """Whether a figure read off a document is an amount of money the sums can be worked out with."""
    return value == 0 or SMALLEST_AMOUNT <= abs(value) <= LARGEST_AMOUNT


AMOUNT_WORDS = f"0 or an amount from {SMALLEST_AMOUNT} to {LARGEST_AMOUNT:,.0f}"
