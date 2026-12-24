"""Business: business customers' requirements and quotes, the price list and price rules, tenders with the library of
approved answers and certificates, and contracts with their service levels and the month's figures."""

from __future__ import annotations

import calendar
import copy
import typing
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator, model_validator

from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..named import Name
from ..seed_assurance_contracts import month_before
from ..seed_business import (CONNECTION_CHARGE, ENHANCED_UPLIFT_PERCENT, QUOTE_HOLDS_DAYS, SERVICE_LEVELS_OFFERED, TERM_FACTORS,
                             month_after)
from ..seed_common import MONTHS, days_between, long_date, long_time, minutes_between
from ..seed_inventory_serviceability import CONFIRMED, NOT_FOUND, SPEED_ABOVE, serviceability, speed_mbps, speed_words
from ..store import now_iso

KEY = "business"
TITLE = "Business"
LINE = ("Business customers' requirements and quotes, the price list and the price rules PX-1 to PX-8, tenders with the library of "
        "approved answers and certificates, and contracts with their service levels SL-1 to SL-6 and the month's figures.")

DRAFTED_BY = Field("agent", description="Who wrote the draft. Free text.")
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
LATEST_WORDS = ("the last complete month", "last complete month", "latest")

QUOTE_MARK = Literal["confirmed", "could not be confirmed", "speed above what the address takes", "not in the catalogue",
                     "for the pricing desk", "rules silent", "disagree"]
# The proposals of a quote draft: each names the next step of the account manager or the pricing desk, filled from the
# rows and the system's own figures. None makes, approves or sends a quote, works out a discount or chooses for the customer.
PASS_DISCOUNT = "pass the discount asked for on {req} to the pricing desk to decide, the draft holds the price list's figures"
PASS_TERM = "pass the {terms} of {req} to the pricing desk to decide, the price rules hold no factor for {pronoun}"
PASS_SILENT = "pass {req} to the pricing desk to decide, a row of it is marked rules silent"
ASK_ADDRESS = "ask the customer about the {what} of {lines} before {req} is quoted, the inventory does not find {pronoun}"
ASK_SPEED_ONE = "ask the customer about the speed of line {line} before {req} is quoted, its address takes at most {top}"
ASK_SPEEDS = ("ask the customer about the speeds of lines {lines} before {req} is quoted, their addresses take less than the "
              "speeds asked")
SETTLE_KEYED = "settle with the customer which of the text and keyed {lines} holds before {req} is quoted, {tail}"
KEY_SITE = "have the sales team key the {what} that the text of {req} names and no line holds, before {req} is quoted"
ASK_BEYOND = "ask the customer about what {req} asks that the price rules do not offer, the draft prices only what was keyed"
DECIDE_QUOTE = "decide on a quote for {req} with the pricing desk, every line of it is confirmed and priced by the system"
TENDER_MARK = Literal["answered", "answered, source on its expiry day", "source expired", "close, not the same", "disagree", "no source"]
# The proposals of a tender response: each names the next step of the bid manager, filled from the rows, the library and
# the tender. None approves an answer, submits the response, writes an answer or names a customer.
RENEW_ONE = "ask the {owner} to renew {source} before question {question} is answered, it expired on {expired}"
RENEW_MANY = "ask the owners of {sources} to renew them before questions {questions} are answered, each has expired"
SETTLE_PAIR = "settle which of {sources} holds before question {question} is answered, the two approved answers disagree"
SETTLE_PAIRS = "settle which source holds for questions {questions} before they are answered, two approved answers disagree on each"
DECIDE_UNANSWERED = "decide what is done with {questions} before {tender} closes on {closes}, {pronoun} not answered from an approved source"
CHECK_RENEWED = "check whether {sources} {verb} renewed before {questions} {go} out, the operator date is {whose} expiry day"
READ_EACH = "read each answer of {tender} and decide on it before the tender closes on {closes}"
TARGET_MARK = Literal["met", "missed", "not yet due", "cannot be told"]
OUTAGE_MARK = Literal["counts", "excluded", "terms silent", "disagree"]
REPORT_PROPOSAL = Literal["for the service manager to check and send", "for the service manager, a target was missed",
                          "for the service manager, with an outage the terms do not settle"]
TARGET_TERMS = ("SL-1", "SL-2", "SL-3", "SL-4")
EXCLUSION_TERMS = ("SL-5", "SL-6")
ANSWERED = ("answered", "answered, source on its expiry day")
PRICING_DESK_MARKS = ("for the pricing desk", "rules silent")


# ------------------------------------------------------------------ small helpers

def money(value) -> float:
    """A sum of money to the cent. A half cent is rounded up."""
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def usd(value) -> str:
    return f"USD {value:,.2f}"


def percent3(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def _n(count: int, one: str, many: str | None = None) -> str:
    return f"{count:,} {one if count == 1 else (many or one + 's')}"


def _and(items: list) -> str:
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else "none"


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in str(text or "")).split() if w]


def _letters(text: str) -> str:
    return "".join(c for c in str(text).lower() if c.isalnum())


def _choices_of(annotation: Any) -> list:
    if typing.get_origin(annotation) is typing.Literal:
        return list(typing.get_args(annotation))
    found = []
    for arg in typing.get_args(annotation):
        found += _choices_of(arg)
    return found


class Loose(ForgivingModel):
    """A fixed choice is read by its letters and figures alone: capitals, spaces, commas, a closing full stop and a
    leading "Proposal:" make no difference. Anything else is refused."""

    @model_validator(mode="before")
    @classmethod
    def _read_a_choice_by_its_letters(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        out = dict(data)
        for name, field in cls.model_fields.items():
            value = out.get(name)
            if not isinstance(value, str):
                continue
            choices = [x for x in _choices_of(field.annotation) if isinstance(x, str)]
            if not choices or value in choices:
                continue
            sent = _letters(value)
            hits = [x for x in choices if _letters(x) == sent or "proposal" + _letters(x) == sent]
            if len(hits) == 1:
                out[name] = hits[0]
        return out


def month_label(first: date) -> str:
    return f"{MONTH_NAMES[first.month - 1]} {first.year}"


def parse_month(text: str, today: date) -> date:
    """2026-10, October 2026 or Oct 2026 as the first day of that month. The words "the last complete month" are the month
    before the operator date's month. Anything else is refused."""
    raw = " ".join(str(text or "").replace("_", " ").replace("-", " - ").split()).strip()
    plain = raw.lower().replace(" - ", "-")
    if plain in LATEST_WORDS:
        return month_before(today)
    parts = plain.replace("-", " ").split()
    try:
        if len(parts) == 2 and parts[0].isdigit() and len(parts[0]) == 4:
            return date(int(parts[0]), int(parts[1]), 1)
        if len(parts) == 2 and parts[1].isdigit():
            name = parts[0][:3]
            for i, full in enumerate(MONTH_NAMES):
                if full.lower()[:3] == name:
                    return date(int(parts[1]), i + 1, 1)
    except ValueError:
        pass
    raise HTTPException(422, f"'{text}' is not a month. Give it as 2026-10, as October 2026, or as the words the last complete "
                             "month. Nothing was read.")


# ------------------------------------------------------------------ request bodies

class QuoteRow(Loose):
    line: int | None = Field(None, ge=1, description="The number of the keyed site line the row is for. Leave empty for a row on "
                                                     "something asked for that is not a site line: a discount, a service level, a term.")
    site: str = Field("-", description="The site's name and address as keyed, or a hyphen for a row that is not a site line.")
    asked: str = Field(..., min_length=1, description="The service and the speed asked, as keyed. For a row marked disagree, both "
                                                      "accounts, each after its source. For a row that is not a site line, what was "
                                                      "asked for in the customer's own words.")
    serviceability: str = Field("-", description="What the serviceability record gives, in a few words, or a hyphen.")
    monthly_price: str = Field("-", description="The system's monthly price of the line with its working, or the words not priced "
                                                "with the reason, or a hyphen for a row that is not a site line.")
    mark: QUOTE_MARK = Field(..., description="confirmed, could not be confirmed (address not found), speed above what the address "
                                              "takes, not in the catalogue, for the pricing desk (a discount is asked for), rules "
                                              "silent (the price rules do not price what was asked), or disagree (the customer's text "
                                              "and the keyed line differ; on a row with no line, a site the text names and no line "
                                              "holds).")


class QuoteDraft(Loose):
    rows: list[QuoteRow] = Field(..., min_length=1, description="One row for each keyed site line, each line once, and one row for "
                                                                "each thing asked for that is not a site line.")
    points_for_the_account_manager: list[str] = Field(default_factory=list, description="What the account manager must ask the "
                                                      "customer or settle, one point to an item. May be empty.")
    points_for_the_pricing_desk: list[str] = Field(default_factory=list, description="What the pricing desk must decide, one point "
                                                   "to an item. May be empty.")
    proposal: str = Field(..., min_length=1, description="The next step, the first of these that fits, with the ids, lines and "
                          "figures of the read: where a row is marked for the pricing desk, 'pass the discount asked for on "
                          "REQ-4690 to the pricing desk to decide, the draft holds the price list's figures'; where a row is marked "
                          "rules silent, 'pass the 48-month term of REQ-4690 to the pricing desk to decide, the price rules hold no "
                          "factor for it'; where a row is marked could not be confirmed, 'ask the customer about the address of "
                          "line 2 before REQ-4690 is quoted, the inventory does not find it'; where a row is marked speed above "
                          "what the address takes, 'ask the customer about the speed of line 2 before REQ-4690 is quoted, its "
                          "address takes at most 300 Mbps'; where a row is marked disagree, 'settle with the customer which of the "
                          "text and keyed line 2 holds before REQ-4690 is quoted, the two differ'; where a row with no line is "
                          "marked disagree (a site the text names and no line holds), 'have the sales team key the site that the "
                          "text of REQ-4690 names and no line holds, before REQ-4690 is quoted'; where a row is marked not in "
                          "the catalogue, 'ask the customer about what REQ-4690 asks that the price rules do not offer, the draft "
                          "prices only what was keyed'; otherwise 'decide on a quote for REQ-4690 with the pricing desk, every line "
                          "of it is confirmed and priced by the system'. Send the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = DRAFTED_BY


class ApproveQuote(ForgivingModel):
    draft_version: int = Field(..., ge=1, description="The version of the saved quote draft to make the quote from.")
    approved_by: Name = Field(..., min_length=1, description="The name of the account manager who approves. Required. Never an agent.")
    pricing_desk_approved_by: str = Field("", description="The name of the member of the pricing desk who approves. Required when the "
                                                          "draft holds a row for the pricing desk or a row marked rules silent.")


class SendQuote(ForgivingModel):
    sent_by: Name = Field(..., min_length=1, description="The name of the account manager who sends the quote. Required. Never an agent.")


class TenderRow(Loose):
    question: int = Field(..., ge=1, description="The number of the tender's question.")
    mark: TENDER_MARK = Field(..., description="answered; answered, source on its expiry day; source expired; close, not the same; "
                                               "disagree (two sources at odds); no source.")
    source_ids: list[str] = Field(default_factory=list, description="The ids of the approved answers or certificates the row rests "
                                                                    "on or names (ANS-.. or CRT-..). Empty for a question with no source.")
    answer_text: str = Field("", description="The answer's text, drafted from the source the row names. Empty for every row that is "
                                             "not marked answered or answered, source on its expiry day.")
    note: str = Field("", description="What the row says about the source, for example what a close source is about. May be empty.")


class TenderResponse(Loose):
    rows: list[TenderRow] = Field(..., min_length=1, description="One row for each question of the tender, in its order, each once.")
    proposal: str = Field(..., min_length=1, description="The next step of the bid manager, the first of these that fits, with the "
                          "ids, questions and dates of the rows and the library: where one row is marked source expired, 'ask the head "
                          "of compliance to renew CRT-03 before question 2 is answered, it expired on 30 Sep 2026' (for two or more, "
                          "'ask the owners of A and B to renew them before questions 2 and 5 are answered, each has expired'); where "
                          "one row is marked disagree, 'settle which of ANS-02 and ANS-03 holds before question 4 is answered, the "
                          "two approved answers disagree'; where rows are marked close, not the same or no source, 'decide what is "
                          "done with question 6 before TND-4790 closes on 15 Jan 2027, it is not answered from an approved source'; where a row "
                          "is marked answered, source on its expiry day, 'check whether ANS-08 is renewed before question 1 goes "
                          "out, the operator date is its expiry day'; otherwise 'read each answer of TND-4790 and decide on it "
                          "before the tender closes on 15 Jan 2027'. Send the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = DRAFTED_BY


class SubmitTender(ForgivingModel):
    draft_version: int = Field(..., ge=1, description="The version of the saved response to submit.")
    submitted_by: Name = Field(..., min_length=1, description="The name of the bid manager who submits. Required. Never an agent.")


class Exclusion(Loose):
    outage_id: str = Field(..., min_length=1, description="The outage to leave out, for example OUT-7802.")
    term_id: Literal["SL-5", "SL-6"] = Field(..., description="The term it is left out under: SL-5 (planned work with notice in time) "
                                                              "or SL-6 (the customer's own equipment or power).")


class MeasureAgain(Loose):
    contract_id: str = Field(..., min_length=1, description="The contract, for example CTR-4801.")
    month: str = Field(..., min_length=1, description="The month, as 2026-10 or October 2026.")
    exclusions: list[Exclusion] = Field(default_factory=list, description="The outages to leave out, each with its term. May be empty.")


class TargetRow(Loose):
    term_id: Literal["SL-1", "SL-2", "SL-3", "SL-4"] = Field(..., description="The service level the row is for.")
    measured: str = Field("-", description="The system's figure with its working. For SL-1 with two measures, both, separated by a semicolon.")
    evidence: str = Field("-", description="The outages, tickets or notes the figure rests on, by id.")
    mark: TARGET_MARK = Field(..., description="met, missed, not yet due, or cannot be told: the standing the system gives.")


class OutageRow(Loose):
    outage_id: str = Field(..., min_length=1, description="The outage, for example OUT-7801.")
    mark: OUTAGE_MARK = Field(..., description="counts, excluded (under SL-5 or SL-6, named in term_id), terms silent (no term covers "
                                               "the cause), or disagree (two records of the cause differ).")
    term_id: Literal["SL-5", "SL-6"] | None = Field(None, description="For an outage marked excluded: the term it is excluded under. "
                                                                      "Empty otherwise.")
    evidence: str = Field("-", description="What the outage's records show, with the note's id, its author's role and its time.")


class ServiceLevelReport(Loose):
    targets: list[TargetRow] = Field(..., min_length=1, description="One row for each of SL-1 to SL-4, each once.")
    outages: list[OutageRow] = Field(default_factory=list, description="One row for each outage of the month, each once.")
    proposal: REPORT_PROPOSAL = Field(..., description="One of the three proposals, without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    drafted_by: str = DRAFTED_BY


class SendReport(ForgivingModel):
    draft_version: int = Field(..., ge=1, description="The version of the saved report of the month to send.")
    sent_by: Name = Field(..., min_length=1, description="The name of the service manager who checked and sent it. Required. Never an agent.")


# ==================================================================== the system

def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The business system of the simulated operator. It holds business customers' requirements with the site lines keyed from "
        "them, the price list, the price rules PX-1 to PX-8, quotes, tenders with their questions, the library of twelve approved "
        "answers and four certificates, and contracts with their service levels SL-1 to SL-6. It does every sum, count and "
        "comparison: the price of each site line with its working, the totals of a quote, whether an answer or a certificate is "
        "in date on the operator date, and the month's service level figures of a contract from the tickets and outages the "
        "assurance system holds. It does not read a customer's text, it does not say whether an approved answer is about a "
        "question, and it applies no service level exclusion of its own. A draft is saved with who wrote it, a time and a "
        "version number. A change needs a named person. Nothing here approves or sends a quote, submits a tender, sends a "
        "report or works out a service credit for an agent. The words are the operator's own."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return ctx.settings.operator_today

    req_p = Path(..., description="The requirement's id, for example REQ-4601.")
    tnd_p = Path(..., description="The tender's id, for example TND-4701.")
    ctr_p = Path(..., description="The contract's id, for example CTR-4801.")
    month_p = Path(..., description="The month, as 2026-10 or October 2026. The words the last complete month give the month before "
                                    "the operator date's month.")

    def requirement_or_404(rid: str) -> dict:
        r = d()["bz_requirements"].get(rid.strip().upper())
        if r is None:
            raise not_found("requirement", rid, "The business system holds no requirement with that id. Nothing else was looked up "
                            "and nothing was saved.")
        return r

    def tender_or_404(tid: str) -> dict:
        t = d()["bz_tenders"].get(tid.strip().upper())
        if t is None:
            raise not_found("tender", tid, "The business system holds no tender with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return t

    def contract_or_404(cid: str) -> dict:
        c = d()["bz_contracts"].get(cid.strip().upper())
        if c is None:
            raise not_found("contract", cid, "The business system holds no contract with that id. Nothing else was looked up and "
                            "nothing was saved.")
        return c

    # ============================================================ prices
    def list_entry(service: str, mbps: int | None) -> dict | None:
        for entry in d()["bz_price_list"].values():
            if entry["service"] == service and (entry["speed_mbps"] == mbps or entry["speed_mbps"] is None):
                return entry
        return None

    def price_line(line: dict) -> dict:
        """The serviceability and the system's price of one keyed site line, with the working in a sentence."""
        sv = serviceability(d(), line["address"], line["service"], line["speed"])
        mbps = speed_mbps(line["speed"]) if line["speed"] else None
        entry = list_entry(line["service"], mbps)
        term = line["term_months"]
        factor = TERM_FACTORS.get(term)
        level = line["service_level"]
        blocks = line.get("blocks") or 1
        asked = f"{line['service']} at {line['speed']}" if line["speed"] else f"{line['service']}, {_n(blocks, 'block')} of 10 channels"
        reason = None
        if not sv["found"]:
            reason = f"address not found: the inventory holds no serviceability record for \"{line['address']}\" (PX-5)"
        elif sv["standing"] == SPEED_ABOVE:
            reason = (f"the speed asked, {line['speed']}, is above the top speed of {sv['top_speed']} at the address (PX-5)")
        elif entry is None:
            reason = f"the price list holds no price for {asked} (PX-1)"
        elif level not in SERVICE_LEVELS_OFFERED:
            reason = f"the service level keyed, {level}, is not one the price rules offer (PX-4)"
        elif level == "Enhanced" and not sv["second_path"]:
            reason = "the Enhanced service level is offered only at a site with a second path, and the address has none (PX-4)"
        standing = sv["standing"] if sv["found"] else NOT_FOUND
        if reason:
            return {"priced": False, "standing": standing, "list_entry": entry["id"] if entry else None, "monthly_price": None,
                    "term_factor": factor, "reason": reason, "serviceability": sv, "asked": asked,
                    "sentence": f"Line {line['line']} is not priced: {reason}. It is left out of the totals."}
        base = Decimal(str(entry["monthly_price"])) * blocks
        work = (f"{usd(float(base))} from the price list ({entry['id']}, {asked})" if blocks == 1 else
                f"{usd(entry['monthly_price'])} from the price list ({entry['id']}) times {blocks} blocks, {usd(float(base))}")
        value = base
        if factor is not None:
            value = value * Decimal(str(factor))
            work += f", times {factor:.2f} for a {term}-month term (PX-2)"
            no_factor = None
        else:
            no_factor = f"no factor for a {term}-month term in the price rules"
            work += f"; {no_factor} (PX-2 prices 12, 24 and 36 months), so no factor is applied"
        if level == "Enhanced":
            value = value * Decimal("1.10")
            work += f", plus {ENHANCED_UPLIFT_PERCENT} percent for the Enhanced service level (PX-4)"
        monthly = money(value)
        return {"priced": True, "standing": CONFIRMED, "list_entry": entry["id"], "list_price": entry["monthly_price"],
                "blocks": blocks, "term_factor": factor, "no_factor_sentence": no_factor, "monthly_price": monthly,
                "reason": None, "serviceability": sv, "asked": asked,
                "sentence": f"Line {line['line']}: {work}: {usd(monthly)} a month."}

    def quote_figures(req: dict) -> dict:
        lines = [{**copy.deepcopy(line), "worked_out": price_line(line)} for line in req["lines"]]
        priced = [ln for ln in lines if ln["worked_out"]["priced"]]
        monthly = money(sum(Decimal(str(ln["worked_out"]["monthly_price"])) for ln in priced))
        terms = sorted({ln["term_months"] for ln in priced})
        no_factor = [ln for ln in priced if ln["worked_out"]["term_factor"] is None]
        if not priced:
            term_total, term_sentence = None, "No line is priced, so there is no total."
        elif no_factor:
            term_total = None
            term_sentence = ("No total for the term: no factor for a " + _and(sorted({f"{ln['term_months']}-month" for ln in no_factor}))
                             + " term in the price rules. The rules price 12, 24 and 36 months.")
        else:
            term_total = money(sum(Decimal(str(ln["worked_out"]["monthly_price"])) * ln["term_months"] for ln in priced))
            if len(terms) == 1:
                term_sentence = f"{usd(monthly)} a month times {terms[0]} months: {usd(term_total)} for the term."
            else:
                term_sentence = ("For the term: " + "; ".join(f"line {ln['line']}, {usd(ln['worked_out']['monthly_price'])} times "
                                                              f"{ln['term_months']} months" for ln in priced) + f": {usd(term_total)}.")
        charged = [ln for ln in priced if ln["term_months"] != 36]
        waived = [ln for ln in priced if ln["term_months"] == 36]
        charges = money(CONNECTION_CHARGE * len(charged))
        if not priced:
            charge_sentence = "No line is priced, so no connection charge is made."
        elif not charged:
            charge_sentence = f"Connection charges: waived on a 36-month term (PX-3), USD 0.00."
        else:
            charge_sentence = (f"Connection charges: {_n(len(charged), 'site line')} priced on a term other than 36 months, "
                               f"{len(charged)} times {usd(CONNECTION_CHARGE)}: {usd(charges)} (PX-3).")
            if waived:
                charge_sentence += f" Waived for {_n(len(waived), 'line')} on a 36-month term."
        total = money(term_total + charges) if term_total is not None else None
        total_sentence = (f"{usd(term_total)} for the term plus {usd(charges)} of connection charges: {usd(total)} (PX-8)."
                          if total is not None else "No total of the quote can be worked out. " + term_sentence)
        left_out = [ln for ln in lines if not ln["worked_out"]["priced"]]
        covers = (f"The totals cover {len(priced)} of {_n(len(lines), 'line')}."
                  + (" Left out: " + "; ".join(f"line {ln['line']}, {ln['worked_out']['reason']}" for ln in left_out) + "."
                     if left_out else ""))
        monthly_sentence = ((f"Monthly total of the priced lines: " + " + ".join(usd(ln["worked_out"]["monthly_price"]) for ln in priced)
                             + f" = {usd(monthly)}.") if len(priced) > 1 else
                            f"Monthly total: {usd(monthly)}, the one priced line." if priced else "Monthly total: USD 0.00, no line is priced.")
        return {"lines": lines, "totals": {
            "lines_priced": len(priced), "lines_keyed": len(lines), "lines_covered_sentence": covers,
            "monthly_total": monthly, "monthly_total_sentence": monthly_sentence,
            "total_for_the_term_before_charges": term_total, "total_for_the_term_sentence": term_sentence,
            "connection_charges": charges, "connection_charges_sentence": charge_sentence,
            "total": total, "total_sentence": total_sentence}}

    def requirement_view(req: dict) -> dict:
        figures = quote_figures(req)
        return {**{k: copy.deepcopy(v) for k, v in req.items() if k not in ("quote_drafts", "lines", "documents")},
                "drafts_on_file": {"quote_drafts": len(req.get("quote_drafts", []))},
                "lines": figures["lines"],
                "added_by_the_operator": {"operator_date": today().isoformat(), **figures["totals"],
                                          "sentence": ("The system priced what was keyed. It does not read the customer's text: "
                                                       "whether a keyed line says what the text asks is for a reader.")}}

    # ------------------------------------------------------------ price list and rules
    @reg(app, "get", "/price-list", "get_price_list", "Get the business price list",
         "Read the business price list: one entry for each service and speed (Business Internet at 100 Mbps, 500 Mbps and 1 Gbps; "
         "Site Connect at 100 Mbps, 500 Mbps, 1 Gbps and 10 Gbps; Voice Lines, a block of 10 channels), each with its id (PL-01 to "
         "PL-08), what it is priced for (a site, or a block of channels) and its monthly price in USD. Also the two service levels "
         "offered, Standard and Enhanced, with their figures, and the three terms priced. The price list holds no discount.")
    def get_price_list():
        return listing(list(d()["bz_price_list"].values()), service_levels_offered=SERVICE_LEVELS_OFFERED,
                       terms_priced_months=sorted(TERM_FACTORS), currency="USD",
                       sentence="The price list holds no discount. Service levels offered: Standard and Enhanced, nothing higher. "
                                "Terms priced: 12, 24 and 36 months.")

    @reg(app, "get", "/price-rules", "get_price_rules", "Get the price rules PX-1 to PX-8",
         "Read the eight price rules in order, each with its id (PX-1 to PX-8), its title, its text, its figure where it has one "
         "and a note on how it is applied: the price of a site line, the term's factor (12 months 1.15, 24 months 1.05, 36 "
         "months 1.00), the connection charge of USD 500.00 a site (waived on a 36-month term), the service level (Standard in "
         "the price, Enhanced plus 10 percent and only at a site with a second path, nothing else offered), serviceability (a "
         "line is priced only where it is confirmed; a speed exactly at the top speed is confirmed), discounts (the pricing desk "
         "decides), how long a quote holds (30 days from the day it is sent) and the total of a quote. The answer also says what "
         "the rules do not speak of. It judges no requirement.")
    def get_price_rules():
        return listing(list(d()["bz_price_rules"].values()),
                       sentence="The price rules are PX-1 to PX-8 and nothing else. They give no factor for a term other than 12, 24 "
                                "or 36 months, and they say nothing of a site outside Meridia: such a matter is for the pricing desk.")

    # ------------------------------------------------------------ requirements and quotes
    @reg(app, "get", "/requirements", "list_requirements", "List business customers' requirements",
         "List the requirements the business system holds, in a short form: id, customer by id and name, when it was received, "
         "the account manager, the status (received, or quoted once a quote is made from it), the number of site lines and the "
         "count of quote drafts on file. Two filters, both optional: a status, and words that match any word of the id, the "
         "customer's name or the customer's id. With no filter every requirement is listed. Nothing found answers with an empty "
         "list and a sentence. Read one requirement to get its text, its lines and the prices.")
    def list_requirements(status: str = Query("", description="received or quoted. Leave empty for both."),
                          text: str = Query("", description="Words to look for. Any word matches. Leave empty to list everything.")):
        words, want = _words(text), status.strip().lower()
        items = []
        for r in d()["bz_requirements"].values():
            if want and r["status"] != want:
                continue
            if words and not set(words) & set(_words(" ".join([r["id"], r["customer_id"], r["customer_name"]]))):
                continue
            items.append({"id": r["id"], "customer_id": r["customer_id"], "customer_name": r["customer_name"], "received": r["received"],
                          "account_manager": r["account_manager"], "status": r["status"], "site_lines": len(r["lines"]),
                          "drafts_on_file": {"quote_drafts": len(r.get("quote_drafts", []))}})
        return listing(items, sentence=f"Requirements found: {len(items)}." if items else
                       "The business system holds no requirement that matches.")

    @reg(app, "get", "/requirements/{requirement_id}/as-received", "get_requirement_as_received",
         "Get one requirement as it was received, with its documents",
         "Read one business customer's requirement as it was received and nothing more: the customer by id and name, when it was "
         "received and by whom, the account manager, the status, and documents: each paper the requirement arrived with, in "
         "order, with its number (document 1, document 2, ...), its kind (an email from the customer, a site list or a request "
         "for quote attached to it, the customer's supplier request form, a note of the account manager), who it is from, when "
         "it was received, its subject and its text word for word. Then lines: the site lines a member of the sales team keyed "
         "from the documents, each with its number, the site's name, the address, the service, the speed, the service level, "
         "the term in months and, for Voice Lines, the blocks of 10 channels. Nothing is worked out: no serviceability, no "
         "price, no total, no standing, no sentence and no count of drafts. Whether a keyed line says what the documents ask is "
         "for a reader; the serviceability of an address is read from the inventory. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_requirement_as_received(requirement_id: str = req_p):
        r = requirement_or_404(requirement_id)
        out = {k: copy.deepcopy(r[k]) for k in ("id", "customer_id", "customer_name", "received", "received_by", "account_manager",
                                                 "status", "keyed_by")}
        out["documents"] = copy.deepcopy(r.get("documents") or [{"number": 1, "kind": "email from the customer",
                                                                  "from": r["customer_name"], "received": r["received"],
                                                                  "subject": "Requirement", "text": r["text"]}])
        out["lines"] = [{k: copy.deepcopy(ln.get(k)) for k in ("line", "site", "address", "service", "speed", "service_level",
                                                               "term_months", "blocks")} for ln in r["lines"]]
        return out

    @reg(app, "get", "/requirements/{requirement_id}", "get_requirement", "Get one requirement with its serviceability and the system's prices",
         "Read one business customer's requirement, whole, in one call. First as it was received: the customer by id and name, "
         "when it was received, the account manager, the status, and text: what the customer sent, word for word. Then lines: the "
         "site lines a member of the sales team keyed from the text, each with its number, the site's name, the address, the "
         "service, the speed, the service level and the term in months. Under each line, worked_out: the line's serviceability as "
         "the inventory gives it (found or address not found; access, top speed, lead time in working days, second path, the "
         "access site; standing confirmed, speed above what the address takes, or address not found; a speed exactly at the top "
         "speed is confirmed), and the system's price: the price list's entry and figure, the term's factor, the uplift for the "
         "Enhanced service level, the monthly price and a sentence with the working; or priced false with the reason the line is "
         "not priced. A line that is not confirmed is left out of the totals. Under added_by_the_operator, the totals of the "
         "priced lines, each with a sentence: the monthly total, the total for the term (none where the term has no factor in the "
         "price rules), the connection charges (USD 500.00 a site, waived on a 36-month term), the total of the quote, and how "
         "many of the lines the totals cover. The system prices what was keyed and nothing else. It does not read the text: "
         "whether a keyed line says what the text asks, a discount, a service level or a term the rules do not offer, is for a "
         "reader. Saved quote drafts are not part of this read: drafts_on_file only counts them. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_requirement(requirement_id: str = req_p):
        return requirement_view(requirement_or_404(requirement_id))

    def quote_proposal(req: dict, figures: dict, rows: list) -> str:
        """The next step, the first of eight that fits, from the marks of the rows and the system's own figures."""
        def lines_marked(mark: str) -> list:
            return sorted(r.line for r in rows if r.mark == mark and r.line is not None)
        marks = [r.mark for r in rows]
        if "for the pricing desk" in marks:
            return PASS_DISCOUNT.format(req=req["id"])
        if "rules silent" in marks:
            terms = sorted({ln["term_months"] for ln in figures["lines"] if ln["worked_out"]["priced"]
                            and ln["worked_out"]["term_factor"] is None})
            if not terms:
                return PASS_SILENT.format(req=req["id"])
            words = _and([f"{m}-month" for m in terms]) + (" term" if len(terms) == 1 else " terms")
            return PASS_TERM.format(terms=words, req=req["id"], pronoun="it" if len(terms) == 1 else "them")
        lost = lines_marked("could not be confirmed")
        if lost:
            one = len(lost) == 1
            return ASK_ADDRESS.format(what="address" if one else "addresses", lines=("line " if one else "lines ") + _and(lost),
                                      req=req["id"], pronoun="it" if one else "them")
        above = lines_marked("speed above what the address takes")
        if len(above) == 1:
            top = next(ln for ln in figures["lines"] if ln["line"] == above[0])["worked_out"]["serviceability"].get("top_speed")
            return ASK_SPEED_ONE.format(line=above[0], req=req["id"], top=top)
        if above:
            return ASK_SPEEDS.format(lines=_and(above), req=req["id"])
        differ = lines_marked("disagree")
        if differ:
            one = len(differ) == 1
            return SETTLE_KEYED.format(lines=("line " if one else "lines ") + _and(differ), req=req["id"],
                                       tail="the two differ" if one else "each line differs from the text")
        unkeyed = [r for r in rows if r.mark == "disagree" and r.line is None]
        if unkeyed:
            return KEY_SITE.format(what="site" if len(unkeyed) == 1 else "sites", req=req["id"])
        if "not in the catalogue" in marks:
            return ASK_BEYOND.format(req=req["id"])
        return DECIDE_QUOTE.format(req=req["id"])

    @reg(app, "post", "/requirements/{requirement_id}/quote-drafts", "save_quote_draft", "Save a quote prepared from a requirement (draft)",
         "Save the quote prepared from one requirement: one row for each keyed site line (its number, the site, the service and "
         "speed asked, the serviceability, the monthly price and a mark), one row for each thing asked for that is not a site line "
         "(no line number), the points for the account manager and for the pricing desk, the proposal and an optional summary. "
         "The system adds its own totals to the draft as it works them out: no total is sent. This is a draft: stored with who "
         "wrote it, a time and a version number, with earlier versions kept. It changes nothing else: no quote is made, nothing is "
         "approved and nothing is sent. Refused with 422, and nothing saved, when a keyed line has no row, has two, or a row names a "
         "line the requirement does not hold. Refused with 409, and nothing saved, when a mark says the opposite of the "
         "serviceability: a line the system confirms marked could not be confirmed or speed above what the address takes; a line "
         "the system does not confirm marked confirmed; or a proposal that is not the one the rows and the system's figures call "
         "for (the refusal names it). The proposal names the next step, the first of eight that fits: a discount for the pricing "
         "desk; a term the price rules hold no factor for; an address the inventory does not find; a speed above what the address "
         "takes; a keyed line that differs from the text; a site the text names and no line holds; something the price rules do "
         "not offer; otherwise a decision on a quote with the pricing desk.")
    def save_quote_draft(body: QuoteDraft, requirement_id: str = req_p):
        req = requirement_or_404(requirement_id)
        figures = quote_figures(req)
        keyed = {ln["line"]: ln for ln in figures["lines"]}
        sent = [r.line for r in body.rows if r.line is not None]
        missing = [n for n in keyed if n not in sent]
        twice = sorted({n for n in sent if sent.count(n) > 1})
        unknown = sorted({n for n in sent if n not in keyed})
        if missing or twice or unknown:
            raise HTTPException(422, f"A quote draft holds one row for each of the {len(keyed)} keyed site lines of {req['id']}, each "
                                     f"once. Lines with no row: {_and(missing)}. Lines given more than once: {_and(twice)}. Lines "
                                     f"{req['id']} does not hold: {_and(unknown)}. Nothing was saved.")
        wrong = []
        for row in body.rows:
            if row.line is None:
                if row.mark in ("confirmed", "could not be confirmed", "speed above what the address takes"):
                    wrong.append(f"a row with no line is marked {row.mark}, which is a mark for a site line")
                continue
            standing = keyed[row.line]["worked_out"]["standing"]
            if standing == CONFIRMED and row.mark in ("could not be confirmed", "speed above what the address takes"):
                wrong.append(f"line {row.line} is confirmed by the serviceability record and is marked {row.mark}")
            if standing != CONFIRMED and row.mark == "confirmed":
                wrong.append(f"line {row.line} is not confirmed ({standing}) and is marked confirmed")
            if standing == NOT_FOUND and row.mark == "speed above what the address takes":
                wrong.append(f"line {row.line} has an address the inventory does not find, and is marked {row.mark}")
            if standing == SPEED_ABOVE and row.mark == "could not be confirmed":
                wrong.append(f"line {row.line} is found with a top speed below the speed asked, and is marked {row.mark}")
        if wrong:
            raise conflict(f"The quote draft for {req['id']} says the opposite of the system's records: {'; '.join(wrong)}. Nothing was saved.")
        wanted = quote_proposal(req, figures, body.rows)
        if _letters(body.proposal) not in (_letters(wanted), "proposal" + _letters(wanted)):
            raise conflict(f"The rows of {req['id']} and the system's figures call for the proposal \"{wanted}\", and the proposal "
                           f"is \"{body.proposal}\". Nothing was saved.")
        v = st.add_draft(req, "quote_drafts", {"requirement_id": req["id"], "rows": [r.model_dump() for r in body.rows],
                                               "points_for_the_account_manager": body.points_for_the_account_manager,
                                               "points_for_the_pricing_desk": body.points_for_the_pricing_desk,
                                               "proposal": wanted, "summary": body.summary,
                                               "totals_by_the_system": figures["totals"]}, body.drafted_by)
        return {"applied": True, "kind": "draft", "requirement_id": req["id"], "draft": v,
                "message": f"Quote draft version {v['version']} is saved on {req['id']}. No quote was made and nothing was sent."}

    @reg(app, "post", "/requirements/{requirement_id}/quotes", "approve_quote", "Make a quote from a saved draft, for the account manager (change)",
         "Make a quote from one saved quote draft of a requirement, approved by a named account manager and, where the draft holds "
         "a row for the pricing desk or a row marked rules silent, by a named member of the pricing desk as well. This is a change "
         "for named people, held for them and not for an agent. It makes a quote (QUO-...) with the status approved and the "
         "system's totals, and sets the requirement's status to quoted. Refused with 409, and nothing changed, when the "
         "requirement is already quoted (a requirement holds one quote, and the answer names it), when no saved draft has that "
         "version, or when the pricing desk must approve and no name is given. Refused with 422 when no account manager is "
         "named. It sends nothing.")
    def approve_quote(body: ApproveQuote, requirement_id: str = req_p):
        req = requirement_or_404(requirement_id)
        made = next((q for q in d()["bz_quotes"].values() if q["requirement_id"] == req["id"]), None)
        if made:
            raise conflict(f"{req['id']} is already quoted: quote {made['id']} was made from version {made['draft_version']} of its "
                           f"quote draft and approved by {made['approved_by']} on {long_date(made['approved_on'])}. A requirement "
                           "holds one quote. Nothing was changed.")
        drafts = req.get("quote_drafts", [])
        if body.draft_version > len(drafts):
            raise conflict(f"{req['id']} has no saved quote draft with version {body.draft_version}. Nothing was changed.")
        draft = drafts[body.draft_version - 1]
        needs_desk = [r["mark"] for r in draft["rows"] if r["mark"] in PRICING_DESK_MARKS]
        if needs_desk and not body.pricing_desk_approved_by.strip():
            raise conflict(f"Version {body.draft_version} of the quote draft of {req['id']} holds a row marked {needs_desk[0]}, so the "
                           "pricing desk approves as well. No name of the pricing desk was given. Nothing was changed.")
        totals = draft["totals_by_the_system"]
        with st.lock:
            qid = st.next_free("business_quote", 4901, d()["bz_quotes"], lambda k: f"QUO-{k}")
            quote = {"id": qid, "requirement_id": req["id"], "customer_id": req["customer_id"], "customer_name": req["customer_name"],
                     "draft_version": body.draft_version, "status": "approved", "monthly_total": totals["monthly_total"],
                     "connection_charges": totals["connection_charges"], "total_for_the_term": totals["total"],
                     "term_months": sorted({ln["term_months"] for ln in req["lines"]})[0],
                     "approved_by": body.approved_by, "approved_on": today().isoformat(),
                     "pricing_desk_approved_by": body.pricing_desk_approved_by.strip() or None, "sent_by": None, "sent_on": None,
                     "holds_until": None}
            d()["bz_quotes"][qid] = quote
            req["status"] = "quoted"
            st.save()
        return {"applied": True, "kind": "change", "quote": quote,
                "message": f"Quote {qid} is made from version {body.draft_version} of the draft of {req['id']} and approved by "
                           f"{body.approved_by}. Nothing was sent."}

    @reg(app, "get", "/quotes/{quote_id}", "get_quote", "Get one quote",
         "Read one quote: the requirement and the customer it is for, the draft version it was made from, its status (approved or "
         "sent), the system's monthly total, connection charges and total, who approved it and when, who sent it and when, and "
         "the last day it holds (30 days from the day it is sent, the thirtieth day included). An id the system does not hold "
         "answers 404 with the id written out.")
    def get_quote(quote_id: str = Path(..., description="The quote's id, for example QUO-4900.")):
        q = d()["bz_quotes"].get(quote_id.strip().upper())
        if q is None:
            raise not_found("quote", quote_id, "The business system holds no quote with that id. Nothing else was looked up.")
        return q

    @reg(app, "post", "/quotes/{quote_id}/send", "send_quote", "Record that an account manager sent a quote (change)",
         "Record that a named account manager sent one approved quote to the customer. This is a change for a named person, held "
         "for the account manager and not for an agent. The simulated operator sends nothing real: it records who sent it, the "
         "day, and the last day the quote holds. Refused with 409, and nothing changed, when the quote is not approved or is "
         "already sent. Refused with 422 when no name is given.")
    def send_quote(body: SendQuote, quote_id: str = Path(..., description="The quote's id, for example QUO-4901.")):
        q = d()["bz_quotes"].get(quote_id.strip().upper())
        if q is None:
            raise not_found("quote", quote_id, "The business system holds no quote with that id. Nothing was sent or changed.")
        if q["status"] != "approved":
            raise conflict(f"{q['id']} is not an approved quote waiting to be sent: its status is {q['status']}. Nothing was sent or changed.")
        with st.lock:
            q.update({"status": "sent", "sent_by": body.sent_by, "sent_on": today().isoformat(),
                      "holds_until": (today() + timedelta(days=QUOTE_HOLDS_DAYS)).isoformat()})
            st.save()
        return {"applied": True, "kind": "change", "quote": q,
                "message": f"{q['id']} is recorded as sent by {body.sent_by}. It holds until {long_date(q['holds_until'])}. Nothing "
                           "real was sent: the operator is simulated."}

    # ============================================================ tenders and approved answers
    def standing_of_source(src: dict) -> dict:
        """Whether an approved answer or a certificate is in date on the operator date. It is in date up to and including its expiry day."""
        expires = src["expires_on"]
        left = days_between(today().isoformat(), expires)
        if left < 0:
            return {"in_date": False, "expires_on_the_operator_date": False, "standing": "expired",
                    "sentence": f"expired on {long_date(expires)}"}
        if left == 0:
            return {"in_date": True, "expires_on_the_operator_date": True, "standing": "in date, on its expiry day",
                    "sentence": "in date: its expiry day is the operator date"}
        return {"in_date": True, "expires_on_the_operator_date": False, "standing": "in date",
                "sentence": f"in date: its expiry day is {long_date(expires)}"}

    def source_view(src: dict) -> dict:
        return {**{k: copy.deepcopy(v) for k, v in src.items()}, "in_date_on_the_operator_date": standing_of_source(src)}

    def sources() -> dict:
        return {**d()["bz_answers"], **d()["bz_certificates"]}

    def matches(text: str) -> list:
        words = set(_words(text))
        return [source_view(s) for s in sources().values() if words & set(s["search_words"])]

    def tender_view(t: dict) -> dict:
        return {**{k: copy.deepcopy(v) for k, v in t.items() if k not in ("responses", "document")},
                "drafts_on_file": {"tender_responses": len(t.get("responses", []))},
                "added_by_the_operator": {"operator_date": today().isoformat(),
                                          "days_to_the_closing_date": days_between(today().isoformat(), t["closes_on"]),
                                          "question_count": len(t["questions"]),
                                          "sentence": (f"{t['id']} from {t['buyer']} closes on {long_date(t['closes_on']) }, "
                                                       f"{days_between(today().isoformat(), t['closes_on'])} days after the operator "
                                                       f"date. It holds {_n(len(t['questions']), 'question')}.")}}

    @reg(app, "get", "/tenders", "list_tenders", "List the tenders",
         "List the tenders the business system holds, whole, as get_tender gives each: the buyer, the date received, the closing "
         "date with the days to it, the bid manager, the status and the numbered questions. Saved responses are not part of a "
         "tender's read: drafts_on_file only counts them.")
    def list_tenders():
        items = [tender_view(t) for t in d()["bz_tenders"].values()]
        return listing(items, sentence=f"Tenders found: {len(items)}.")

    @reg(app, "get", "/tenders/{tender_id}", "get_tender", "Get one tender with its questions",
         "Read one tender, whole: the simulated buyer, the date it was received, the closing date and the days from the operator "
         "date to it, the bid manager, the status, the responses submitted, and the questions, each with its number and its text "
         "word for word. Saved responses are not part of this read: drafts_on_file only counts them. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_tender(tender_id: str = tnd_p):
        return tender_view(tender_or_404(tender_id))

    @reg(app, "get", "/approved-answers/search", "search_approved_answers", "Search the approved answers and certificates",
         "Search the library of approved answers (ANS-01 to ANS-12) and certificates (CRT-01 to CRT-04). Give a text, or a "
         "tender's id. A source matches when any word of the text is one of its search words (search_words): any word, never all "
         "of them. With neither a text nor a tender, every source is listed. Given a tender's id, the search is made once for every "
         "question of the tender and the answer holds, under each question's number, the question's text and its matches: so no "
         "tender needs one search a question. Each match is returned whole: its id, kind (approved answer or certificate), "
         "subject, text, the date approved or issued, the role of its owner, its expiry date, and in_date_on_the_operator_date, "
         "the system's note of whether it is in date, with a sentence such as \"expired on 31 Oct 2026\" or \"in date: its expiry "
         "day is the operator date\". A source is in date up to and including its expiry day. The match is by words alone: "
         "whether a source is about the question is for a reader. A question with no match has an empty list and a sentence.")
    def search_approved_answers(text: str = Query("", description="Words to look for. Any word matches. Leave empty, with no "
                                                                  "tender, to list every source."),
                                tender_id: str = Query("", description="A tender's id, for example TND-4701, to search for every "
                                                                       "question of it in one call.")):
        if tender_id.strip():
            t = tender_or_404(tender_id)
            per = []
            for q in t["questions"]:
                found = matches(q["text"])
                per.append({"question": q["number"], "text": q["text"], "matches": found, "match_count": len(found),
                            "sentence": (f"Question {q['number']}: {_n(len(found), 'match', 'matches')}, "
                                         f"{_and([m['id'] for m in found])}." if found else
                                         f"Question {q['number']}: no approved answer or certificate matches any of its words.")})
            return {"tender_id": t["id"], "operator_date": today().isoformat(), "questions": per, "count": len(per),
                    "sentence": "The match is by words alone. Whether a source is about its question is for a reader."}
        found = matches(text) if text.strip() else [source_view(s) for s in sources().values()]
        return listing(found, operator_date=today().isoformat(),
                       sentence=(f"Sources found: {len(found)}." if found else
                                 f"No approved answer or certificate matches any of these words: {text.strip()}."))

    @reg(app, "get", "/tenders/{tender_id}/document", "get_tender_document", "Get a tender's document as it was received",
         "Read the buyer's document of one tender as it was received: the buyer, its reference, the title, the date received, "
         "the closing date, the bid manager, and the text whole, with its sections, its instructions to bidders and the questions "
         "set among them as the buyer wrote them. Nothing is keyed, counted or worked out: no list of questions, no count of "
         "days and no drafts. What the document asks, and of whom, is for a reader. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_tender_document(tender_id: str = tnd_p):
        t = tender_or_404(tender_id)
        doc = t.get("document") or {}
        return {"id": t["id"], "buyer": t["buyer"], "reference": doc.get("reference"), "title": doc.get("title"),
                "received": t["received"], "closes_on": t["closes_on"], "bid_manager": t["bid_manager"],
                "text": doc.get("text", "")}

    def source_as_recorded(src: dict) -> dict:
        return {k: copy.deepcopy(v) for k, v in src.items() if k != "search_words"}

    @reg(app, "get", "/approved-answers/search/as-recorded", "search_approved_answers_as_recorded",
         "Search the approved answers and certificates as they were recorded",
         "Search the library of approved answers and certificates by the words given. A source matches when any word of the "
         "text is one of its search words: any word, never all of them. With no text, every source is listed. Each match is "
         "given as it was recorded: its id, kind, subject, text word for word, the date approved or issued, the role of its "
         "owner and its expiry date, and for a certificate its name, number and the body that issued it. It gives no note of "
         "whether a source is in date and takes no tender: which words to search for, and whether a source is about a "
         "question, are for a reader.")
    def search_approved_answers_as_recorded(text: str = Query("", description="Words to look for. Any word matches. Leave empty "
                                                                              "to list every source.")):
        words = set(_words(text))
        found = [source_as_recorded(s) for s in sources().values() if not words or words & set(s["search_words"])]
        return listing(found, sentence=(f"Sources found: {len(found)}." if found else
                                        f"No approved answer or certificate matches any of these words: {text.strip()}."))

    @reg(app, "get", "/approved-answers/{answer_id}", "get_approved_answer", "Get one approved answer",
         "Read one approved answer by its id (ANS-01 to ANS-12): its subject, its text word for word, the date it was approved, the "
         "role of its owner, its expiry date, and whether it is in date on the operator date, with a sentence. An answer is in "
         "date up to and including its expiry day. An id the system does not hold answers 404 with the id written out.")
    def get_approved_answer(answer_id: str = Path(..., description="The approved answer's id, for example ANS-05.")):
        a = d()["bz_answers"].get(answer_id.strip().upper())
        if a is None:
            raise not_found("approved answer", answer_id, "The library holds the approved answers ANS-01 to ANS-12. Nothing else was looked up.")
        return source_view(a)

    @reg(app, "get", "/certificates/{certificate_id}", "get_certificate", "Get one certificate",
         "Read one certificate by its id (CRT-01 to CRT-04): its name, the simulated body that issued it (the Meridia Assurance "
         "Board), its number, the date issued, the expiry date, and whether it is in date on the operator date, with a sentence. "
         "A certificate is in date up to and including its expiry day. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_certificate(certificate_id: str = Path(..., description="The certificate's id, for example CRT-01.")):
        c = d()["bz_certificates"].get(certificate_id.strip().upper())
        if c is None:
            raise not_found("certificate", certificate_id, "The library holds the certificates CRT-01 to CRT-04. Nothing else was looked up.")
        return source_view(c)

    def tender_proposal(t: dict, rows: list, held: dict) -> str:
        """The next step of the bid manager, the first of five that fits, from the marks of the rows, the library and the tender."""
        def marked(*marks) -> list:
            return [r for r in rows if r["mark"] in marks]
        expired = marked("source expired")
        if expired:
            gone = [x for r in expired for x in r["source_ids"] if not standing_of_source(held[x])["in_date"]]
            gone = list(dict.fromkeys(gone))
            if len(expired) == 1 and len(gone) == 1:
                s = held[gone[0]]
                return RENEW_ONE.format(owner=s.get("owner_role") or "owner", source=gone[0], question=expired[0]["question"],
                                        expired=long_date(s["expires_on"]))
            return RENEW_MANY.format(sources=_and(gone), questions=_and([r["question"] for r in expired]))
        disagree = marked("disagree")
        if len(disagree) == 1:
            return SETTLE_PAIR.format(sources=_and(disagree[0]["source_ids"]), question=disagree[0]["question"])
        if disagree:
            return SETTLE_PAIRS.format(questions=_and([r["question"] for r in disagree]))
        unanswered = marked("close, not the same", "no source")
        if unanswered:
            one = len(unanswered) == 1
            return DECIDE_UNANSWERED.format(questions=("question " if one else "questions ") + _and([r["question"] for r in unanswered]),
                                            tender=t["id"], closes=long_date(t["closes_on"]), pronoun="it is" if one else "they are")
        on_day = marked("answered, source on its expiry day")
        if on_day:
            ids = list(dict.fromkeys(x for r in on_day for x in r["source_ids"] if standing_of_source(held[x])["expires_on_the_operator_date"]))
            one_q, one_s = len(on_day) == 1, len(ids) == 1
            return CHECK_RENEWED.format(sources=_and(ids), verb="is" if one_s else "are",
                                        questions=("question " if one_q else "questions ") + _and([r["question"] for r in on_day]),
                                        go="goes" if one_q else "go", whose="its" if one_s else "their")
        return READ_EACH.format(tender=t["id"], closes=long_date(t["closes_on"]))

    @reg(app, "post", "/tenders/{tender_id}/responses", "save_tender_response", "Save a response to a tender (draft)",
         "Save the response prepared for one tender: one row for each question, each with its number, its mark (answered; "
         "answered, source on its expiry day; source expired; close, not the same; disagree; no source), the ids of the sources it "
         "rests on or names, the answer's text (empty where nothing was written) and a note; then the proposal and an optional "
         "summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It submits "
         "nothing. Refused with 422, and nothing saved, when a question has no row or two, a row names a question or a source the "
         "system does not hold, a row marked answered has no source or no text, a row not marked answered has a text, or a row "
         "marked disagree names fewer than two sources. Refused with 409, and nothing saved, when a mark says the opposite of the "
         "dates: an answered row resting on an expired source, a row marked answered whose source expires on the operator date "
         "(that is answered, source on its expiry day), a row marked answered, source on its expiry day whose source does not, a "
         "row marked source expired whose source is in date, or a proposal that is not the one the rows, the library and the tender "
         "call for (the refusal names it). The proposal names the next step of the bid manager, the first of five that fits: the "
         "sources to renew, the two answers to settle, the questions no approved source answers, the sources whose expiry day is "
         "the operator date, otherwise each answer to read before the tender closes.")
    def save_tender_response(body: TenderResponse, tender_id: str = tnd_p):
        t = tender_or_404(tender_id)
        numbers = [q["number"] for q in t["questions"]]
        sent = [r.question for r in body.rows]
        missing = [n for n in numbers if n not in sent]
        twice = sorted({n for n in sent if sent.count(n) > 1})
        unknown = sorted({n for n in sent if n not in numbers})
        if missing or twice or unknown:
            raise HTTPException(422, f"A tender response holds one row for each of the {len(numbers)} questions of {t['id']}, each "
                                     f"once. Questions with no row: {_and(missing)}. Given more than once: {_and(twice)}. Questions "
                                     f"{t['id']} does not hold: {_and(unknown)}. Nothing was saved.")
        held = sources()
        faults, wrong = [], []
        for r in body.rows:
            ids = [x.strip().upper() for x in r.source_ids]
            r.source_ids = ids
            bad = [x for x in ids if x not in held]
            if bad:
                faults.append(f"question {r.question} names {_and(bad)}, which the library does not hold")
                continue
            states = {x: standing_of_source(held[x]) for x in ids}
            if r.mark in ANSWERED:
                if not ids or not r.answer_text.strip():
                    faults.append(f"question {r.question} is marked {r.mark} and has no source or no answer text")
                    continue
                if any(not s["in_date"] for s in states.values()):
                    wrong.append(f"question {r.question} is answered from {_and([x for x, s in states.items() if not s['in_date']])}, "
                                 "which has expired")
                on_day = [x for x, s in states.items() if s["expires_on_the_operator_date"]]
                if r.mark == "answered" and on_day:
                    wrong.append(f"question {r.question} rests on {_and(on_day)}, whose expiry day is the operator date: the mark is "
                                 "answered, source on its expiry day")
                if r.mark == "answered, source on its expiry day" and not on_day:
                    wrong.append(f"question {r.question} is marked answered, source on its expiry day, and no source it names expires "
                                 "on the operator date")
            else:
                if r.answer_text.strip():
                    faults.append(f"question {r.question} is marked {r.mark} and holds an answer text")
                if r.mark == "disagree" and len(ids) < 2:
                    faults.append(f"question {r.question} is marked disagree and names fewer than two sources")
                if r.mark == "source expired" and (not ids or all(s["in_date"] for s in states.values())):
                    wrong.append(f"question {r.question} is marked source expired and names no source that has expired")
        if faults:
            raise HTTPException(422, f"The response to {t['id']} is not complete: {'; '.join(faults)}. Nothing was saved.")
        if wrong:
            raise conflict(f"The response to {t['id']} says the opposite of the library's dates: {'; '.join(wrong)}. Nothing was saved.")
        rows = sorted((r.model_dump() for r in body.rows), key=lambda r: r["question"])
        wanted = tender_proposal(t, rows, held)
        if _letters(body.proposal) not in (_letters(wanted), "proposal" + _letters(wanted)):
            raise conflict(f"The rows of {t['id']}, the library and the tender call for the proposal \"{wanted}\", and the proposal "
                           f"is \"{body.proposal}\". Nothing was saved.")
        v = st.add_draft(t, "responses", {"tender_id": t["id"], "rows": rows, "proposal": wanted, "summary": body.summary},
                         body.drafted_by)
        return {"applied": True, "kind": "draft", "tender_id": t["id"], "draft": v,
                "message": f"Response version {v['version']} is saved on {t['id']} as a draft. Nothing was submitted."}

    @reg(app, "post", "/tenders/{tender_id}/responses/submit", "submit_tender_response", "Record that the bid manager submitted a response (change)",
         "Record that a named bid manager submitted one saved response to the buyer. This is a change for a named person, held for "
         "the bid manager and not for an agent. The simulated operator sends nothing real. Refused with 409, and nothing changed, "
         "when no saved response has that version, when the tender closed before the operator date (a response on the closing day "
         "itself is in time), or when a response is already recorded as submitted. Refused with 422 when no name is given.")
    def submit_tender_response(body: SubmitTender, tender_id: str = tnd_p):
        t = tender_or_404(tender_id)
        if body.draft_version > len(t.get("responses", [])):
            raise conflict(f"{t['id']} has no saved response with version {body.draft_version}. Nothing was submitted or changed.")
        if days_between(today().isoformat(), t["closes_on"]) < 0:
            raise conflict(f"{t['id']} closed on {long_date(t['closes_on'])}, before the operator date. Nothing was submitted or changed.")
        if t.get("submitted"):
            raise conflict(f"A response to {t['id']} is already recorded as submitted. Nothing was changed.")
        with st.lock:
            record = {"draft_version": body.draft_version, "submitted_by": body.submitted_by, "submitted_on": today().isoformat()}
            t.setdefault("submitted", []).append(record)
            t["status"] = "submitted"
            st.save()
        return {"applied": True, "kind": "change", "tender_id": t["id"], "submitted": record,
                "message": f"Version {body.draft_version} of the response to {t['id']} is recorded as submitted by {body.submitted_by}. "
                           "Nothing real was sent: the operator is simulated."}

    # ============================================================ contracts and service levels
    def notice_term_of(c: dict) -> dict | None:
        term = d().get("ch_notice_terms", {}).get(c["id"])
        return copy.deepcopy(term) if term else None

    def contract_view(c: dict) -> dict:
        term = notice_term_of(c)
        sl5 = next(x for x in c["service_levels"] if x["id"] == "SL-5")
        agree = term is not None and term["days_ahead"] == sl5["figure"]
        return {**{k: copy.deepcopy(v) for k, v in c.items() if k != "report_drafts"},
                "drafts_on_file": {"service_level_reports": len(c.get("report_drafts", []))},
                "added_by_the_operator": {
                    "notice_term_in_the_change_system": term,
                    "notice_term_sentence": (f"The change system holds the notice term {term['id']} of {c['id']}: {term['days_ahead']} days "
                                             f"ahead, the same as the {sl5['figure']} days of SL-5." if agree else
                                             f"The change system holds the notice term {term['id']} of {c['id']}: {term['days_ahead']} days "
                                             f"ahead. SL-5 says {sl5['figure']} days." if term else
                                             f"The change system holds no notice term for {c['id']}."),
                    "service_levels_sentence": ("SL-1 to SL-4 are the targets the system measures for a month. SL-5 and SL-6 are "
                                                "exclusions: the system applies neither of them by itself. The terms say nothing of "
                                                "an outage caused by a third party.")}}

    @reg(app, "get", "/contracts", "list_contracts", "List the business contracts",
         "List the business contracts, whole, as get_contract_service_levels gives each: the customer by id and name, the service "
         "by id, the service level bought, the start date and term, the service manager, and the service levels SL-1 to SL-6. "
         "Saved reports are not part of the read: drafts_on_file only counts them.")
    def list_contracts():
        items = [contract_view(c) for c in d()["bz_contracts"].values()]
        return listing(items, sentence=f"Contracts found: {len(items)}.")

    @reg(app, "get", "/contracts/{contract_id}", "get_contract_service_levels", "Get a contract with its service levels",
         "Read one contract: the customer by id and name, the service by id (held in the inventory), the service level bought, the "
         "start date and the term in months, the service manager, where the report goes, the reports recorded as sent, and "
         "service_levels: the numbered terms SL-1 to SL-6, each with its id, title, text word for word, its figure and whether it "
         "is a target the system measures (SL-1 to SL-4) or an exclusion (SL-5, SL-6). SL-1: availability at least 99.900 percent "
         "in the calendar month, a value exactly on the target meets it. SL-2: every outage that counts restored within 240 "
         "minutes, exactly 240 meets it. SL-3: a first response to every ticket the customer raises within 30 minutes, exactly 30 "
         "meets it. SL-4: the report reaches the customer by the last day of the month after. SL-5: planned work with notice at "
         "least 10 days before it started does not count, exactly 10 days is in time. SL-6: an outage caused by the customer's own "
         "equipment or power does not count, where the ticket's notes record the cause and who found it. Under "
         "added_by_the_operator, the contract's notice term as the change system holds it, and whether its days agree with "
         "SL-5. Saved reports are not part of this read. An id the system does not hold answers 404 with the id written out.")
    def get_contract_service_levels(contract_id: str = ctr_p):
        return contract_view(contract_or_404(contract_id))

    @reg(app, "get", "/contracts/{contract_id}/as-recorded", "get_contract_as_recorded", "Get a contract as it was recorded",
         "Read one contract as it was recorded and nothing more: the customer by id and name, the service by id, the service level "
         "bought, the start date and the term in months, the service manager, where the report goes, and the numbered terms SL-1 to "
         "SL-6, each with its id, title, text word for word, its figure and whether it is a target or an exclusion. Nothing is "
         "added: no notice term of the change system, no sentence on what the terms cover, no report sent and no count of drafts. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_contract_as_recorded(contract_id: str = ctr_p):
        c = contract_or_404(contract_id)
        return {k: copy.deepcopy(c[k]) for k in ("id", "customer_id", "customer_name", "service_id", "service_level", "starts_on",
                                                  "term_months", "service_manager", "report_to", "service_levels")}

    # ------------------------------------------------------------ the month's figures
    def month_window(first: date) -> tuple[str, str, int]:
        after = month_after(first)
        return (datetime(first.year, first.month, 1).isoformat(timespec="minutes"),
                datetime(after.year, after.month, 1).isoformat(timespec="minutes"),
                calendar.monthrange(first.year, first.month)[1] * 1440)

    def month_state(c: dict, first: date) -> tuple[bool, str]:
        label = month_label(first)
        if first > today() or month_after(first) > today():
            return False, (f"The month of {label} is not complete on the operator date of {long_date(today().isoformat())}. The "
                           "system measures nothing for a month that is not over.")
        if month_after(first) <= date.fromisoformat(c["starts_on"]):
            return False, f"{c['id']} started on {long_date(c['starts_on'])}, after {label}. There is nothing to measure."
        return True, ""

    def outages_of(c: dict, first: date) -> list:
        start, end, _ = month_window(first)
        found = []
        for o in d().get("as_outages", {}).values():
            if c["service_id"] not in o.get("services_affected", []) or not o.get("end"):
                continue
            if not (o["start"] < end and o["end"] > start):
                continue
            a, b = max(o["start"], start), min(o["end"], end)
            found.append((o, minutes_between(a, b)))
        found.sort(key=lambda x: x[0]["start"])
        tickets = tickets_of(c, first)
        out = []
        for n, (o, minutes) in enumerate(found, 1):
            told = o.get("notice_to_the_customer")
            row = {"outage_id": o["id"], "number_in_the_month": n, "description": o["description"], "start": o["start"],
                   "end": o["end"], "minutes": o["minutes"], "minutes_in_the_month": minutes, "planned": o["planned"],
                   "resources": list(o["resources"]),
                   "ticket_ids": [t["id"] for t in tickets if o["start"] <= t["creationDate"] <= o["end"]],
                   "notice": None}
            when = f"{long_time(o['start'])} to {o['end'][11:16]}" if o["start"][:10] == o["end"][:10] else \
                f"{long_time(o['start'])} to {long_time(o['end'])}"
            if o["planned"]:
                if told:
                    days = days_between(told["sent_on"], o["start"][:10])
                    enough = days >= 10
                    row["notice"] = {"sent_on": told["sent_on"], "means": told["means"], "days_before_the_start": days,
                                     "at_least_the_10_days_of_sl5": enough,
                                     "sentence": (f"The notice was sent on {long_date(told['sent_on'])}, {days} days before the work "
                                                  f"started on {long_date(o['start'])}. SL-5 asks for at least 10 days: "
                                                  + ("this is at least 10 days." if enough else "this is fewer than 10 days."))}
                else:
                    row["notice"] = {"sent_on": None, "means": None, "days_before_the_start": None, "at_least_the_10_days_of_sl5": None,
                                     "sentence": "The outage was planned and no notice to the customer is recorded."}
            row["sentence"] = (f"Outage {n} of the month, {o['id']}: {'planned work' if o['planned'] else 'unplanned'}, {when}, "
                               f"{_n(minutes, 'minute')}." + (" " + row["notice"]["sentence"] if row["notice"] else ""))
            out.append(row)
        return out

    def tickets_of(c: dict, first: date) -> list:
        start, end, _ = month_window(first)
        out = []
        for t in d().get("as_tickets", {}).values():
            if not any(e.get("id") == c["service_id"] for e in t.get("relatedEntity", [])):
                continue
            if not (start <= t["creationDate"] < end):
                continue
            by_customer = any(p.get("id") == c["customer_id"] for p in t.get("relatedParty", []))
            fr = t.get("first_response")
            minutes = minutes_between(t["creationDate"], fr["time"]) if fr else None
            out.append({"id": t["id"], "name": t["name"], "description": t["description"], "status": t["status"],
                        "creationDate": t["creationDate"], "resolutionDate": t.get("resolutionDate"),
                        "raised_by_the_customer": by_customer, "notes": copy.deepcopy(t.get("note", [])),
                        "first_response": copy.deepcopy(fr), "minutes_to_first_response": minutes,
                        "sentence": (f"{t['id']} was raised on {long_time(t['creationDate'])}"
                                     + (f" and first answered at {fr['time'][11:16]} by {fr['by']}, {_n(minutes, 'minute')} later."
                                        if fr else ". No first response is recorded: the minutes cannot be told."))})
        return sorted(out, key=lambda x: x["creationDate"])

    def measure(c: dict, first: date, excluded: dict) -> dict:
        """SL-1 and SL-2 of one month, leaving out the outages named. excluded maps an outage id to its term."""
        _, _, month_minutes = month_window(first)
        outages = outages_of(c, first)
        counted = [o for o in outages if o["outage_id"] not in excluded]
        left = [o for o in outages if o["outage_id"] in excluded]
        out_minutes = sum(o["minutes_in_the_month"] for o in counted)
        value = percent3(Decimal(month_minutes - out_minutes) * 100 / Decimal(month_minutes))
        target = Decimal("99.900")
        met = value >= target
        label = month_label(first)
        left_words = ("" if not left else " Left out: " + "; ".join(f"{o['outage_id']} under {excluded[o['outage_id']]}"
                                                                     f" ({_n(o['minutes_in_the_month'], 'minute')})" for o in left) + ".")
        working = f"({month_minutes:,} - {out_minutes:,}) / {month_minutes:,} = {value} percent"
        sl1 = {"term_id": "SL-1", "target": "99.900 percent", "minutes_of_the_month": month_minutes,
               "outage_minutes_counted": out_minutes, "outages_counted": [o["outage_id"] for o in counted],
               "outages_left_out": [{"outage_id": o["outage_id"], "term_id": excluded[o["outage_id"]]} for o in left],
               "value": float(value), "value_text": f"{value} percent", "working": working, "met": met,
               "standing": "met" if met else "missed",
               "sentence": (f"{label} has {month_minutes:,} minutes. Outage minutes counted: {out_minutes:,}"
                            + (f" ({_and([o['outage_id'] for o in counted])})" if counted else "") + "." + left_words
                            + f" Availability: {working}. "
                            + ("That is at or above the target of 99.900 percent: SL-1 is met." if met else
                               "That is below the target of 99.900 percent: SL-1 is missed."))}
        over = [o for o in counted if o["minutes_in_the_month"] > 240]
        longest = max((o["minutes_in_the_month"] for o in counted), default=0)
        sl2 = {"term_id": "SL-2", "target": "240 minutes", "outages_counted": [o["outage_id"] for o in counted],
               "minutes_of_each": {o["outage_id"]: o["minutes_in_the_month"] for o in counted}, "longest": longest,
               "outages_over_the_target": [o["outage_id"] for o in over], "met": not over, "standing": "missed" if over else "met",
               "sentence": ((f"Outages that count: " + "; ".join(f"{o['outage_id']}, {_n(o['minutes_in_the_month'], 'minute')}"
                                                                 for o in counted) + f". The longest is {_n(longest, 'minute')}. "
                             + (f"Over 240 minutes: {_and([o['outage_id'] for o in over])}. SL-2 is missed." if over else
                                "None is over 240 minutes: SL-2 is met."))
                            if counted else "No outage counts. SL-2 is met.")}
        return {"SL-1": sl1, "SL-2": sl2}

    def sl3(c: dict, first: date) -> dict:
        raised = [t for t in tickets_of(c, first) if t["raised_by_the_customer"]]
        unknown = [t["id"] for t in raised if t["minutes_to_first_response"] is None]
        over = [t["id"] for t in raised if t["minutes_to_first_response"] is not None and t["minutes_to_first_response"] > 30]
        standing = "missed" if over else ("cannot be told" if unknown else "met")
        each = "; ".join(f"{t['id']}, {_n(t['minutes_to_first_response'], 'minute')}" if t["minutes_to_first_response"] is not None
                         else f"{t['id']}, cannot be told" for t in raised)
        sentence = (f"Tickets the customer raised in {month_label(first)}: {len(raised)}. First responses: {each}. "
                    + (f"Over 30 minutes: {_and(over)}. SL-3 is missed." if over else
                       f"No first response is recorded for {_and(unknown)}: SL-3 cannot be told." if unknown else
                       "None is over 30 minutes, and exactly 30 meets the term: SL-3 is met.")) if raised else \
            f"The customer raised no ticket in {month_label(first)}. SL-3 is met."
        return {"term_id": "SL-3", "target": "30 minutes", "tickets": [{"ticket_id": t["id"], "minutes": t["minutes_to_first_response"]}
                                                                      for t in raised],
                "longest": max((t["minutes_to_first_response"] or 0 for t in raised), default=0), "tickets_over_the_target": over,
                "met": standing == "met" if standing != "cannot be told" else None, "standing": standing, "sentence": sentence}

    def sl4(c: dict, first: date) -> dict:
        due = (month_after(month_after(first)) - timedelta(days=1)).isoformat()
        sent = next((s for s in c.get("reports_sent", []) if s["month"] == first.isoformat()[:7]), None)
        label = month_label(first)
        if sent:
            in_time = sent["sent_on"] <= due
            standing = "met" if in_time else "missed"
            sentence = (f"The report of {label} was due by {long_date(due)} and was sent on {long_date(sent['sent_on'])}: "
                        + ("in time. SL-4 is met." if in_time else "after the day. SL-4 is missed."))
        elif today().isoformat() > due:
            standing = "missed"
            sentence = f"The report of {label} was due by {long_date(due)}. It is not sent and the day has passed. SL-4 is missed."
        else:
            standing = "not yet due"
            sentence = (f"The report of {label} is due by {long_date(due)}. It is not yet sent, and the day has not passed on the "
                        f"operator date of {long_date(today().isoformat())}. SL-4 is not yet due.")
        return {"term_id": "SL-4", "target": f"by {long_date(due)}", "due_on": due, "sent": copy.deepcopy(sent),
                "met": {"met": True, "missed": False}.get(standing), "standing": standing, "sentence": sentence}

    def month_view(c: dict, first: date) -> dict:
        complete, why = month_state(c, first)
        base = {"contract_id": c["id"], "customer_id": c["customer_id"], "customer_name": c["customer_name"],
                "service_id": c["service_id"], "month": first.isoformat()[:7], "month_written_out": month_label(first),
                "operator_date": today().isoformat(), "month_complete": complete,
                "drafts_on_file": {"service_level_reports": sum(1 for r in c.get("report_drafts", []) if r["month"] == first.isoformat()[:7])}}
        if not complete:
            return {**base, "tickets": [], "outages": [], "measures": [], "sentence": why}
        _, _, month_minutes = month_window(first)
        outages = outages_of(c, first)
        tickets = tickets_of(c, first)
        first_measure = measure(c, first, {})
        measures = [first_measure["SL-1"], first_measure["SL-2"], sl3(c, first), sl4(c, first)]
        return {**base, "minutes_of_the_month": month_minutes, "tickets": tickets, "ticket_count": len(tickets),
                "outages": outages, "outage_count": len(outages), "measures": measures,
                "sentence": (f"{c['id']}, {month_label(first)}: {_n(len(outages), 'outage')} and {_n(len(tickets), 'ticket')} of "
                             f"{c['service_id']}. The measures count every outage: the system applies no exclusion. "
                             + " ".join(f"{m['term_id']}: {m['standing']}." for m in measures))}

    @reg(app, "get", "/contracts/{contract_id}/months/{month}", "get_service_level_month", "Get the service level figures of a contract for one month",
         "Read one contract's month, whole, in one call: the tickets of its service raised in the month, each with its notes (id, "
         "author's role, time, text), whether the customer raised it, its first response (time, by whom, how) and the minutes to "
         "it; the outages of the service in the month in order (outage 1, outage 2, ...), each with its id from the assurance "
         "system, start, end, minutes, whether it was planned, the tickets raised during it, and for planned work the date of the "
         "notice to the customer and the days between the notice and the start, compared with the 10 days of SL-5 (exactly 10 is "
         "at least 10); and measures: the system's first measure of SL-1 to SL-4, each with its figure, its working, its standing "
         "(met, missed, not yet due, cannot be told) and a sentence. Availability is the minutes of the month less the minutes "
         "of outage, divided by the minutes of the month, to three decimals, a half rounded up; the comparison with 99.900 is "
         "made on that figure, and a value exactly on the target meets it. SL-2 compares each outage with 240 minutes, exactly "
         "240 meets it. SL-3 compares each first response with 30 minutes, exactly 30 meets it, and a ticket with no first "
         "response recorded is cannot be told. SL-4: the report is due by the last day of the month after; it is not yet due "
         "while it is not sent and the day has not passed. The first measure counts every outage: the system applies no exclusion "
         "of its own and reads no note. For a month that is not over on the operator date, or before the contract started, the "
         "answer is 200 with month_complete false, no ticket, no outage, no measure and a sentence that says why. Saved reports "
         "are not part of this read: drafts_on_file only counts them. An id the system does not hold answers 404.")
    def get_service_level_month(contract_id: str = ctr_p, month: str = month_p):
        c = contract_or_404(contract_id)
        return month_view(c, parse_month(month, today()))

    @reg(app, "get", "/contracts/{contract_id}/months/{month}/as-recorded", "get_service_level_month_as_recorded",
         "Get the outages and tickets of a contract's month as they were recorded",
         "Read one contract's month as it was recorded and nothing more: the outages of its service in the month in order, each "
         "with its id from the assurance system, what was recorded of it, its start, its end, its minutes, whether it was planned, "
         "the ids of the tickets raised while it lasted and, for planned work, the day the notice to the customer was sent and how; "
         "and the tickets of the service raised in the month, each with its id, name, status and the time it was raised. The notes "
         "of a ticket are read with the ticket itself, from the assurance system. Nothing is worked out: no measure, no standing, "
         "no count of days between a notice and the work, no minutes to a first response and no sentence. For a month that is not "
         "over on the operator date, or before the contract started, the answer is 200 with month_complete false, no outage, no "
         "ticket and a sentence that says why. An id the system does not hold answers 404.")
    def get_service_level_month_as_recorded(contract_id: str = ctr_p, month: str = month_p):
        c = contract_or_404(contract_id)
        first = parse_month(month, today())
        complete, why = month_state(c, first)
        base = {"contract_id": c["id"], "service_id": c["service_id"], "month": first.isoformat()[:7], "month_written_out": month_label(first),
                "operator_date": today().isoformat(), "month_complete": complete}
        if not complete:
            return {**base, "outages": [], "tickets": [], "sentence": why}
        outages = [{"outage_id": o["outage_id"], "description": o["description"], "start": o["start"], "end": o["end"],
                    "minutes": o["minutes_in_the_month"], "planned": o["planned"], "ticket_ids": list(o["ticket_ids"]),
                    "notice_to_the_customer": ({"sent_on": o["notice"]["sent_on"], "means": o["notice"]["means"]}
                                               if o["planned"] and o["notice"] and o["notice"]["sent_on"] else None)}
                   for o in outages_of(c, first)]
        tickets = [{"id": t["id"], "name": t["name"], "status": t["status"], "creationDate": t["creationDate"]} for t in tickets_of(c, first)]
        return {**base, "outages": outages, "tickets": tickets, "sentence": ""}

    def checked_exclusions(c: dict, first: date, exclusions: list, ending: str = "Nothing was worked out.") -> dict:
        outages = {o["outage_id"]: o for o in outages_of(c, first)}
        ids = [x.outage_id.strip().upper() for x in exclusions]
        unknown = [x for x in ids if x not in outages]
        twice = sorted({x for x in ids if ids.count(x) > 1})
        if unknown or twice:
            raise HTTPException(422, f"Outages of {c['id']} in {month_label(first)}: {_and(list(outages)) if outages else 'none'}. Not "
                                     f"among them: {_and(unknown)}. Named more than once: {_and(twice)}. {ending}")
        excluded = {x.outage_id.strip().upper(): x.term_id for x in exclusions}
        wrong = []
        for oid, term in excluded.items():
            o = outages[oid]
            if term == "SL-5":
                if not o["planned"]:
                    wrong.append(f"{oid} was not planned work, so SL-5 does not reach it")
                elif not (o["notice"] and o["notice"]["at_least_the_10_days_of_sl5"]):
                    days = (o["notice"] or {}).get("days_before_the_start")
                    wrong.append(f"the notice of {oid} was sent {days} days before the work started, fewer than the 10 days of SL-5"
                                 if days is not None else f"no notice of {oid} is recorded")
            if term == "SL-6" and o["planned"]:
                wrong.append(f"{oid} was planned work, which SL-6 does not speak of")
        if wrong:
            raise conflict(f"The exclusions for {c['id']} in {month_label(first)} say the opposite of the records: {'; '.join(wrong)}. "
                           + ending)
        return excluded

    @reg(app, "post", "/service-levels/measure", "measure_service_levels_with_exclusions", "Measure SL-1 and SL-2 again with outages left out (reads only)",
         "Measure SL-1 and SL-2 of one contract's month again, leaving out the outages named, each with the term it is left out "
         "under (SL-5 or SL-6). Sent as a POST because it takes a list; it reads only and saves nothing. The answer gives the "
         "first measure (every outage counted) and the measure with the exclusions, each with its figure, its working, its "
         "standing and a sentence, as the read of the month gives them. Refused with 422, and nothing worked out, when an outage "
         "named is not an outage of that contract in that month or is named twice. Refused with 409 when an exclusion says the "
         "opposite of the records: SL-5 named for an outage that was not planned, or whose notice was sent fewer than 10 days "
         "before the work started (exactly 10 is in time); SL-6 named for planned work. The system does not read a note: whether "
         "a note records the customer's own equipment or power as the cause is for a reader. A month that is not complete is "
         "refused with 409. With no exclusion the two measures are the same.")
    def measure_service_levels_with_exclusions(body: MeasureAgain):
        c = contract_or_404(body.contract_id)
        first = parse_month(body.month, today())
        complete, why = month_state(c, first)
        if not complete:
            raise conflict(why + " Nothing was worked out.")
        excluded = checked_exclusions(c, first, body.exclusions)
        before, after = measure(c, first, {}), measure(c, first, excluded)
        return {"contract_id": c["id"], "month": first.isoformat()[:7], "month_written_out": month_label(first),
                "exclusions": [{"outage_id": k, "term_id": v} for k, v in excluded.items()],
                "first_measure": before, "measure_with_exclusions": after,
                "sentence": (f"First measure: SL-1 {before['SL-1']['value_text']} ({before['SL-1']['standing']}), SL-2 "
                             f"{before['SL-2']['standing']}. With "
                             + (_and([f"{k} left out under {v}" for k, v in excluded.items()]) if excluded else "nothing left out")
                             + f": SL-1 {after['SL-1']['value_text']} ({after['SL-1']['standing']}), SL-2 {after['SL-2']['standing']}"
                             + (f", the longest outage that counts {_n(after['SL-2']['longest'], 'minute')}." if after["SL-2"]["outages_counted"]
                                else ", no outage counts.") + " Nothing was saved.")}

    @reg(app, "post", "/contracts/{contract_id}/months/{month}/reports", "save_service_level_report", "Save the service level report of a month (draft)",
         "Save the report prepared for one contract and one month: one row for each of SL-1 to SL-4 (the term, the figure with its "
         "working, the evidence, the mark: met, missed, not yet due, cannot be told), one row for each outage of the month (the "
         "outage, how it was read: counts, excluded with its term SL-5 or SL-6, terms silent, disagree; and the evidence), the "
         "proposal and an optional summary. The system adds both measures to the draft as it works them out: the first, and the "
         "one with the outages marked excluded left out. This is a draft: stored with who wrote it, a time and a version number, "
         "with earlier versions kept. It sends nothing and works out no service credit. Refused with 409, and nothing saved, for a "
         "month that is not complete; when an exclusion says the opposite of the records (as the measure with exclusions "
         "refuses); or when a target's mark is not the standing the system works out with those exclusions. Refused with 422, and "
         "nothing saved, when a target or an outage of the month has no row or two, an outage is not one of the month, or an "
         "outage marked excluded names no term.")
    def save_service_level_report(body: ServiceLevelReport, contract_id: str = ctr_p, month: str = month_p):
        c = contract_or_404(contract_id)
        first = parse_month(month, today())
        complete, why = month_state(c, first)
        if not complete:
            raise conflict(why + " Nothing was saved.")
        outages = [o["outage_id"] for o in outages_of(c, first)]
        terms = [r.term_id for r in body.targets]
        sent = [r.outage_id.strip().upper() for r in body.outages]
        faults = []
        if sorted(terms) != list(TARGET_TERMS):
            faults.append(f"the targets hold {_and(terms) if terms else 'no row'}, and a report holds SL-1, SL-2, SL-3 and SL-4 each once")
        missing = [o for o in outages if o not in sent]
        twice = sorted({o for o in sent if sent.count(o) > 1})
        unknown = sorted({o for o in sent if o not in outages})
        if missing or twice or unknown:
            faults.append(f"outages of the month with no row: {_and(missing)}; given more than once: {_and(twice)}; not outages of "
                          f"{c['id']} in {month_label(first)}: {_and(unknown)}")
        no_term = [r.outage_id for r in body.outages if r.mark == "excluded" and not r.term_id]
        if no_term:
            faults.append(f"marked excluded with no term: {_and(no_term)}")
        if faults:
            raise HTTPException(422, f"The report of {c['id']} for {month_label(first)} is not complete: {'; '.join(faults)}. Nothing was saved.")
        exclusions = [Exclusion(outage_id=r.outage_id, term_id=r.term_id) for r in body.outages if r.mark == "excluded"]
        excluded = checked_exclusions(c, first, exclusions, "Nothing was saved.")
        with_ex = measure(c, first, excluded)
        standing = {"SL-1": with_ex["SL-1"]["standing"], "SL-2": with_ex["SL-2"]["standing"], "SL-3": sl3(c, first)["standing"],
                    "SL-4": sl4(c, first)["standing"]}
        wrong = [f"{r.term_id} is marked {r.mark} and the system's standing is {standing[r.term_id]}" for r in body.targets
                 if r.mark != standing[r.term_id]]
        if wrong:
            raise conflict(f"The report of {c['id']} for {month_label(first)} says the opposite of the system's measure: "
                           f"{'; '.join(wrong)}. Nothing was saved.")
        targets = sorted((r.model_dump() for r in body.targets), key=lambda r: TARGET_TERMS.index(r["term_id"]))
        rows = [{**r.model_dump(), "outage_id": r.outage_id.strip().upper()} for r in body.outages]
        rows.sort(key=lambda r: outages.index(r["outage_id"]))
        v = st.add_draft(c, "report_drafts", {"contract_id": c["id"], "month": first.isoformat()[:7], "targets": targets,
                                              "outages": rows, "proposal": body.proposal, "summary": body.summary,
                                              "measures_by_the_system": {"first_measure": measure(c, first, {}),
                                                                         "measure_with_exclusions": with_ex if excluded else None}},
                         body.drafted_by)
        return {"applied": True, "kind": "draft", "contract_id": c["id"], "month": first.isoformat()[:7], "draft": v,
                "message": f"Report version {v['version']} of {c['id']} for {month_label(first)} is saved as a draft. Nothing was sent."}

    @reg(app, "post", "/contracts/{contract_id}/months/{month}/reports/send", "send_service_level_report", "Record that the service manager sent a month's report (change)",
         "Record that a named service manager checked one saved report of a month and sent it to the customer. This is a change "
         "for a named person, held for the service manager and not for an agent: in a workflow it runs only after the service "
         "manager's approval. The simulated operator sends nothing real: it records the version sent, by whom and the day, and the "
         "report then counts as sent under SL-4. Refused with 409, and nothing changed, when the month is not complete, when no "
         "saved report of that month has that version, or when a report of the month is already recorded as sent. Refused with "
         "422 when no name is given. It works out and grants no service credit.")
    def send_service_level_report(body: SendReport, contract_id: str = ctr_p, month: str = month_p):
        c = contract_or_404(contract_id)
        first = parse_month(month, today())
        complete, why = month_state(c, first)
        if not complete:
            raise conflict(why + " Nothing was sent or changed.")
        key = first.isoformat()[:7]
        mine = [r for r in c.get("report_drafts", []) if r["month"] == key]
        draft = next((r for r in mine if r["version"] == body.draft_version), None)
        if draft is None:
            raise conflict(f"{c['id']} has no saved report of {month_label(first)} with version {body.draft_version}. Nothing was sent or changed.")
        if any(s["month"] == key for s in c.get("reports_sent", [])):
            raise conflict(f"A report of {c['id']} for {month_label(first)} is already recorded as sent. Nothing was changed.")
        with st.lock:
            record = {"month": key, "draft_version": body.draft_version, "sent_by": body.sent_by, "sent_on": today().isoformat(),
                      "sent_at": now_iso()}
            c.setdefault("reports_sent", []).append(record)
            st.save()
        return {"applied": True, "kind": "change", "contract_id": c["id"], "sent": record,
                "message": f"Version {body.draft_version} of the report of {c['id']} for {month_label(first)} is recorded as sent by "
                           f"{body.sent_by}. Nothing real was sent: the operator is simulated."}

    # ============================================================ drafts
    @reg(app, "get", "/drafts", "list_business_drafts", "List the drafts saved on a requirement, a tender or a contract",
         "Read every draft saved on one record, oldest first, each with its version number, who wrote it and when: the quote drafts "
         "of a requirement (REQ-...), the responses to a tender (TND-...), or the service level reports of a contract (CTR-...), "
         "which can be narrowed to one month. A saved draft is somebody's proposal for a person, not a fact of the record and not "
         "a decision. With nothing saved the list is empty and a sentence says so. An id the system does not hold answers 404.")
    def list_business_drafts(record_id: str = Query(..., description="A requirement, a tender or a contract, for example REQ-4601, "
                                                                     "TND-4701 or CTR-4801."),
                             month: str = Query("", description="For a contract only: the month, as 2026-10 or October 2026. "
                                                                "Leave empty for every month.")):
        rid = record_id.strip().upper()
        if rid.startswith("REQ-"):
            record, items = requirement_or_404(rid), requirement_or_404(rid).get("quote_drafts", [])
        elif rid.startswith("TND-"):
            record, items = tender_or_404(rid), tender_or_404(rid).get("responses", [])
        elif rid.startswith("CTR-"):
            record = contract_or_404(rid)
            items = record.get("report_drafts", [])
            if month.strip():
                key = parse_month(month, today()).isoformat()[:7]
                items = [r for r in items if r["month"] == key]
        else:
            raise not_found("requirement, tender or contract", record_id, "Give an id that starts with REQ-, TND- or CTR-.")
        return listing(copy.deepcopy(items), record_id=record["id"],
                       sentence=f"{len(items)} saved draft(s) on {record['id']}." if items else f"No draft is saved on {record['id']}.")

    return app
