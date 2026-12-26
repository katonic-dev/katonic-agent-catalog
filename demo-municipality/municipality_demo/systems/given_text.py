"""What every body takes as a text and as a figure: a needed text shows something, a figure can be worked with, a saved
draft has a writer, and the words of a quote are in the text it names."""

from __future__ import annotations

import unicodedata
from typing import Annotated

from pydantic import AfterValidator, Field

# Letters, marks and symbols that show nothing: the Hangul fillers, the empty braille cell, the grapheme joiner, the
# Khmer inherent vowels and the variation selectors.
FILLERS = {*"\u115f\u1160\u3164\uffa0\u2800\u034f\u17b4\u17b5\u180b\u180c\u180d\u180f",
           *map(chr, range(0xfe00, 0xfe10)), *map(chr, range(0xe0100, 0xe01f0))}
LARGEST = 1e12  # the largest figure the systems work with


def shows_nothing(text: str) -> bool:
    """True for an empty text and for one of spaces, control, format and filler characters only."""
    return all(c.isspace() or c in FILLERS or unicodedata.category(c) in ("Cc", "Cf") for c in text)


def _shown(value: str) -> str:
    if shows_nothing(value):
        raise ValueError("a text is needed, and this one shows nothing. Nothing was saved.")
    return value


def quoted_in(given: str, text: str) -> bool:
    """The words of a quote are in the text letter for letter, end marks stripped. A quote of nothing is in no text."""
    bare = " ".join(given.split()).strip(" .,;:")
    return bool(bare) and bare in text


NeededText = Annotated[str, Field(min_length=1), AfterValidator(_shown)]
DraftedBy = Annotated[str, AfterValidator(lambda value: "agent" if shows_nothing(value) else value)]
# A figure read off a paper: a number, not infinite and not beyond what a sum can hold. SignedFigure may be below zero.
Figure = Annotated[float, Field(allow_inf_nan=False, le=LARGEST)]
SignedFigure = Annotated[float, Field(allow_inf_nan=False, ge=-LARGEST, le=LARGEST)]
