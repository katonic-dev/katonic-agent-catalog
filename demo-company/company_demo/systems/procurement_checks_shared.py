"""Procurement, the pieces the six checks of group 4 share: the validators of a mark and a proposal, a vendor's name, a
quantity as written, the rows with their standings and the proposal they give, a section's text sentence by sentence, an
amount in cents, and the helpers each part's operations use (a record held or 404, a closed month or 409, the versions
saved)."""

from __future__ import annotations

import re

from fastapi import HTTPException
from pydantic import Field, field_validator

from ..common import not_found
from ..seed_registry import vendor_of
from .procurement_contracts import read_review_month, run_day
from .procurement_shared import c, clean_proposal, dec, first_that_applies, long_date, standings_sentence, upper
from .procurement_suppliers import month_words

NOTE = "The system names the records only and judges no person."
SUMMARY = Field("", description="The few lines of summary above the table. May be left empty.")
AUTHOR = Field("agent", description="Who wrote the draft. Free text.")


def mark_validator(choices):
    def check(cls, value):
        return clean_proposal(value, choices)
    return field_validator("mark", mode="before")(classmethod(check))


def proposal_validator(choices):
    def check(cls, value):
        return clean_proposal(value, choices)
    return field_validator("proposal", mode="before")(classmethod(check))


def vendor_name(d, vendor_id) -> str:
    return (vendor_of(d, vendor_id) or {}).get("name") or str(vendor_id)


def qty(x) -> str:
    """A quantity as written: 40, 2.5."""
    q = dec(x)
    return str(int(q)) if q == q.to_integral_value() else format(q.normalize(), "f")


def result(rows: list, order: list, otherwise: str) -> dict:
    """The rows, the sentence that lists them by standing, and the first proposal of the order their standings give."""
    return {"rows": rows, "standings_sentence": standings_sentence(rows) if rows else "",
            "proposal_the_rules_give": first_that_applies([r["standing"] for r in rows], order, otherwise)}


def sentences_of(text: str) -> list[str]:
    """A section's text, sentence by sentence: each sentence ends with its full stop."""
    return [s.strip() for s in re.split(r"(?<=[.?!])\s+", str(text or "").strip()) if s.strip()]


def cents(quantity, price) -> int:
    return c(dec(quantity) * dec(price))


def helpers(st):
    """The company's data, its date, a record held (or 404), a closed month (or 409), and the versions saved in a book."""
    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def held(record_set: str, kind: str, ident) -> dict:
        rid = upper(ident)
        rec = d().get(record_set, {}).get(rid)
        if rec is None:
            raise not_found(kind, rid, f"The procurement system holds no {kind} with that id. Nothing else was looked up "
                                       "and nothing was saved.")
        return rec

    def closed(value, what: str) -> tuple[str, str]:
        ym, read = read_review_month(value, st.settings.company_today)
        if ym >= today()[:7]:
            raise HTTPException(409, f"{what} for {month_words(ym)} {'are' if what.endswith('s') else 'is'} checked once the "
                                     f"month has ended; the run is on {long_date(run_day(ym))}. Nothing was saved.")
        return ym, read

    def versions(book: str, wanted=None) -> list:
        return [{"id": x["id"], **{k: v for k, v in x.items() if k not in ("id", "drafts")}, **ver}
                for x in sorted(d().get(book, {}).values(), key=lambda x: x["id"])
                if wanted is None or x["id"] == wanted for ver in x.get("drafts", [])]

    return d, today, held, closed, versions
