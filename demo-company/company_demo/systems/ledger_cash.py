"""Ledger, part 8: the cash forecast inputs and the cash forecast rules FC-1 to FC-7 (Cash Forecast Preparation),
registered on the ledger app.

For a forecast that starts on a Monday the system works out the 13 weeks: each week's opening balance, the customer
invoices it counts (the due date plus the customer's average days late), the vendor invoices and calendar payments it
counts, and its closing balance against the minimum cash balance; a disputed invoice left out; an item with no due date,
which cannot be placed; and the assumptions written out. The forecast is saved as a draft. Nothing here pays, moves or
borrows cash.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import HTTPException, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, reg
from ..seed_ledger_cash import FC_RULES, monday_of
from ..seed_registry import named
from .ledger_shared import Author, NeededText, amt, c, clean_proposal, long_date, money_c, once, plural, read_date

MARK = Literal["at or above minimum", "below minimum", "left out", "cannot tell", "worked out"]
READY = "for the treasury analyst, ready to share"
BELOW = "for the treasury analyst, weeks below the minimum first"
CANNOT_TELL = "for the treasury analyst, items with no date first"
PROPOSAL = Literal["for the treasury analyst, ready to share", "for the treasury analyst, weeks below the minimum first",
                   "for the treasury analyst, items with no date first"]
WEEKS = 13
DRAFTS = "forecast_drafts"
OUT_KINDS = ("vendor invoice", "payroll", "tax", "rent", "loan")


class ForecastRow(ForgivingModel):
    week_or_item: NeededText = Field(..., min_length=1, description="The week (Week 1, 30 Nov 2026 to 6 Dec 2026), the item left out "
                                                             "or not placed, or 'Assumptions'. Never a hyphen.")
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with the balances, items and dates as the system gave them."))
    rule: str = Field("-", description="The cash forecast rules, FC-1 to FC-7. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: at or above minimum, below minimum, left out, cannot tell, worked out.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class CashForecast(ForgivingModel):
    rows: Annotated[list[ForecastRow], once("week_or_item", r"\bweek [0-9]+|CFI-[0-9]+")] = Field(..., min_length=1, description="One row per week, then each item left out or not placed, "
                                                                   "then the assumptions.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the treasury analyst, items with no date first; weeks below the minimum first; ready "
        "to share (each after 'for the treasury analyst, '). Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the treasury analyst. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def _row(item, rule, standing, sentence, **facts) -> dict:
    return {"item": item, "rule": rule, "standing": standing, "sentence": sentence, "source": "the cash forecast input",
            "facts": facts}


def _who(d: dict, it: dict) -> str:
    return f"{it['kind']} {it['id']}" + (f", {named(d, it['with'])}" if it.get("with") else "")


def forecast_of(d: dict, f: dict) -> dict:
    start = date.fromisoformat(f["week_starting"])
    late = f["average_days_late"]
    minimum = c(f["minimum_cash"])
    weeks = {w: {"in": [], "out": []} for w in range(WEEKS)}
    left_out, unplaced, beyond = [], [], []
    for it in f["items"]:
        if it.get("disputed"):
            left_out.append(it)
            continue
        if not it.get("due_date"):
            unplaced.append(it)
            continue
        day = date.fromisoformat(it["due_date"])
        if it["kind"] == "customer invoice":
            day += timedelta(days=late.get(it["with"], 0))
        w = max(0, (day - start).days // 7)
        if w >= WEEKS:
            beyond.append(it)
            continue
        weeks[w]["out" if it["kind"] in OUT_KINDS else "in"].append(it)
    rows, balance = [], c(f["opening_cash"])
    below = []
    for w in range(WEEKS):
        first = start + timedelta(days=7 * w)
        label = f"Week {w + 1}, {long_date(first.isoformat())} to {long_date((first + timedelta(days=6)).isoformat())}"
        cash_in = sum(c(it["amount"]) for it in weeks[w]["in"])
        cash_out = sum(c(it["amount"]) for it in weeks[w]["out"])
        closing = balance + cash_in - cash_out
        ins = "; ".join(f"{_who(d, it)}, {money_c(c(it['amount']))}" for it in weeks[w]["in"]) or "nothing"
        outs = "; ".join(f"{_who(d, it)}, {money_c(c(it['amount']))}" for it in weeks[w]["out"]) or "nothing"
        text = (f"Opens at {money_c(balance)}; in {money_c(cash_in)} ({ins}); out {money_c(cash_out)} ({outs}); closes at "
                f"{money_c(closing)}")
        if closing < minimum:
            text += f", {money_c(minimum - closing)} below the minimum {money_c(minimum)} (FC-6)."
            standing = "below minimum"
            below.append(w + 1)
        elif closing == minimum:
            text += f", exactly at the minimum {money_c(minimum)}, which is not below it (FC-6)."
            standing = "at or above minimum"
        else:
            text += f", above the minimum {money_c(minimum)} (FC-6)."
            standing = "at or above minimum"
        rule = "FC-1; FC-2; FC-4; FC-5; FC-6"
        rows.append(_row(label, rule, standing, text, week=w + 1, opening=amt(balance), cash_in=amt(cash_in),
                         cash_out=amt(cash_out), closing=amt(closing)))
        balance = closing
    for it in left_out:
        rows.append(_row(f"Left out {it['id']}", "FC-3", "left out",
                         f"The {_who(d, it)}, {money_c(c(it['amount']))} due {long_date(it['due_date'])}, is disputed by the "
                         "customer and is left out of every week (FC-3).", item_id=it["id"]))
    for it in unplaced:
        rows.append(_row(f"Not placed {it['id']}", "FC-7", "cannot tell",
                         f"The {_who(d, it)}, {money_c(c(it['amount']))}, has no due date, so it cannot be placed in a week "
                         "and is left out of every week; the forecast cannot tell the week it falls in (FC-7).",
                         item_id=it["id"]))
    days = "; ".join(f"{named(d, cus)} {plural(n, 'day')}" for cus, n in sorted(late.items()))
    text = (f"Customer invoices are counted at their due date plus the customer's average days late (FC-2): {days}. Vendor "
            "invoices are counted at their due date (FC-4), and payroll, tax, rent and the loan at the payment calendar's "
            f"dates (FC-5). The minimum cash balance is {money_c(minimum)} (FC-6). Week 1 opens with "
            f"{money_c(c(f['opening_cash']))} held across the group's bank accounts (FC-1).")
    if beyond:
        text += f" {plural(len(beyond), 'item')} due after week 13 left out (FC-1)."
    rows.append(_row("Assumptions", "FC-1; FC-2; FC-4; FC-5; FC-6", "worked out", text))
    marks = [r["standing"] for r in rows]
    if "cannot tell" in marks:
        proposal = CANNOT_TELL
    elif "below minimum" in marks:
        proposal = BELOW
    else:
        proposal = READY
    return {"rows": rows, "proposal": proposal, "below": below, "closing": amt(balance)}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def forecast_or_404(week_starting) -> tuple[dict, str]:
        text = str(week_starting or "").strip()
        raw = text[4:] if text.upper().startswith("CFW-") else text
        day, read = read_date(raw, st.settings.company_today)
        if text.lower() in ("", "today", "-"):
            monday = monday_of(st.settings.company_today).isoformat()
            read = f"Read the Monday of the company's week, {long_date(monday)}, from {text or 'an empty value'!r}."
            day = monday
        f = d().get("gl_cash_forecasts", {}).get(f"CFW-{day}")
        if f is None:
            raise HTTPException(404, f"No cash forecast input is held for the week starting {long_date(day)}. {read} "
                                     "Nothing else was looked up and nothing was saved.")
        return f, read

    week_q = Query(None, description="The Monday the forecast starts, 30 Nov 2026 or 2026-11-30. Empty, today or a hyphen "
                                     "is the Monday of the company's week.")

    @reg(app, "get", "/cash-forecasts/forecast", "get_cash_forecast",
         "Get a 13-week cash forecast with every forecast rule worked out",
         "Read one cash forecast input CFW-<Monday> whole, in one call: the Monday it starts, the cash held across the "
         "group's bank accounts at the start, the minimum cash balance, each customer's average days late, and the items "
         "(open customer invoices with any dispute, open vendor invoices, and the payment calendar's payroll, tax, rent and "
         "loan payments), each with its id, who it is with, its due date or none and its amount. Then under "
         "added_by_the_company: the start written out, a head sentence and rule_measures: one row per week, 13 weeks from "
         "a Monday to the Sunday after it (the opening, the items in and out with their ids, the closing against the "
         "minimum; exactly at the minimum is not below it); one row for each disputed customer invoice left out; one row "
         "for each item with no due date, which cannot be placed; and the assumptions. Each row has a standing in the "
         "words of the marks (at or above minimum, below minimum, left out, cannot tell, worked out), a rule, a sentence "
         "and a source; then proposal_the_rules_give. The week is 30 Nov 2026 or 2026-11-30; empty, today or a hyphen is "
         "the Monday of the company's week. A Monday with no input answers 404 with the date written out. It pays, moves "
         "and borrows nothing.")
    def get_cash_forecast(week_starting: str | None = week_q):
        f, read = forecast_or_404(week_starting)
        r = forecast_of(d(), f)
        return {**{k: v for k, v in f.items() if k != DRAFTS}, "date_read_sentence": read,
                "drafts_on_file": {"cash_forecasts": len(f.get(DRAFTS, []))},
                "added_by_the_company": {
                    "week_starting_written_out": long_date(f["week_starting"]),
                    "head_sentence": f"The cash forecast {f['id']} for the 13 weeks from {long_date(f['week_starting'])}: "
                                     f"opening cash {money_c(c(f['opening_cash']))}, {plural(len(f['items']), 'item')} "
                                     f"read, closing cash after week 13 {money_c(c(r['closing']))}.",
                    "rule_measures": r["rows"], "proposal_the_rules_give": r["proposal"],
                    "note": "The system pays, moves and borrows nothing. The treasury analyst decides what the forecast "
                            "leads to and with whom it is shared."}}

    @reg(app, "get", "/cash-forecasts/drafts", "list_cash_forecasts",
         "List the cash forecasts saved for a week",
         "Read every cash forecast saved on one week's input, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. A saved forecast moves nothing. With none saved the list is empty "
         "and a sentence says so. A Monday with no input answers 404.")
    def list_cash_forecasts(week_starting: str | None = week_q):
        f, _ = forecast_or_404(week_starting)
        items = f.get(DRAFTS, [])
        return {"count": len(items), "items": items, "forecast_id": f["id"],
                "sentence": f"{plural(len(items), 'forecast')} saved on {f['id']}." if items else f"No forecast is saved on {f['id']}."}

    @reg(app, "post", "/cash-forecasts/drafts", "save_cash_forecast",
         "Save a 13-week cash forecast for the treasury analyst (draft)",
         "Save the forecast of one week's input: one row per week, then each item left out or not placed, then the "
         "assumptions, each with the week or item, what the records show, the rule and a mark (at or above minimum, below "
         "minimum, left out, cannot tell, worked out), then the proposal (for the treasury analyst, ready to share; weeks "
         "below the minimum first; items with no date first) and an optional summary. This is a draft, kept on the input "
         "with who wrote it, a time and a version number, earlier versions kept. It pays, moves and borrows nothing. "
         "Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, no row is "
         "sent, two rows are about the same thing, or a needed text is blank; 404 for a Monday with no input.")
    def save_cash_forecast(body: CashForecast, week_starting: str | None = week_q):
        f, _ = forecast_or_404(week_starting)
        v = st.add_draft(f, DRAFTS, {"forecast_id": f["id"], "rows": [r.model_dump() for r in body.rows],
                                     "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "forecast_id": f["id"], "draft": v,
                "message": f"Cash forecast version {v['version']} is saved on {f['id']}. No cash was moved."}


__all__ = ["register", "forecast_of", "FC_RULES"]
