"""Pieces the three parts of the office seed share: a written date moved with the company date, and the words a date is
said in, in English and in Arabic. Every date of the office data is written as it reads for 30 Nov 2026 and built the same
number of days from the company date, so the data moves with the company date. A date said in a transcript, a document
or a report is built the same way, so the words always name the day the record holds."""

from __future__ import annotations

from datetime import date

from .seed_common import long_date
from .seed_registry import written_to_date

FULL_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")
ARABIC_MONTHS = ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر",
                 "ديسمبر")


def w(today: date, written: str) -> str:
    """'27 Nov 2026' -> the date as many days from the company date as 27 Nov 2026 is from 30 Nov 2026."""
    return written_to_date(today, written)


def said(today: date, written: str) -> str:
    """'4 Dec 2026' -> '4 December', the day moved with the company date, as a person says it in a meeting."""
    day = date.fromisoformat(w(today, written))
    return f"{day.day} {FULL_MONTHS[day.month - 1]}"


def said_ar(today: date, written: str) -> str:
    """'8 Dec 2026' -> '8 ديسمبر', the day moved with the company date, as it is said in Arabic."""
    day = date.fromisoformat(w(today, written))
    return f"{day.day} {ARABIC_MONTHS[day.month - 1]}"


def written(today: date, text: str) -> str:
    """'27 Nov 2026' -> the same day moved with the company date, written out as 27 Nov 2026."""
    return long_date(w(today, text))
