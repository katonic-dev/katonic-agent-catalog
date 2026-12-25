"""Customer care and billing: customers, accounts, bills with their lines and reads, payments, the tariffs and service
terms as numbered sections, payment arrangement requests, the arrangement policy and the hardship register.

A bill is corrected, a payment recorded and an arrangement request decided only in the name of a member of staff."""

from __future__ import annotations

import copy
from datetime import date, timedelta
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import ConfigDict, Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import days_between, long_date, long_time, usd
from ..seed_customer import price_lines, rate_text, twelve_months_before
from . import customer_disconnection, decisions

KEY = "customer"
TITLE = "Customer care and billing"
LINE = ("Customers, accounts, bills with their lines and the reads they were made from, payments, the tariffs and service terms "
        "TS-1 to TS-14, payment arrangement requests, the arrangement policy PA-1 to PA-6 and the hardship register, with each "
        "bill's comparison and each request's measure against the policy worked out.")

EXPLANATION_MARK = Literal["explained", "worth a look", "disagree", "cannot be told"]
EXPLANATION_PROPOSAL = Literal["for the care agent, the bill is explained", "for the care agent, a point to check first",
                               "for billing staff, the records disagree"]
ASSESSMENT_MARK = Literal["met", "not met", "not stated", "disagree", "rules silent"]
ASSESSMENT_PROPOSAL = Literal["for the care agent to offer", "for the team leader, outside the policy",
                              "for the care agent, no arrangement needed"]
ABOUT_THE_SAME = 15.0  # a daily average that moved by 15 percent or less is about the same
OPTION_COUNTS = (6, 12, 26)
LITTLE_WORDS = {"a", "an", "the", "of", "and", "or", "to", "in", "on", "for", "is", "it", "my", "i", "can", "do", "does", "what",
                "how", "with", "at", "by", "be", "me", "you", "your", "much", "many", "which", "that", "this", "are", "there", "any",
                "s", "if", "from", "when", "who", "get", "about", "we", "our"}
SILENCE = ("A matter that no section speaks of is one the tariffs and terms do not say. Nothing is to be read into them, and staff "
           "decide.")


def _flat(text: str) -> str:
    return " ".join(text.strip().lower().replace("_", " ").replace("-", " ").split())


def _clean_proposal(value, choices):
    """A proposal may arrive as the agent wrote it in its reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if text.lower().startswith("proposal:"):
        text = text[len("proposal:"):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if _flat(choice) == _flat(text):
            return choice
    return text


def _words(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() else " " for c in text).split() if w]


def _search_words(text: str) -> list[str]:
    """The words asked for. An id such as TS-4 stays one word; every other word is split at its hyphens."""
    out = []
    for token in "".join(c.lower() if c.isalnum() or c == "-" else " " for c in text).split():
        head, _, tail = token.partition("-")
        out += [token] if head.isalpha() and tail.isdigit() else [w for w in token.split("-") if w]
    seen = []
    for w in out:
        if w not in LITTLE_WORDS and w not in seen:
            seen.append(w)
    return seen


def _stem(word: str) -> str:
    """A plain word and its plural are the same word to a search: battery and batteries, hour and hours."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _plural(n, one: str, many: str) -> str:
    return f"{n:,} {one if n == 1 else many}"


def _join(items) -> str:
    items = list(items)
    if not items:
        return "none"
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _d(x) -> Decimal:
    return Decimal(str(x))


def _m(x) -> float:
    return float(_d(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _pct(change, base) -> float | None:
    if not base:
        return None
    return float((_d(change) * 100 / _d(base)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _signed_usd(x: float) -> str:
    return ("+" if x > 0 else "-" if x < 0 else "") + usd(abs(x))


def _signed_pct(p) -> str:
    return "cannot be told" if p is None else f"{'+' if p > 0 else ''}{p}%"


def _units(n, unit: str) -> str:
    return f"{n:,} {unit if unit == 'kWh' or n == 1 else unit + 's'}"


class ExplanationRow(ForgivingModel):
    number: int | None = Field(None, description="The row's number in the table, from 1. May be left empty.")
    what_changed: str = Field(..., min_length=1, description="What the row is about, in a few words, for example: days in the "
                                                             "period, the reads, the use, the rates, the meter.")
    what_the_records_show: str = Field(..., min_length=1, description=(
        "What the comparison shows, in one line, with the figures as the system gave them. Where nothing was found, say so in "
        "plain words, for example: no rate change in the period."))
    source: str = Field("-", description="The ids the facts come from: the bill, the earlier bill, the read, the meter, the tariff "
                                         "section. A hyphen when there is none.")
    mark: EXPLANATION_MARK = Field(..., description=(
        "explained when the records account for the change. worth a look when the customer or staff should check something, for "
        "example the meter recorded continuous flow. disagree when two records give different figures, for example the bill's "
        "read and the meter system's read. cannot be told when the records needed are not held."))


class BillExplanation(ForgivingModel):
    rows: list[ExplanationRow] = Field(..., min_length=1, description="One row for each change, in the order of the table.")
    letter: str = Field("", description="The letter to the customer in plain words, from the system's figures. It offers no credit "
                                        "and names no cause the records do not show. May be left empty.")
    proposal: EXPLANATION_PROPOSAL = Field(..., description=(
        "for the care agent, the bill is explained: every row is explained. for the care agent, a point to check first: a row is "
        "worth a look or cannot be told. for billing staff, the records disagree: a row is disagree. Send the words without the "
        "word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the care agent. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, EXPLANATION_PROPOSAL.__args__)


class AssessmentRow(ForgivingModel):
    rule_id: str = Field(..., min_length=1, description="The policy rule the row is about, for example PA-1.")
    what_the_account_shows: str = Field(..., min_length=1, description=(
        "What the account shows against the rule, in one line, with the figures as the system gave them. Where the records say "
        "nothing, say so in plain words."))
    source: str = Field("-", description="The ids the facts come from: the request, the account, a bill, the hardship register "
                                         "entry, the usage point. A hyphen when there is none.")
    mark: ASSESSMENT_MARK = Field(..., description=(
        "met when the account meets the rule. not met when it does not. not stated when the request or the account does not give "
        "what the rule needs. disagree when two records say different things. rules silent when the policy does not speak of "
        "the matter."))


class ArrangementAssessment(ForgivingModel):
    rows: list[AssessmentRow] = Field(..., min_length=1, description="One row for each policy rule, in the order of the table.")
    options_to_offer: str = Field("", description="The options as the system worked them out, in plain words. May be left empty, "
                                                  "and is empty when no arrangement is needed.")
    proposal: ASSESSMENT_PROPOSAL = Field(..., description=(
        "for the care agent to offer: the rules are met and the options can be offered. for the team leader, outside the policy: "
        "a rule is not met, disagree or rules silent in a way that takes the request outside the policy. for the care agent, no "
        "arrangement needed: the balance is below USD 50.00. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the care agent. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_proposal(value, ASSESSMENT_PROPOSAL.__args__)


# ------------------------------------------------------------------ what a change asks for
PAYMENT_METHOD = Literal["direct debit", "card", "bank transfer", "customer desk"]
NOTE = Field(None, description="A note to keep beside it. May be left empty.")


class NamedChange(decisions.ChangeRequest):
    """The body of a change: a field it does not know is refused, so a misspelt one is not passed over."""
    model_config = ConfigDict(extra="forbid")


class ArrangementDecision(NamedChange):
    decision: Literal["agree", "decline"] = Field(..., description="agree or decline.")
    decided_by: str = decisions.staff_field("the care agent or the team leader who decides", KEY)
    instalments: int | None = Field(None, ge=1, description=(
        "The number of fortnightly instalments agreed: one of the options the read of the request gives. Required to agree. "
        "Left empty to decline."))
    grounds: str | None = Field(None, description="Why the request is declined, or why a team leader agrees one that is outside the "
                                                  "policy. Required for both.")
    draft_version: int | None = Field(None, ge=1, description="The version of the saved assessment the decision rests on. May be "
                                                              "left empty.")
    note: str | None = NOTE


class AccountPayment(NamedChange):
    amount_usd: float = Field(..., allow_inf_nan=False, description="The amount received in USD, more than zero, with at most two "
                                                                    "decimals, for example 107.01.")
    method: PAYMENT_METHOD = Field(..., description="How it was paid: direct debit, card, bank transfer or customer desk.")
    received_on: str = Field(..., description="The day the payment was received, as YYYY-MM-DD. Not after the utility date.")
    received_by: str = decisions.staff_field("the care agent or the billing officer who records the payment", KEY)
    reference: str | None = Field(None, description="The reference of the payment, for example the one on the bank transfer. One "
                                                    "reference stands for one payment. May be left empty.")
    note: str | None = NOTE

    @field_validator("amount_usd", mode="before")
    @classmethod
    def _a_number(cls, value):
        if isinstance(value, bool):
            raise ValueError("an amount in USD is a number")
        return value


class BillCorrection(decisions.ChangeRequest):
    reason: str = Field(..., description="Why the bill is to be corrected, in one or two lines. Required.")
    summary: str = Field("", description="The few lines of summary for billing staff. May be left empty.")
    drafted_by: str = Field("agent", description="Who wrote the draft. Free text.")


class CorrectionApproval(NamedChange):
    approved_by: str = decisions.staff_field("the billing officer or the billing manager who approves", KEY)
    draft_version: int = Field(..., ge=1, description="The version of the saved draft corrected bill to approve. Required.")
    note: str | None = NOTE


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The customer system of the simulated utility. It holds the customers; their accounts, each on a usage point of the "
        "network model; the bills, each with its lines, its total and the two reads it was made from (actual or estimated), "
        "which the meter system also holds; the payments; the tariffs and service terms as fourteen numbered sections TS-1 to "
        "TS-14; the payment arrangement requests; the arrangement policy PA-1 to PA-6; and the hardship register. For a bill it "
        "works out the comparison with the bill before and the bill of the same period a year before, the use the estimated "
        "bills missed, the split of a period across a change of rate, and the meter's flags from the meter system. For an "
        "arrangement request it works out the balance and how long each part has been owed, the missed payments and broken "
        "arrangements of the last 12 months, each policy rule with a sentence, and the instalment options. A bill explanation "
        "and an arrangement assessment are saved as drafts, and so is a corrected bill that the system works out from the "
        "meter system's reads. A change is made in the name of a member of staff, and never of an agent: deciding an "
        "arrangement request, recording a payment and approving a corrected bill. The rules for deciding say "
        "who may make them. No operation waives a fee, gives a credit of its own or disconnects anyone."
        + customer_disconnection.ABOUT))
    st = ctx.store

    def d() -> dict:
        return st.data

    today = st.settings.utility_today
    today_iso = today.isoformat()

    bill_p = Path(..., description="The bill's id, for example BIL-5101.")
    acc_p = Path(..., description="The account's id, for example ACC-3001.")
    par_p = Path(..., description="The arrangement request's id, for example PAR-7101.")

    def one(record_set: str, kind: str, ident: str, hint: str) -> dict:
        rec = d().get(record_set, {}).get(ident.strip().upper())
        if rec is None:
            raise not_found(kind, ident, hint)
        return rec

    def bill_or_404(bid):
        return one("cu_bills", "bill", bid, "The customer system holds no bill with that id. Nothing else was looked up and "
                                            "nothing was saved.")

    def request_or_404(rid):
        return one("cu_arrangement_requests", "arrangement request", rid, "The customer system holds no payment arrangement "
                                                                          "request with that id. Nothing else was looked up and "
                                                                          "nothing was saved.")

    def strip(rec: dict, drafts: str, label: str) -> dict:
        on_file = {label: len(rec.get(drafts, []))}
        if rec.get("correction_drafts"):
            on_file["bill_corrections"] = len(rec["correction_drafts"])
        return {**{k: v for k, v in rec.items() if k not in (drafts, "correction_drafts")}, "drafts_on_file": on_file}

    # ------------------------------------------------------------ money on a bill
    def payments_of(acc: str) -> list[dict]:
        return sorted((p for p in d().get("cu_payments", {}).values() if p["account_id"] == acc),
                      key=lambda p: (p["paid_on"], p["id"]))

    def paid_on(b: dict, by: str | None = None) -> float:
        return _m(sum(_d(p["amount_usd"]) for p in d().get("cu_payments", {}).values()
                      if p["bill_id"] == b["id"] and (by is None or p["paid_on"] <= by)))

    def outstanding(b: dict) -> float:
        return _m(_d(b["total_usd"]) - _d(paid_on(b)))

    def bills_of(acc: str) -> list[dict]:
        return sorted((b for b in d().get("cu_bills", {}).values() if b["account_id"] == acc), key=lambda b: (b["period_start"], b["id"]))

    def brief(b: dict) -> dict:
        out = outstanding(b)
        return {"id": b["id"], "period_start": b["period_start"], "period_end": b["period_end"], "issued_on": b["issued_on"],
                "due_on": b["due_on"], "total_usd": b["total_usd"], "paid_usd": paid_on(b), "outstanding_usd": out,
                "standing": "paid" if out <= 0 else ("part paid" if paid_on(b) > 0 else "not paid")}

    # ------------------------------------------------------------ the comparison
    def summary_of(b: dict) -> dict:
        days = days_between(b["period_start"], b["period_end"])
        by_charge: dict = {}
        for line in b["lines"]:
            by_charge[line["charge"]] = _m(_d(by_charge.get(line["charge"], 0)) + _d(line["amount_usd"]))
        return {"id": b["id"], "period_start": b["period_start"], "period_end": b["period_end"],
                "period_written": f"{long_date(b['period_start'])} to {long_date(b['period_end'])}", "days": days,
                "consumption": b["consumption"], "unit": b["unit"],
                "daily_average": round(b["consumption"] / days, 2) if days else None,
                "total_usd": b["total_usd"], "lines": b["lines"], "amount_by_charge": by_charge,
                "opening_read": b["reads"]["opening"], "closing_read": b["reads"]["closing"],
                "reads_sentence": (f"Opening read {b['reads']['opening']['value']:,} on {long_date(b['reads']['opening']['read_on'])} "
                                   f"({b['reads']['opening']['kind']}); closing read {b['reads']['closing']['value']:,} on "
                                   f"{long_date(b['reads']['closing']['read_on'])} ({b['reads']['closing']['kind']}).")}

    def previous_of(b: dict) -> dict | None:
        earlier = [x for x in bills_of(b["account_id"]) if x["period_end"] <= b["period_start"] and x["id"] != b["id"]]
        return earlier[-1] if earlier else None

    def year_before_of(b: dict) -> dict | None:
        start = date.fromisoformat(b["period_start"])
        try:
            target = start.replace(year=start.year - 1)
        except ValueError:
            target = start.replace(year=start.year - 1, day=28)
        near = [(abs((date.fromisoformat(x["period_start"]) - target).days), x["period_start"], x) for x in bills_of(b["account_id"])
                if x["id"] != b["id"] and x["period_end"] <= b["period_start"]]
        near = [n for n in near if n[0] <= 31]
        return min(near, key=lambda n: (n[0], n[1]))[2] if near else None

    def against(this: dict, then: dict | None, label: str) -> dict:
        if then is None:
            return {"bill": None, "sentence": f"The customer system holds no bill for {label}: the change cannot be told."}
        a, b = summary_of(this), summary_of(then)
        change = _m(_d(a["total_usd"]) - _d(b["total_usd"]))
        lines = []
        for charge in list(dict.fromkeys(list(a["amount_by_charge"]) + list(b["amount_by_charge"]))):
            x, y = a["amount_by_charge"].get(charge, 0.0), b["amount_by_charge"].get(charge, 0.0)
            diff = _m(_d(x) - _d(y))
            lines.append({"charge": charge, "this_bill_usd": x, "that_bill_usd": y, "change_usd": diff, "change_percent": _pct(diff, y),
                          "sentence": f"{charge.capitalize()}: {usd(x)} against {usd(y)}, {_signed_usd(diff)} ({_signed_pct(_pct(diff, y))})."})
        cons = a["consumption"] - b["consumption"]
        avg_change = (round(a["daily_average"] - b["daily_average"], 2)
                      if a["daily_average"] is not None and b["daily_average"] is not None else None)
        ratio = round(a["consumption"] / b["consumption"], 1) if b["consumption"] else None
        return {"bill": b, "total_change_usd": change, "total_change_percent": _pct(change, b["total_usd"]),
                "days_change": a["days"] - b["days"], "consumption_change": cons, "consumption_change_percent": _pct(cons, b["consumption"]),
                "consumption_times": ratio, "daily_average_change": avg_change,
                "daily_average_change_percent": _pct(avg_change, b["daily_average"]) if avg_change is not None else None,
                "lines": lines,
                "sentence": (f"{this['id']} is {usd(a['total_usd'])} for {a['days']} days against {usd(b['total_usd'])} for "
                             f"{b['days']} days on {then['id']} ({label}): {_signed_usd(change)} "
                             f"({_signed_pct(_pct(change, b['total_usd']))}). Use {_units(a['consumption'], a['unit'])} against "
                             f"{_units(b['consumption'], b['unit'])}" + (f", {ratio} times" if ratio is not None else "") +
                             f"; daily average {a['daily_average']} against {b['daily_average']} {a['unit'] if a['unit'] == 'kWh' else a['unit'] + 's'} "
                             f"a day ({_signed_pct(_pct(avg_change, b['daily_average']) if avg_change is not None else None)}).")}

    def catch_up_of(b: dict) -> dict:
        """The use the estimated bills before this one missed, which this bill's actual closing read catches up."""
        closing, opening = b["reads"]["closing"], b["reads"]["opening"]
        if closing["kind"] == "estimated":
            return {"applies": False, "closing_estimated": True,
                    "sentence": f"{b['id']} was made from an estimated closing read. The next actual read corrects it (TS-6)."}
        if opening["kind"] == "actual":
            return {"applies": False, "closing_estimated": False,
                    "sentence": f"Both reads of {b['id']} are actual: no estimate was used."}
        chain, cur = [], b
        while True:
            prev = previous_of(cur)
            if prev is None or prev["reads"]["closing"]["kind"] != "estimated":
                break
            chain.insert(0, prev)
            if prev["reads"]["opening"]["kind"] == "actual":
                break
            cur = prev
        if not chain or chain[0]["reads"]["opening"]["kind"] != "actual":
            return {"applies": False, "closing_estimated": False,
                    "sentence": f"The opening read of {b['id']} is estimated and the last actual read before it is not held: the "
                                "use the estimates missed cannot be told."}
        last = chain[0]["reads"]["opening"]
        span = days_between(last["read_on"], closing["read_on"])
        use = closing["value"] - last["value"]
        days = days_between(b["period_start"], b["period_end"])
        est_days = span - days
        billed = sum(x["consumption"] for x in chain)
        at_avg = int((_d(use) * days / span).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        catch = b["consumption"] - at_avg
        rate = next((ln["rate_usd"] for ln in b["lines"] if ln["charge"] != "supply charge"), None)
        unit = b["unit"]
        return {"applies": True, "closing_estimated": False, "estimated_bills": [x["id"] for x in chain],
                "last_actual_read": last, "days_since_last_actual_read": span, "use_since_last_actual_read": use,
                "daily_average_since_last_actual_read": round(use / span, 2), "estimated_days": est_days,
                "billed_on_estimates": billed, "use_of_this_period_at_that_average": at_avg, "catch_up": catch,
                "catch_up_usd_at_the_rate": _m(_d(catch) * _d(rate)) if rate is not None else None,
                "daily_average_without_the_catch_up": round(at_avg / days, 2) if days else None,
                "sentence": (f"The {_plural(len(chain), 'bill', 'bills')} before {b['id']} ({_join(x['id'] for x in chain)}) "
                             f"{'was' if len(chain) == 1 else 'were'} made from estimated "
                             f"reads and charged {_units(billed, unit)} for {est_days} days. The actual closing read "
                             f"{closing['value']:,} of {long_date(closing['read_on'])} against the last actual read {last['value']:,} "
                             f"of {long_date(last['read_on'])} shows {_units(use, unit)} in {span} days, "
                             f"{round(use / span, 2)} {unit if unit == 'kWh' else unit + 's'} a day. At that average the {days} days of {b['id']} used "
                             f"{_units(at_avg, unit)}; the other {_units(catch, unit)} on {b['id']} is use the estimated bills "
                             f"missed, {usd(_m(_d(catch) * _d(rate)))} at {rate_text(rate)} a {unit}.")}

    def rates_of(b: dict) -> dict:
        section = d().get("cu_tariff_sections", {}).get(b["tariff_section_id"], {})
        rates = section.get("rates", [])
        inside = [r for r in rates if r.get("from") and b["period_start"] < r["from"] < b["period_end"]]
        split = [ln for ln in b["lines"] if ln.get("days_at_this_rate") is not None and len(
            [x for x in b["lines"] if x["charge"] == ln["charge"]]) > 1]
        effect = None
        sentence = f"No rate of {b['tariff_section_id']} changed inside the period of {b['id']}."
        if inside and split:
            old = next((r for r in rates if r["charge"] == inside[0]["charge"] and r.get("until")
                        and r["until"] < inside[0]["from"]), None)
            after = [ln for ln in split if ln.get("rate_from") == inside[0]["from"]]
            if old and after:
                q = sum(ln["quantity"] for ln in after)
                effect = {"units_at_the_new_rate": q, "old_rate_usd": old["usd"], "new_rate_usd": inside[0]["usd"],
                          "added_by_the_change_usd": _m(_d(q) * (_d(inside[0]["usd"]) - _d(old["usd"]))),
                          "this_use_at_the_old_rate_usd": _m(_d(b["consumption"]) * _d(old["usd"]))}
                parts = "; ".join(f"{_plural(ln['days_at_this_rate'], 'day', 'days')}, {_units(ln['quantity'], ln['unit'])} at {usd(ln['rate_usd'])}, "
                                  f"{usd(ln['amount_usd'])}" for ln in split)
                sentence = (f"The {inside[0]['charge']} rate of {b['tariff_section_id']} changed on {long_date(inside[0]['from'])} "
                            f"from {usd(old['usd'])} to {usd(inside[0]['usd'])} a {inside[0]['unit']}, inside the period. The "
                            f"system shares the use by days: {parts}. The change adds {usd(effect['added_by_the_change_usd'])} "
                            f"to {b['id']}: the same use all at the old rate would have been "
                            f"{usd(effect['this_use_at_the_old_rate_usd'])}.")
        return {"tariff_section_id": b["tariff_section_id"], "title": section.get("title"), "rates_in_force": rates,
                "changes_inside_the_period": inside, "split_of_the_period": split, "effect_of_the_change": effect,
                "sentence": sentence}

    def meter_flags(b: dict) -> dict:
        meter = b["meter_id"]
        events = sorted((e for e in d().get("md_events", {}).values() if e["meter_id"] == meter
                         and b["period_start"] <= e["at"][:10] < b["period_end"]), key=lambda e: (e["at"], e["id"]))
        flow_days = sorted({e["at"][:10] for e in events if e["kind"] == "continuous flow"})
        differ = []
        held = bool(d().get("md_reads"))
        for side in ("opening", "closing"):
            br = b["reads"][side]
            mr = d().get("md_reads", {}).get(br.get("read_id", ""), {})
            if mr and mr.get("value") != br["value"]:
                differ.append({"read": side, "read_on": br["read_on"], "bill_says": br["value"], "meter_system_holds": mr["value"],
                               "meter_read_id": mr["id"], "meter_read_source": mr.get("source"),
                               "difference": br["value"] - mr["value"]})
        parts = []
        if flow_days:
            parts.append(f"{meter} recorded continuous flow over 24 hours on {len(flow_days)} days of the period, from "
                         f"{long_date(flow_days[0])} to {long_date(flow_days[-1])}.")
        for x in differ:
            parts.append(f"{b['id']} gives its {x['read']} read as {x['bill_says']:,} on {long_date(x['read_on'])}; the meter system "
                         f"holds {x['meter_system_holds']:,} for the same day ({x['meter_read_id']}, {x['meter_read_source']}), "
                         f"{abs(x['difference']):,} {'lower' if x['difference'] > 0 else 'higher'}.")
        if not held:
            parts.append("The meter system holds no reads: whether its reads match the bill's cannot be told.")
        if not parts:
            parts.append(f"The meter system holds no continuous flow from {meter} in the period, and its reads match the bill's.")
        return {"meter_id": meter, "events_in_the_period": events, "continuous_flow_days": len(flow_days),
                "continuous_flow_first": flow_days[0] if flow_days else None, "continuous_flow_last": flow_days[-1] if flow_days else None,
                "reads_that_differ": differ, "sentence": " ".join(parts)}

    def comparison(b: dict) -> dict:
        this = summary_of(b)
        prev, year = previous_of(b), year_before_of(b)
        vs_prev, vs_year = against(b, prev, "the bill before"), against(b, year, "the same period a year before")
        catch, rates, flags = catch_up_of(b), rates_of(b), meter_flags(b)
        unit = b["unit"] if b["unit"] == "kWh" else b["unit"] + "s"
        points = []
        if prev:
            p = summary_of(prev)
            extra = this["days"] - p["days"]
            supply = next((ln for ln in vs_prev["lines"] if ln["charge"] == "supply charge"), None)
            points.append({"what_changed": "days in the period", "standing": "explained", "sentence": (
                f"{this['days']} days against {p['days']} on {prev['id']}" + (f": {_plural(abs(extra), 'day', 'days')} {'more' if extra > 0 else 'fewer'}" if extra else ": the same length")
                + (f"; the supply charge is {usd(supply['this_bill_usd'])} against {usd(supply['that_bill_usd'])}." if supply else "."))})
        if catch.get("closing_estimated"):
            points.append({"what_changed": "the reads", "standing": "worth a look", "sentence": catch["sentence"]})
        else:
            points.append({"what_changed": "the reads", "standing": "explained" if catch["applies"] or "Both reads" in catch["sentence"]
                           else "cannot be told", "sentence": catch["sentence"]})
        # the use
        disagree = bool(flags["reads_that_differ"])
        if disagree and prev:
            x = flags["reads_that_differ"][-1]
            meter_use = b["consumption"] - x["difference"]
            p_use = prev["consumption"]
            points.append({"what_changed": "the use", "standing": "disagree", "sentence": (
                f"By the bill's reads the use is {_units(b['consumption'], b['unit'])}, {_signed_pct(_pct(b['consumption'] - p_use, p_use))} "
                f"on {prev['id']}; by the meter system's read for the same day it is {_units(meter_use, b['unit'])}, "
                f"{_signed_pct(_pct(meter_use - p_use, p_use))}. The difference is {_units(x['difference'], b['unit'])}.")})
        elif flags["continuous_flow_days"] and prev:
            points.append({"what_changed": "the use", "standing": "worth a look", "sentence": (
                f"Use {_units(b['consumption'], b['unit'])} against {_units(prev['consumption'], prev['unit'])} on {prev['id']}, "
                f"{vs_prev['consumption_times']} times, while the meter recorded continuous flow on {flags['continuous_flow_days']} "
                f"days of the period. The records name no cause.")})
        elif catch["applies"]:
            base = vs_year["bill"] if year else None
            points.append({"what_changed": "the use", "standing": "explained", "sentence": (
                f"Use {_units(b['consumption'], b['unit'])}, of which {_units(catch['catch_up'], b['unit'])} is the catch-up. Without it "
                f"the daily average is {catch['daily_average_without_the_catch_up']} {unit} a day"
                + (f", against {base['daily_average']} a day on {year['id']}, the same period a year before "
                   f"({_signed_pct(_pct(round(catch['daily_average_without_the_catch_up'] - base['daily_average'], 2), base['daily_average']))})."
                   if base else "."))})
        elif prev:
            moved = vs_prev["daily_average_change_percent"]
            same = moved is not None and abs(moved) <= ABOUT_THE_SAME
            points.append({"what_changed": "the use", "standing": "explained" if same else "worth a look", "sentence": (
                f"Daily average {this['daily_average']} {unit} a day against {vs_prev['bill']['daily_average']} on {prev['id']} "
                f"({_signed_pct(moved)}): " + ("about the same." if same else "the records show no reason for the change."))})
        else:
            points.append({"what_changed": "the use", "standing": "cannot be told",
                           "sentence": f"The customer system holds no bill before {b['id']}: the change in use cannot be told."})
        points.append({"what_changed": "the rates", "standing": "explained", "sentence": rates["sentence"]})
        points.append({"what_changed": "the meter", "standing": "disagree" if disagree else
                       ("worth a look" if flags["continuous_flow_days"] else "explained"), "sentence": flags["sentence"]})
        if year:
            y = vs_year["bill"]
            own = catch["daily_average_without_the_catch_up"] if catch["applies"] else this["daily_average"]
            moved = _pct(round(own - y["daily_average"], 2), y["daily_average"])
            if disagree:
                x = flags["reads_that_differ"][-1]
                meter_avg = round((b["consumption"] - x["difference"]) / this["days"], 2)
                standing = "disagree"
                said = (f"Daily average a year before on {year['id']}: {y['daily_average']} {unit} a day. By the bill's reads "
                        f"{this['daily_average']} ({_signed_pct(_pct(round(this['daily_average'] - y['daily_average'], 2), y['daily_average']))}); "
                        f"by the meter system's read {meter_avg} ({_signed_pct(_pct(round(meter_avg - y['daily_average'], 2), y['daily_average']))}).")
            else:
                same = moved is not None and abs(moved) <= ABOUT_THE_SAME
                standing = "explained" if same and not flags["continuous_flow_days"] else "worth a look"
                said = (f"Daily average {own} {unit} a day" + (" without the catch-up" if catch["applies"] else "")
                        + f" against {y['daily_average']} on {year['id']}, {y['period_written']} ({_signed_pct(moved)}): "
                        + ("about the same." if same else "not the same."))
            points.append({"what_changed": "the same period a year before", "standing": standing, "sentence": said})
        else:
            points.append({"what_changed": "the same period a year before", "standing": "cannot be told",
                           "sentence": "The customer system holds no bill for the same period a year before: this point cannot be "
                                       "told, and that alone does not leave the bill unexplained."})
        # No bill a year before is held: that point cannot be told, and that alone leaves the bill no less explained.
        no_year = not year
        counted = [p for p in points if not (no_year and p["what_changed"] == "the same period a year before")]
        not_explained = [p["what_changed"] for p in counted if p["standing"] != "explained"]
        standings = {p["standing"] for p in counted}
        overall = next((w for w in ("disagree", "worth a look", "cannot be told") if w in standings), "explained")
        year_note = (" No bill of the same period a year before is held: that point cannot be told, and that alone does not "
                     "leave the bill unexplained." if no_year else "")
        return {"this_bill": this, "against_the_bill_before": vs_prev, "against_the_same_period_a_year_before": vs_year,
                "estimated_reads": catch, "rates": rates, "meter_flags": flags, "points_worked_out": points,
                "overall_standing": overall,
                "points_sentence": (f"Points that are not explained: {_join(not_explained)}. Overall: {overall}." if not_explained
                                    else "Every point the system checks is explained. Overall: explained.") + year_note}

    # ------------------------------------------------------------ the arrangement measure
    def arrangement_in_place(acc: str) -> dict | None:
        return next((a for a in d().get("cu_accounts", {}).get(acc, {}).get("arrangements", []) if a["outcome"] == "in place"), None)

    def life_support_of(acc: dict) -> list[dict]:
        ups = d().get("nw_usage_points", {})
        return [{"usage_point_id": u, "premises": ups[u]["premises"]} for u in acc.get("usage_point_ids", [])
                if ups.get(u, {}).get("life_support_registered")]

    def hardship_of(cid: str) -> dict | None:
        return next((h for h in d().get("cu_hardship_register", {}).values() if h["customer_id"] == cid), None)

    def instalments(balance: float, n: int, first_on: str, fee: float | None) -> dict:
        regular = float((_d(balance) / n).quantize(Decimal("0.01"), rounding=ROUND_DOWN))
        last = _m(_d(balance) - _d(regular) * (n - 1))
        first_amount = _m(_d(regular) + _d(fee or 0)) if n > 1 else _m(_d(last) + _d(fee or 0))
        last_on = (date.fromisoformat(first_on) + timedelta(days=14 * (n - 1))).isoformat()
        fee_text = (f" The first instalment adds the arrangement fee of {usd(fee)}: {usd(first_amount)}." if fee else "")
        return {"instalments": n, "frequency": "fortnightly", "regular_instalment_usd": regular, "last_instalment_usd": last,
                "first_instalment_usd": first_amount, "fee_usd": fee, "first_on": first_on, "last_on": last_on,
                "total_usd": _m(_d(balance) + _d(fee or 0)),
                "sentence": (f"{n} fortnightly instalments: {n - 1} of {usd(regular)} and a last of {usd(last)}, from "
                             f"{long_date(first_on)} to {long_date(last_on)}." + fee_text)}

    def assessment(r: dict) -> dict:
        acc = d().get("cu_accounts", {}).get(r["account_id"], {})
        cid = acc.get("customer_id") or r.get("customer_id")
        customer = d().get("cu_customers", {}).get(cid, {})
        start = twelve_months_before(today).isoformat()
        bills = bills_of(r["account_id"])
        owed = []
        for b in bills:
            out = outstanding(b)
            if out <= 0:
                continue
            past = max(0, days_between(b["due_on"], today_iso))
            owed.append({"bill_id": b["id"], "issued_on": b["issued_on"], "due_on": b["due_on"], "total_usd": b["total_usd"],
                         "paid_usd": paid_on(b), "outstanding_usd": out, "days_past_due": past,
                         "days_since_issued": days_between(b["issued_on"], today_iso),
                         "sentence": (f"{usd(out)} of {b['id']}, issued {long_date(b['issued_on'])}, due {long_date(b['due_on'])}: "
                                      + (f"{past} days past its due date." if past else "not yet due."))})
        balance = _m(sum(_d(o["outstanding_usd"]) for o in owed))
        missed = [b["id"] for b in bills if start <= b["due_on"] < today_iso and paid_on(b, b["due_on"]) < b["total_usd"]]
        pays = [p for p in payments_of(r["account_id"]) if p["paid_on"] >= start]
        arrs = acc.get("arrangements", [])
        broken = [a for a in arrs if a["outcome"] == "broken" and start <= a["ended_on"] <= today_iso]
        broken_before = [a for a in arrs if a["outcome"] == "broken" and a["ended_on"] < start]
        entry = hardship_of(cid)
        notes = [n for n in acc.get("notes", []) if "hardship" in n.get("text", "").lower()]
        life = life_support_of(acc)
        policy = d().get("cu_arrangement_policy", {})
        fee_rate = next((x["usd"] for x in d().get("cu_tariff_sections", {}).get("TS-11", {}).get("rates", [])
                         if x["charge"] == "arrangement fee"), None)
        least = policy.get("PA-1", {}).get("figures", {}).get("least_balance_usd", 50.00)
        most = policy.get("PA-2", {}).get("figures", {}).get("most_instalments", 26)
        most_broken = policy.get("PA-3", {}).get("figures", {}).get("most_broken_in_12_months", 1)
        within = policy.get("PA-6", {}).get("figures", {}).get("first_instalment_within_days", 14)
        rules = []

        def rule(pid, standing, sentence, **measure):
            rules.append({"rule_id": pid, "title": policy.get(pid, {}).get("title"), "text": policy.get(pid, {}).get("text"),
                          "standing": standing, "sentence": sentence, "measure": measure})

        needed = balance >= least
        rule("PA-1", "met" if needed else "not met",
             (f"The balance is {usd(balance)}, {usd(least)} or more: it may be paid by arrangement."
              + (" A balance of exactly USD 50.00 counts as USD 50.00 or more." if balance == least else "")) if needed else
             f"The balance is {usd(balance)}, below {usd(least)}: no arrangement is needed.", balance_usd=balance, limit_usd=least)
        n, freq = r.get("instalments_asked"), r.get("frequency_asked")
        if freq and _flat(freq) != "fortnightly":
            rule("PA-2", "rules silent", f"The request asks for {n} {freq} instalments. The policy speaks only of fortnightly "
                                         f"instalments: it is silent on {freq} ones.", instalments_asked=n, frequency_asked=freq)
        elif n is None:
            rule("PA-2", "not stated", "The request does not say how many instalments the customer asks for. The policy allows "
                                       f"up to {most} fortnightly instalments.", instalments_asked=None, most=most)
        else:
            ok = n <= most
            rule("PA-2", "met" if ok else "not met", f"The request asks for {n} fortnightly instalments; the policy allows up to "
                                                     f"{most}." + ("" if ok else f" {n} is more than {most}."),
                 instalments_asked=n, most=most)
        rule("PA-3", "met" if len(broken) <= most_broken else "not met",
             (f"{_plural(len(broken), 'broken arrangement', 'broken arrangements')} in the last 12 months ({long_date(start)} to {long_date(today_iso)})"
              + (f": {_join(a['id'] + ', broken ' + long_date(a['ended_on']) for a in broken)}" if broken else "")
              + (f". No more than {most_broken} is allowed: met." if len(broken) <= most_broken else
                 f". Two or more go to a team leader: not met.")
              + (f" Broken before the 12 months and not counted: {_join(a['id'] + ', ' + long_date(a['ended_on']) for a in broken_before)}."
                 if broken_before else "")),
             broken_in_12_months=len(broken), most=most_broken)
        if entry:
            rule("PA-4", "met", f"{cid} is on the hardship register ({entry['id']}, entered {long_date(entry['entered_on'])}): refer "
                                "the customer to the hardship programme. The arrangement carries no arrangement fee.",
                 on_the_register=True, register_entry_id=entry["id"], account_notes=notes)
        elif notes:
            n0 = notes[0]
            rule("PA-4", "disagree", f"The account note of {long_time(n0['at'])} by {n0['by']} says: {n0['text']} The hardship "
                                     f"register holds no entry for {cid}. The two records disagree; each stands after its source.",
                 on_the_register=False, register_entry_id=None, account_notes=notes)
        else:
            rule("PA-4", "met", f"{cid} is not on the hardship register: PA-4 does not apply, and the arrangement fee of TS-11 "
                                f"({usd(fee_rate) if fee_rate is not None else 'not held'}) applies.",
                 on_the_register=False, register_entry_id=None, account_notes=[])
        warn = [x for x in acc.get("notes", []) if "disconnection warning" in x.get("text", "").lower()]
        pa5 = (f"{_join(x['usage_point_id'] + ' (' + x['premises'] + ')' for x in life)} "
               f"{'is' if len(life) == 1 else 'are'} registered for life support: no disconnection. " if life else
               "No usage point of the account is registered for life support. ")
        made = r.get("decision")
        if not made:
            pa5 += "While this request is being considered no one is disconnected."
        elif made["decision"] == "agreed":
            pa5 += "The request is agreed: while the arrangement is kept no one is disconnected (TS-12)."
        else:
            pa5 += "The request is declined and holds back no disconnection."
        if warn:
            pa5 += f" A disconnection warning was sent on {long_date(warn[0]['at'])}" + (
                "; it does not go ahead while the request is considered." if not made else
                "; it does not go ahead while the arrangement is kept." if made["decision"] == "agreed" else ".")
        rule("PA-5", "met", pa5, life_support=life, disconnection_warning=bool(warn))
        first = r.get("first_payment_asked_on")
        latest = (today + timedelta(days=within)).isoformat()
        if first:
            gap = days_between(today_iso, first)
            ok = 0 <= gap <= within
            rule("PA-6", "met" if ok else "not met",
                 f"The customer asks to pay the first instalment on {long_date(first)}, {gap} days after {long_date(today_iso)}, "
                 f"if the arrangement is agreed that day: " + (f"within {within} days" + (f" ({within} days exactly is within)." if gap == within else ".") if ok else
                                                                f"later than {within} days."),
                 first_asked_on=first, days_after_agreement=gap, within_days=within)
        else:
            rule("PA-6", "not stated", f"The request does not say when the first instalment is to be paid. Agreed on "
                                       f"{long_date(today_iso)}, it falls on {long_date(latest)} at the latest.",
                 first_asked_on=None, days_after_agreement=None, within_days=within)
        in_place = arrangement_in_place(r["account_id"])
        if made:
            options, opt_sentence = [], (f"No options: {r['id']} is already decided: {made['decision']}, by {made['name']} on "
                                         f"{long_date(made['on'])}.")
        elif in_place:
            options, opt_sentence = [], (f"No options: {r['account_id']} already has the arrangement {in_place['id']} in place, agreed "
                                         f"on {long_date(in_place['agreed_on'])}, for what it owes.")
        elif not needed:
            options, opt_sentence = [], f"No options: the balance of {usd(balance)} is below {usd(least)}, so no arrangement is needed (PA-1)."
        else:
            start_on = first if first and 0 <= days_between(today_iso, first) <= within else latest
            fee = 0.0 if entry else (None if notes else fee_rate)
            options = [instalments(balance, k, start_on, fee) for k in OPTION_COUNTS if k <= most]
            fee_said = ("No arrangement fee: the customer is on the hardship register (PA-4)." if entry else
                        f"The records disagree on hardship, so the options are shown without the fee of {usd(fee_rate)}; a "
                        "team leader decides." if notes else f"The arrangement fee of {usd(fee_rate)} (TS-11) is added to the first instalment.")
            opt_sentence = (f"Options for {usd(balance)}, the first instalment on {long_date(start_on)}: "
                            + " ".join(o["sentence"] for o in options) + f" The last instalment takes the rounding. {fee_said}")
        outside = [x["rule_id"] for x in rules if x["standing"] in ("not met", "disagree", "rules silent") and x["rule_id"] != "PA-1"]
        return {"account": {k: v for k, v in acc.items() if k not in ("arrangements", "notes")}, "customer": customer,
                "balance_usd": balance, "owed": owed,
                "balance_sentence": (f"{r['account_id']} owes {usd(balance)}: " + " ".join(o["sentence"] for o in owed)) if owed
                else f"{r['account_id']} owes nothing.",
                "twelve_months_from": start, "payments_in_the_last_12_months": pays, "missed_payments_in_the_last_12_months": len(missed),
                "bills_missed": missed,
                "missed_sentence": (f"{_plural(len(missed), 'bill', 'bills')} with a due date in the last 12 months "
                                    f"{'was' if len(missed) == 1 else 'were'} not paid in full by that "
                                    f"date: {_join(missed)}." if missed else "Every bill due in the last 12 months was paid in "
                                                                             "full by its due date."),
                "arrangements": arrs, "broken_arrangements_in_the_last_12_months": len(broken),
                "on_the_hardship_register": bool(entry), "hardship_register_entry": entry, "hardship_notes_on_the_account": notes,
                "life_support": life, "policy_rules": rules, "options": options, "options_sentence": opt_sentence,
                "rules_outside_the_policy": outside,
                "rules_sentence": ("Rules not met, in disagreement or silent: " + _join(f"{x['rule_id']} {x['standing']}" for x in rules
                                                                                       if x["standing"] != "met") + "."
                                   if any(x["standing"] != "met" for x in rules) else "Every policy rule is met.")}

    # ------------------------------------------------------------ what the changes rest on
    def balance_of(acc: str) -> float:
        return _m(sum(_d(outstanding(b)) for b in bills_of(acc)))

    def owed_text(amount: float) -> str:
        return usd(amount) if amount >= 0 else f"{usd(-amount)} in credit"

    def corrected(b: dict) -> tuple[dict | None, str]:
        """The bill as the meter system's reads make it, or None, and a sentence. The save and the approval both call it."""
        issued = b["reads"]
        held = {side: d().get("md_reads", {}).get(issued[side].get("read_id"), {}) for side in ("opening", "closing")}
        if "estimated" in (issued["closing"]["kind"], held["closing"].get("kind")):
            return None, (f"The closing read of {b['id']} is estimated. The next actual read puts an estimated read right on the bill "
                          "made from it (TS-6), so no corrected bill is drafted.")
        for side, read in held.items():
            if read.get("value") is None:
                return None, (f"The meter system holds no value for the {side} read of {b['id']}, so a corrected bill cannot be "
                              "worked out.")
        differ = meter_flags(b)["reads_that_differ"]
        if not differ:
            return None, f"The reads of {b['id']} are the reads the meter system holds, so there is nothing to correct."
        reads = {side: {**issued[side], "value": held[side]["value"], "kind": held[side]["kind"]} for side in issued}
        units = reads["closing"]["value"] - reads["opening"]["value"]
        lines = price_lines(d()["cu_tariff_sections"][b["tariff_section_id"]]["rates"], b["service"], b["period_start"],
                            b["period_end"], units)
        total = _m(sum(_d(ln["amount_usd"]) for ln in lines))
        change = _m(_d(total) - _d(b["total_usd"]))
        said = "; ".join(f"the {x['read']} read is {x['meter_system_holds']:,} in the meter system ({x['meter_read_id']}) and "
                         f"{x['bill_says']:,} on the bill" for x in differ)
        size = f"{usd(abs(change))} {'less' if change < 0 else 'more'} than" if change else "the same as"
        return ({"reads": reads, "consumption": units, "unit": b["unit"], "lines": lines, "total_usd": total,
                 "total_as_issued_usd": b["total_usd"], "difference_usd": change},
                f"{b['id']}: {said}. On the meter system's reads the use is {_units(units, b['unit'])} and the bill is {usd(total)}, "
                f"{size} the {usd(b['total_usd'])} issued.")

    # ------------------------------------------------------------ operations: customers and accounts
    @reg(app, "get", "/customers/{customer_id}", "get_customer", "Get one customer with their accounts",
         "Read one customer: id, name, kind (residential or business), how they like to be contacted, the date they became a "
         "customer, the postal address and the ids of their accounts. Under added_by_the_utility: each account with its usage "
         "point, service, premises, status and balance; the usage points registered for life support in the network model, each "
         "in a list of its own; whether the customer is on the hardship register, with the entry; and a sentence. It reads only. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_customer(customer_id: str = Path(..., description="The customer's id, for example CUS-2005.")):
        c = one("cu_customers", "customer", customer_id, "The customer system holds no customer with that id. Nothing else was "
                                                         "looked up.")
        accs = [d()["cu_accounts"][a] for a in c["account_ids"] if a in d().get("cu_accounts", {})]
        rows = [{"id": a["id"], "usage_point_ids": a["usage_point_ids"], "service": a["service"], "premises": a["premises"],
                 "status": a["status"], "balance_usd": balance_of(a["id"])} for a in accs]
        life = [x for a in accs for x in life_support_of(a)]
        entry = hardship_of(c["id"])
        return {**c, "added_by_the_utility": {
            "accounts": rows, "life_support": life, "on_the_hardship_register": bool(entry), "hardship_register_entry": entry,
            "sentence": (f"{c['id']} {c['name']} holds {_plural(len(rows), 'account', 'accounts')}: {_join(r['id'] + ' (' + r['service'] + ', ' + r['status'] + ')' for r in rows)}. "
                         + (f"Registered for life support: {_join(x['usage_point_id'] for x in life)}. " if life else "")
                         + ("On the hardship register." if entry else "Not on the hardship register."))}}

    @reg(app, "get", "/accounts/{account_id}", "get_account", "Get one account with its bills, payments and balance",
         "Read one account: id, customer, usage points, service, premises, tariff section, status (open or closed), the move-in "
         "and move-out dates, how often it is billed, the payment method, the notes care and billing wrote on it, and its "
         "payment arrangements with their outcome (completed, broken, or in place where it is being kept). Under "
         "added_by_the_utility: the customer; each usage point as the network model holds it, with its life-support registration; every bill, oldest first, with its period, "
         "total, what was paid and what is outstanding; every payment; the balance (the sum of what is outstanding); whether "
         "the customer is on the hardship register; and a sentence. It reads only and changes no balance. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_account(account_id: str = acc_p):
        a = one("cu_accounts", "account", account_id, "The customer system holds no account with that id. Nothing else was "
                                                      "looked up.")
        bills = [brief(b) for b in bills_of(a["id"])]
        balance = balance_of(a["id"])
        ups = d().get("nw_usage_points", {})
        entry = hardship_of(a["customer_id"])
        return {**a, "added_by_the_utility": {
            "customer": d().get("cu_customers", {}).get(a["customer_id"], {}),
            "usage_points": [ups.get(u, {}) for u in a["usage_point_ids"]], "life_support": life_support_of(a),
            "bills": bills, "payments": payments_of(a["id"]), "balance_usd": balance,
            "on_the_hardship_register": bool(entry),
            "sentence": (f"{a['id']} is the {a['status']} {a['service']} account of {a['customer_id']} at {a['premises']}, on "
                         f"{a['tariff_section_id']}. {_plural(len(bills), 'bill', 'bills')} held; balance {owed_text(balance)}.")}}

    @reg(app, "post", "/accounts/{account_id}/payments", "record_account_payment", "Record a payment on an account (change)",
         "Record a payment received on one account, in the name of a member of staff. This is a change for a named person and not "
         "for an agent, and no real money moves. The payment is set against the oldest bill first (TS-8), and what is left goes "
         "to the next: the ledger gets one row for each bill it reaches, all with the same receipt id, and the rows add up to the "
         "amount. The balance, the days past due and the options of an arrangement request follow, because the reads add up the "
         "ledger. The balance is the sum of the bills: an arrangement fee is not part of it, and a payment marks no instalment "
         "as paid. Refused with 404 for an account or a member of staff that is not held. Refused with 422 for an amount that is "
         "zero, negative, not a number or has more than two decimals, a day that is not a date of the calendar as YYYY-MM-DD, "
         "a method that is not one of the four, no staff id, and a field that is missing or not known. "
         "Refused with 409 when the day is after the utility date; when the person is neither a care agent nor a billing officer "
         "(AU-11); when a payment with the same "
         "reference is already recorded on any account; when no reference is given and the account already has a payment of the "
         "same amount, day and method, since only a reference tells the two apart; when the account owes nothing; when the amount "
         "is more than the balance (exactly the balance is taken); and when the payment was received before a bill it would "
         "reach was issued. After a refusal nothing is changed.")
    def record_account_payment(body: AccountPayment, account_id: str = acc_p):
        with st.lock:
            a = one("cu_accounts", "account", account_id, "The customer system holds no account with that id. Nothing was changed.")
            amount = _d(body.amount_usd)
            if amount <= 0 or amount.normalize().as_tuple().exponent < -2:
                raise decisions.refused(422, "A payment is an amount in USD of more than zero, with at most two decimals.")
            day = decisions.read_day(body.received_on, "The day the payment was received")
            if day > today_iso:
                raise decisions.refused(409, f"The payment cannot have been received on {long_date(day)}, after the utility date of "
                                             f"{long_date(today_iso)}.")
            reference = " ".join(decisions.written(body.reference).split())
            who = decisions.holder(st, body.received_by, ("billing officer", "care agent"))
            receipts: dict = {}
            for p in d()["cu_payments"].values():
                if reference and (p.get("reference") or "").casefold() == reference.casefold():
                    raise decisions.refused(409, f"A payment with the reference {reference} is already recorded on {p['account_id']}, "
                                                 f"received on {long_date(p['paid_on'])}. A payment is recorded once.")
                if p["account_id"] == a["id"] and (p["paid_on"], p["method"]) == (day, body.method):
                    key = p.get("receipt_id") or p["id"]
                    receipts[key] = receipts.get(key, Decimal(0)) + _d(p["amount_usd"])
            if not reference and amount in receipts.values():
                raise decisions.refused(409, f"{a['id']} already has a payment of {usd(amount)} by {body.method} received on "
                                             f"{long_date(day)}. If this is another one, give the reference that tells the two apart.")
            owed = [b for b in bills_of(a["id"]) if outstanding(b) > 0]
            balance = _m(sum(_d(outstanding(b)) for b in owed))
            if not owed:
                raise decisions.refused(409, f"{a['id']} owes nothing, so there is no bill to set a payment against.")
            if amount > _d(balance):
                raise decisions.refused(409, f"The payment of {usd(amount)} is more than the {usd(balance)} that {a['id']} owes. A "
                                             "payment is not more than the balance owed (AU-11).")
            left, shares = amount, []
            for b in owed:
                if left <= 0:
                    break
                if b["issued_on"] > day:
                    raise decisions.refused(409, f"The payment would reach {b['id']}, issued on {long_date(b['issued_on'])}, after "
                                                 f"the day it was received, {long_date(day)}.")
                share = min(left, _d(outstanding(b)))
                shares.append((b, share))
                left -= share
            receipt = f"RCP-{st.next_number('receipt', 6501)}"
            rows = []
            for b, share in shares:
                pid = st.next_free("payment", 6101, d()["cu_payments"], lambda k: f"PMT-{k}")
                rows.append({"id": pid, "account_id": a["id"], "bill_id": b["id"], "amount_usd": _m(share), "paid_on": day,
                             "method": body.method, "received_by": who["name"], "receipt_id": receipt,
                             "reference": reference or None, "recorded_by": dict(who), "note": decisions.written(body.note) or None})
                d()["cu_payments"][pid] = rows[-1]
            st.save()
            now_owed = balance_of(a["id"])
            return {"applied": True, "kind": "change", "account_id": a["id"],
                    "payment": {"receipt_id": receipt, "amount_usd": _m(amount), "received_on": day, "method": body.method,
                                "reference": reference or None, "recorded_by": who, "rows": rows},
                    "balance_before_usd": balance, "balance_usd": now_owed,
                    "message": f"{usd(amount)} is recorded on {a['id']} by {who['name']}: "
                               + _join(f"{usd(r['amount_usd'])} on {r['bill_id']}" for r in rows)
                               + f". The balance is {owed_text(now_owed)}. No real money moved."}

    @reg(app, "get", "/bills", "list_bills", "List bills",
         "List the bills the customer system holds, oldest first: id, account, period, issued and due dates, total, what was paid, "
         "what is outstanding and a standing (paid, part paid, not paid). One filter, optional: an account id. With no filter "
         "every bill is listed. A list that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_bills(account_id: str | None = Query(None, description="Only the bills of this account, for example ACC-3001.")):
        acc = (account_id or "").strip().upper()
        items = [{**brief(b), "account_id": b["account_id"]} for b in sorted(d().get("cu_bills", {}).values(),
                                                                              key=lambda b: (b["account_id"], b["period_start"]))
                 if not acc or b["account_id"] == acc]
        looked = f"account {acc}" if acc else "every bill"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items
                                        else f"Looked for: {looked}. The customer system holds no bill that matches."))

    @reg(app, "get", "/bills/{bill_id}", "get_bill", "Get one bill with its lines, its reads and its payments",
         "Read one bill as it was issued, or as billing staff corrected it: id, account, customer, usage point, meter, "
         "service, tariff section, the period (from the opening read date to the closing read date), issued and "
         "due dates, the two reads it was made from (each with its id in the meter system, date, value and kind: actual "
         "or estimated), the consumption and its unit, each line (charge, description, quantity, unit, rate, amount; a use line split by a change of rate gives the days at each rate), the total, "
         "and the enquiries care logged on it. A corrected bill also gives correction (who approved it, when and the difference) "
         "and as_issued (the reads, consumption, lines and total of the bill as first issued). Under added_by_the_utility: "
         "the days in the period, the payments against it, what was paid and what is outstanding. The "
         "comparison is a separate read. Saved explanations and draft corrected bills are not part of this read: drafts_on_file "
         "only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_bill(bill_id: str = bill_p):
        b = bill_or_404(bill_id)
        pays = [p for p in d().get("cu_payments", {}).values() if p["bill_id"] == b["id"]]
        return {**strip(b, "explanation_drafts", "bill_explanations"), "added_by_the_utility": {
            "days_in_the_period": days_between(b["period_start"], b["period_end"]), "payments": pays,
            "paid_usd": paid_on(b), "outstanding_usd": outstanding(b),
            "sentence": f"{b['id']}: {usd(b['total_usd'])} for {long_date(b['period_start'])} to {long_date(b['period_end'])}, "
                        + (f"{owed_text(outstanding(b))}" + ("." if outstanding(b) < 0 else " outstanding."))
                        + (f" Corrected from {usd(b['as_issued']['total_usd'])} on {long_date(b['correction']['on'])}, approved by "
                           f"{b['correction']['name']}." if b.get("correction") else "")}}

    @reg(app, "get", "/bills/{bill_id}/comparison", "get_bill_comparison",
         "Get one bill with the system's comparison against the bill before and a year before",
         "Read one bill and everything a high bill explanation needs, in one call. First the bill (as the read of the "
         "bill gives it). Then, under added_by_the_utility: this_bill, with the days in the period, the consumption, the daily "
         "average (consumption over days), the amount by charge and the two reads with their kind; against_the_bill_before and "
         "against_the_same_period_a_year_before (the bill of the same account whose period starts nearest a year before this "
         "one's start, within 31 days), each with that bill's own figures, the change of the total in USD and percent, the "
         "change in days, in consumption (and how many times), in the daily average, and each charge's change in USD and "
         "percent, or a sentence that no such bill is held and the change cannot be told; estimated_reads, which for a bill "
         "whose opening read was estimated and closing read actual works out the use the estimated bills missed (the use "
         "since the last actual read, its daily average, the use of this period at that average, the catch-up in units and in "
         "USD at the bill's rate, and the daily average without the catch-up), and otherwise says whether both reads are actual "
         "or the closing read was estimated; rates, the rates of the tariff section in force, any change of rate inside the "
         "period, the split of the period by days and what the change added; meter_flags, from the meter system: the meter's "
         "events in the period, the days with continuous flow over 24 hours with the first and last, and any read the meter "
         "system holds for the bill's read dates that differs from the bill's, with the difference; and points_worked_out, one "
         "entry each for days in the period, the reads, the use, the rates, the meter and the same period a year before, each "
         "with a standing in the words of the marks (explained, worth a look, disagree, cannot be told) and a sentence; then "
         "overall_standing, the first of disagree, worth a look and cannot be told that a point holds, else explained. Where no "
         "bill of the same period a year before is held, that point cannot be told and is left out of the overall standing: "
         "that alone does not leave a bill unexplained. A daily "
         "average that moved by 15 percent or less, exactly 15 included, is about the same. Percentages are rounded to one "
         "place. The read changes no bill and offers no credit. Saved explanations are not part of this read: drafts_on_file "
         "only counts them. An id the system does not hold answers 404 with the id written out.")
    def get_bill_comparison(bill_id: str = bill_p):
        b = bill_or_404(bill_id)
        return {**strip(b, "explanation_drafts", "bill_explanations"), "added_by_the_utility": comparison(b)}

    @reg(app, "get", "/bills/{bill_id}/explanations", "list_bill_explanations", "List the explanations saved on a bill",
         "Read every explanation saved on one bill, oldest first, each with its version number, who wrote it and when, its rows "
         "(number, what changed, what the records show, source, mark), the letter, the proposal and the summary. A saved "
         "explanation is a proposal for the care agent, not a fact of the bill. With none saved the list is empty and a sentence "
         "says so. An id the system does not hold answers 404 with the id written out.")
    def list_bill_explanations(bill_id: str = bill_p):
        b = bill_or_404(bill_id)
        items = b.get("explanation_drafts", [])
        return listing(items, bill_id=b["id"], sentence=(f"{_plural(len(items), 'saved explanation', 'saved explanations')} on {b['id']}." if items
                                                         else f"No explanation is saved on {b['id']}."))

    @reg(app, "post", "/bills/{bill_id}/explanations", "save_bill_explanation",
         "Save an explanation of a bill and the letter for the care agent (draft)",
         "Save the explanation of one bill: one row for each change, each with what the records show, the source and a mark "
         "(explained, worth a look, disagree, cannot be told), the letter to the customer, the proposal (for the care agent, the "
         "bill is explained; for the care agent, a point to check first; for billing staff, the records disagree) and an optional "
         "summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. It changes "
         "nothing else: the bill, its total and its reads stay as they were, no letter is sent and no credit is given. Refused "
         "with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent. An id the "
         "system does not hold answers 404 and nothing is saved.")
    def save_bill_explanation(body: BillExplanation, bill_id: str = bill_p):
        b = bill_or_404(bill_id)
        rows = [r.model_dump() for r in body.rows]
        for i, r in enumerate(rows, start=1):
            r["number"] = r["number"] or i
        v = st.add_draft(b, "explanation_drafts", {"bill_id": b["id"], "rows": rows, "letter": body.letter,
                                                   "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "bill_id": b["id"], "draft": v,
                "message": f"Explanation version {v['version']} is saved on {b['id']} as a draft. The bill is unchanged and no "
                           "letter was sent."}

    @reg(app, "get", "/bills/{bill_id}/corrections", "list_bill_corrections", "List the draft corrected bills saved on a bill",
         "Read every draft corrected bill saved on one bill, oldest first, each with its version number, who wrote it and when, "
         "the reason and the summary, and what the system worked out: the reads, the consumption, the lines, the total, the total "
         "as issued, the difference and a sentence. A draft changes no bill: billing staff approve it or leave it. With none "
         "saved the list is empty and a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_bill_corrections(bill_id: str = bill_p):
        b = bill_or_404(bill_id)
        items = b.get("correction_drafts", [])
        return listing(items, bill_id=b["id"], sentence=(
            f"{_plural(len(items), 'saved draft corrected bill', 'saved draft corrected bills')} on {b['id']}." if items
            else f"No draft corrected bill is saved on {b['id']}."))

    @reg(app, "post", "/bills/{bill_id}/corrections", "save_bill_correction", "Save a draft corrected bill (draft)",
         "Save a corrected bill as a draft for billing staff, for a bill whose read differs from the read the meter system holds "
         "for the same day. The caller gives the reason and no figure: the system takes the meter system's reads, works out the "
         "consumption, prices the lines from the tariff section and gives the total and the difference from the bill as issued. "
         "This is a draft: stored with who wrote it, a time and a version number, with earlier versions kept. The bill, its reads "
         "and the balance stay as they were. Refused with 404 for a bill that is not held. Refused with 422 when no reason is "
         "given: blanks are not a reason. Refused with 409 when the bill is already corrected; when its closing read is "
         "estimated, since the next actual read puts it right (TS-6); when the meter system holds no value for one of its reads; "
         "and when its reads are the reads the meter system holds. After a refusal nothing is saved.")
    def save_bill_correction(body: BillCorrection, bill_id: str = bill_p):
        with st.lock:
            b = bill_or_404(bill_id)
            reason = decisions.needed(body.reason, "A draft corrected bill needs a reason: say why the bill is to be corrected.",
                                      "Nothing was saved.")
            decisions.decided_once(b, "correction", "Nothing was saved.")
            figures, sentence = corrected(b)
            if figures is None:
                raise decisions.refused(409, sentence, "Nothing was saved.")
            v = st.add_draft(b, "correction_drafts", {"bill_id": b["id"], "reason": reason, "summary": body.summary, **figures,
                                                      "sentence": sentence}, body.drafted_by)
        return {"applied": True, "kind": "draft", "bill_id": b["id"], "draft": v,
                "message": f"Corrected bill version {v['version']} is saved on {b['id']} as a draft. {sentence} The bill is unchanged."}

    @reg(app, "post", "/bills/{bill_id}/corrections/approve", "approve_bill_correction", "Approve a corrected bill (change)",
         "Approve one saved draft corrected bill in the name of a member of staff. This is a change for a named person and not "
         "for an agent. The corrected reads, consumption, lines and total stand on the bill, the bill as first issued is kept "
         "beside them under as_issued, and the balance of the account follows. A billing officer approves a correction of up to "
         "USD 40.00, exactly 40.00 included, whether the bill becomes smaller or larger; the billing manager approves any (AU-4). "
         "No letter is sent and no money is paid back: where more was paid than the corrected bill, the account stands in credit. "
         "Refused with 404 for a bill or a member of staff that is not held. Refused with 422 when no staff id or no draft "
         "version is given, and for a field that is malformed or not known. Refused with 409 when the person is neither a "
         "billing officer nor the billing manager; when the bill is already corrected (AU-10); when no draft corrected bill has "
         "the version given; when the draft is not what the meter system's reads make of the bill at the approval; and when the "
         "correction is above the billing officer's limit. After a refusal nothing is changed.")
    def approve_bill_correction(body: CorrectionApproval, bill_id: str = bill_p):
        with st.lock:
            b = one("cu_bills", "bill", bill_id, "The customer system holds no bill with that id. Nothing was changed.")
            who = decisions.holder(st, body.approved_by, ("billing manager", "billing officer"))
            decisions.decided_once(b, "correction")
            draft = decisions.saved_draft(b, "correction_drafts", body.draft_version, "draft corrected bill")
            figures, sentence = corrected(b)
            if figures is None or any(draft[k] != figures[k] for k in figures):
                raise decisions.refused(409, f"Version {draft['version']} of the draft corrected bill does not match the reads the "
                                             f"meter system holds. {sentence}")
            limit = decisions.rule(st, "AU-4")["figure"]
            size = abs(figures["difference_usd"])
            if who["role"] != "billing manager" and size > limit:
                raise decisions.refused(409, f"The correction of {b['id']} is {usd(size)}, above the {usd(limit)} a billing officer "
                                             "approves. The billing manager approves it (AU-4).")
            made = {"decision": "corrected", **who, "draft_version": draft["version"], "reason": draft["reason"],
                    "difference_usd": figures["difference_usd"], "note": decisions.written(body.note) or None}
            b["as_issued"] = {k: b[k] for k in ("reads", "consumption", "lines", "total_usd")}
            b.update({k: copy.deepcopy(draft[k]) for k in ("reads", "consumption", "lines", "total_usd")})
            b["correction"] = made
            st.save()
            return {"applied": True, "kind": "change", "bill_id": b["id"], "correction": made, "bill": brief(b),
                    "message": f"{b['id']} is corrected from {usd(b['as_issued']['total_usd'])} to {usd(b['total_usd'])}, approved by "
                               f"{who['name']}. The balance of {b['account_id']} is {owed_text(balance_of(b['account_id']))}. "
                               "No letter was sent."}

    # ------------------------------------------------------------ operations: arrangements
    @reg(app, "get", "/arrangement-requests", "list_arrangement_requests", "List payment arrangement requests",
         "List the payment arrangement requests, by id: account, customer, when and how it was received, who logged it, what "
         "the customer said, the instalments and frequency asked, the first payment date asked (empty when not stated) and the "
         "status (being considered, agreed or declined). One filter, optional: a status. A decided request also gives its decision: "
         "who decided, on what day and with what grounds. It holds nothing worked out and no saved assessment: "
         "drafts_on_file only counts them. A list that finds nothing answers 200 with an empty list and a sentence.")
    def list_arrangement_requests(status: str | None = Query(None, description="Only requests with this status, for example "
                                                                                "being considered.")):
        want = _flat(status or "")
        items = [strip(r, "assessment_drafts", "arrangement_assessments")
                 for r in sorted(d().get("cu_arrangement_requests", {}).values(), key=lambda r: r["id"])
                 if not want or _flat(r["status"]) == want]
        looked = f"status {want}" if want else "every request"
        return listing(items, sentence=(f"Looked for: {looked}. Found {len(items)}." if items
                                        else f"Looked for: {looked}. The customer system holds no request that matches."))

    @reg(app, "get", "/arrangement-requests/{request_id}", "get_arrangement_request",
         "Get one payment arrangement request with the account measured against the policy",
         "Read one payment arrangement request, whole, in one call. First the request as logged: id, account, customer, when "
         "and how it was received, who logged it, what the customer said, the instalments and the frequency asked, the first "
         "payment date asked and the status (being considered, agreed or declined, a decided one with its decision). Then, under "
         "added_by_the_utility: the account and the customer; the balance (the "
         "sum of what is outstanding on its bills) and owed, each unpaid bill with what is outstanding, its issued and due "
         "dates, the days since it was issued and the days past its due date (0 when not yet due); the payments of the last 12 "
         "months (from the same date a year before the utility date, that day included); the count of missed payments (bills "
         "due in those 12 months and not paid in full by their due date) and the bills; the arrangements with their outcome "
         "and the count of broken arrangements in the 12 months; whether the customer is on the hardship register, with the "
         "entry, and any note on the account that speaks of hardship; the usage points registered for life support; "
         "policy_rules, one entry for each rule PA-1 to PA-6 with its text, a standing in the words of the marks (met, not met, "
         "not stated, disagree, rules silent), a sentence and the measure. PA-1: a balance of exactly USD 50.00 is met. PA-2: up "
         "to 26 fortnightly instalments, exactly 26 met; another frequency is rules silent. PA-3: one broken arrangement in "
         "the 12 months is met, two or more not met. PA-4: on the register is met, with the referral and no fee; a note that "
         "says hardship and no register entry is disagree; neither is met, and the fee applies. PA-5 is met and names each "
         "life-support usage point. PA-6: a first payment asked 14 days after the utility date, exactly 14 included, is met; "
         "none asked is not stated. Then options: for 6, 12 and 26 fortnightly instalments, each with the regular instalment "
         "(the balance divided and rounded down to the cent), the last instalment (which takes the rounding), the first "
         "instalment with the arrangement fee of TS-11 added where it applies, the fee, the dates of the first and last "
         "instalments and the total; no options when the balance is below USD 50.00, when the request is already decided "
         "or when the account already has an arrangement in place. The first instalment falls on the date the customer asked when "
         "that is within 14 days of the utility date, otherwise on the 14th day. The read agrees nothing, "
         "waives no fee and disconnects no one. Saved assessments are not part of this read: drafts_on_file only counts them. "
         "An id the system does not hold answers 404 with the id written out.")
    def get_arrangement_request(request_id: str = par_p):
        r = request_or_404(request_id)
        return {**strip(r, "assessment_drafts", "arrangement_assessments"), "added_by_the_utility": assessment(r)}

    @reg(app, "get", "/arrangement-requests/{request_id}/assessments", "list_arrangement_assessments",
         "List the assessments saved on an arrangement request",
         "Read every assessment saved on one request, oldest first, each with its version number, who wrote it and when, its "
         "rows (rule, what the account shows, source, mark), the options to offer, the proposal and the summary. A saved "
         "assessment is a proposal for the care agent, not an agreement. With none saved the list is empty and a sentence says "
         "so. An id the system does not hold answers 404 with the id written out.")
    def list_arrangement_assessments(request_id: str = par_p):
        r = request_or_404(request_id)
        items = r.get("assessment_drafts", [])
        return listing(items, request_id=r["id"], sentence=(f"{_plural(len(items), 'saved assessment', 'saved assessments')} on {r['id']}." if items
                                                            else f"No assessment is saved on {r['id']}."))

    @reg(app, "post", "/arrangement-requests/{request_id}/assessments", "save_arrangement_assessment",
         "Save an assessment of an arrangement request for the care agent (draft)",
         "Save the assessment of one payment arrangement request: one row for each policy rule, each with what the account "
         "shows, the source and a mark (met, not met, not stated, disagree, rules silent), the options to offer, the proposal "
         "(for the care agent to offer; for the team leader, outside the policy; for the care agent, no arrangement needed) and "
         "an optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier versions "
         "kept. It changes nothing else: the request stays being considered, no arrangement is agreed, no fee is waived and no "
         "one is disconnected. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, "
         "a rule is not PA-1 to PA-6 or has two rows, or no row is sent. Refused with 409, and nothing saved, when the request is already "
         "decided. An id the system does not hold answers 404 and nothing is saved.")
    def save_arrangement_assessment(body: ArrangementAssessment, request_id: str = par_p):
        r = request_or_404(request_id)
        rows = [x.model_dump() for x in body.rows]
        for x in rows:
            x["rule_id"] = x["rule_id"].strip().upper()
        bad = list(dict.fromkeys(x["rule_id"] for x in rows if x["rule_id"] not in d().get("cu_arrangement_policy", {})))
        if bad:
            raise HTTPException(422, f"The assessment names {_join(bad)}, which is not a policy rule. Use PA-1 to PA-6. Nothing was saved.")
        named = [x["rule_id"] for x in rows]
        twice = list(dict.fromkeys(x for x in named if named.count(x) > 1))
        if twice:
            raise HTTPException(422, f"The assessment has more than one row for {_join(twice)}. Each policy rule has one row. Nothing was saved.")
        decisions.decided_once(r, nothing="Nothing was saved.")
        v = st.add_draft(r, "assessment_drafts", {"request_id": r["id"], "rows": rows, "options_to_offer": body.options_to_offer,
                                                  "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": r["id"], "draft": v,
                "message": f"Assessment version {v['version']} is saved on {r['id']} as a draft. The request is still being "
                           "considered and nothing was agreed."}

    @reg(app, "post", "/arrangement-requests/{request_id}/decision", "decide_arrangement_request",
         "Agree or decline a payment arrangement request (change)",
         "Agree one payment arrangement request on one of the options the system works out for it, or decline it, in the name of "
         "a member of staff. This is a change for a named person and not for an agent. Agreeing writes the arrangement on the "
         "account with the system's own instalments, fee, first and last dates, and the request becomes agreed; declining makes "
         "it declined. The fee stands on the arrangement and is not part of the balance, which is the sum of the bills. "
         "Nothing is collected and no letter is sent. A care agent agrees a request when no policy rule is not met, "
         "in disagreement or silent (AU-3); a rule that is not stated, such as no first payment date, does not stand in the way, "
         "and the system's date is used. A team leader decides any other, with grounds, and every decline. Refused with 404 for "
         "a request or a member of staff that is not held. Refused with 422 when no staff id is given, when agreeing names no "
         "number of instalments, when declining names one or gives no grounds, when a team leader agrees a request outside the "
         "policy without grounds, and for a field that is missing, malformed or not known. Refused with 409 when the person is "
         "neither a care agent nor a team leader; when the request is already decided (AU-10); when no saved assessment has the "
         "version given; when a care agent declines, or agrees a request with a rule of PA-2 to PA-6 not met, in disagreement or "
         "silent; when anyone agrees a request with a balance below USD 50.00 (PA-1), a request of an account that already has an "
         "arrangement in place, or a request whose arrangement fee cannot be told because the records disagree on hardship; and "
         "when the number of instalments is not one of the options. After a refusal nothing is changed.")
    def decide_arrangement_request(body: ArrangementDecision, request_id: str = par_p):
        with st.lock:
            r = one("cu_arrangement_requests", "arrangement request", request_id,
                    "The customer system holds no payment arrangement request with that id. Nothing was changed.")
            agree, grounds = body.decision == "agree", decisions.written(body.grounds) or None
            if agree and body.instalments is None:
                raise decisions.refused(422, f"Agreeing {r['id']} needs the number of instalments, one of the options its read gives.")
            if not agree:
                if body.instalments is not None:
                    raise decisions.refused(422, "A decline names no number of instalments.")
                decisions.needed(grounds, "A decline needs grounds: say why the request is declined.")
            who = decisions.holder(st, body.decided_by, ("team leader", "care agent"))
            decisions.decided_once(r)
            decisions.saved_draft(r, "assessment_drafts", body.draft_version, "assessment")
            leader = who["role"] == "team leader"
            found = assessment(r)
            by_rule = {x["rule_id"]: x for x in found["policy_rules"]}
            made = {"decision": "agreed" if agree else "declined", **who, "grounds": grounds, "draft_version": body.draft_version,
                    "note": decisions.written(body.note) or None}
            if not agree:
                if not leader:
                    raise decisions.refused(409, f"{who['name']} ({who['staff_id']}) is a care agent. A care agent agrees a request "
                                                 "whose policy rules are each met or not stated, and a team leader decides any other, with "
                                                 "grounds (AU-3).")
                r["decision"], r["status"] = made, "declined"
                st.save()
                return {"applied": True, "kind": "change", "request_id": r["id"], "decision": made,
                        "message": f"{r['id']} is declined by {who['name']}. No arrangement was made and no letter was sent."}
            if by_rule["PA-1"]["standing"] != "met":
                raise decisions.refused(409, by_rule["PA-1"]["sentence"] + " The care agent agrees a date to pay instead (PA-1).")
            if arrangement_in_place(r["account_id"]):
                raise decisions.refused(409, found["options_sentence"])
            outside = found["rules_outside_the_policy"]
            if outside and not leader:
                raise decisions.refused(409, f"{r['id']} is outside the policy. "
                                        + " ".join(f"{x} {by_rule[x]['standing']}: {by_rule[x]['sentence']}" for x in outside)
                                        + " A team leader decides it, with grounds (AU-3).")
            if any(o["fee_usd"] is None for o in found["options"]):
                raise decisions.refused(409, by_rule["PA-4"]["sentence"] + " Until they agree, the arrangement fee cannot be told and no "
                                                                          "arrangement is agreed (PA-4, TS-11).")
            if outside:
                decisions.needed(grounds, f"{r['id']} is outside the policy ({_join(outside)}), and a team leader agrees it only with "
                                          "grounds (AU-3).")
            option = next((o for o in found["options"] if o["instalments"] == body.instalments), None)
            if option is None:
                raise decisions.refused(409, f"{body.instalments} instalments is not an option for {r['id']}. The options are "
                                             f"{_join(str(o['instalments']) for o in found['options'])} fortnightly instalments.")
            held = d()["cu_accounts"][r["account_id"]].setdefault("arrangements", [])
            taken, n = {a["id"] for a in held}, 1
            while f"ARR-{r['account_id'][4:]}-{n}" in taken:
                n += 1
            arrangement = {"id": f"ARR-{r['account_id'][4:]}-{n}", "agreed_on": who["on"], "instalments": option["instalments"],
                           "frequency": option["frequency"], "instalment_usd": option["regular_instalment_usd"], "outcome": "in place",
                           "ended_on": None, "note": f"Agreed on request {r['id']}.", "request_id": r["id"],
                           "first_instalment_usd": option["first_instalment_usd"], "last_instalment_usd": option["last_instalment_usd"],
                           "fee_usd": option["fee_usd"], "total_usd": option["total_usd"], "first_on": option["first_on"],
                           "last_on": option["last_on"]}
            made["arrangement_id"] = arrangement["id"]
            held.append(arrangement)
            r["decision"], r["status"] = made, "agreed"
            st.save()
            return {"applied": True, "kind": "change", "request_id": r["id"], "decision": made, "arrangement": arrangement,
                    "message": f"{r['id']} is agreed by {who['name']}. {arrangement['id']} is in place on {r['account_id']}: "
                               f"{option['sentence']} Nothing was collected and no letter was sent."}

    @reg(app, "get", "/arrangement-policy", "get_arrangement_policy", "Get the arrangement policy PA-1 to PA-6",
         "Read the arrangement policy: the rules PA-1 to PA-6 in order, each with its id, title, text and the figures the system "
         "measures against (the least balance, the most instalments and their frequency, the most broken arrangements in 12 "
         "months, the days within which the first instalment falls). The policy is these six rules and nothing else: a matter no "
         "rule speaks of is one the policy is silent on, and a team leader decides. It reads only.")
    def get_arrangement_policy():
        items = list(d().get("cu_arrangement_policy", {}).values())
        return listing(items, sentence=f"The arrangement policy is the {len(items)} rules {items[0]['id']} to {items[-1]['id']} "
                                       "and nothing else. A matter no rule speaks of is one the policy is silent on." if items else
                       "The customer system holds no arrangement policy.")

    # ------------------------------------------------------------ operations: tariffs and terms
    def section_hay(s: dict) -> set[str]:
        return {_stem(w) for w in _words(f"{s['title']} {s['text']} {s['applies_to']}")} | {s["id"].lower()}

    @reg(app, "get", "/tariff-sections", "search_tariff_sections", "Search the tariffs and service terms TS-1 to TS-14",
         "Search the utility's tariffs and service terms, fourteen numbered sections TS-1 to TS-14. With no words every section "
         "is returned, in order. With q, only the sections that hold any of the words sent, in the id, the title or the text; "
         "any word matches, never all of them, a plural matches its singular, and little words such as a, the and of are passed "
         "over. The sections that match most words come first, then by number. Each section gives its id, title, what it "
         "applies to (electricity, water, gas or all), its text in full, the rates it states as figures, and words_matched. The "
         "answer also gives words_no_section_holds, sections_held and a sentence. Words that match nothing answer 200 with an "
         "empty list and a sentence. The tariffs and terms are these fourteen sections and nothing else: a matter no section "
         "speaks of is one they do not say. A section is text: the system does not read it against a question, and where two "
         "sections state different figures both stand as they are.")
    def search_tariff_sections(q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to read "
                                                                        "every section.")):
        words = _search_words(q or "")
        stems = [_stem(w) for w in words]
        sections = sorted(d().get("cu_tariff_sections", {}).values(), key=lambda s: int(s["id"].split("-")[1]))
        items = []
        for s in sections:
            hay = section_hay(s)
            hit = [w for w, x in zip(words, stems) if x in hay or w in hay]
            if words and not hit:
                continue
            items.append({**s, "words_matched": hit})
        if words:
            items.sort(key=lambda s: (-len(s["words_matched"]), int(s["id"].split("-")[1])))
        none = [w for w, x in zip(words, stems) if not any(x in section_hay(s) or w in section_hay(s) for s in sections)]
        held = (f"The tariffs and terms are the {len(sections)} sections {sections[0]['id']} to {sections[-1]['id']} and nothing "
                "else." if sections else "The customer system holds no tariff section.")
        if not words:
            sentence = held
        elif items:
            sentence = (f"{len(items)} of {len(sections)} sections hold one or more of the words {', '.join(words)}. "
                        + (f"No section holds the {'word' if len(none) == 1 else 'words'} {', '.join(none)}. " if none else "") + held)
        else:
            sentence = f"No section holds any of the words {', '.join(words)}. " + held
        return listing(items, sections_held=len(sections), looked_for=", ".join(words) if words else "every section",
                       words_no_section_holds=none, sentence=sentence, what_the_sections_do_not_say=SILENCE)

    @reg(app, "get", "/tariff-sections/{section_id}", "get_tariff_section", "Get one tariff or service terms section",
         "Read one section of the tariffs and service terms by id, TS-1 to TS-14: its id, title, what it applies to "
         "(electricity, water, gas or all), its text in full and the rates it states as figures (charge, unit, amount in USD, "
         "and the dates a rate runs from and until, empty when open). A section is text: which section bears on a question is "
         "the reader's judgement, and where two sections state different figures both stand as they are. An id the system does "
         "not hold answers 404 with the id written out.")
    def get_tariff_section(section_id: str = Path(..., description="The section's id, for example TS-4.")):
        s = one("cu_tariff_sections", "tariff section", section_id, "The tariffs and terms are the sections TS-1 to TS-14 and "
                                                                    "nothing else. Nothing else was looked up.")
        return {**s, "added_by_the_utility": {"sentence": f"{s['id']} {s['title']}, for {s['applies_to'] if s['applies_to'] != 'all' else 'every service'}.",
                                              "what_the_sections_do_not_say": SILENCE}}

    decisions.rules_read(app, ctx, KEY)
    customer_disconnection.register(app, ctx)
    return app
