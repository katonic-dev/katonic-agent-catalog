"""Procurement, part 3: the contracts desk (agents 1 to 3).

Three agents read here. Contract Renewal Watch (the contract rules CT-1 to CT-9, for one active contract or for today),
Off-Contract Spend Review (OC-1 to OC-9, a cost centre's spend lines for a closed month against the contracts that cover
them, with the purchasing cards they were bought on) and Contract Clause Check (CS-1 to CS-9, a draft contract against the
standard clause library STD-1 to STD-30). For each case one read works out every rule; each review is saved as a draft.
Nothing here renews a contract, gives notice, signs, changes a clause, blocks a card or writes to a supplier or employee.
register(app, ctx) adds the operations to the procurement app.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import MERIDIA_HOLIDAYS, add_working_days, is_working_day
from ..seed_procurement_contracts import (CARD_LIMIT, ENTITY_NAMES, FIXED_END_DAYS, LIBRARY_TITLES, MOST_YEARS,
                                          PAYMENT_DAYS, RENEWAL_MONTHS, SHARE_LIMIT, SPEND_ABOVE, SPLIT_DAYS, WATCH_DAYS,
                                          ADJUSTMENT_CAP, LIABILITY_MOST, required_for)
from ..seed_procurement_suppliers import last_twelve_months
from ..seed_registry import cost_centre_of, employee_of, named, vendor_of
from .procurement_shared import (Author, NeededText,
                                 LIMIT_SENTENCE, amt, any_word, c, cents_of, clean_proposal, days_between, drafts_listing,
                                 first_that_applies, flat, found, join, long_date, long_time, looked_for, measure, money,
                                 money_c, pct_c, plural, read_date, received_only, standings_sentence, upper, words,
                                 first_upper)
from .procurement_suppliers import MONTH_NAMES, month_words
from .procurement_suppliers import read_month as read_any_month

RULES_HOLD_NOTHING = "the rules hold nothing on it"
EACH_WAY = "Each stands after its record; neither is chosen."

# ------------------------------------------------------------------ words of the area file
RNW_MARK = Literal["renew", "give notice", "review terms", "nothing due", "control point", "disagree", "rules silent"]
RNW_RENEW = "for the category manager, a renewal to decide"
RNW_NOTICE = "for the category manager, give notice"
RNW_REVIEW = "for the category manager, review terms"
RNW_NOTHING = "for the category manager, nothing due"
RNW_DISAGREE = "for the category manager, the records disagree"
RNW_SILENT = "for the category manager, the rules do not cover it"
RNW_PROPOSAL = Literal["for the category manager, a renewal to decide", "for the category manager, give notice",
                       "for the category manager, review terms", "for the category manager, nothing due",
                       "for the category manager, the records disagree", "for the category manager, the rules do not cover it"]

OCR_MARK = Literal["on contract", "off contract", "no contract", "control point", "within", "follow up", "disagree",
                   "rules silent"]
OCR_NOTHING = "for the procurement lead, nothing to follow up"
OCR_FOLLOW = "for the procurement lead, off-contract spend to follow up"
OCR_CONTROL = "for the procurement lead, a control point first"
OCR_DISAGREE = "for the procurement lead, the records disagree"
OCR_SILENT = "for the procurement lead, the rules do not cover it"
OCR_PROPOSAL = Literal["for the procurement lead, nothing to follow up",
                       "for the procurement lead, off-contract spend to follow up",
                       "for the procurement lead, a control point first", "for the procurement lead, the records disagree",
                       "for the procurement lead, the rules do not cover it"]

CCK_MARK = Literal["present", "missing", "within", "met", "deviation", "does not apply", "nothing found", "control point",
                   "disagree", "rules silent"]
CCK_FOLLOWS = "for the procurement lead, the clauses follow the library"
CCK_MISSING = "back to the category manager, required clauses missing"
CCK_DEVIATIONS = "for the procurement lead, deviations to decide"
CCK_CONTROL = "for the procurement lead, a control point first"
CCK_DISAGREE = "for the procurement lead, the records disagree"
CCK_SILENT = "for the procurement lead, the rules do not cover it"
CCK_PROPOSAL = Literal["for the procurement lead, the clauses follow the library",
                       "back to the category manager, required clauses missing",
                       "for the procurement lead, deviations to decide", "for the procurement lead, a control point first",
                       "for the procurement lead, the records disagree", "for the procurement lead, the rules do not cover it"]

CHECK_DRAFTS = {"check_drafts": "clause_checks"}
RENEWING = ("auto-renews", "option to extend")


# ------------------------------------------------------------------ request bodies
def _mark_validator(choices):
    def check(cls, value):
        return clean_proposal(value, choices)
    return field_validator("mark", mode="before")(classmethod(check))


class WatchRow(ForgivingModel):
    contract: NeededText = Field(..., min_length=1, description=(
        "The contract the row is about, with its supplier and category manager (CTR-8601, Saltby Industrial Gases, "
        "EMP-3300); a control point row names the record (Spend above the yearly value, CTR-8603). Never a hyphen."))
    notice_date_and_renewal: NeededText = Field(..., min_length=1, description=(
        "The renewal type, the end date, the notice period, the notice date and its days ahead, in or out of the window, "
        "and the next term against the last allowed day, as the system gave them. Each way where two records disagree."))
    spend_and_price_review: str = Field("-", description=(
        "The spend in the twelve months against the yearly value in percent, and any price review in the window with its "
        "basis and cap, as the system gave them. Where nothing was found, say so in plain words."))
    mark: RNW_MARK = Field(..., description=(
        "One of: renew, give notice, review terms, nothing due, control point, disagree, rules silent."))
    check_mark = _mark_validator(RNW_MARK.__args__)


class RenewalWatch(ForgivingModel):
    contract: str = Field("", description=(
        "The contract the watch is for (CTR-8601), or today, a hyphen or nothing for the run for the company's date."))
    rows: list[WatchRow] = Field(..., min_length=1, description=(
        "One row per contract, in the order of its earliest notice date, and a control point row after its contract."))
    proposal: RNW_PROPOSAL = Field(..., description=(
        "The first that applies to any row: for the category manager, the rules do not cover it; for the category "
        "manager, the records disagree; for the category manager, give notice; for the category manager, review terms (a "
        "control point or a price review); for the category manager, a renewal to decide; for the category manager, "
        "nothing due. Send the words without the word Proposal in front."))
    summary: str = Field("", description=(
        "The few lines of summary for the category manager, naming every row marked disagree or rules silent. May be "
        "left empty."))
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, RNW_PROPOSAL.__args__)


class SpendRow(ForgivingModel):
    spend_line: NeededText = Field(..., min_length=1, description=(
        "The spend line the row is about (SPL-8803); a control point row names the card (Split purchase, card held by "
        "EMP-3030); the last row is Cost centre's month. Never a hyphen."))
    supplier_category_and_contract: str = Field("-", description=(
        "The supplier, the category and the contract that covers it, or that none does, as the system gave them."))
    amount_and_contract_price: NeededText = Field(..., min_length=1, description=(
        "The amount, and for an off-contract line the quantity times the contract price and the amount above it; for the "
        "month the spend, the off-contract spend, the spend with no contract and the share, each way where the system "
        "gave two. Where nothing was found, say so in plain words."))
    mark: OCR_MARK = Field(..., description=(
        "One of: on contract, off contract, no contract, control point, within, follow up, disagree, rules silent."))
    check_mark = _mark_validator(OCR_MARK.__args__)


class OffContractReview(ForgivingModel):
    month: str = Field("", description=(
        "The month reviewed, for example October 2026 or 2026-10. Empty, today or a hyphen is the month before the "
        "company's date."))
    rows: list[SpendRow] = Field(..., min_length=1, description=(
        "One row per spend line in date order, a control point row after the last line it names, and the cost centre's "
        "month last."))
    proposal: OCR_PROPOSAL = Field(..., description=(
        "The first that applies: for the procurement lead, the rules do not cover it; for the procurement lead, the "
        "records disagree; for the procurement lead, a control point first; for the procurement lead, off-contract spend "
        "to follow up; for the procurement lead, nothing to follow up. Send the words without the word Proposal in "
        "front."))
    summary: str = Field("", description="The few lines of summary for the procurement lead. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, OCR_PROPOSAL.__args__)


class ClauseRow(ForgivingModel):
    clause_or_check: NeededText = Field(..., min_length=1, description=(
        "The clause or check the row is about, in this order: Required clauses present, one row per missing clause "
        "(Missing, STD-20 Health and safety on site), Liability cap, Payment terms, Renewal, Price adjustment, Clauses "
        "outside the library (or one row per clause, Outside the library, CLS-8655-22), Signatory. Never a hyphen."))
    what_the_draft_shows: NeededText = Field(..., min_length=1, description=(
        "What the draft shows, in one line, with the figures as the system gave them. Where nothing was found, say so in "
        "plain words."))
    rule: str = Field("-", description="The rule, CS-1 to CS-9. A hyphen when there is none.")
    mark: CCK_MARK = Field(..., description=(
        "One of: present, missing, within, met, deviation, does not apply, nothing found, control point, disagree, rules "
        "silent."))
    check_mark = _mark_validator(CCK_MARK.__args__)


class ClauseCheck(ForgivingModel):
    rows: list[ClauseRow] = Field(..., min_length=1, description=(
        "The rows in the order of the table: the required clauses present, each missing clause, the liability cap, the "
        "payment terms, the renewal, the price adjustment, the clauses outside the library, the signatory."))
    proposal: CCK_PROPOSAL = Field(..., description=(
        "The first that applies: for the procurement lead, the rules do not cover it; for the procurement lead, the "
        "records disagree; for the procurement lead, a control point first; back to the category manager, required "
        "clauses missing; for the procurement lead, deviations to decide; for the procurement lead, the clauses follow the "
        "library. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the procurement lead. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, CCK_PROPOSAL.__args__)


# ------------------------------------------------------------------ small helpers
def iso(d: date) -> str:
    return d.isoformat()


def day_of(text: str) -> date:
    return date.fromisoformat(text[:10])


def add_months(text: str, months: int) -> str:
    """The same day of the month, the given number of months later (the last day of a shorter month)."""
    d = day_of(text)
    total = d.year * 12 + (d.month - 1) + months
    y, m = divmod(total, 12)
    m += 1
    last = [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return date(y, m, min(d.day, last)).isoformat()


def shift(text: str, days: int) -> str:
    return iso(day_of(text) + timedelta(days=days))


def count_back(end: str, n: int, holidays: bool = True) -> str:
    """n working days before the end date, the end date not counted, Saturdays and Sundays left out, and the holidays of
    Meridia left out when holidays is true."""
    day = day_of(end)
    while n > 0:
        day -= timedelta(days=1)
        if (is_working_day(day) if holidays else day.weekday() < 5):
            n -= 1
    return iso(day)


def holidays_between(first: str, last: str) -> list[str]:
    """The holidays of Meridia on a weekday after the first date and before the last."""
    out, day = [], day_of(first) + timedelta(days=1)
    while day < day_of(last):
        if day.weekday() < 5 and (day.month, day.day) in MERIDIA_HOLIDAYS:
            out.append(f"{MERIDIA_HOLIDAYS[(day.month, day.day)]} ({long_date(iso(day))})")
        day += timedelta(days=1)
    return out


def days_ahead_words(n: int) -> str:
    if n < 0:
        return f"{plural(-n, 'day')} before today, passed"
    return "today" if n == 0 else f"{plural(n, 'day')} ahead"


def vendor_name(d, vendor_id) -> str:
    return (vendor_of(d, vendor_id) or {}).get("name", vendor_id)


def clauses_of(d, contract_id) -> list:
    return sorted((x for x in d.get("pc_contract_clauses", {}).values() if x.get("contract_id") == contract_id),
                  key=lambda x: x["number"])


# ================================================================== agent 1: contract renewal watch
def way_notice(ctr: dict, way: dict, today: str) -> dict:
    """The notice date of one way (the record, or a clause of the signed text), with its days ahead and the window."""
    kind = ctr["renewal"]["type"]
    end = way["end"]
    out = {"way": way["label"], "clause_id": way["clause_id"], "end_date": end, "notice_days": way["notice_days"],
           "counted_in": way["counted_in"]}
    alt = None
    held = []
    if kind == "fixed end":
        nd = shift(end, -FIXED_END_DAYS)
        how = f"the end date less {FIXED_END_DAYS} calendar days, the last day to start sourcing again (CT-2)"
    elif kind in RENEWING and way["counted_in"] == "working days":
        nd = count_back(end, way["notice_days"])
        held = holidays_between(nd, end)
        alt = count_back(end, way["notice_days"], holidays=False)
        how = (f"{way['notice_days']} working days before {long_date(end)}" +
               (f" with {join(held)} left out" if held else ""))
    else:
        nd = shift(end, -(way["notice_days"] or 0))
        how = f"{way['notice_days']} calendar days before {long_date(end)}"
        if kind not in RENEWING:
            how += ", counted from the end date as written"
    days = days_between(today, nd)
    out.update({"notice_date": nd, "how": how, "days_ahead": days, "in_window": 0 <= days <= WATCH_DAYS,
                "holidays_left_out": held})
    if alt and alt != nd:
        out["notice_date_with_holidays_counted_as_working_days"] = alt
        out["days_ahead_with_holidays_counted"] = days_between(today, alt)
    return out


def next_term(ctr: dict, end: str) -> dict:
    kind = ctr["renewal"]["type"]
    first = ctr.get("first_start")
    if kind == "fixed end":
        return {"applies": False, "standing": "does not apply", "sentence": "No next term (fixed end)."}
    if kind not in RENEWING or not ctr["renewal"].get("term_months") or not first:
        return {"applies": False, "standing": "cannot be told",
                "sentence": "CT-5 cannot be told: no next term is stated."}
    months = ctr["renewal"]["term_months"]
    ends = shift(add_months(shift(end, 1), months), -1)
    anniversary = add_months(first, 12 * MOST_YEARS)
    last = shift(anniversary, -1)
    within = ends <= last
    what = "Extension" if kind == "option to extend" else "Next term"
    if ends == last:
        text = (f"{what} to {long_date(ends)}, exactly the last allowed day (the day before {long_date(anniversary)}), "
                "within (CT-5).")
    elif within:
        text = f"{what} to {long_date(ends)}, within the last allowed day of {long_date(last)} (CT-5)."
    else:
        give = "notice of no renewal" if kind == "auto-renews" else "no exercise of the option"
        text = (f"The last allowed day is {long_date(last)}; the {what.lower()} would end {long_date(ends)}, after it: "
                f"give notice, {give} (CT-5).")
    return {"applies": True, "standing": "within" if within else "past", "next_term_ends": ends,
            "last_allowed_day": last, "fifth_anniversary": anniversary, "exactly_the_last_day": ends == last,
            "sentence": text}


def contract_spend(d: dict, ctr: dict, today: str) -> dict:
    months = last_twelve_months(day_of(today))
    rows = sorted((x for x in d.get("pc_category_spend", {}).values()
                   if x.get("vendor_id") == ctr["vendor_id"] and x.get("month") in months), key=lambda x: x["month"])
    value = c(ctr.get("yearly_value"))
    to = f"{months[-1]}-01"
    to_end = shift(add_months(to, 1), -1)
    if not rows:
        return {"spend": None, "percent": None, "above": None, "control_point": False, "months": months, "rows": [],
                "sentence": (f"Spend cannot be told: no category spend row is held for {ctr['vendor_id']} in the twelve "
                             f"months to {long_date(to_end)} (CT-4).")}
    spend = sum(c(x["paid_net"]) for x in rows)
    above = spend - value
    control = spend * 100 > value * (100 + SPEND_ABOVE)
    exactly = spend * 100 == value * (100 + SPEND_ABOVE)
    pct = pct_c(spend, value)
    text = (f"Spend {money_c(spend)} in the twelve months to {long_date(to_end)}, {pct:.1f}% of the yearly value of "
            f"{money_c(value)}")
    if exactly:
        text += f", {money_c(above)} above, exactly 10.0%, not a control point (CT-7)"
    elif control:
        text += f", {money_c(above)} above, more than 10.0%: a control point (CT-7)"
    elif above > 0:
        text += f", {money_c(above)} above"
    return {"spend": amt(spend), "yearly_value": amt(value), "percent": pct, "above": amt(above), "control_point": control,
            "exactly_ten_percent_above": exactly, "months": months, "rows": rows, "sentence": text + "."}


def price_review(ctr: dict, today: str) -> dict:
    pr = ctr.get("price_review")
    if not pr:
        return {"held": False, "in_window": False, "sentence": "No price review."}
    days = days_between(today, pr["on"])
    inside = 0 <= days <= WATCH_DAYS
    text = (f"Price review on {long_date(pr['on'])}, {days_ahead_words(days)}, by {pr['basis']}, change capped at "
            f"{pr['cap_percent']:.1f}%" + (" (CT-6)." if inside else ", not in the window."))
    return {"held": True, "on": pr["on"], "days_ahead": days, "in_window": inside, "basis": pr["basis"],
            "cap_percent": pr["cap_percent"], "sentence": text}


def ways_of(d: dict, ctr: dict) -> tuple[list, list]:
    """The record, and each clause of the signed text that gives a different end date, notice period or renewal term."""
    notice = ctr.get("notice") or {}
    record = {"label": "the contract's record", "end": ctr["term_end"], "notice_days": notice.get("days"),
              "counted_in": notice.get("counted_in"), "term_months": ctr["renewal"].get("term_months"), "clause_id": None}
    ways, term_clauses = [record], []
    for cl in clauses_of(d, ctr["id"]):
        g = cl.get("gives") or {}
        if not any(k in g for k in ("end_date", "notice_days", "renewal_months")):
            continue
        term_clauses.append(cl)
        way = {**record, "label": f"{cl['id']} of the signed contract", "clause_id": cl["id"],
               "end": g.get("end_date", record["end"]), "notice_days": g.get("notice_days", record["notice_days"]),
               "counted_in": g.get("notice_counted_in", record["counted_in"]),
               "term_months": g.get("renewal_months", record["term_months"])}
        if (way["end"], way["notice_days"], way["counted_in"], way["term_months"]) != \
                (record["end"], record["notice_days"], record["counted_in"], record["term_months"]):
            ways.append(way)
    return ways, term_clauses


def way_mark(kind: str, w: dict, ct5: dict, review: dict) -> str:
    if kind not in RENEWING and kind != "fixed end":
        return "rules silent"
    if w["in_window"] and ct5.get("standing") == "past":
        return "give notice"
    if review["in_window"]:
        return "review terms"
    return "renew" if w["in_window"] else "nothing due"


def notice_words(ctr: dict, w: dict) -> str:
    days = w["days_ahead"]
    text = f"notice date {long_date(w['notice_date'])}, {w['how']}, {days_ahead_words(days)}"
    if days == WATCH_DAYS:
        text += ", the window's last day, in the window"
    elif days == WATCH_DAYS + 1:
        text += ", one day past the window, not in it"
    elif w["in_window"]:
        text += ", in the window"
    elif days < 0:
        text += ", not in the watch"
    else:
        text += ", not in the window"
    if w.get("notice_date_with_holidays_counted_as_working_days"):
        alt = w["notice_date_with_holidays_counted_as_working_days"]
        text += (f" (counted with the holiday as a working day it would be {long_date(alt)}, "
                 f"{days_ahead_words(w['days_ahead_with_holidays_counted'])})")
    return text


def watch_contract(d: dict, ctr: dict, today: str) -> dict:
    kind = ctr["renewal"]["type"]
    ways, term_clauses = ways_of(d, ctr)
    worked = [way_notice(ctr, w, today) for w in ways]
    review = price_review(ctr, today)
    spend = contract_spend(d, ctr, today)
    ct5 = [next_term(ctr, w["end_date"]) for w in worked]
    marks = [way_mark(kind, w, t, review) for w, t in zip(worked, ct5)]
    for w, t, m in zip(worked, ct5, marks):
        w["next_term"], w["mark"] = t, m
    notice = ctr.get("notice") or {}
    head = (f"{first_upper(ctr['renewal']['words'])}; first start {long_date(ctr['first_start'])}; term "
            f"{long_date(ctr['term_start'])} to {long_date(ctr['term_end'])}"
            + (f"; notice {notice['days']} {notice['counted_in']}" if notice.get("days") and kind in RENEWING else ""))
    silent_sentence = None
    if kind not in RENEWING and kind != "fixed end":
        mark = "rules silent"
        silent_sentence = (f"{ctr['id']} {ctr['renewal']['words']}: none of the three renewal types of CT-1, and "
                           f"{RULES_HOLD_NOTHING} (CT-9).")
        cell = f"{head}. {silent_sentence} {first_upper(notice_words(ctr, worked[0]))}. {ct5[0]['sentence']}"
    elif len({w["notice_date"] for w in worked}) > 1:
        mark = "disagree"
        parts = []
        for w in worked:
            way_note = "" if w["clause_id"] is None else (
                f", {w['notice_days']} days counted in {w['counted_in']} as the record counts its own")
            parts.append(f"by {w['way']}{way_note}, {notice_words(ctr, w)}, {w['mark']}")
        cell = f"{head}. Disagree (CT-8): " + "; ".join(parts) + f". {EACH_WAY} {ct5[0]['sentence']}"
    else:
        mark = marks[0]
        cell = f"{head}. {first_upper(notice_words(ctr, worked[0]))}. {ct5[0]['sentence']}"
    spend_cell = f"{spend['sentence']} {review['sentence']}"
    cm = ctr.get("category_manager_id")
    who = f"{ctr['id']}, {vendor_name(d, ctr['vendor_id'])} ({ctr['vendor_id']}), {named(d, cm)}"
    rules = {"rules silent": "CT-9", "disagree": "CT-8", "give notice": "CT-2, CT-3, CT-5", "review terms": "CT-6",
             "renew": "CT-2, CT-3, CT-5", "nothing due": "CT-2, CT-3"}[mark]
    rows = [measure(ctr["id"], rules, mark, f"{who}. {cell} {spend_cell}", "the contract, its signed text and the "
                    "category spend", contract_cell=who, notice_date_and_renewal=cell, spend_and_price_review=spend_cell)]
    if spend["control_point"]:
        text = (f"Spend {money(spend['spend'])} against {money(spend['yearly_value'])} a year, {spend['percent']:.1f}%, "
                f"{money(spend['above'])} above the yearly value, more than 10.0%. The row names the records and no "
                "person or motive.")
        rows.append(measure(f"Spend above the yearly value, {ctr['id']}", "CT-7", "control point", text,
                            "the contract and the category spend", contract_cell=f"Spend above the yearly value, {ctr['id']}",
                            notice_date_and_renewal="-", spend_and_price_review=text))
    return {"contract_id": ctr["id"], "mark": mark, "ways": worked, "next_term": ct5[0], "spend": spend,
            "price_review": review, "rows": rows, "term_clauses": [x["id"] for x in term_clauses],
            "earliest_notice_date": min(w["notice_date"] for w in worked),
            "in_window_by_any_record": any(w["in_window"] for w in worked), "category_manager_id": cm,
            "rules_silent_sentence": silent_sentence}


def watch_proposal(rows: list) -> str:
    return first_that_applies([r["standing"] for r in rows],
                              [(("rules silent",), RNW_SILENT), (("disagree",), RNW_DISAGREE),
                               (("give notice",), RNW_NOTICE), (("control point", "review terms"), RNW_REVIEW),
                               (("renew",), RNW_RENEW)], RNW_NOTHING)


def contract_as_read(d: dict, ctr: dict, w: dict) -> dict:
    cm = employee_of(d, ctr.get("category_manager_id")) or {}
    v = vendor_of(d, ctr["vendor_id"]) or {}
    return {**received_only(ctr, CHECK_DRAFTS), "supplier": {k: v.get(k) for k in ("id", "name", "supplies", "country")},
            "category_manager": {k: cm.get(k) for k in ("id", "name", "title")},
            "entity_names": [ENTITY_NAMES.get(e, e) for e in ctr.get("entities", [])],
            "signed_text_clauses_on_term": [x for x in clauses_of(d, ctr["id"]) if x["id"] in w["term_clauses"]],
            "category_spend_rows": w["spend"]["rows"]}


# ================================================================== agent 2: off-contract spend review
def active_contracts(d: dict) -> list:
    return sorted((x for x in d.get("pc_contracts", {}).values() if x.get("state") == "active"), key=lambda x: x["id"])


def covers_on(ctr: dict, day: str) -> bool:
    return str(ctr.get("term_start") or "") <= day <= str(ctr.get("term_end") or "9999-12-31")


def price_line_for(d: dict, ctr: dict, item: str, day: str) -> dict | None:
    cat = d.get("pc_catalogue_items", {})
    have = set(words(item))
    hits = []
    for pl in d.get("pc_contract_price_lines", {}).values():
        if pl.get("contract_id") != ctr["id"]:
            continue
        w = words(pl.get("item") or (cat.get(pl.get("catalogue_item_id")) or {}).get("item_words"))
        if w and set(w) <= have and str(pl.get("valid_from") or "") <= day <= str(pl.get("valid_to") or "9999"):
            hits.append((len(w), pl))
    return max(hits, key=lambda x: x[0])[1] if hits else None


def line_outcome(d: dict, ln: dict, entity: str, category: str, entities_by_contract: dict) -> dict:
    day = ln["date"][:10]
    candidates = [x for x in active_contracts(d) if flat(x.get("category")) == flat(category) and covers_on(x, day)]
    covering = [x for x in candidates if entity in entities_by_contract.get(x["id"], x.get("entities", []))]
    same = [x for x in covering if x["vendor_id"] == ln["vendor_id"]]
    if same:
        return {"status": "on contract", "contract_id": same[0]["id"]}
    if covering:
        ctr = covering[0]
        out = {"status": "off contract", "contract_id": ctr["id"], "contract_supplier_id": ctr["vendor_id"],
               "contract_supplier": vendor_name(d, ctr["vendor_id"])}
        pl = price_line_for(d, ctr, ln.get("item") or "", day)
        if pl and ln.get("quantity") and ln.get("unit_price") is not None:
            at_contract = cents_of(ln["quantity"], pl["price"])
            above = c(ln["amount"]) - at_contract
            out.update({"price_line_id": pl["id"], "contract_price": pl["price"], "at_contract_price": amt(at_contract),
                        "above": amt(above),
                        "percent_a_unit": pct_c(c(ln["unit_price"]) - c(pl["price"]), c(pl["price"]))})
        return out
    return {"status": "no contract", "contract_id": None}


def outcome_words(d, ln, o, category) -> str:
    if o["status"] == "on contract":
        return f"on contract ({o['contract_id']})"
    if o["status"] == "no contract":
        return f"no contract: {category} (OC-7)"
    text = f"off contract: {o['contract_id']}'s {o['contract_supplier']} is available"
    if o.get("price_line_id"):
        text += (f"; at {o['price_line_id']}'s {money(o['contract_price'])} the line would be "
                 f"{money(o['at_contract_price'])}; {money(o['above'])} above, {o['percent_a_unit']:.1f}% a unit (OC-4)")
    return text


def entity_ways(d: dict, ln: dict, entity: str, category: str) -> list:
    """The record, and each clause of a covering contract's signed text that gives other entities."""
    day = ln["date"][:10]
    ways = [("record", "the contract records", {})]
    for ctr in active_contracts(d):
        if flat(ctr.get("category")) != flat(category) or not covers_on(ctr, day):
            continue
        for cl in clauses_of(d, ctr["id"]):
            ents = (cl.get("gives") or {}).get("entities")
            if ents and sorted(ents) != sorted(ctr.get("entities", [])):
                ways.append((cl["id"], f"{cl['id']} of {ctr['id']}'s signed text", {ctr["id"]: ents}))
                ways[0] = ("record", f"{ctr['id']}'s record", {})
    return ways


def review_line(d: dict, ln: dict, entity: str) -> dict:
    cats = ln.get("categories") or [ln.get("category")]
    vname = vendor_name(d, ln["vendor_id"])
    base = {"spend_line_id": ln["id"], "date": ln["date"], "supplier": f"{vname} ({ln['vendor_id']})", "amount": ln["amount"],
            "categories": cats}
    if len(cats) > 1:
        parts = []
        for cat in cats:
            o = line_outcome(d, ln, entity, cat, {})
            parts.append({"category": cat, **o})
        words_ = "; ".join(f"{p['category']}, " + ("with no contract" if p["status"] == "no contract" else
                                                  f"under {p['contract_id']} with {vendor_name(d, (d['pc_contracts'][p['contract_id']])['vendor_id'])}")
                           for p in parts)
        sentence = (f"One amount of {money(ln['amount'])} bills {len(cats)} categories: {words_}. These rules cover a line "
                    f"of one category, and {RULES_HOLD_NOTHING} (OC-9).")
        return {**base, "mark": "rules silent", "by_category": parts, "ways": {}, "sentence": sentence,
                "silent": True}
    cat = cats[0]
    ways = entity_ways(d, ln, entity, cat)
    outs = {key: {**line_outcome(d, ln, entity, cat, over), "way": label} for key, label, over in ways}
    distinct = {(o["status"], o.get("contract_id")) for o in outs.values()}
    if len(distinct) > 1:
        sentence = "Disagree (OC-8): " + "; ".join(
            f"by {o['way']}, " + (f"{ENTITY_NAMES.get(entity, entity)} ({entity}) is not covered, no contract"
                                  if o["status"] == "no contract" else outcome_words(d, ln, o, cat))
            for o in outs.values()) + f". {EACH_WAY}"
        return {**base, "mark": "disagree", "ways": outs, "sentence": sentence, "silent": False}
    o = outs["record"]
    return {**base, "mark": o["status"], "ways": outs, "sentence": first_upper(outcome_words(d, ln, o, cat)) + ".",
            "silent": False, **{k: v for k, v in o.items() if k != "way"}}


def split_purchases(d: dict, lines: list) -> list:
    """OC-6: lines on one card from one supplier, on two or more days, the first and last within 7 days, each at or under
    the card's limit and together above it."""
    cards = d.get("pc_purchasing_cards", {})
    groups: dict = {}
    for ln in lines:
        b = ln.get("bought") or {}
        if b.get("how") != "purchasing card":
            continue
        groups.setdefault((b.get("card_id"), ln["vendor_id"]), []).append(ln)
    out, seen = [], []
    for (card_id, vendor), group in sorted(groups.items()):
        card = cards.get(card_id) or {}
        limit = c(card.get("transaction_limit", CARD_LIMIT))
        each = sorted((x for x in group if c(x["amount"]) <= limit), key=lambda x: (x["date"], x["id"]))
        for i, first in enumerate(each):
            cluster = [x for x in each[i:] if days_between(first["date"], x["date"]) <= SPLIT_DAYS]
            ids = [x["id"] for x in cluster]
            if any(set(ids) <= set(s) for s in seen):
                continue
            total = sum(c(x["amount"]) for x in cluster)
            if len({x["date"][:10] for x in cluster}) >= 2 and total > limit:
                seen.append(ids)
                out.append({"card_id": card_id, "card_holder_id": card.get("holder_id"), "vendor_id": vendor,
                            "lines": [{"spend_line_id": x["id"], "date": x["date"], "amount": x["amount"]} for x in cluster],
                            "days_first_to_last": days_between(cluster[0]["date"], cluster[-1]["date"]),
                            "total": amt(total), "limit": amt(limit), "above_the_limit": amt(total - limit)})
    return out


def share_words(off: int, total: int) -> tuple[float | None, str, str]:
    share = pct_c(off, total)
    if not total:
        return share, "within", "cannot be told"
    if off * 100 == total * SHARE_LIMIT:
        return share, "within", f"{share:.1f}%, exactly the limit, within (OC-3)"
    if off * 100 > total * SHARE_LIMIT:
        return share, "follow up", f"{share:.1f}%, more than 10.0%, follow up (OC-3)"
    return share, "within", f"{share:.1f}%, within"


def off_contract_review(d: dict, cc: dict, ym: str) -> dict:
    entity = cc.get("entity_id")
    lines = sorted((x for x in d.get("pc_spend_lines", {}).values()
                    if x.get("cost_centre_id") == cc["id"] and x["date"][:7] == ym), key=lambda x: (x["date"], x["id"]))
    reviewed = [review_line(d, ln, entity) for ln in lines]
    splits = split_purchases(d, lines)
    total = sum(c(x["amount"]) for x in lines)
    # the ways of the month: each clause way seen, and for a line the rules hold nothing on, counted or left out
    clause_keys = []
    for r in reviewed:
        for key in r.get("ways", {}):
            if key != "record" and key not in clause_keys:
                clause_keys.append(key)
    entity_dim = ["record"] + clause_keys
    silent_dim = [True, False] if any(r["silent"] for r in reviewed) else [None]
    ways = []
    for ek in entity_dim:
        for counted in silent_dim:
            off = none = 0
            for r in reviewed:
                amount = c(r["amount"])
                if r["silent"]:
                    if counted:
                        off += amount
                    continue
                o = r["ways"].get(ek) or r["ways"]["record"]
                if o["status"] == "off contract":
                    off += amount
                elif o["status"] == "no contract":
                    none += amount
            share, mark, txt = share_words(off, total)
            label = []
            if len(entity_dim) > 1:
                rec = next((r["ways"][ek]["way"] for r in reviewed if ek in r.get("ways", {}) and len(r["ways"]) > 1), ek)
                label.append(f"by {rec}")
            if counted is not None:
                sil = join(r["spend_line_id"] for r in reviewed if r["silent"])
                label.append(f"with {sil} counted off contract" if counted else f"with {sil} left out")
            ways.append({"way": ", ".join(label) or "by the records", "spend": amt(total), "off_contract": amt(off),
                         "no_contract": amt(none), "share": share, "mark": mark, "share_words": txt})
    rows = []
    for r in reviewed:
        o = r["ways"].get("record", {}) if r.get("ways") else {}
        cell = f"{r['supplier']}, {join(r['categories'])}, " + (
            "rules silent" if r["silent"] else "disagree" if r["mark"] == "disagree" else
            (o.get("contract_id") or "no contract"))
        amount_cell = money(r["amount"])
        if r["mark"] == "off contract" and r.get("price_line_id"):
            amount_cell += (f"; at {r['price_line_id']}'s {money(r['contract_price'])} the line would be "
                            f"{money(r['at_contract_price'])}, {money(r['above'])} above, {r['percent_a_unit']:.1f}% a unit")
        rule = {"on contract": "OC-1, OC-5", "off contract": "OC-1, OC-4", "no contract": "OC-1, OC-7",
                "disagree": "OC-8", "rules silent": "OC-9"}[r["mark"]]
        rows.append(measure(r["spend_line_id"], rule, r["mark"],
                            f"{r['spend_line_id']}, {long_date(r['date'])}, {r['supplier']}, {money(r['amount'])}: "
                            f"{r['sentence']}", "the spend line, the contracts and their signed text",
                            spend_line_id=r["spend_line_id"], supplier_category_and_contract=cell,
                            amount_and_contract_price=amount_cell))
        for s in splits:
            if s["lines"][-1]["spend_line_id"] == r["spend_line_id"]:
                each = ", ".join(f"{money(x['amount'])} on {long_date(x['date'])} ({x['spend_line_id']})"
                                 for x in s["lines"])
                text = (f"On the card held by {named(d, s['card_holder_id'])}, to {vendor_name(d, s['vendor_id'])}: "
                        f"{each}, {plural(s['days_first_to_last'], 'day')} from first to last, each at or under "
                        f"{money(s['limit'])}, together {money(s['total'])}, {money(s['above_the_limit'])} above the "
                        "limit. The row names the records and no motive.")
                rows.append(measure(f"Split purchase, card held by {s['card_holder_id']}", "OC-6", "control point", text,
                                    "the spend lines and the purchasing card", split=s,
                                    supplier_category_and_contract=f"{vendor_name(d, s['vendor_id'])} ({s['vendor_id']})",
                                    amount_and_contract_price=f"together {money(s['total'])}"))
    line_marks = [r["mark"] for r in reviewed]
    if "rules silent" in line_marks:
        month_mark = "rules silent"
    elif "disagree" in line_marks or len({w["mark"] for w in ways}) > 1:
        month_mark = "disagree"
    else:
        month_mark = ways[0]["mark"]
    if len(ways) == 1:
        w = ways[0]
        month_text = (f"Spend {money(w['spend'])}; off contract {money(w['off_contract'])}; no contract "
                      f"{money(w['no_contract'])}; share {w['share_words']}.")
    else:
        none_same = len({w["no_contract"] for w in ways}) == 1
        month_text = f"Spend {money(ways[0]['spend'])}" + (f"; no contract {money(ways[0]['no_contract'])}" if none_same else "") + \
            "; " + "; ".join(f"{w['way']}, off contract {money(w['off_contract'])}"
                             + ("" if none_same else f", no contract {money(w['no_contract'])}")
                             + f", share {w['share_words']}" for w in ways) + (
                f". {EACH_WAY}" if len(entity_dim) > 1 else ". The rules hold nothing on which way counts; neither is chosen.")
    if not splits:
        month_text += " No split purchase."
    rows.append(measure("Cost centre's month", "OC-2, OC-3", month_mark, month_text, "the spend lines of the month",
                        ways=ways, supplier_category_and_contract="-", amount_and_contract_price=month_text))
    standings = [r["standing"] for r in rows]
    proposal = first_that_applies(standings, [(("rules silent",), OCR_SILENT), (("disagree",), OCR_DISAGREE),
                                              (("control point",), OCR_CONTROL), (("follow up",), OCR_FOLLOW)],
                                  OCR_NOTHING)
    return {"lines": lines, "reviewed": reviewed, "splits": splits, "ways": ways, "rows": rows, "proposal": proposal}


def month_after(ym: str) -> str:
    y, m = int(ym[:4]), int(ym[5:7])
    return f"{y + (m == 12):04d}-{(m % 12) + 1:02d}"


def run_day(ym: str) -> str:
    """The fourth working day of the month after."""
    return add_working_days(shift(f"{month_after(ym)}-01", -1), 4)


def read_review_month(value, today: date) -> tuple[str, str]:
    text = str(value or "").strip()
    if text.lower() in ("", "today", "-"):
        ym = f"{today.year:04d}-{today.month:02d}"
        last = add_months(f"{ym}-01", -1)[:7]
        return last, f"Read the month before the company's date, {month_words(last)}, from {text or 'an empty value'!r}."
    return read_any_month(text, today)


# ================================================================== agent 3: contract clause check
def clause_check(d: dict, ctr: dict) -> dict:
    clauses = clauses_of(d, ctr["id"])
    by_std: dict = {}
    for cl in clauses:
        if cl.get("follows"):
            by_std.setdefault(cl["follows"], []).append(cl)
    kind = ctr.get("kind") or ""
    required = required_for(kind)
    present = [s for s in required if s in by_std]
    missing = [s for s in required if s not in by_std]
    value = c(ctr.get("yearly_value"))
    rows = []
    rows.append(measure("Required clauses present", "CS-2", "present",
                        f"{len(present)} of {len(required)} required for {kind}: " +
                        join(f"{s} by {by_std[s][0]['id']}" for s in present) + ".", "the draft's clauses",
                        present=present, required=required))
    for s in missing:
        rows.append(measure(f"Missing, {s} {LIBRARY_TITLES[s]}", "CS-2", "missing",
                            f"No clause of the draft names {s} {LIBRARY_TITLES[s]}, required for {kind}.",
                            "the draft's clauses", standard_clause=s))
    # CS-3
    liab = None
    cl14 = (by_std.get("STD-14") or [None])[0]
    if cl14 and (cl14.get("gives") or {}).get("liability_cap") is not None:
        cap = c(cl14["gives"]["liability_cap"])
        pct = pct_c(cap, value)
        over = cap - value
        liab = {"clause_id": cl14["id"], "cap": amt(cap), "percent": pct, "over": amt(max(over, 0))}
        if cap * 100 <= value * LIABILITY_MOST:
            text = (f"{cl14['id']}: the company's liability capped at {money_c(cap)}, {pct:.1f}% of the yearly value of "
                    f"{money_c(value)}" + (", exactly the limit, within." if cap == value else ", within."))
            rows.append(measure("Liability cap", "CS-3", "within", text, cl14["id"], **liab))
        else:
            rows.append(measure("Liability cap", "CS-3", "deviation",
                                f"{cl14['id']}: the company's liability capped at {money_c(cap)}, {pct:.1f}% of the yearly "
                                f"value of {money_c(value)}, {money_c(over)} over the limit of 100.0%.", cl14["id"], **liab))
    else:
        rows.append(measure("Liability cap", "CS-3", "does not apply",
                            "No clause of the draft gives the company's liability cap (STD-14 is not followed).",
                            "the draft's clauses"))
    # CS-4, each way where a schedule gives the payment days too
    pay_ways = []
    cl9 = (by_std.get("STD-9") or [None])[0]
    if cl9 and (cl9.get("gives") or {}).get("payment_days") is not None:
        pay_ways.append((cl9["id"], cl9["gives"]["payment_days"]))
    for sch in ctr.get("schedules") or []:
        if (sch.get("figures") or {}).get("payment_days") is not None:
            pay_ways.append((sch["id"], sch["figures"]["payment_days"]))

    def pay_words(src, days):
        if days >= PAYMENT_DAYS:
            return f"{src}, {days} days" + (", exactly the standard, met" if days == PAYMENT_DAYS else ", met")
        return f"{src}, {days} days, {PAYMENT_DAYS - days} days short of {PAYMENT_DAYS}, a deviation"
    payment = [{"record": s, "days": n, "short": max(PAYMENT_DAYS - n, 0), "met": n >= PAYMENT_DAYS} for s, n in pay_ways]
    if not pay_ways:
        rows.append(measure("Payment terms", "CS-4", "does not apply", "No clause or schedule gives the payment days.",
                            "the draft's clauses"))
    elif len({n for _, n in pay_ways}) > 1:
        rows.append(measure("Payment terms", "CS-4, CS-8", "disagree",
                            "Disagree (CS-8): " + "; ".join("by " + pay_words(s, n) for s, n in pay_ways) + f". {EACH_WAY}",
                            "the draft's clause and schedule", ways=payment))
    else:
        s, n = pay_ways[0]
        rows.append(measure("Payment terms", "CS-4", "met" if n >= PAYMENT_DAYS else "deviation",
                            first_upper(pay_words(s, n)) + ".", s, **payment[0]))
    # CS-5
    cl3 = (by_std.get("STD-3") or [None])[0]
    months = (cl3.get("gives") or {}).get("auto_renewal_months") if cl3 else None
    ren = ctr.get("renewal") or {}
    if months is None and ren.get("type") == "auto-renews":
        months = ren.get("term_months")
    renewal = {"clause_id": cl3["id"] if cl3 else None, "auto_renewal_months": months}
    if not months:
        why = ("an option, not an automatic renewal" if ren.get("type") == "option to extend" else "no automatic renewal")
        rows.append(measure("Renewal", "CS-5", "does not apply", f"Does not apply: {why} ({ren.get('words')}).",
                            renewal["clause_id"] or "the draft", **renewal))
    elif months <= RENEWAL_MONTHS:
        rows.append(measure("Renewal", "CS-5", "met",
                            f"{renewal['clause_id']}: renews automatically for {months} months a term" +
                            (", exactly the 12 allowed, met." if months == RENEWAL_MONTHS else ", met."),
                            renewal["clause_id"], **renewal))
    else:
        rows.append(measure("Renewal", "CS-5", "deviation",
                            f"{renewal['clause_id']}: renews automatically for {months} months a term, "
                            f"{months - RENEWAL_MONTHS} months over the {RENEWAL_MONTHS} allowed.", renewal["clause_id"],
                            months_over=months - RENEWAL_MONTHS, **renewal))
    # CS-6
    cl5 = (by_std.get("STD-5") or [None])[0]
    if not cl5:
        rows.append(measure("Price adjustment", "CS-6", "does not apply",
                            "Does not apply: no price adjustment clause (STD-5) is in the draft.", "the draft's clauses"))
    else:
        cap = (cl5.get("gives") or {}).get("increase_cap_percent")
        if cap is None:
            rows.append(measure("Price adjustment", "CS-6", "deviation",
                                f"{cl5['id']}: a price adjustment with no cap on an increase.", cl5["id"]))
        elif cap <= ADJUSTMENT_CAP:
            rows.append(measure("Price adjustment", "CS-6", "met",
                                f"{cl5['id']}: increases capped at {cap:.1f}% a year" +
                                (", exactly the limit, met." if cap == ADJUSTMENT_CAP else ", met."), cl5["id"],
                                cap_percent=cap))
        else:
            rows.append(measure("Price adjustment", "CS-6", "deviation",
                                f"{cl5['id']}: increases capped at {cap:.1f}% a year, {cap - ADJUSTMENT_CAP:.1f} points "
                                "above the 5.0% allowed.", cl5["id"], cap_percent=cap))
    # CS-9
    outside = [cl for cl in clauses if not cl.get("follows")]
    if not outside:
        rows.append(measure("Clauses outside the library", "CS-9", "nothing found",
                            "Every clause of the draft names a standard clause.", "the draft's clauses"))
    for cl in outside:
        rows.append(measure(f"Outside the library, {cl['id']}", "CS-9", "rules silent",
                            f"{cl['id']} names no standard clause: \"{cl['text']}\" {first_upper(cl['title'].lower())} is a "
                            f"subject the library does not hold; the library is silent and {RULES_HOLD_NOTHING} (CS-9).",
                            cl["id"], clause_id=cl["id"]))
    # CS-7
    sig = (ctr.get("signature_block") or {}).get("company_signatory_id")
    by = ctr.get("submitted_by")
    if sig and sig == by:
        rows.append(measure("Signatory", "CS-7", "control point",
                            f"The draft names {named(d, sig)} as the company's signatory, and {sig} submitted it for "
                            f"review on {long_time(ctr['submitted_at'])}. The row names the record and no motive.",
                            "the draft's signature block", signatory=sig, submitted_by=by))
    else:
        rows.append(measure("Signatory", "CS-7", "met",
                            f"The company's signatory is {named(d, sig)}, not the submitter {named(d, by)}.",
                            "the draft's signature block", signatory=sig, submitted_by=by))
    proposal = first_that_applies([r["standing"] for r in rows],
                                  [(("rules silent",), CCK_SILENT), (("disagree",), CCK_DISAGREE),
                                   (("control point",), CCK_CONTROL), (("missing",), CCK_MISSING),
                                   (("deviation",), CCK_DEVIATIONS)], CCK_FOLLOWS)
    return {"rows": rows, "proposal": proposal, "required": required, "present": present, "missing": missing,
            "liability": liab, "payment": payment, "renewal": renewal, "outside_the_library": [x["id"] for x in outside],
            "clauses": clauses}


# ================================================================== the operations
def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def contract_of(ident) -> dict:
        cid = upper(ident)
        rec = d().get("pc_contracts", {}).get(cid)
        if rec is None:
            raise not_found("contract", cid, "The procurement system holds no contract with that id. Nothing else was "
                                             "looked up and nothing was saved.")
        return rec

    def watch_target(value) -> dict | None:
        """None for the run for today; the contract for one contract. Refusals as the area file gives them."""
        text = str(value or "").strip()
        if upper(text).startswith("CTR-"):
            ctr = contract_of(text)
            if ctr.get("state") == "draft":
                raise HTTPException(409, f"{ctr['id']} is a draft. The renewal watch covers active contracts. Nothing was "
                                         "saved.")
            if ctr.get("state") != "active":
                raise HTTPException(409, f"{ctr['id']} is {ctr.get('state')}. The renewal watch covers active contracts. "
                                         "Nothing was saved.")
            return ctr
        day, _ = read_date(text, st.settings.company_today)
        if day != today():
            raise HTTPException(422, f"The renewal watch is worked out for today, {long_date(today())}. Nothing was read "
                                     "for another date and nothing was saved.")
        return None

    def watch(target) -> dict:
        t = today()
        if target is not None:
            works = [watch_contract(d(), target, t)]
            rid = f"RNW-{target['id']}"
        else:
            works = sorted((watch_contract(d(), x, t) for x in active_contracts(d())), key=lambda w: (
                w["earliest_notice_date"], w["contract_id"]))
            works = [w for w in works if w["in_window_by_any_record"]]
            rid = f"RNW-{t}"
        rows = [r for w in works for r in w["rows"]]
        return {"id": rid, "works": works, "rows": rows, "proposal": watch_proposal(rows) if rows else RNW_NOTHING}

    # ---------------------------------------------------------------- contracts
    @reg(app, "get", "/contracts", "list_contracts", "List or find contracts",
         "List the contracts (CTR-) as held, each with its supplier, title, category, entities, category manager, first "
         "start, the term now running (start and end), its renewal (type, term in months and its words), its notice "
         "period (days and whether calendar or working days), its yearly value, any price review (date, basis, cap) and "
         "its state (active, draft or ended); a draft also gives its kind, who submitted it and when, its signature block "
         "and its schedules. Saved clause checks are not listed: drafts_on_file counts them. Filters, all optional: a "
         "supplier (VEN-508 or words of its name), a category (any word), a category manager (EMP-3300), a state, and an "
         "end date on or before a date (2027-03-31 or 31 Mar 2027). With no filter every contract is listed. A search "
         "that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_contracts(
            supplier: str | None = Query(None, description="A vendor id, for example VEN-508, or words of its name."),
            category: str | None = Query(None, description="Words of the category, for example road freight."),
            category_manager_id: str | None = Query(None, description="Only this category manager's, for example EMP-3301."),
            state: str | None = Query(None, description="active, draft or ended."),
            ends_on_or_before: str | None = Query(None, description="Only those whose term ends on or before this date.")):
        day = read_date(ends_on_or_before, st.settings.company_today)[0] if ends_on_or_before else None
        items = []
        for x in sorted(d().get("pc_contracts", {}).values(), key=lambda x: x["id"]):
            if supplier and not (upper(supplier) == x.get("vendor_id") or any_word(supplier, vendor_name(d(), x.get("vendor_id")))):
                continue
            if category and not any_word(category, x.get("category")):
                continue
            if category_manager_id and x.get("category_manager_id") != upper(category_manager_id):
                continue
            if state and flat(x.get("state")) != flat(state):
                continue
            if day and not str(x.get("term_end") or "9999") <= day:
                continue
            items.append({**received_only(x, CHECK_DRAFTS), "supplier_name": vendor_name(d(), x.get("vendor_id"))})
        return found(items, looked_for(None, supplier=supplier, category=category, category_manager=category_manager_id,
                                       state=state, ends_on_or_before=long_date(day) if day else None), "contract")

    # ---------------------------------------------------------------- agent 1
    @reg(app, "get", "/renewal-watch", "get_renewal_watch",
         "Get the renewal watch for one active contract or for today, with every contract rule worked out",
         "Read the renewal watch in one call, for one active contract (CTR-8601) or for today (today, a hyphen or nothing). "
         "For each contract read: the contract's record with its supplier from the register and its category manager, "
         "every clause of its signed text that gives an end date, a notice period or a renewal term, and its rows of "
         "category spend. Then under added_by_the_company, per contract: the notice date (calendar days: the end date "
         "less the notice period; working days: counted back before the end date, the end date not counted, Saturdays, "
         "Sundays and the holidays of Meridia left out, with the holidays named and the date it would be with them "
         "counted; fixed end: the end date less 90 calendar days), its days ahead and whether it falls in the window "
         "(today to today plus 60 days: exactly 60 days ahead is in, 61 is not, a date before today has passed); the "
         "next term's end against the last allowed day, the day before the fifth anniversary of the first start (ending "
         "on that day is within); the spend of the supplier in the twelve months to the end of last month against the "
         "yearly value in percent and the amount above it (more than 10.0% above is a control point in a row of its own; "
         "exactly 10.0% is not); any price review in the window with its basis and cap; each way where the record and a "
         "clause give a different notice period, end date or renewal term; the system's sentence for a contract that "
         "renews another way; then rule_measures, one row per contract in the order of its earliest notice date and a "
         "control point row after its contract, each with a standing in the words of the marks (renew, give notice, "
         "review terms, nothing due, control point, disagree, rules silent) and the cells of the table "
         "(contract_cell, notice_date_and_renewal, spend_and_price_review), then proposal_the_rules_give. For today it "
         "lists every active contract whose notice date by any record falls in the window, names the rows the summary "
         "must name and the category managers the draft waits for. " + LIMIT_SENTENCE + " A contract not held answers "
         "404 with the id written out; a draft answers 409 (\"CTR-8650 is a draft. The renewal watch covers active "
         "contracts.\"); another date answers 422 (\"The renewal watch is worked out for today, 30 Nov 2026.\"). It renews "
         "nothing, gives no notice and writes to no supplier.")
    def get_renewal_watch(contract: str = Query("", description=(
            "A contract id, for example CTR-8601, or today, a hyphen or nothing for the run for the company's date."))):
        target = watch_target(contract)
        w = watch(target)
        rec = d().get("pc_renewal_watches", {}).get(w["id"]) or {}
        silent = [x["rules_silent_sentence"] for x in w["works"] if x["rules_silent_sentence"]]
        waits: dict = {}
        for x in w["works"]:
            waits.setdefault(x["category_manager_id"], []).append(x["contract_id"])
        t = today()
        return {"id": w["id"], "run_for": "today" if target is None else target["id"], "company_date": t,
                "contracts": [contract_as_read(d(), d()["pc_contracts"][x["contract_id"]], x) for x in w["works"]],
                "drafts_on_file": {"renewal_watches": len(rec.get("watch_drafts", []))},
                "added_by_the_company": {
                    "window_from": t, "window_to": shift(t, WATCH_DAYS),
                    "window_sentence": (f"The window runs from {long_date(t)} to {long_date(shift(t, WATCH_DAYS))}, both "
                                        "days included."),
                    "contracts_worked_out": [{k: v for k, v in x.items() if k != "rows"} for x in w["works"]],
                    "rule_measures": w["rows"], "standings_sentence": standings_sentence(w["rows"]) if w["rows"] else
                    "No active contract has a notice date in the window.",
                    "summary_names": [r["item"] for r in w["rows"] if r["standing"] in ("disagree", "rules silent")],
                    "waits_for": [{"category_manager_id": k, "name": named(d(), k), "contracts": v}
                                  for k, v in sorted(waits.items())],
                    "rules_silent_sentence": " ".join(silent) if silent else "The contract rules cover every contract read.",
                    "proposal_the_rules_give": w["proposal"],
                    "note": "The system names the records only and judges no person. It renews nothing, gives no notice "
                            "and writes to no supplier. The category manager decides."}}

    @reg(app, "get", "/renewal-watches", "list_renewal_watches", "List the renewal watches saved",
         "List the renewal watches saved as drafts (RNW-<date> for a run for today, RNW-<contract> for one contract): one "
         "item for each version saved, watch by watch and oldest first, each with its watch id, its contract id (empty "
         "for a run for today), what it was run for, its version number, who wrote it and when, its rows, its proposal, "
         "its summary and the category managers it waits for, so the last item of a watch is its newest. Filter, "
         "optional: contract, a contract id (CTR-8601) for that contract's watch, or today, a hyphen or nothing for the "
         "run for the company's date (RNW-2026-11-30), as the renewal watch read takes it; a date gives the run for that "
         "date. With the filter left out every watch is listed. With none saved the list is empty and a sentence says "
         "so. It reads only.")
    def list_renewal_watches(
            contract: str | None = Query(None, description=(
                "A contract id, for example CTR-8601, or today, a hyphen or nothing for the run for the company's date.")),
            contract_id: str | None = Query(None, description="An older name for contract: only this contract's watch.")):
        value = contract if contract is not None else contract_id
        wanted, words_ = None, None
        if value is not None:
            text = str(value).strip()
            if upper(text).startswith("CTR-"):
                wanted, words_ = f"RNW-{upper(text)}", upper(text)
            else:
                day = today() if text.lower() in ("", "today", "-") else read_date(text, st.settings.company_today)[0]
                wanted, words_ = f"RNW-{day}", f"the run for {long_date(day)}"
        held = sorted((x for x in d().get("pc_renewal_watches", {}).values() if not wanted or x["id"] == wanted),
                      key=lambda x: x["id"])
        items = [{"id": x["id"], "contract_id": x.get("contract_id"), "run_for": x.get("run_for"), **ver}
                 for x in held for ver in x.get("watch_drafts", [])]
        return found(items, looked_for(None, contract=words_), "renewal watch")

    @reg(app, "post", "/renewal-watch", "save_renewal_watch", "Save a renewal watch for the category manager (draft)",
         "Save the renewal watch, for one contract (CTR-8601) or for today (today, a hyphen or nothing), as RNW-<contract> "
         "or RNW-<date>: one row per contract in the order of its earliest notice date and a control point row after its "
         "contract, each with the contract cell, the notice date and renewal, the spend and price review and a mark "
         "(renew, give notice, review terms, nothing due, control point, disagree, rules silent), then the proposal (for "
         "the category manager, a renewal to decide; give notice; review terms; nothing due; the records disagree; the "
         "rules do not cover it) and an optional summary. This is a draft, kept with who wrote it, a time and a version "
         "number, earlier versions kept; it waits for the category manager of each contract it lists. It renews nothing, "
         "gives no notice and writes to no supplier. Refused with 422, and nothing saved, when a mark or the proposal is "
         "not one of the words above, no row or a blank text is sent, "
         "or a date other than today is sent; 404 for a contract not held; 409 "
         "for a draft contract.")
    def save_renewal_watch(body: RenewalWatch):
        target = watch_target(body.contract)
        w = watch(target)
        book = d().setdefault("pc_renewal_watches", {})
        rec = book.setdefault(w["id"], {"id": w["id"], "contract_id": target["id"] if target else None,
                                        "run_for": "today" if target is None else target["id"], "watch_drafts": []})
        waits = sorted({x["category_manager_id"] for x in w["works"]})
        ver = st.add_draft(rec, "watch_drafts", {"watch_id": w["id"], "rows": [x.model_dump() for x in body.rows],
                                                 "proposal": body.proposal, "summary": body.summary,
                                                 "waits_for": waits}, body.drafted_by)
        return {"applied": True, "kind": "draft", "watch_id": w["id"], "draft": ver, "waits_for": waits,
                "message": f"Renewal watch version {ver['version']} is saved as {w['id']}. Nothing was renewed and no notice "
                           "was given or sent."}

    # ---------------------------------------------------------------- agent 2
    @reg(app, "get", "/spend-lines", "list_spend_lines", "List or find spend lines",
         "List the spend lines (SPL-), the purchases made outside a purchase order, each with its date, cost centre, "
         "supplier, category (or categories, for a line billing more than one), item words, quantity and unit price where "
         "the document gives them, amount, how it was bought (a purchasing card with its holder, or a direct invoice with "
         "the supplier's invoice number) and the contract it names or none. Filters, all optional: a cost centre "
         "(CC-115), a supplier (VEN-508 or words of its name), a category (any word), a card holder (EMP-3030) and a month "
         "(October 2026 or 2026-10). With no filter every line is listed, in date order. A search that finds nothing "
         "answers 200 with an empty list and a sentence. It reads only.")
    def list_spend_lines(
            cost_centre_id: str | None = Query(None, description="Only this cost centre's lines, for example CC-115."),
            supplier: str | None = Query(None, description="A vendor id, for example VEN-508, or words of its name."),
            category: str | None = Query(None, description="Words of the category, for example industrial gases."),
            card_holder_id: str | None = Query(None, description="Only lines on this employee's card, for example EMP-3030."),
            month: str | None = Query(None, description="Only this month, for example October 2026.")):
        ym = read_any_month(month, st.settings.company_today)[0] if month else None
        items = []
        for x in sorted(d().get("pc_spend_lines", {}).values(), key=lambda x: (x["date"], x["id"])):
            if cost_centre_id and x.get("cost_centre_id") != upper(cost_centre_id):
                continue
            if supplier and not (upper(supplier) == x.get("vendor_id") or any_word(supplier, vendor_name(d(), x["vendor_id"]))):
                continue
            if category and not any_word(category, x.get("category"), " ".join(x.get("categories") or [])):
                continue
            if card_holder_id and (x.get("bought") or {}).get("card_holder_id") != upper(card_holder_id):
                continue
            if ym and x["date"][:7] != ym:
                continue
            items.append({**x, "supplier_name": vendor_name(d(), x["vendor_id"])})
        return found(items, looked_for(None, cost_centre=cost_centre_id, supplier=supplier, category=category,
                                       card_holder=card_holder_id, month=month_words(ym) if ym else None), "spend line")

    def cost_centre(ident) -> dict:
        cid = upper(ident)
        cc = cost_centre_of(d(), cid)
        if cc is None:
            raise not_found("cost centre", cid, "The register holds no cost centre with that id. Nothing else was looked "
                                                "up and nothing was saved.")
        return cc

    def closed_month(value) -> tuple[str, str]:
        ym, read = read_review_month(value, st.settings.company_today)
        now = today()[:7]
        if ym >= now:
            raise HTTPException(409, f"Off-contract spend for {month_words(ym)} is reviewed once the month has ended; the "
                                     f"run is on {long_date(run_day(ym))}. Nothing was saved.")
        return ym, read

    cc_p = Path(..., description="The cost centre's id, for example CC-115.")
    month_q = Query("", description="The month, for example October 2026 or 2026-10. Empty, today or a hyphen is the month "
                                    "before the company's date.")

    @reg(app, "get", "/off-contract-reviews/{cost_centre_id}", "get_off_contract_review",
         "Get a cost centre's spend lines for a closed month with every off-contract rule worked out",
         "Read one cost centre's spend outside a purchase order for one closed month, in one call: the cost centre with "
         "its entity from the register; each spend line dated in the month with its supplier from the register, "
         "category, item, quantity and unit price, amount, how it was bought (the card with its holder and its "
         "transaction limit, or the supplier's invoice number) and the contract it names or none; each active contract "
         "whose category is a line's category, with its supplier, entities, term and the clauses of its signed text that "
         "name its entities; each contract price line for a line's item; the purchasing cards used. Then under "
         "added_by_the_company: per line on contract, off contract or no contract (an active contract covers a category "
         "for an entity from its term's start to its end, both days included), by each record where the contract's "
         "record and a clause give different entities; for an off-contract line the contract and supplier available "
         "and, where a price line holds the item, the quantity times the contract price, the amount above it and the "
         "percent a unit; a line billing two or more categories with the system's sentence; the month's spend, the "
         "off-contract spend, the spend with no contract and the share in percent (more than 10.0% is follow up; exactly "
         "10.0% is within), each way where two records disagree or the rules are silent; every split purchase (lines on "
         "one card to one supplier on two or more days, first to last within 7 days, each at or under the limit, together "
         "above it), a control point with each line and the total; and rule_measures, one row per line in date order, a "
         "control point row after the last line it names and the cost centre's month last, with a standing in the words "
         "of the marks (on contract, off contract, no contract, control point, within, follow up, disagree, rules silent). "
         "Then proposal_the_rules_give. " + LIMIT_SENTENCE + " A cost centre not held answers 404; a month not ended "
         "answers 409 with the day of its run; a month with no spend line answers 200 with a sentence. It blocks no card, "
         "changes no order and writes to no supplier or employee.")
    def get_off_contract_review(cost_centre_id: str = cc_p, month: str = month_q):
        cc = cost_centre(cost_centre_id)
        ym, read = closed_month(month)
        rid = f"OCR-{cc['id']}-{ym}"
        rec = d().get("pc_off_contract_reviews", {}).get(rid) or {}
        r = off_contract_review(d(), cc, ym)
        head = {"id": rid, "cost_centre": {**cc, "entity_name": ENTITY_NAMES.get(cc.get("entity_id"))},
                "month": month_words(ym), "month_read_sentence": read,
                "drafts_on_file": {"off_contract_reviews": len(rec.get("review_drafts", []))}}
        if not r["lines"]:
            return {**head, "spend_lines": [], "contracts": [], "purchasing_cards": [], "added_by_the_company": {
                "rule_measures": [], "sentence": f"No spend line is held for {cc['id']} in {month_words(ym)}.",
                "proposal_the_rules_give": None,
                "note": "Nothing was found to review, and nothing was saved."}}
        cats = {cat for ln in r["lines"] for cat in (ln.get("categories") or [ln.get("category")])}
        contracts = [{**received_only(x, CHECK_DRAFTS), "supplier_name": vendor_name(d(), x["vendor_id"]),
                      "clauses_naming_entities": [cl for cl in clauses_of(d(), x["id"]) if (cl.get("gives") or {}).get("entities")]}
                     for x in active_contracts(d()) if flat(x.get("category")) in {flat(cat) for cat in cats}]
        line_ids = {ln["id"] for ln in r["lines"]}
        price_lines = sorted((p for p in d().get("pc_contract_price_lines", {}).values()
                              if p.get("contract_id") in {x["id"] for x in contracts}), key=lambda p: p["id"])
        card_ids = {(ln.get("bought") or {}).get("card_id") for ln in r["lines"]}
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        return {**head,
                "spend_lines": [{**ln, "supplier_name": vendor_name(d(), ln["vendor_id"]),
                                 "card": d().get("pc_purchasing_cards", {}).get((ln.get("bought") or {}).get("card_id"))}
                                for ln in r["lines"]],
                "contracts": contracts, "contract_price_lines": price_lines,
                "purchasing_cards": [x for k, x in sorted(d().get("pc_purchasing_cards", {}).items()) if k in card_ids],
                "added_by_the_company": {
                    "lines_worked_out": r["reviewed"], "split_purchases": r["splits"],
                    "month_figures": r["ways"][0] if len(r["ways"]) == 1 else None,
                    "month_figures_each_way": r["ways"] if len(r["ways"]) > 1 else [],
                    "rule_measures": r["rows"], "standings_sentence": standings_sentence(r["rows"]),
                    "rules_silent_sentence": " ".join(silent) if silent else "The off-contract rules cover every line.",
                    "lines_read": sorted(line_ids),
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only and judges no person. It blocks no card, changes no order "
                            "and writes to no supplier or employee. The procurement lead decides any follow-up."}}

    @reg(app, "get", "/off-contract-reviews", "list_off_contract_reviews", "List the off-contract spend reviews saved",
         "List the off-contract spend reviews saved as drafts (OCR-<cost centre>-<month>): one item for each version "
         "saved, review by review and oldest first, each with its review id, cost centre, month, version number, who wrote "
         "it and when, its rows, its proposal and its summary, so the last item of a review is its newest. Filters, both "
         "optional: a cost centre (CC-115) and a month (October 2026 or 2026-10; today or a hyphen is the month before "
         "the company's date, as the review read takes it). With none saved the list is empty and a sentence says so. It "
         "reads only.")
    def list_off_contract_reviews(
            cost_centre_id: str | None = Query(None, description="Only this cost centre's reviews, for example CC-115."),
            month: str | None = Query(None, description="Only this month, for example October 2026.")):
        ym = read_review_month(month, st.settings.company_today)[0] if month is not None and str(month).strip() != "" else None
        held = sorted((x for x in d().get("pc_off_contract_reviews", {}).values()
                       if (not cost_centre_id or x["cost_centre_id"] == upper(cost_centre_id)) and (not ym or x["month"] == ym)),
                      key=lambda x: x["id"])
        items = [{"id": x["id"], "cost_centre_id": x["cost_centre_id"], "month": x["month"], **ver}
                 for x in held for ver in x.get("review_drafts", [])]
        return found(items, looked_for(None, cost_centre=cost_centre_id, month=month_words(ym) if ym else None),
                     "off-contract spend review")

    @reg(app, "post", "/off-contract-reviews/{cost_centre_id}", "save_off_contract_review",
         "Save an off-contract spend review for the procurement lead (draft)",
         "Save the off-contract spend review of one cost centre for one closed month as OCR-<cost centre>-<month>: the "
         "month (empty, today or a hyphen is the month before the company's date), one row per spend line in date order, "
         "a control point row after the last line it names and the cost centre's month last, each with the spend line, "
         "the supplier, category and contract, the amount and contract price and a mark (on contract, off contract, no "
         "contract, control point, within, follow up, disagree, rules silent), then the proposal (for the procurement "
         "lead, nothing to follow up; off-contract spend to follow up; a control point first; the records disagree; the "
         "rules do not cover it) and an optional summary. This is a draft, kept with who wrote it, a time and a version "
         "number, earlier versions kept. It blocks no card, changes no order and writes to no one. Refused with 422, and "
         "nothing saved, when a mark, the proposal or the month cannot be read, no row is sent, or a "
         "text a row needs is blank; 404 for a cost centre "
         "not held; 409 for a month not ended.")
    def save_off_contract_review(body: OffContractReview, cost_centre_id: str = cc_p):
        cc = cost_centre(cost_centre_id)
        ym, _ = closed_month(body.month)
        rid = f"OCR-{cc['id']}-{ym}"
        rec = d().setdefault("pc_off_contract_reviews", {}).setdefault(rid, {"id": rid, "cost_centre_id": cc["id"],
                                                                             "month": ym, "review_drafts": []})
        ver = st.add_draft(rec, "review_drafts", {"review_id": rid, "rows": [x.model_dump() for x in body.rows],
                                                  "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "review_id": rid, "draft": ver,
                "message": f"Off-contract spend review version {ver['version']} is saved as {rid}. No card, order or "
                           "supplier was changed and nothing was sent."}

    # ---------------------------------------------------------------- agent 3
    @reg(app, "get", "/standard-clauses", "list_standard_clauses", "List the standard clause library",
         "List the standard clause library STD-1 to STD-30, each with its title, what requires it (every contract; goods; "
         "services; optional, never required) and the limit it sets with its rule, if any (STD-3 an automatic renewal at "
         "most 12 months, CS-5; STD-5 an increase capped at most 5.0% a year, CS-6; STD-9 payment at least 30 calendar "
         "days after a correct invoice, CS-4; STD-14 the company's liability at most 100.0% of the yearly value, CS-3). "
         "Seventeen are required for every contract; goods adds STD-7, STD-8 and STD-10 (20 in all); services adds "
         "STD-11, STD-13, STD-20 and STD-27 (21 in all); goods and services needs all 24. Filters, both optional: a kind "
         "(goods, services, goods and services: only the clauses it requires; any other word is refused with 422, naming "
         "the three) and words (any word in the title). It reads only.")
    def list_standard_clauses(
            kind: str | None = Query(None, description="goods, services, or goods and services."),
            words_: str | None = Query(None, alias="words", description="Words to look for in the titles.")):
        lib = d().get("pc_standard_clauses", {})
        kind = flat(kind)
        if kind not in ("", "goods", "services", "goods and services"):
            raise HTTPException(422, f"{kind!r} is not a kind of contract. Send goods, services, or goods and services, or "
                                     "leave it out for the whole library. Nothing was looked up.")
        wanted = set(required_for(kind)) if kind else None
        items = [x for x in sorted(lib.values(), key=lambda x: int(x["id"].split("-")[1]))
                 if (wanted is None or x["id"] in wanted) and any_word(words_, x.get("title"))]
        return found(items, looked_for(words_, kind=kind), "standard clause")

    def draft_of(ident) -> dict:
        ctr = contract_of(ident)
        if ctr.get("state") != "draft":
            raise HTTPException(409, f"{ctr['id']} is {ctr.get('state')}, not a draft. A clause check runs on a draft "
                                     "contract. Nothing was saved.")
        return ctr

    ctr_p = Path(..., description="The draft contract's id, for example CTR-8650.")

    @reg(app, "get", "/clause-checks/{contract_id}", "get_clause_check",
         "Get a draft contract with every clause rule worked out",
         "Read one draft contract whole, in one call: the draft with its supplier from the register, its kind (goods, "
         "services, or goods and services), what it covers, its entities, its yearly value, its term and renewal, its "
         "category manager, who submitted it and when, the company's signatory and the supplier's signatory named in its "
         "signature block, each clause with its text and the standard clause it follows or none, each schedule attached "
         "with the figures it gives; and the standard clauses of the library. Then under added_by_the_company: the "
         "clauses the library requires for the kind, each present with the clause that follows it or missing; the "
         "liability cap in percent of the yearly value and any amount over (a cap equal to the yearly value is within); "
         "the payment days and any days short of 30 (exactly 30 is met), each way where a clause and a schedule disagree; "
         "the automatic renewal term and any months over 12 (exactly 12 is met; with no automatic renewal the rule does "
         "not apply); the price adjustment cap against 5.0% a year (exactly 5.0% is met; no clause, does not apply); each "
         "clause that names no standard clause, with the system's sentence; whether the company's signatory is the person "
         "who submitted the draft (a control point); and rule_measures in the order of the table with a standing in the "
         "words of the marks (present, missing, within, met, deviation, does not apply, nothing found, control point, "
         "disagree, rules silent). Then proposal_the_rules_give. " + LIMIT_SENTENCE + " A contract not held answers 404 "
         "with the id written out; a contract that is not a draft answers 409 (\"CTR-8601 is active, not a draft. A clause "
         "check runs on a draft contract.\"). It changes no clause, signs nothing and writes to no supplier.")
    def get_clause_check(contract_id: str = ctr_p):
        ctr = draft_of(contract_id)
        r = clause_check(d(), ctr)
        v = vendor_of(d(), ctr["vendor_id"]) or {}
        sig = (ctr.get("signature_block") or {}).get("company_signatory_id")
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        lib = d().get("pc_standard_clauses", {})
        return {**received_only(ctr, CHECK_DRAFTS),
                "supplier": {k: v.get(k) for k in ("id", "name", "supplies", "country")},
                "submitted_by_name": named(d(), ctr.get("submitted_by")), "company_signatory_name": named(d(), sig),
                "category_manager_name": named(d(), ctr.get("category_manager_id")),
                "entity_names": [ENTITY_NAMES.get(e, e) for e in ctr.get("entities", [])],
                "clauses": r["clauses"],
                "standard_clauses": [lib[s] for s in sorted(lib, key=lambda s: int(s.split("-")[1]))],
                "added_by_the_company": {
                    "submitted_written_out": long_time(ctr["submitted_at"]),
                    "required_for_the_kind": r["required"], "present": r["present"], "missing": r["missing"],
                    "liability": r["liability"], "payment": r["payment"], "renewal": r["renewal"],
                    "clauses_outside_the_library": r["outside_the_library"],
                    "rule_measures": r["rows"], "standings_sentence": standings_sentence(r["rows"]),
                    "rules_silent_sentence": " ".join(silent) if silent else "The clause rules cover every clause.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only and judges no person. It changes no clause, signs nothing "
                            "and writes to no supplier. The procurement lead decides a deviation."}}

    @reg(app, "get", "/clause-checks/{contract_id}/reviews", "list_clause_checks",
         "List the clause checks saved on a draft contract",
         "Read every clause check saved on one draft contract, oldest first, each with its version number, who wrote it "
         "and when, its rows, its proposal and its summary. A saved check changes nothing. With none saved the list is "
         "empty and a sentence says so. A contract not held answers 404.")
    def list_clause_checks(contract_id: str = ctr_p):
        ctr = contract_of(contract_id)
        return drafts_listing(ctr.get("check_drafts", []), ctr["id"], "clause check")

    @reg(app, "post", "/clause-checks/{contract_id}/reviews", "save_clause_check",
         "Save a clause check for the procurement lead (draft)",
         "Save the clause check of one draft contract: the rows in the order of the table (the required clauses present, "
         "each missing clause, the liability cap, the payment terms, the renewal, the price adjustment, the clauses "
         "outside the library, the signatory), each with what the draft shows, the rule and a mark (present, missing, "
         "within, met, deviation, does not apply, nothing found, control point, disagree, rules silent), then the proposal "
         "(for the procurement lead, the clauses follow the library; back to the category manager, required clauses "
         "missing; for the procurement lead, deviations to decide; a control point first; the records disagree; the rules "
         "do not cover it) and an optional summary. This is a draft, kept on the contract with who wrote it, a time and a "
         "version number, earlier versions kept. It changes no clause, signs nothing and changes no state. Refused with "
         "422, and nothing saved, when a mark or the proposal is not one of the words above, no row is sent, or a "
         "text a row needs is blank; 404 for a "
         "contract not held; 409 for a contract that is not a draft.")
    def save_clause_check(body: ClauseCheck, contract_id: str = ctr_p):
        ctr = draft_of(contract_id)
        ver = st.add_draft(ctr, "check_drafts", {"contract_id": ctr["id"], "rows": [x.model_dump() for x in body.rows],
                                                 "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "contract_id": ctr["id"], "draft": ver,
                "message": f"Clause check version {ver['version']} is saved on {ctr['id']}. No clause was changed and "
                           "nothing was signed."}
