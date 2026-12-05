"""The day a list is asked for.

A list of the simulated operator (the morning's stopped orders, the night's flagged accounts, a region's reconciliation,
a segment's signs of leaving, a region's links or equipment) is worked out from the records as they stand on the operator
date. A read of such a list takes the day it is asked for: left empty, the operator date. For any other day the system
lists nothing and says that it holds no list for that day, since it keeps no list of an earlier day and works out none
for a day to come.
"""

from __future__ import annotations

from datetime import date, datetime

from fastapi import HTTPException

from .seed_common import long_date

DAY_DESCRIPTION = ("The day of the list, as 2026-11-28 or 28 Nov 2026. Leave empty for the operator date. The system works out "
                   "the list for the operator date only: for another day it lists nothing and its sentence says that it holds "
                   "no list for that day.")


def day_asked(value: str | None, today: date) -> str:
    """The day asked for, as 2026-11-28. Empty is the operator date. A day written as 2026-11-28, 28 Nov 2026 or
    28 November 2026 is read; anything else is refused with 422 and the words of the refusal say how to write it."""
    text = " ".join(str(value or "").replace(",", " ").split()).rstrip(".")
    if not text:
        return today.isoformat()
    for fmt in ("%Y-%m-%d", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    raise HTTPException(422, f"day is a date, for example {today.isoformat()} or {long_date(today.isoformat())}. '{value}' is "
                             "not one. Nothing was read or saved.")


def day_fields(day: str, today: date) -> dict:
    """The fields every list read gives on its day: the day asked for, in words, and whether the system holds a list for it."""
    return {"day": day, "day_written_out": long_date(day), "list_held_for_the_day": day == today.isoformat()}
