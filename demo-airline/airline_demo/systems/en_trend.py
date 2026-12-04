"""Engineering, the part of Safety Occurrence Trend Report: one read of a month's occurrences by event category, each
category's count measured against the alert level of the twelve months before it, and the drafts of the report.

The alert level is the average of the twelve months before plus twice their standard deviation. A category is above the
alert level when the month's count is more than it; a count exactly on it is within. A category whose count, or any count
of the twelve months before, is not recorded cannot be told. The rows come above the alert level first, then cannot
tell, then within, each in category order.

Nothing here opens an investigation or changes a record. Every save is a draft.
"""

from __future__ import annotations

import re
from datetime import date

from fastapi import Path

from ..common import Ctx, listing, not_found, reg
from ..seed_common import long_date, long_month, month_back
from ..seed_eng_trend import CATEGORIES, HISTORY_MONTHS, SPREAD
from .shared import as_received, plural, register_drafts, row, tally

OWN = {"trend_report_drafts": "occurrence_trend_reports"}
MARKS = ("above the alert level", "within", "cannot tell")
PROPOSALS = ("for the safety manager, categories above the alert level",
             "for the safety manager, occurrence records to complete",
             "for the safety manager, every category within its alert level")
ORDER = {"above the alert level": 0, "cannot tell": 1, "within": 2}
LAST = "last"


def month_or_404(d: dict, today: date, month: str) -> dict:
    asked = (month or "").strip().lower()
    period = month_back(today, 1) if asked == LAST else asked
    held = next((x for x in d.get("en_trend_months", []) if x["id"] == period), None)
    if held is None:
        named = long_month(period) if re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", period) else period
        raise not_found("month", period, f"The engineering system holds no occurrence trend for {named}. Nothing else "
                                         "was looked up and nothing was saved.")
    return held


def _before(period: str, k: int) -> str:
    y, m = int(period[:4]), int(period[5:7]) - k
    while m < 1:
        m += 12
        y -= 1
    return f"{y:04d}-{m:02d}"


def _num(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".")


def measure(d: dict, period: str, category: str) -> dict:
    tallies = d.get("en_occurrence_tally", {})
    history = [(_before(period, k), (tallies.get(_before(period, k)) or {}).get(category))
               for k in range(HISTORY_MONTHS, 0, -1)]
    count = (tallies.get(period) or {}).get(category)
    item = category[0].upper() + category[1:]
    facts = dict(count=count, average=None, standard_deviation=None, alert_level=None)
    gaps = [long_month(m) for m, c in history if c is None]
    if count is None or gaps:
        what = (f"the count for {long_month(period)} is not recorded" if count is None
                else f"the count for {', '.join(gaps)} is not recorded")
        return row(item, "cannot tell", f"{item}: {what}, so the alert level cannot be counted.", f"{category} {period}",
                   **facts)
    xs = [c for _, c in history]
    mean = sum(xs) / len(xs)
    sd = (sum((x - mean) ** 2 for x in xs) / len(xs)) ** 0.5
    alert = mean + SPREAD * sd
    facts.update(average=round(mean, 2), standard_deviation=round(sd, 2), alert_level=round(alert, 2))
    head = (f"{item}: {plural(count, 'occurrence')} in {long_month(period)}. The twelve months before average "
            f"{_num(mean)} with a standard deviation of {_num(sd)}, so the alert level is {_num(alert)}.")
    if count > alert + 1e-9:
        return row(item, "above the alert level", f"{head} Above the alert level.", f"{category} {period}", **facts)
    edge = " Exactly on the alert level, which is within it." if abs(count - alert) < 1e-9 else ""
    return row(item, "within", f"{head}{edge} Within.", f"{category} {period}", **facts)


def whole(d: dict, rec: dict, today: str) -> dict:
    period = rec["id"]
    rows = sorted((measure(d, period, c) for c in CATEGORIES), key=lambda r: ORDER[r["standing"]])
    total = sum(r["facts"]["count"] or 0 for r in rows)
    return {**as_received(rec, OWN), "month": period, "added_by_the_system": {
        "day_of_the_review": long_date(today),
        "headline": (f"Safety occurrences of {long_month(period)}: {plural(total, 'occurrence')} recorded in "
                     f"{plural(len(rows), 'event category', 'event categories')}."),
        "detail": (f"The alert level of a category is the average of the {HISTORY_MONTHS} months before plus {SPREAD} "
                   f"standard deviations; a count more than it is above, a count exactly on it is within."),
        "rows": rows,
        "standing_by_item": {r["item"]: r["standing"] for r in rows},
        "standings_sentence": tally(rows),
        "note": "The system opens no investigation and changes no record: the safety manager decides."}}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/occurrence-tally", "list_occurrence_tally", "List the monthly occurrence tally",
         "List the safety office's monthly tally of occurrences: one entry for each month, with the count of each event "
         "category (bird strike, unruly passenger, unstable approach, rejected take-off), empty where not recorded. It "
         "reads only.")
    def list_occurrence_tally():
        items = [{"id": m, "counts": counts} for m, counts in d().get("en_occurrence_tally", {}).items()]
        return listing(items, sentence=f"Found {plural(len(items), 'month')}.")

    @reg(app, "get", "/occurrence-months/{month}/trend-report", "get_occurrence_trend_report",
         "Get a month's occurrences by category measured against the alert level of the twelve months before",
         "Read one month for the safety occurrence trend report, in one call. The month is YYYY-MM, or last for the "
         "month before the company's month; the read names the month it read. Under added_by_the_system: a headline, "
         "the rule (the alert level is the average of the twelve months before plus two standard deviations; a count "
         "exactly on it is within), and rows: one for each event category, above the alert level first, each with a "
         "standing (above the alert level, within, cannot tell), a sentence with the count, the average, the standard "
         "deviation and the alert level, the category and month as its source, and the facts. standing_by_item gives "
         "the standing of each. The read decides nothing. A month the system holds no trend for answers 404 with the "
         "month written out.")
    def get_occurrence_trend_report(month: str = Path(..., description="The month as YYYY-MM, for example 2026-10, or last.")):
        return whole(d(), month_or_404(d(), st.settings.airline_today, month), st.settings.airline_today.isoformat())

    register_drafts(app, ctx, path="/occurrence-months/{month}/trend-reports",
                    find=lambda i: month_or_404(d(), st.settings.airline_today, i),
                    field="trend_report_drafts", noun="safety occurrence trend report",
                    list_op="list_occurrence_trend_reports", save_op="save_occurrence_trend_report",
                    id_name="month", id_param="month", id_desc="The month as YYYY-MM, for example 2026-10, or last.",
                    marks=MARKS, proposals=PROPOSALS,
                    row_desc="The event category, for example: Bird strike.",
                    who="the safety manager",
                    unchanged="The occurrence tally stays as it was, and no investigation is opened.")
