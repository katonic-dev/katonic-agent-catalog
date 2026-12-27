"""Lending, part 4: the plain read of an approved loan's file, the sums a check of its documents turns on, and the drafts
of differences saved on it. Registered on the lending app by lending.build.

A reader that checks the signed documents of an approved loan reads here the loan as approved, with the list of its
documents and, if asked, the words of each. Nothing in that read is compared: no mark, no difference, no earlier
draft. One operation works out what the check needs: given the instalments read off a repayment schedule, their total
set beside the approved principal, with the working and the gap; and given the dates read off the documents, the
number of days between each and the date the approved terms give. It judges nothing and saves nothing. A last read
gives back the drafts of differences saved on a loan, oldest first, for the person who reads them.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import Body, HTTPException, Path, Query
from pydantic import BaseModel, Field

from ..common import Ctx, listing, not_found, reg
from ..fields import AMOUNT_WORDS, FiniteNumber, is_an_amount

CENT = Decimal("0.01")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DATES = {"first repayment date": "first_repayment_date", "final repayment date": "final_repayment_date"}
ROW = re.compile(r"^Instalment (\d{1,3})$")


class InstalmentRead(BaseModel):
    document_id: str = Field(..., min_length=1, description="The repayment schedule the row was read from, for example DOC-901502.")
    row: str = Field(..., min_length=1, description="The row as the schedule names it, for example Instalment 3.")
    amount: FiniteNumber = Field(..., description="The amount of principal on that row, without its currency, for example 25000.")


class LoanDateRead(BaseModel):
    document_id: str = Field(..., min_length=1, description="The document the date was read from, for example DOC-901501.")
    what: str = Field(..., min_length=1, description="What the date is: first repayment date or final repayment date.")
    date: str = Field(..., min_length=1, description="The date as 2029-10-15.")


class LoanFigures(BaseModel):
    instalments: list[InstalmentRead] = Field(default_factory=list, description=(
        "Every instalment row read off the loan's repayment schedules, one item for each row."))
    dates: list[LoanDateRead] = Field(default_factory=list, description="Every repayment date read off the documents.")


def _dec(value) -> Decimal:
    return Decimal(str(value).replace(",", ""))


def money(value) -> str:
    return format(_dec(value).quantize(CENT, rounding=ROUND_HALF_UP), ",.2f")


def _day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def work_out(terms: dict, instalments: list[dict], dates: list[dict]) -> dict:
    """The sums of one check. instalments and dates are already held to the loan's documents."""
    principal = _dec(terms["amount"])
    schedules, groups = [], {}
    for r in instalments:
        groups.setdefault(r["document_id"], []).append(r)
    for did, rows in groups.items():
        rows = sorted(rows, key=lambda r: int(ROW.match(r["row"]).group(1)))
        total = sum(_dec(r["amount"]) for r in rows)
        gap = principal - total
        working = " + ".join(money(r["amount"]) for r in rows) + " = " + money(total)
        where = ("equal to the principal" if gap == 0 else f"{money(abs(gap))} {'short of' if gap > 0 else 'more than'} "
                 f"the principal of {money(principal)}: {money(max(principal, total))} - {money(min(principal, total))} "
                 f"= {money(abs(gap))}")
        schedules.append({"document_id": did, "rows": [r["row"] for r in rows], "count": len(rows),
                          "total": float(total), "working": working, "principal": float(principal),
                          "gap": float(gap), "reaches_the_principal": gap == 0,
                          "sentence": f"The {len(rows)} instalment{'' if len(rows) == 1 else 's'} of {did} total "
                                      f"{money(total)}, {where}."})
    days = []
    for x in dates:
        approved = terms.get(DATES[x["what"]])
        item = {"document_id": x["document_id"], "what": x["what"], "date": x["date"], "approved": approved,
                "days_from_approved": None, "agrees": None}
        if approved:
            apart = (date.fromisoformat(x["date"]) - date.fromisoformat(approved)).days
            item.update(days_from_approved=apart, agrees=apart == 0)
            item["sentence"] = (f"The {x['what']} of {x['document_id']}, {_day(x['date'])}, is "
                                + ("the date the approved terms give." if not apart else
                                   f"{abs(apart):,} day{'' if abs(apart) == 1 else 's'} {'after' if apart > 0 else 'before'} "
                                   f"the date the approved terms give, {_day(approved)}."))
        else:
            item["sentence"] = f"The approved terms of {terms['loan_id']} give no {x['what']}."
        days.append(item)
    return {"loan_id": terms["loan_id"], "currency": terms["currency"], "principal": float(principal),
            "schedules": schedules, "dates": days,
            "sentence": "Sums only. Nothing is judged, no document is marked and nothing was saved."}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def loan(loan_id: str) -> dict:
        terms = d()["approved_terms"].get(loan_id.strip().upper())
        if terms is None:
            raise not_found("approved loan", loan_id, "Only approved loans with documents are held here, for example "
                                                      "LN-9001. Nothing else was looked up and nothing was saved.")
        return terms

    @reg(app, "get", "/loans/{loan_id}/file", "get_loan_file",
         "Get one approved loan with its approved terms and the list of its documents",
         "Read one approved loan as the credit committee approved it: the borrower, the facility, the amount and "
         "currency, the term in months, the rate, the repayment, the fees, each covenant with its threshold and its "
         "test, the security, any guarantor, any repayment date, the governing law and the approval reference; and "
         "the list of every document of the loan, each with its id, its type and its title. The words of each "
         "document come with get_loan_document, or here with with_text set to true. Nothing is compared and nothing "
         "is judged: no mark, no difference and no earlier draft (drafts_on_file only counts them). An id the system "
         "does not hold answers 404 with the id written out.")
    def get_loan_file(loan_id: str = Path(..., description="The approved loan's id, for example LN-9014."),
                      with_text: bool = Query(False, description="True to give the words of every document in the same read.")):
        terms = loan(loan_id)
        lid = terms["loan_id"]
        docs = [{k: v for k, v in x.items() if k != "loan_id" and (with_text or k != "text")}
                for x in d()["loan_docs"].get(lid, {}).values()]
        drafts = (d()["document_differences"].get(lid) or {}).get("drafts") or []
        return {"loan_id": lid, "approved_terms": dict(terms), "documents": docs,
                "drafts_on_file": {"document_differences": len(drafts)},
                "sentence": (f"{lid} as approved, with {len(docs)} document{'' if len(docs) == 1 else 's'}: "
                             + "; ".join(f"{x['document_id']} {x['title']}" for x in docs) + ".")}

    @reg(app, "post", "/loans/{loan_id}/figures", "work_out_loan_figures",
         "Work out the sums of a check of a loan's documents from the rows and dates read (reads only)",
         "Given an approved loan and what was read off its documents, work out the sums a check of the documents "
         "needs. For each repayment schedule, the instalment rows given (each with its row name, Instalment 1 and "
         "so on, and its amount of principal), their count, their total with the working, and the total set beside "
         "the approved principal, with the gap and whether the instalments reach the principal. For each date read "
         "(first repayment date or final repayment date), the date the approved terms give and the number of days "
         "between the two. Amounts to the cent, rounded half up. Sums only: it judges nothing, marks nothing and "
         "saves nothing. A document that is not the loan's, a row that is not named Instalment and a number, one row "
         "given twice with different amounts, an amount below zero or too small or too large to be an amount of money, a date that is not written 2029-10-15 or a date "
         "that is neither of the two is refused with 422. A loan id the system does not hold answers 404.")
    def work_out_loan_figures(loan_id: str = Path(..., description="The approved loan's id, for example LN-9015."),
                              body: LoanFigures = Body(LoanFigures())):
        terms = loan(loan_id)
        lid = terms["loan_id"]
        docs = d()["loan_docs"].get(lid, {})
        faults, rows, seen, dates = [], [], {}, []
        for r in body.instalments:
            did, row = r.document_id.strip().upper(), " ".join(r.row.split()).capitalize()
            if did not in docs:
                faults.append(f"{did} is not a document of {lid}")
                continue
            if not ROW.match(row):
                faults.append(f"{r.row} is not a row named Instalment and a number")
                continue
            if r.amount < 0:
                faults.append(f"the amount of {row} of {did} is below zero")
                continue
            if not is_an_amount(r.amount):
                faults.append(f"the amount of {row} of {did} is {r.amount:g}, and it must be {AMOUNT_WORDS}")
                continue
            key = (did, row)
            if key in seen and seen[key] != r.amount:
                faults.append(f"{row} of {did} is given twice with different amounts")
                continue
            if key not in seen:
                seen[key] = r.amount
                rows.append({"document_id": did, "row": row, "amount": r.amount})
        for x in body.dates:
            did, what = x.document_id.strip().upper(), " ".join(x.what.lower().split())
            if did not in docs:
                faults.append(f"{did} is not a document of {lid}")
                continue
            if what not in DATES:
                faults.append(f"{x.what} is not a first repayment date or a final repayment date")
                continue
            try:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", x.date.strip()):
                    raise ValueError
                date.fromisoformat(x.date.strip())
            except ValueError:
                faults.append(f"{x.date} is not a date written 2029-10-15")
                continue
            dates.append({"document_id": did, "what": what, "date": x.date.strip()})
        if faults:
            raise HTTPException(422, "The sums were not worked out: " + "; ".join(faults) + ". Nothing was saved.")
        return work_out(terms, rows, dates)

    @reg(app, "get", "/loans/{loan_id}/document-differences", "get_document_differences",
         "List the drafts of differences saved on an approved loan",
         "Read the drafts of differences saved on one approved loan, oldest first: each with its version, who wrote "
         "it, when, the differences, and, where the draft holds them, the findings with their quotes, the documents "
         "read and the questions for the loan operations officer. A loan with no draft gives an empty list. A loan id "
         "the system does not hold answers 404.")
    def get_document_differences(loan_id: str = Path(..., description="The approved loan's id, for example LN-9001.")):
        lid = loan(loan_id)["loan_id"]
        return listing(list((d()["document_differences"].get(lid) or {}).get("drafts") or []), loan_id=lid)
