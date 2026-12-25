"""Onboarding, part 2: the plain reads of an account opening application and the dates a reader's check turns on.
Registered on the onboarding app by onboarding.build.

A reader that checks an application itself reads it here: the application as it was received, with the form as the
applicant typed it and the list of its documents, and each document as it reads, with the notes of the person who
scanned it. Nothing in these reads is worked out: no checklist marked against the bank's requirements, no age of a
document, no date of a document taken out of its words, no earlier file. One operation works out the dates: given the
dates read off the documents, it gives each one's distance in days from the bank's date, whether an identity document
has expired, whether a proof of address is within the bank's rule and the applicant's age in years. It decides nothing
and saves nothing.
"""

from __future__ import annotations

import re
from datetime import date

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, not_found, reg

WHATS = ("date of birth", "date of issue", "date of expiry", "document date")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
FORM_KEYS = ("application_id", "kind", "status", "applicant", "product", "channel", "received", "form")


class DateRead(BaseModel):
    document_id: str = Field(..., min_length=1, description="The document the date was read from, for example OND-1001-01.")
    what: str = Field(..., min_length=1, description="What the date is: date of birth, date of issue, date of expiry or "
                                                     "document date (the date a proof of address was issued or dated).")
    date: str = Field(..., min_length=10, max_length=10, description="The date as YYYY-MM-DD, for example 2026-10-29.")


class DatesRead(BaseModel):
    dates: list[DateRead] = Field(default_factory=list, description="Every date read off the application's documents "
                                                                    "that a check turns on, one item each.")


def _written(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {SHORT_MONTHS[d.month - 1]} {d.year}"


def _years(born: date, on: date) -> int:
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def _from_bank_date(days: int, bank: str) -> str:
    """How far a date is from the bank date. days is the days before it, below zero for a date after it."""
    return f"{_days(abs(days))} {'after' if days < 0 else 'before'} the bank date {bank}"


def _days(n: int) -> str:
    return f"{n:,} day" + ("" if n == 1 else "s")


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    d = lambda: st.data
    app_p = Path(..., description="Application id, for example ONB-1001.")
    doc_p = Path(..., description="Document id, as the application lists it, for example OND-1001-02.")

    def application(i):
        a = d()["onb_applications"].get(i)
        if not a:
            raise not_found("application", i, "Use list_onboarding_applications to find ids.")
        return a

    def as_written(doc, with_text=True):
        out = {"document_id": doc["document_id"], "kind": doc["doc_type"], "title": doc["title"], "received": doc["received"]}
        if with_text:
            out["text"] = doc.get("document_text") or doc["text"]
        return out

    def max_age_days() -> int:
        rule = d()["onb_requirements"]["bank_rules"]["proof_of_address_max_age"]
        return int(re.search(r"(\d+) days", rule).group(1))

    @reg(app, "get", "/applications/{application_id}/as-received", "read_onboarding_application",
         "Read an application as it was received",
         "Read one account opening application as it was received: its id, kind (individual or business), status, the "
         "applicant, the product, the channel, the date received, the form exactly as the applicant typed it, and the "
         "list of its documents (id, kind as the branch filed it, title and date received). With with_text, each "
         "document's words as it reads, with the scan notes. Nothing is compared or worked out: no checklist, no age "
         "of a document, no earlier file. Read the words and compare them yourself.")
    def read_onboarding_application(application_id: str = app_p,
                                    with_text: bool = Query(False, description="True to give the words of every document in the same read.")):
        a = application(application_id)
        docs = [as_written(x, with_text) for x in d()["onb_documents"].get(application_id, {}).values()]
        return {**{k: a[k] for k in FORM_KEYS}, "documents": docs,
                "sentence": (f"{application_id} as received, with {len(docs)} document{'' if len(docs) == 1 else 's'}: "
                             + "; ".join(f"{x['document_id']} {x['title']}" for x in docs) + ".")}

    @reg(app, "get", "/applications/{application_id}/documents/{document_id}/as-written", "read_onboarding_document",
         "Read one document of an application as it reads",
         "Read one document of an account opening application as it reads: an identity card front and back, a bill or "
         "a statement as a letter, a statement in the applicant's own words, each with the notes of the person who "
         "scanned it. Gives the document's id, its kind as the branch filed it, its title, the date received and its "
         "words. No date is taken out of the words and no age is worked out.")
    def read_onboarding_document(application_id: str = app_p, document_id: str = doc_p):
        application(application_id)
        doc = d()["onb_documents"].get(application_id, {}).get(document_id)
        if not doc:
            raise not_found("document", document_id, "The application's read lists its documents.")
        return {"application_id": application_id, **as_written(doc)}

    @reg(app, "post", "/applications/{application_id}/dates", "work_out_onboarding_dates",
         "Work out the dates of an application's documents (reads only)",
         "Given an account opening application and the dates read off its documents (each with the document's id, what "
         "the date is and the date as YYYY-MM-DD), work out each against the bank's date today (read_on): its distance "
         "in days; for a date of expiry, whether the document has expired; for the document date of a proof of address, "
         "its age in days and whether it is within the bank's rule (90 days); for a date of birth, the age in whole "
         "years. Each item has a plain sentence. Sums only: it judges nothing else, decides nothing and saves nothing. "
         "A document that is not the application's, a kind of date off the list, a date that is not a date or a date of birth after the bank's date is "
         "refused with 422. An application id the system does not hold answers 404.")
    def work_out_onboarding_dates(body: DatesRead, application_id: str = app_p):
        a = application(application_id)
        docs = d()["onb_documents"].get(application_id, {})
        today = ctx.settings.bank_today
        limit = max_age_days()
        faults, out = [], []
        for x in body.dates:
            did, what = x.document_id.strip().upper(), " ".join(x.what.lower().split())
            if did not in docs:
                faults.append(f"{did} is not a document of {application_id}")
                continue
            if what not in WHATS:
                faults.append(f"{x.what} is not one of {', '.join(WHATS)}")
                continue
            try:
                when = date.fromisoformat(x.date)
            except ValueError:
                faults.append(f"{x.date} is not a date as YYYY-MM-DD")
                continue
            days = (today - when).days
            if what == "date of birth" and days < 0:
                faults.append(f"the date of birth {x.date} on {did} is after the bank date {today.isoformat()}")
                continue
            item = {"document_id": did, "what": what, "date": when.isoformat(), "days_before_the_bank_date": days}
            shown, bank = _written(when.isoformat()), _written(today.isoformat())
            if what == "date of expiry":
                item["expired"] = when < today
                item["sentence"] = (f"{did} expired on {shown}, {_days(days)} before the bank date {bank}." if when < today
                                    else f"{did} is valid until {shown}, {_days(-days)} after the bank date {bank}.")
            elif what == "document date":
                item["age_days"] = days
                if docs[did]["doc_type"] == "proof_of_address":
                    item["within_the_rule"] = 0 <= days <= limit
                    item["sentence"] = (f"{did} is dated {shown}, {_from_bank_date(days, bank)}, "
                                        + (f"within the {limit} days the bank allows for a proof of address."
                                           if item["within_the_rule"] else
                                           f"outside the {limit} days the bank allows for a proof of address."))
                else:
                    item["sentence"] = f"{did} is dated {shown}, {_from_bank_date(days, bank)}."
            elif what == "date of birth":
                item["age_years"] = _years(when, today)
                item["sentence"] = f"The date of birth {shown} on {did} gives an age of {item['age_years']} years at the bank date {bank}."
            else:
                item["sentence"] = f"{did} was issued on {shown}, {_from_bank_date(days, bank)}."
            out.append(item)
        if faults:
            raise HTTPException(422, "The dates were not worked out: " + "; ".join(faults) + ". Nothing was saved.")
        return {"application_id": a["application_id"], "read_on": today.isoformat(), "proof_of_address_max_age_days": limit,
                "dates": out}
