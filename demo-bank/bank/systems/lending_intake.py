"""Lending, part 3: the sums an intake of a loan application turns on. Registered on the lending app by lending.build.

A reader that checks an application pack reads the application as received and the words of its documents with the
reads of part 2. It works out nothing itself. One operation works out what the check needs: given the monthly figures
read off a document (each month's credits, pay or salary credit), the total, the number of months and the average a
month, set beside the figure the applicant wrote on the form where the form gives one, with the gap and its share of
the form figure; and given the dates read off the documents, the number of days from the day the application was
received to each date. It judges nothing, decides nothing and saves nothing.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import Body, HTTPException, Path
from pydantic import BaseModel, Field

from ..common import Ctx, not_found, reg
from ..fields import AMOUNT_WORDS, FiniteNumber, is_an_amount

CENT = Decimal("0.01")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
# The figure of the form a monthly figure of a document is set beside, by the document's kind and the figure's name.
BESIDE = {("bank_statements_6_months", "monthly credits"): ("average_monthly_turnover", "average monthly turnover"),
          ("payslips_3_months", "gross pay"): ("gross_monthly_income", "gross monthly income")}
FIELDS = {"payslips_3_months": ("gross pay", "net pay"), "bank_statements_3_months": ("salary credit", "loan payment"),
          "bank_statements_6_months": ("monthly credits",)}


class MonthlyFigure(BaseModel):
    document_id: str = Field(..., min_length=1, description="The document the figure was read from, for example DOC-8203.")
    field: str = Field(..., min_length=1, description=(
        "The figure, in plain words. Business bank statements: monthly credits. Payslips: gross pay or net pay. Personal "
        "bank statements: salary credit or loan payment."))
    period: str = Field(..., min_length=1, description="The month as the document names it, for example Month -1.")
    value: FiniteNumber = Field(..., description="The figure as the document gives it, without its sign, for example 49800.")


class DateRead(BaseModel):
    document_id: str = Field(..., min_length=1, description="The document the date was read from, for example DOC-8101.")
    what: str = Field(..., min_length=1, description="What the date is, in plain words, for example date of expiry.")
    date: str = Field(..., min_length=1, description="The date as 2032-02-15.")


class IntakeFigures(BaseModel):
    monthly_figures: list[MonthlyFigure] = Field(default_factory=list, description=(
        "Every monthly figure read off the application's documents, one item for each document, figure and month."))
    dates: list[DateRead] = Field(default_factory=list, description="Every date read off the documents that the check needs.")


def _dec(value) -> Decimal:
    return Decimal(str(value).replace(",", ""))


def money(value) -> str:
    return format(_dec(value).quantize(CENT, rounding=ROUND_HALF_UP), ",.2f")


def _day(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def _period(text: str) -> str:
    found = re.fullmatch(r"\s*month\s*-\s*(\d{1,2})\s*", str(text), re.I)
    return f"Month -{int(found.group(1))}" if found else ""


def work_out(application: dict, docs: dict, monthly: list[dict], dates: list[dict]) -> dict:
    """The sums of one intake. monthly and dates are already held to the application's documents."""
    aid, received = application["application_id"], application["received"]
    form = application.get("form_fields") or {}
    averages = []
    groups: dict = {}
    for f in monthly:
        groups.setdefault((f["document_id"], f["field"]), []).append(f)
    for (did, field), rows in groups.items():
        rows = sorted(rows, key=lambda r: -int(r["period"].split("-")[1]))
        values = [_dec(r["value"]) for r in rows]
        total = sum(values)
        count = len(values)
        average = (total / count).quantize(CENT, rounding=ROUND_HALF_UP)
        item = {"document_id": did, "field": field, "periods": [r["period"] for r in rows], "months": count,
                "total": float(total), "average": float(average),
                "working": f"{money(total)} / {count} = {money(average)}"}
        beside = BESIDE.get((docs[did]["doc_type"], field))
        sentence = (f"The {field} of {did} over {count} month{'' if count == 1 else 's'} total {money(total)}, "
                    f"{money(average)} a month ({item['working']}).")
        if beside and form.get(beside[0]) is not None:
            given = _dec(form[beside[0]])
            gap = abs(given - average)
            share = (gap / given * 100).quantize(CENT, rounding=ROUND_HALF_UP) if given else None
            item.update(form_figure=beside[1], form_value=float(given), gap=float(gap),
                        gap_percent=None if share is None else float(share))
            sentence += (f" The form gives {beside[1]} {money(given)}: the two are {money(gap)} apart"
                         + ("" if share is None else f", {share} percent of the form figure") + ".")
        item["sentence"] = sentence
        averages.append(item)
    days = []
    start = date.fromisoformat(received)
    for x in dates:
        when = date.fromisoformat(x["date"])
        after = (when - start).days
        days.append({"document_id": x["document_id"], "what": x["what"], "date": x["date"], "received": received,
                     "days_after_received": after, "before_received": after < 0,
                     "sentence": (f"The {x['what']} of {x['document_id']}, {_day(x['date'])}, is "
                                  + (f"{abs(after):,} day{'' if abs(after) == 1 else 's'} "
                                     f"{'after' if after > 0 else 'before'} " if after else "the day ")
                                  + f"the application was received, {_day(received)}.")})
    return {"application_id": aid, "received": received, "currency": application["currency"], "averages": averages,
            "dates": days, "sentence": "Sums only. Nothing is judged, the application is not decided and nothing was saved."}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "post", "/applications/{application_id}/intake-figures", "work_out_intake_figures",
         "Work out the sums of an intake check from the figures and dates read (reads only)",
         "Given a loan application and what was read off its documents, work out the sums an intake check needs. For "
         "each document and monthly figure (business bank statements: monthly credits; payslips: gross pay or net pay; "
         "personal bank statements: salary credit or loan payment), the months given, the total, the number of months "
         "and the average a month to the cent, rounded half up, with the working. Where the form gives the matching "
         "figure (average monthly turnover beside monthly credits, gross monthly income beside gross pay), the form's "
         "figure, the gap between the two and the gap as a percentage of the form's figure, to two decimal places. For "
         "each date read (for example the date of expiry of an identity document), the number of days from the day "
         "the application was received to it, and whether it is before that day. Sums only: it judges nothing, "
         "decides nothing and saves nothing. A document that is not the application's, a figure that is not one of "
         "the document's kind, a month that is not written Month -1 to Month -12, one month given twice with "
         "different values, a figure too small or too large to be an amount of money, or a date that is not written 2032-02-15 is refused with 422. An application id the "
         "system does not hold answers 404.")
    def work_out_intake_figures(
            application_id: str = Path(..., description="The loan application's id, for example LAP-8002."),
            body: IntakeFigures = Body(IntakeFigures())):
        a = d()["applications"].get(application_id.strip().upper())
        if a is None:
            raise not_found("loan application", application_id, "The lending system holds no loan application with that "
                                                                 "id. Nothing was worked out and nothing was saved.")
        docs = d()["application_docs"].get(a["application_id"], {})
        faults, monthly, seen, dates = [], [], {}, []
        for f in body.monthly_figures:
            did, field, period = f.document_id.strip().upper(), " ".join(f.field.lower().split()), _period(f.period)
            if did not in docs:
                faults.append(f"{did} is not a document of {a['application_id']}")
                continue
            if field not in FIELDS.get(docs[did]["doc_type"], ()):
                faults.append(f"{field} is not a monthly figure of the {docs[did]['doc_type'].replace('_', ' ')} ({did})")
                continue
            if not period or not 1 <= int(period.split("-")[1]) <= 12:
                faults.append(f"{f.period} is not a month written Month -1 to Month -12")
                continue
            if not is_an_amount(f.value):
                faults.append(f"{field}, {period}, of {did} is {f.value:g}, and a figure must be {AMOUNT_WORDS}")
                continue
            key = (did, field, period)
            if key in seen and seen[key] != abs(f.value):
                faults.append(f"{field}, {period}, of {did} is given twice with different values")
                continue
            if key not in seen:
                seen[key] = abs(f.value)
                monthly.append({"document_id": did, "field": field, "period": period, "value": abs(f.value)})
        for x in body.dates:
            did = x.document_id.strip().upper()
            if did not in docs:
                faults.append(f"{did} is not a document of {a['application_id']}")
                continue
            try:
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", x.date.strip()):
                    raise ValueError
                date.fromisoformat(x.date.strip())
            except ValueError:
                faults.append(f"{x.date} is not a date written 2032-02-15")
                continue
            dates.append({"document_id": did, "what": " ".join(x.what.split()), "date": x.date.strip()})
        if faults:
            raise HTTPException(422, "The sums were not worked out: " + "; ".join(faults) + ". Nothing was saved.")
        return work_out(a, docs, monthly, dates)
