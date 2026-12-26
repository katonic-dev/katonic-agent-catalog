"""Onboarding, part 3: the plain reads of a periodic review and the figures a reader's check turns on.
Registered on the onboarding app by onboarding.build.

A reader that prepares the refreshed profile of a periodic review itself reads it here: the review with the profile
the bank holds, the activity written on file at the last review, the bank's rating rule and the list of the fresh
documents; each fresh document as it reads; and the summary of the customer's account activity, month by month. Nothing
in these reads is worked out: no date is taken out of a document, no age of a document, no comparison with the profile,
no rating. One operation works out the figures: given the dates read off the fresh documents, it gives each one's
distance in days from the bank's date (for a proof of address, whether it is within the bank's 90 days), and it gives
the average credits of the last three full months against the monthly credits on file. It decides nothing and saves
nothing.
"""

from __future__ import annotations

import re
from datetime import date

from fastapi import HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, not_found, reg
from .onboarding_reads import _days, _from_bank_date, _written, _years

WHATS = ("date of birth", "date of issue", "date of expiry", "document date")
HOME_COUNTRY = "Meridia"
ACTIVITY_TIMES = 3
MONTHS_COUNTED = 3
HIGHER_RISK_OCCUPATIONS = ["precious metals", "precious stones", "bullion", "jewellery", "money transfer",
                           "currency exchange", "casino", "gambling", "betting", "arms dealer", "dealer in arms"]
RATING_RULE = [
    "The rating proposed after a review is the highest of the rating held and each rating the facts below call for. A "
    "review never lowers a rating: a lower rating is for a person to decide.",
    "High: the customer, or an owner, whose country, nationality or address is in a country on the bank's higher-risk "
    "list. That person also needs enhanced checks, which a person carries out.",
    "High: an occupation, or for a business a main activity, in a higher-risk category: dealing in precious metals, "
    "precious stones, bullion or jewellery; money transfer or currency exchange; a casino, gambling or betting; dealing "
    "in arms.",
    "Medium: a customer whose home address is outside Meridia, in a country that is not on the higher-risk list.",
    "Medium: credits to the customer's accounts that average more than 3 times the monthly credits on file, over the "
    "last three full months.",
    "A change of rating needs the approval of a named person before the review is completed.",
]
REVIEW_KEYS = ("review_id", "status", "review_reason", "customer_id", "last_review_date", "due_date", "risk_rating",
               "held_profile")
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


class ReviewDate(BaseModel):
    document_id: str = Field(..., min_length=1, description="The fresh document the date was read from, for example KYD-1001-02.")
    what: str = Field(..., min_length=1, description="What the date is: date of birth, date of issue, date of expiry or "
                                                     "document date (the date a proof of address or a letter was issued, "
                                                     "dated or signed).")
    date: str = Field(..., min_length=10, max_length=10, description="The date as YYYY-MM-DD, for example 2026-10-22.")


class ReviewDates(BaseModel):
    dates: list[ReviewDate] = Field(default_factory=list, description="Every date read off the review's fresh documents "
                                                                      "that a check turns on, one item each. Leave it "
                                                                      "empty for the activity alone.")


def _month(text: str) -> str:
    """2026-10 as Oct 2026."""
    return "%s %s" % (SHORT_MONTHS[int(text[5:7]) - 1], text[:4])


def _usd(amount: float) -> str:
    return "USD {:,.2f}".format(amount)


def register(app, ctx: Ctx) -> None:
    st = ctx.store
    d = lambda: st.data
    rev_p = Path(..., description="Review id, for example KYR-1001.")
    doc_p = Path(..., description="Document id, as the review lists it, for example KYD-1001-02.")

    def review(i):
        r = d()["kyc_reviews"].get(i)
        if not r:
            raise not_found("review", i, "Use list_kyc_reviews to find ids.")
        return r

    def as_written(doc, with_text=True):
        out = {"document_id": doc["document_id"], "kind": doc["doc_type"], "title": doc["title"], "received": doc["received"]}
        if with_text:
            out["text"] = doc.get("document_text") or doc["text"]
        return out

    def max_age_days() -> int:
        rule = d()["onb_requirements"]["bank_rules"]["proof_of_address_max_age"]
        return int(re.search(r"(\d+) days", rule).group(1))

    def activity_figures(r):
        act, monthly = r.get("activity") or {}, float((r.get("expected_activity") or {}).get("monthly_credits") or 0)
        months = (act.get("months") or [])[-MONTHS_COUNTED:]
        if not months or monthly <= 0:
            return {"months": [], "sentence": "No account activity or no monthly credits on file to compare."}
        average = round(sum(m["credits"] for m in months) / len(months), 2)
        times = round(average / monthly, 1)
        above = average > ACTIVITY_TIMES * monthly
        names = ", ".join(_month(m["month"]) for m in months[:-1]) + " and " + _month(months[-1]["month"])
        return {"activity_id": act.get("activity_id", ""), "months": [m["month"] for m in months],
                "average_monthly_credits": average, "monthly_credits_on_file": monthly, "times_on_file": times,
                "rule_times": ACTIVITY_TIMES, "above_the_rule": above,
                "sentence": ("Credits to the customer's accounts average %s a month over %s, %s times the monthly credits "
                             "on file, %s: %s the %d times of the bank's rule."
                             % (_usd(average), names, times, _usd(monthly), "more than" if above else "within", ACTIVITY_TIMES))}

    @reg(app, "get", "/reviews/{review_id}/as-held", "read_kyc_review", "Read a periodic review as the bank holds it",
         "Read one periodic review as the bank holds it: its id, status, reason, the customer (id, kind, name, customer "
         "since), the date of the last review and the date it was due, the risk rating held, the profile the bank holds, "
         "the activity written on file at the last review, the bank's higher-risk countries and its rating rule, and the "
         "list of the fresh documents (id, kind as filed, title and date received). With with_text, each document's "
         "words as it reads. Nothing is compared or worked out: no age of a document, no change, no rating proposed and "
         "no earlier draft. Read the words and compare them yourself.")
    def read_kyc_review(review_id: str = rev_p,
                        with_text: bool = Query(False, description="True to give the words of every fresh document in the same read.")):
        r = review(review_id)
        c = d()["customers"][r["customer_id"]]
        docs = [as_written(x, with_text) for x in d()["kyc_documents"].get(review_id, {}).values()]
        return {**{k: r[k] for k in REVIEW_KEYS},
                "customer": {k: c[k] for k in ("customer_id", "type", "name", "customer_since")},
                "expected_activity": (r.get("expected_activity") or {}).get("on_file", ""),
                "higher_risk_countries": ["Kharnovia (QP)"], "home_country": HOME_COUNTRY,
                "higher_risk_occupations": HIGHER_RISK_OCCUPATIONS, "rating_rule": RATING_RULE,
                "activity_id": (r.get("activity") or {}).get("activity_id", ""), "documents": docs,
                "sentence": (f"{review_id} as held, with {len(docs)} fresh document{'' if len(docs) == 1 else 's'}: "
                             + "; ".join(f"{x['document_id']} {x['title']}" for x in docs) + ".")}

    @reg(app, "get", "/reviews/{review_id}/documents/{document_id}/as-written", "read_kyc_review_document",
         "Read one fresh document of a review as it reads",
         "Read one fresh document of a periodic review as it reads: an identity card extract, a bill, a letter, a registry "
         "extract or an ownership declaration. Gives the document's id, its kind as filed, its title, the date received and "
         "its words. No date is taken out of the words and no age is worked out.")
    def read_kyc_review_document(review_id: str = rev_p, document_id: str = doc_p):
        review(review_id)
        doc = d()["kyc_documents"].get(review_id, {}).get(document_id)
        if not doc:
            raise not_found("document", document_id, "The review's read lists its fresh documents.")
        return {"review_id": review_id, **as_written(doc)}

    @reg(app, "get", "/reviews/{review_id}/activity", "read_review_activity", "Read the account activity of a review",
         "Read the summary of the customer's account activity prepared for a periodic review: its id (KYA- and the "
         "review's number), the accounts, the period, and for each of the twelve full months before the bank's date the "
         "credits, the number of credits and the debits, as the core ledger totals them; then the largest credits of the "
         "last three months with the date, the amount, the payer and the reference. It gives no reason for any payment "
         "and compares nothing with the activity on file.")
    def read_review_activity(review_id: str = rev_p):
        r = review(review_id)
        if not r.get("activity"):
            raise not_found("activity summary of review", review_id, "No activity summary was prepared for this review.")
        return {**r["activity"], "read_on": ctx.settings.bank_today.isoformat()}

    @reg(app, "post", "/reviews/{review_id}/figures", "work_out_review_figures",
         "Work out the figures of a periodic review (reads only)",
         "Given a periodic review and the dates read off its fresh documents (each with the document's id, what the date "
         "is and the date as YYYY-MM-DD), work out each against the bank's date today (read_on): its distance in days; for "
         "a date of expiry, whether the document has expired; for the document date of a proof of address, its age in "
         "days and whether it is within the bank's rule (90 days); for a date of birth, the age in whole years. It also "
         "gives the activity: the average credits of the last three full months against the monthly credits on file, "
         "how many times that is and whether it is more than the 3 times of the bank's rule. Each item has a plain "
         "sentence. Sums only: it judges nothing else, decides nothing and saves nothing. A document that is not the "
         "review's, a kind of date off the list, a date that is not a date or a date of birth after the bank's date is refused with 422. A review id the "
         "system does not hold answers 404.")
    def work_out_review_figures(body: ReviewDates, review_id: str = rev_p):
        r = review(review_id)
        docs = d()["kyc_documents"].get(review_id, {})
        today = ctx.settings.bank_today
        limit = max_age_days()
        faults, out = [], []
        for x in body.dates:
            did, what = x.document_id.strip().upper(), " ".join(x.what.lower().split())
            if did not in docs:
                faults.append(f"{did} is not a fresh document of {review_id}")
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
            raise HTTPException(422, "The figures were not worked out: " + "; ".join(faults) + ". Nothing was saved.")
        return {"review_id": r["review_id"], "read_on": today.isoformat(), "proof_of_address_max_age_days": limit,
                "dates": out, "activity": activity_figures(r)}
