"""Procurement, part 2: the supplier desk.

Four agents read here. Supplier Onboarding Check (the onboarding rules OB-1 to OB-9), Supplier Performance Scorecard (SP-1
to SP-9, read from the payables purchase orders, goods receipts and invoices with the promised dates, the quantities
rejected and the returns procurement keeps beside them), Supplier Risk Review (SR-1 to SR-9, with the payables bank change
requests) and Catalogue Price Check (CP-1 to CP-9). For each case one read works out every rule; each review is saved as a
draft. Nothing here onboards or blocks a supplier, changes a vendor's status, terms or prices, raises a query or writes to
a supplier. register(app, ctx) adds the operations to the procurement app.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_registry import employee_of, named, vendor_of
from ..seed_procurement_suppliers import REQUIRED_DOCUMENTS, last_twelve_months
from .payables_shared import ending, masked, month_number
from .procurement_shared import (Author, NeededText,
                                 LIMIT_SENTENCE, amt, any_word, c, cents_of, clean_proposal, days_between, drafts_listing,
                                 first_that_applies, flat, found, join, long_date, long_time, looked_for, measure, money,
                                 money_c, pct_c, pct_words, plural, read_date, received_only, standings_sentence, upper,
                                 words, first_upper)

MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")

# ------------------------------------------------------------------ words of the area file
SOB_DRAFTS = {"review_drafts": "onboarding_reviews"}
SOB_MARK = Literal["met", "not met", "nothing found", "control point", "disagree", "rules silent"]
SOB_READY = "for the procurement lead, ready to decide"
SOB_BACK = "back to the supplier onboarding officer to complete the record"
SOB_CONTROL = "for the procurement lead, a control point first"
SOB_DISAGREE = "for the procurement lead, the records disagree"
SOB_SILENT = "for the procurement lead, the rules do not cover it"
SOB_PROPOSAL = Literal["for the procurement lead, ready to decide",
                       "back to the supplier onboarding officer to complete the record",
                       "for the procurement lead, a control point first", "for the procurement lead, the records disagree",
                       "for the procurement lead, the rules do not cover it"]

SCO_MARK = Literal["on target", "below target", "keep as approved", "review", "improvement plan", "nothing found",
                   "control point", "disagree", "rules silent"]
SCO_KEEP = "for the category manager, keep as approved"
SCO_REVIEW = "for the category manager, review with the supplier"
SCO_PLAN = "for the category manager, an improvement plan"
SCO_CONTROL = "for the category manager, a control point first"
SCO_DISAGREE = "for the category manager, the records disagree"
SCO_SILENT = "for the category manager, the rules do not cover it"
SCO_PROPOSAL = Literal["for the category manager, keep as approved", "for the category manager, review with the supplier",
                       "for the category manager, an improvement plan", "for the category manager, a control point first",
                       "for the category manager, the records disagree",
                       "for the category manager, the rules do not cover it"]
BANDS = {"keep as approved": ("keep as approved", SCO_KEEP), "review with the supplier": ("review", SCO_REVIEW),
         "an improvement plan": ("improvement plan", SCO_PLAN)}

SRR_MARK = Literal["act", "watch", "clear", "nothing found", "control point", "disagree", "rules silent"]
SRR_NONE = "for the procurement lead, no action"
SRR_WATCH = "for the procurement lead, watch"
SRR_ACT = "for the procurement lead, act now"
SRR_CONTROL = "for the procurement lead, a control point first"
SRR_DISAGREE = "for the procurement lead, the records disagree"
SRR_SILENT = "for the procurement lead, the rules do not cover it"
SRR_PROPOSAL = Literal["for the procurement lead, no action", "for the procurement lead, watch",
                       "for the procurement lead, act now", "for the procurement lead, a control point first",
                       "for the procurement lead, the records disagree", "for the procurement lead, the rules do not cover it"]
RISK_BANDS = {"no action": ("clear", SRR_NONE), "watch": ("watch", SRR_WATCH), "act now": ("act", SRR_ACT)}

CPC_MARK = Literal["within tolerance", "over tolerance", "expired", "not in catalogue", "control point", "disagree",
                   "rules silent"]
CPC_OK = "for the buyer, prices as contracted"
CPC_QUERY = "for the buyer, a price query for the supplier"
CPC_RENEW = "for the buyer, price lines to renew or add"
CPC_CONTROL = "for the buyer, a control point first"
CPC_DISAGREE = "for the buyer, the records disagree"
CPC_SILENT = "for the buyer, the rules do not cover it"
CPC_PROPOSAL = Literal["for the buyer, prices as contracted", "for the buyer, a price query for the supplier",
                       "for the buyer, price lines to renew or add", "for the buyer, a control point first",
                       "for the buyer, the records disagree", "for the buyer, the rules do not cover it"]

COVER_LIMIT = 100000000      # USD 1,000,000.00 in cents (OB-3)
EXPIRY_DAYS = 30             # OB-2
SCREENING_DAYS = 30          # OB-4
TARGETS = {"on_time": Decimal("95.0"), "accepted": Decimal("98.0"), "invoice_accuracy": Decimal("90.0")}
WEIGHTS = {"on_time": Decimal("0.4"), "accepted": Decimal("0.3"), "invoice_accuracy": Decimal("0.3")}
ACT_DAYS, WATCH_DAYS = 30, 60   # SR-1
SHARE_LIMIT = 700               # 70.0%, in tenths of a percent (SR-2)
CHANGE_DAYS = 90                # SR-3
INCIDENT_DAYS = 30              # SR-4
TOLERANCE = 1                   # CP-4, percent
RULES_HOLD_NOTHING = "the rules hold nothing on it"


# ------------------------------------------------------------------ request bodies
def _mark_validator(choices):
    def check(cls, value):
        return clean_proposal(value, choices)
    return field_validator("mark", mode="before")(classmethod(check))


class OnboardingRow(ForgivingModel):
    check: NeededText = Field(..., min_length=1, description=(
        "The check the row is about, in this order: Documents held, then one row per document with an expiry date (Expiry, "
        "tax registration certificate), Insurance cover, Screening record, Bank's letter, Account held elsewhere (one row, "
        "or one per record found), Declarations of interest (one row, or one per declaration found), Country. Never a "
        "hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with dates, days and amounts as the system gave them, and only the last four "
        "digits of any account. Where nothing was found, say so in plain words."))
    rule: str = Field("-", description="The rule, OB-1 to OB-9. A hyphen when there is none.")
    mark: SOB_MARK = Field(..., description="One of: met, not met, nothing found, control point, disagree, rules silent.")
    check_mark = _mark_validator(SOB_MARK.__args__)


class OnboardingReview(ForgivingModel):
    rows: list[OnboardingRow] = Field(..., min_length=1, description=(
        "One row each for the documents held, each document with an expiry date, the cover, the screening record, the "
        "bank's letter, the account held elsewhere, the declarations and the country."))
    proposal: SOB_PROPOSAL = Field(..., description=(
        "The first that applies: for the procurement lead, the rules do not cover it; for the procurement lead, the records "
        "disagree; for the procurement lead, a control point first; back to the supplier onboarding officer to complete the "
        "record; for the procurement lead, ready to decide. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the procurement lead. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, SOB_PROPOSAL.__args__)


class ScorecardRow(ForgivingModel):
    measure_or_check: NeededText = Field(..., min_length=1, description=(
        "The measure or check the row is about, in this order: On-time delivery, Quality, Invoice accuracy, Weighted "
        "score, Receipt check (one row, or one per receipt found), then one row for each disagreement or company change "
        "(Receipt date, GR-7249; Promised date moved, PO-7145 line 4). Never a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with the counts, rates and score as the system gave them. Where nothing was "
        "found, say so in plain words."))
    rule: str = Field("-", description="The rule, SP-1 to SP-9. A hyphen when there is none.")
    mark: SCO_MARK = Field(..., description=(
        "One of: on target, below target, keep as approved, review, improvement plan, nothing found, control point, "
        "disagree, rules silent."))
    check_mark = _mark_validator(SCO_MARK.__args__)


class Scorecard(ForgivingModel):
    quarter: str = Field("", description=(
        "The quarter scored, for example 2026-Q3. Empty, today or a hyphen is the last complete quarter."))
    rows: list[ScorecardRow] = Field(..., min_length=1, description=(
        "One row each for on-time delivery, quality, invoice accuracy and the weighted score, then the receipt check, then "
        "a row for each disagreement or company change."))
    proposal: SCO_PROPOSAL = Field(..., description=(
        "The first that applies: for the category manager, the rules do not cover it; for the category manager, the "
        "records disagree; for the category manager, a control point first; otherwise the band: for the category manager, "
        "keep as approved; for the category manager, review with the supplier; for the category manager, an improvement "
        "plan. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the category manager. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, SCO_PROPOSAL.__args__)


class RiskRow(ForgivingModel):
    risk_or_check: NeededText = Field(..., min_length=1, description=(
        "The risk or check the row is about, in this order: one row per certificate or insurance entry (Certificate or "
        "insurance, SRK-8301; or Certificates and insurance when none is held), Spend share, Changes (one row, or one per "
        "change found), Quality incidents (one row, or one per open incident), Rating, an entry of another kind (Other "
        "entry, SRK-8311), Bank change request (one row, or one per request open), and Band last. Never a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with dates, days, amounts and the share as the system gave them. Where "
        "nothing was found, say so in plain words."))
    rule: str = Field("-", description="The rule, SR-1 to SR-9. A hyphen when there is none.")
    mark: SRR_MARK = Field(..., description="One of: act, watch, clear, nothing found, control point, disagree, rules silent.")
    check_mark = _mark_validator(SRR_MARK.__args__)


class RiskReview(ForgivingModel):
    rows: list[RiskRow] = Field(..., min_length=1, description=(
        "One row per certificate or insurance entry, then the spend share, the changes, the quality incidents, the rating, "
        "any entry of another kind, the bank change request, and the band last."))
    proposal: SRR_PROPOSAL = Field(..., description=(
        "The first that applies: for the procurement lead, the rules do not cover it; for the procurement lead, the records "
        "disagree; for the procurement lead, a control point first; otherwise the band: for the procurement lead, act now; "
        "for the procurement lead, watch; for the procurement lead, no action. Send the words without the word Proposal "
        "in front."))
    summary: str = Field("", description="The few lines of summary for the procurement lead. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, SRR_PROPOSAL.__args__)


class PriceRow(ForgivingModel):
    line: NeededText = Field(..., min_length=1, description=(
        "The line the row is about, named by its purchase order or invoice and line (PO-7146 line 1, copier paper A4, "
        "box); a control point row names the price line (Control point, CPL-8509); the last row is Overcharge in the "
        "month. Never a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with prices, percentages and amounts as the system gave them. Where nothing "
        "was found, say so in plain words."))
    rule: str = Field("-", description="The rule, CP-1 to CP-9. A hyphen when there is none.")
    mark: CPC_MARK = Field(..., description=(
        "One of: within tolerance, over tolerance, expired, not in catalogue, control point, disagree, rules silent."))
    check_mark = _mark_validator(CPC_MARK.__args__)


class PriceCheck(ForgivingModel):
    month: str = Field("", description=(
        "The month checked, for example November 2026 or 2026-11. Empty, today or a hyphen is the current month; "
        "last month is the month before."))
    rows: list[PriceRow] = Field(..., min_length=1, description=(
        "One row for each line checked, a row of its own for each control point, and the month's overcharge last."))
    proposal: CPC_PROPOSAL = Field(..., description=(
        "The first that applies: for the buyer, the rules do not cover it; for the buyer, the records disagree; for the "
        "buyer, a control point first; for the buyer, a price query for the supplier; for the buyer, price lines to renew "
        "or add; for the buyer, prices as contracted. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the buyer. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, CPC_PROPOSAL.__args__)


# ------------------------------------------------------------------ small helpers
def norm(text) -> str:
    """Whole words, ignoring case, spacing and punctuation."""
    return " ".join(words(text))


def last4(number) -> str:
    return f"ending {ending(number) or 'cannot be told'}"


def proposal_of(rows, order, otherwise) -> str:
    return first_that_applies([r["standing"] for r in rows], order, otherwise)


def one_dec(x) -> Decimal | None:
    return None if x is None else Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def category_of(d, vendor_id) -> str | None:
    """The vendor's procurement category, read by the vendor's id in pc_vendor_categories, whatever the record's key."""
    return next((x.get("category") for x in d.get("pc_vendor_categories", {}).values() if x.get("vendor_id") == vendor_id),
                None)


def vendor_name(d, vendor_id) -> str:
    return (vendor_of(d, vendor_id) or {}).get("name", vendor_id)


# ================================================================== agent 1: supplier onboarding check
def onboarding_check(d: dict, ck: dict, today: str) -> dict:
    sup = d.get("pc_prospective_suppliers", {}).get(ck.get("supplier_id"), {})
    legal = sup.get("legal_name") or ck.get("supplier_id")
    rows = []
    docs = ck.get("documents") or []
    kinds = {x["kind"]: x for x in docs}
    held = [k for k in REQUIRED_DOCUMENTS if k in kinds]
    missing = [k for k in REQUIRED_DOCUMENTS if k not in kinds]
    rows.append(measure("Documents held", "OB-1", "not met" if missing else "met",
                        (f"{len(held)} of the four documents held: {join(held)}. Not held: {join(missing)}."
                         if missing else f"The four documents are held: {join(held)}."), "the onboarding check",
                        held=held, missing=missing))
    # OB-2
    limit_day = (date.fromisoformat(today[:10]).toordinal() + EXPIRY_DAYS)
    limit_iso = date.fromordinal(limit_day).isoformat()
    expiries = []
    for x in docs:
        last_day = str(x.get("valid_until") or x.get("expires_on") or "")[:10]
        if not last_day:
            continue
        x = {**x, "expires_on": last_day}
        days = days_between(today, x["expires_on"])
        ok = x["expires_on"] >= limit_iso
        expiries.append({"kind": x["kind"], "expires_on": x["expires_on"], "days_from_today": days,
                         "on_or_after_the_30th_day": ok})
        text = f"{first_upper(x['kind'])} expires on {long_date(x['expires_on'])}, {plural(days, 'day')} after today"
        if days == EXPIRY_DAYS:
            text += ", exactly the 30th day, which meets the rule."
        elif ok:
            text += ", on or after the 30th day."
        else:
            text += f", before the 30th day ({long_date(limit_iso)})."
        rows.append(measure(f"Expiry, {x['kind']}", "OB-2", "met" if ok else "not met", text, "the documents",
                            expires_on=x["expires_on"], days_from_today=days))
    # OB-3
    ins = kinds.get("public liability insurance certificate")
    cover = None
    if ins is None or ins.get("cover") is None:
        rows.append(measure("Insurance cover", "OB-3", "not met", "No public liability insurance certificate is held, so "
                            "no cover is held.", "the documents"))
    else:
        cover = c(ins["cover"])
        short = max(COVER_LIMIT - cover, 0)
        if cover == COVER_LIMIT:
            text = f"Cover {money_c(cover)}, exactly the limit of USD 1,000,000.00, which meets the rule."
        elif short:
            text = f"Cover {money_c(cover)}, short of USD 1,000,000.00 by {money_c(short)}."
        else:
            text = f"Cover {money_c(cover)}, at least USD 1,000,000.00."
        rows.append(measure("Insurance cover", "OB-3", "not met" if short else "met", text, "the insurance certificate",
                            cover=amt(cover), shortfall=amt(short)))
    # OB-4
    scr = ck.get("screening") or {}
    age = days_between(scr["run_on"], today) if scr.get("run_on") else None
    result = scr.get("result") or ""
    if not scr:
        rows.append(measure("Screening record", "OB-4", "not met", "No screening record is held.", "the onboarding check"))
    else:
        in_time = age is not None and 0 <= age <= SCREENING_DAYS
        when = (f"run on {long_date(scr['run_on'])}, {plural(age, 'day')} ago"
                + (", on the limit of 30 days" if age == SCREENING_DAYS else "")
                + ("" if in_time else f", {plural(age - SCREENING_DAYS, 'day')} over the limit of 30"))
        if flat(result).startswith("no match"):
            rows.append(measure("Screening record", "OB-4", "met" if in_time else "not met",
                                f"The screening service recorded \"{result}\", {when}.", "the screening record",
                                result=result, age_days=age))
        else:
            rows.append(measure("Screening record", "OB-4", "control point",
                                f"The screening service recorded, in its words: \"{result}\"; {when}. The result is given "
                                "as the service recorded it and is not weighed.", "the screening record",
                                result=result, age_days=age, in_time=in_time))
    # OB-5 and OB-8
    form = sup.get("bank_account_on_form") or {}
    letter = ck.get("bank_letter")
    letter_facts = {}
    if not letter:
        rows.append(measure("Bank's letter", "OB-5", "not met", "No letter from the bank confirming the account is held.",
                            "the onboarding check"))
    else:
        holder_ok = flat(letter.get("holder")) == flat(legal)
        acct_ok = letter.get("account_number") == form.get("account_number")
        letter_facts = {"holder_is_the_legal_name": holder_ok, "account_is_the_forms": acct_ok,
                        "letter_account_ending": ending(letter.get("account_number")),
                        "form_account_ending": ending(form.get("account_number"))}
        if holder_ok and acct_ok:
            rows.append(measure("Bank's letter", "OB-5", "met",
                                f"{letter['bank']}'s letter of {long_date(letter['dated'])} gives the holder "
                                f"{letter['holder']} and the account {last4(letter['account_number'])}, the legal name and "
                                "the account on the form.", "the bank's letter and the onboarding form"))
        else:
            parts = []
            if not acct_ok:
                parts.append(f"the form gives the account {last4(form.get('account_number'))} at {form.get('bank')}; "
                             f"{letter['bank']}'s letter of {long_date(letter['dated'])} gives the account "
                             f"{last4(letter.get('account_number'))}")
            if not holder_ok:
                parts.append(f"the legal name is {legal}; the letter gives the holder {letter.get('holder')}")
            rows.append(measure("Bank's letter", "OB-5, OB-8", "disagree",
                                first_upper("; ".join(parts)) + ". Each stands after its record; neither is chosen.",
                                "the bank's letter and the onboarding form"))
    # OB-8, the registration extract against the form
    ext = ck.get("registration_extract") or {}
    ext_diff = []
    if ext:
        if norm(ext.get("legal_name")) != norm(legal):
            ext_diff.append(f"the form gives the name {legal}; the registration extract gives {ext.get('legal_name')}")
        if norm(ext.get("registered_address")) != norm(sup.get("registered_address")):
            ext_diff.append(f"the form gives the address {sup.get('registered_address')}; the registration extract gives "
                            f"{ext.get('registered_address')}")
        if sorted(norm(o) for o in ext.get("owners") or []) != sorted(norm(o) for o in sup.get("owners") or []):
            ext_diff.append(f"the form names the owners {join(sup.get('owners') or [])}; the registration extract names "
                            f"{join(ext.get('owners') or [])}")
    if ext_diff:
        rows.append(measure("Registration extract", "OB-8", "disagree",
                            first_upper("; ".join(ext_diff)) + ". Each stands after its record; neither is chosen.",
                            "the registration extract and the onboarding form"))
    # OB-6
    numbers = {n for n in (form.get("account_number"), (letter or {}).get("account_number")) if n}
    found_accounts = []
    for bd in d.get("ap_vendor_bank_details", {}).values():
        acc = bd.get("account_on_file") or {}
        if acc.get("account_number") in numbers:
            found_accounts.append({"record": bd.get("id"), "vendor_id": bd.get("vendor_id"),
                                   "holder": vendor_name(d, bd.get("vendor_id")), "bank": acc.get("bank"),
                                   "account_ending": ending(acc["account_number"]), "kind": "vendor"})
    for other in d.get("pc_prospective_suppliers", {}).values():
        if other["id"] == sup.get("id"):
            continue
        acc = other.get("bank_account_on_form") or {}
        if acc.get("account_number") in numbers:
            found_accounts.append({"record": other["id"], "vendor_id": None, "holder": other.get("legal_name"),
                                   "bank": acc.get("bank"), "account_ending": ending(acc["account_number"]),
                                   "kind": "prospective supplier"})
    if found_accounts:
        for f in found_accounts:
            who = (f"{named(d, f['vendor_id'])}, a vendor in the register (bank details {f['record']})"
                   if f["kind"] == "vendor" else f"{f['holder']} ({f['record']}), another prospective supplier")
            rows.append(measure(f"Account held elsewhere, {f['vendor_id'] or f['record']}", "OB-6", "control point",
                                f"The account ending {f['account_ending']} at {f['bank']} is the account on file for "
                                f"{who}. The row names the record and no motive.", "the payables bank details",
                                **f))
    else:
        compared = join(f"the account {last4(n)}" for n in sorted(numbers))
        rows.append(measure("Account held elsewhere", "OB-6", "nothing found",
                            f"No vendor in the register and no other prospective supplier holds {compared}, compared on "
                            "the full number.", "the payables bank details and the prospective suppliers"))
    # OB-7
    owners = {norm(o): o for o in (sup.get("owners") or [])}
    address = norm(sup.get("registered_address"))
    found_dois = []
    decls = d.get("pc_interest_declarations", {})
    for doi in decls.values():
        by_person = norm(doi.get("person_named")) in owners if doi.get("person_named") else False
        by_address = bool(doi.get("address_named")) and norm(doi.get("address_named")) == address
        if by_person or by_address:
            found_dois.append({"declaration_id": doi["id"], "employee_id": doi.get("employee_id"),
                               "declared_on": doi.get("declared_on"), "names_an_owner": by_person,
                               "names_the_address": by_address, "person_named": doi.get("person_named"),
                               "address_named": doi.get("address_named"), "words": doi.get("words")})
    if found_dois:
        for f in found_dois:
            what = (f"names {f['person_named']}, the supplier's owner" if f["names_an_owner"] else
                    f"names {f['address_named']}, the supplier's registered address")
            rows.append(measure(f"Declaration of interest, {f['declaration_id']}", "OB-7", "control point",
                                f"{f['declaration_id']}, declared by {named(d, f['employee_id'])} on "
                                f"{long_date(f['declared_on'])}, {what}. The declaration records: \"{f['words']}\" The row "
                                "names the declaration only and says nothing more of the employee.",
                                "the declarations of interest", **f))
    else:
        rows.append(measure("Declarations of interest", "OB-7", "nothing found",
                            f"Of the {plural(len(decls), 'declaration')} of interest held, none names "
                            f"{join(sup.get('owners') or ['an owner'])} or the address {sup.get('registered_address')}, "
                            "compared as whole words.", "the declarations of interest"))
    # OB-9
    countries = [x.get("name") for x in d.get("rg_countries", {}).values()]
    country = sup.get("country_of_registration")
    covered = country in countries
    silent_sentence = (f"{country} is not Meridia, Ostrenia or Calvaro: the onboarding rules cover a company registered "
                       f"in one of those three, and {RULES_HOLD_NOTHING}.")
    rows.append(measure("Country", "OB-9", "met" if covered else "rules silent",
                        f"Registered in {country}, a country the rules cover." if covered else silent_sentence,
                        "the registration extract", country=country, on_the_registers_list=covered))
    proposal = proposal_of(rows, [(("rules silent",), SOB_SILENT), (("disagree",), SOB_DISAGREE),
                                  (("control point",), SOB_CONTROL), (("not met",), SOB_BACK)], SOB_READY)
    return {"rows": rows, "proposal": proposal, "supplier": sup, "documents": {"held": held, "missing": missing},
            "expiries": expiries, "the_30th_day": limit_iso, "cover": amt(cover) if cover is not None else None,
            "cover_shortfall": amt(max(COVER_LIMIT - cover, 0)) if cover is not None else None,
            "screening_age_days": age, "letter": letter_facts, "accounts_held_elsewhere": found_accounts,
            "declarations_found": found_dois, "country_on_the_registers_list": covered,
            "rules_silent_sentence": silent_sentence if not covered else "The onboarding rules cover this supplier."}


# ================================================================== agent 2: supplier performance scorecard
YEARS = (2000, 2100)  # the years a quarter or a month is read in
QUARTER_RE = re.compile(r"(\d{4})\D*Q([1-4])|Q([1-4])\D*(\d{4})", re.IGNORECASE)


def quarter_bounds(year: int, q: int) -> tuple[str, str]:
    start = date(year, 3 * q - 2, 1)
    end = date(year + (q == 4), 1 if q == 4 else 3 * q + 1, 1)
    return start.isoformat(), date.fromordinal(end.toordinal() - 1).isoformat()


def read_quarter(value, today: date) -> dict:
    text = str(value or "").strip()
    if text.lower() in ("", "today", "-"):
        q = (today.month - 1) // 3 + 1
        year, q = (today.year - 1, 4) if q == 1 else (today.year, q - 1)
        how = f"Read the last complete quarter, {year}-Q{q}, from {text or 'an empty value'!r}."
    else:
        m = QUARTER_RE.search(text)
        year, q = (0, 0) if not m else (int(m.group(1)), int(m.group(2))) if m.group(1) else (int(m.group(4)), int(m.group(3)))
        if not YEARS[0] <= year <= YEARS[1]:
            raise HTTPException(422, f"{text!r} cannot be read as a quarter. Send 2026-Q3, Q3 2026, today, a hyphen or "
                                     "nothing. Nothing was saved.")
        how = f"Read {year}-Q{q} from {text!r}."
    start, end = quarter_bounds(year, q)
    return {"quarter": f"{year}-Q{q}", "starts_on": start, "ends_on": end, "read_sentence": how,
            "complete": end < today.isoformat(), "started": start <= today.isoformat()}


def band_of(score: Decimal | None) -> str | None:
    if score is None:
        return None
    if score >= Decimal("90.0"):
        return "keep as approved"
    if score >= Decimal("75.0"):
        return "review with the supplier"
    return "an improvement plan"


def rate(n, total) -> Decimal | None:
    return None if not total else Decimal(n * 100) / Decimal(total)


def figures(lines, invoices, use_note: bool, use_company: bool) -> dict:
    on = late = counted = 0
    received = rejected = 0
    late_lines = []
    for x in lines:
        got = x["note_date"] if use_note and x.get("note_date") else x["received_on"]
        qty = x["note_quantity"] if use_note and x.get("note_quantity") is not None else x["quantity"]
        due = x["company_date"] if use_company and x.get("company_date") else x["promised_on"]
        received += qty
        rejected += x["rejected"]
        if due is None:
            continue
        counted += 1
        if got <= due:
            on += 1
        else:
            late += 1
            late_lines.append({"po_id": x["po_id"], "po_line": x["po_line"], "gr_id": x["gr_id"],
                               "days_late": days_between(due, got)})
    matched = sum(1 for i in invoices if i["matched_first_time"])
    rates = {"on_time": one_dec(rate(on, counted)), "accepted": one_dec(rate(received - rejected, received)),
             "invoice_accuracy": one_dec(rate(matched, len(invoices)))}
    parts = {k: (None if v is None else (v * WEIGHTS[k]).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
             for k, v in rates.items()}
    score = None if any(v is None for v in rates.values()) else sum(
        (rates[k] * WEIGHTS[k] for k in rates), Decimal(0)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    band = band_of(score)
    return {"lines_counted": counted, "lines_on_time": on, "late_lines": late_lines, "quantity_received": received,
            "quantity_rejected": rejected, "quantity_accepted": received - rejected,
            "invoices": len(invoices), "invoices_matched_first_time": matched,
            "rates": {k: (None if v is None else float(v)) for k, v in rates.items()},
            "score_parts": {k: (None if v is None else float(v)) for k, v in parts.items()},
            "score": None if score is None else float(score), "band": band}


def num(x) -> str:
    return "cannot be told" if x is None else f"{x:.1f}"


def scorecard(d: dict, vendor_id: str, q: dict) -> dict:
    pos = {k: v for k, v in d.get("ap_purchase_orders", {}).items() if v.get("vendor_id") == vendor_id}
    promises = d.get("pc_delivery_promises", {})
    inspections = d.get("pc_receipt_inspections", {})
    returns = {x.get("invoice_id"): x for x in d.get("pc_invoice_returns", {}).values()}
    start, end = q["starts_on"], q["ends_on"]
    vendor_invoices = [i for i in d.get("ap_invoices", {}).values() if i.get("vendor_id") == vendor_id]
    notes = {}
    for inv in vendor_invoices:
        for note in inv.get("delivery_notes") or []:
            for nl in note.get("lines") or []:
                notes[(inv.get("po_id"), nl.get("po_line"))] = {**note, "invoice_id": inv["id"],
                                                                 "quantity": nl.get("quantity")}
    receipts = sorted((g for g in d.get("ap_goods_receipts", {}).values()
                       if g.get("po_id") in pos and start <= g.get("received_on", "") <= end),
                      key=lambda g: (g["received_on"], g["id"]))
    lines, receipts_out, checks, differences, changes = [], [], [], [], []
    for g in receipts:
        po = pos[g["po_id"]]
        out_lines = []
        for gl in g["lines"]:
            p = promises.get(f"{g['po_id']}-{gl['po_line']}") or {}
            insp = inspections.get(f"{g['id']}-{gl['po_line']}") or {}
            moved = (p.get("company_changes") or [None])[-1]
            note = notes.get((g["po_id"], gl["po_line"]))
            x = {"gr_id": g["id"], "po_id": g["po_id"], "po_line": gl["po_line"], "received_on": g["received_on"],
                 "quantity": gl["quantity"], "rejected": insp.get("quantity_rejected", 0),
                 "promised_on": p.get("promised_on"), "company_date": (moved or {}).get("to_date"),
                 "note_date": None, "note_quantity": None}
            if note and (note.get("signed_on") != g["received_on"] or note.get("quantity") != gl["quantity"]):
                x["note_date"], x["note_quantity"] = note.get("signed_on"), note.get("quantity")
                x["note_id"] = note["id"]
            if moved:
                changes.append({"po_id": g["po_id"], "po_line": gl["po_line"], "promised_on": p.get("promised_on"),
                                "moved_to": moved["to_date"], "recorded_by": moved.get("recorded_by"),
                                "recorded_on": moved.get("recorded_on"), "why": moved.get("why")})
            due = x["promised_on"]
            x["on_time"] = None if due is None else g["received_on"] <= due
            x["days_late"] = None if due is None else max(days_between(due, g["received_on"]), 0)
            x["inspected_by"] = insp.get("inspected_by")
            lines.append(x)
            out_lines.append({k: v for k, v in x.items() if k not in ("note_date", "note_quantity")})
        notes_here = sorted({x.get("note_id") for x in lines if x["gr_id"] == g["id"] and x.get("note_id")})
        for nid in notes_here:
            nl = [x for x in lines if x["gr_id"] == g["id"] and x.get("note_id") == nid]
            differences.append({"gr_id": g["id"], "note_id": nid, "gr_date": g["received_on"],
                                "note_date": nl[0]["note_date"], "lines": [x["po_line"] for x in nl],
                                "gr_quantities": [x["quantity"] for x in nl],
                                "note_quantities": [x["note_quantity"] for x in nl],
                                "signed_for": next((n.get("signed_for") for n in notes.values() if n["id"] == nid), None),
                                "invoice_id": next((n.get("invoice_id") for n in notes.values() if n["id"] == nid), None)})
        by = g.get("received_by")
        role = "raised" if by == po.get("requester_id") else "approved" if by == po.get("approver_id") else None
        if role:
            checks.append({"gr_id": g["id"], "po_id": g["po_id"], "recorded_by": by, "role": role})
        receipts_out.append({"id": g["id"], "po_id": g["po_id"], "received_on": g["received_on"], "site": g.get("site"),
                             "received_by": by, "po_requester_id": po.get("requester_id"),
                             "po_approver_id": po.get("approver_id"), "lines": out_lines})
    invs = []
    for i in sorted(vendor_invoices, key=lambda i: (i.get("invoice_date", ""), i["id"])):
        if i.get("kind") == "credit note" or not (start <= i.get("invoice_date", "") <= end):
            continue
        back = (returns.get(i["id"]) or {}).get("returns") or []
        approved = bool(i.get("approved_on")) or i.get("state") in ("approved", "paid")
        invs.append({"id": i["id"], "vendor_invoice_number": i.get("vendor_invoice_number"),
                     "invoice_date": i.get("invoice_date"), "state": i.get("state"), "approved_on": i.get("approved_on"),
                     "returns": back, "delivery_notes": [n.get("id") for n in i.get("delivery_notes") or []],
                     "matched_first_time": approved and not back,
                     "why": ("approved for payment and never returned" if approved and not back else
                             f"returned to the vendor on {long_date(back[0]['returned_on'])}: {back[0]['reason']}" if back
                             else "not yet approved for payment")})
    use_note_options = [False, True] if differences else [False]
    use_company_options = [False, True] if changes else [False]
    ways = []
    for un in use_note_options:
        for uc in use_company_options:
            parts = []
            if differences:
                parts.append("by the goods receipts" if not un else "by the delivery notes")
            if changes:
                parts.append("against the promised dates" if not uc else "against the dates the company asked for")
            label = ", ".join(parts) or "by the records"
            ways.append({"way": label, "by_the_delivery_notes": un, "against_the_company_dates": uc,
                         **figures(lines, invs, un, uc)})
    base = ways[0]
    return {"lines": lines, "receipts": receipts_out, "invoices": invs, "checks": checks, "differences": differences,
            "changes": changes, "ways": ways, "base": base}


def scorecard_rows(d: dict, vendor_id: str, q: dict, s: dict) -> tuple[list, str]:
    rows = []
    base, ways = s["base"], s["ways"]
    silent = bool(s["changes"])
    disagree = bool(s["differences"])
    varies = len(ways) > 1
    way_mark = "rules silent" if silent else "disagree"

    def each_way(key, fmt):
        return "; ".join(f"{w['way']}, {fmt(w)}" for w in ways)

    # on-time
    if base["lines_counted"] == 0:
        rows.append(measure("On-time delivery", "SP-1, SP-2", "nothing found",
                            f"No goods receipt line of {vendor_name(d, vendor_id)} with a promised date is dated in "
                            f"{q['quarter']}; the on-time rate cannot be told.", "the goods receipts"))
    else:
        on_rate = Decimal(str(base["rates"]["on_time"]))
        on_target = on_rate >= TARGETS["on_time"]
        text = (f"{base['lines_on_time']} of {base['lines_counted']} lines on time, {num(base['rates']['on_time'])}%; "
                f"target 95.0%")
        late = "; ".join(f"{x['po_id']} line {x['po_line']} on {x['gr_id']} {plural(x['days_late'], 'day')} late"
                         for x in base["late_lines"])
        if late:
            text += f". Late: {late}"
        exact = [x for x in s["lines"] if x["promised_on"] and x["received_on"] == x["promised_on"]]
        if exact:
            on_day = join(x["po_id"] + " line " + str(x["po_line"]) for x in exact)
            text += f". Received on the promised date, so on time: {on_day}"
        diff_on = len({w["rates"]["on_time"] for w in ways}) > 1
        if diff_on:
            text += ". Each way: " + each_way("on_time", lambda w: f"{num(w['rates']['on_time'])}%")
        rows.append(measure("On-time delivery", "SP-2" + (", SP-9" if silent else ", SP-8" if disagree else ""),
                            way_mark if diff_on else ("on target" if on_target else "below target"), text + ".",
                            "the goods receipts and the delivery promises", rate=base["rates"]["on_time"],
                            lines_on_time=base["lines_on_time"], lines=base["lines_counted"]))
    # quality
    if base["quantity_received"] == 0:
        rows.append(measure("Quality", "SP-3", "nothing found", f"Nothing was received in {q['quarter']}; the accepted "
                            "rate cannot be told.", "the goods receipts"))
    else:
        acc = Decimal(str(base["rates"]["accepted"]))
        text = (f"{base['quantity_accepted']:,} of {base['quantity_received']:,} accepted, "
                f"{num(base['rates']['accepted'])}% ({base['quantity_rejected']:,} rejected on receipt); target 98.0%")
        if acc == TARGETS["accepted"]:
            text += ", exactly the target, which meets it"
        diff_q = len({w["rates"]["accepted"] for w in ways}) > 1
        if diff_q:
            text += ". Each way: " + each_way("accepted", lambda w: f"{num(w['rates']['accepted'])}%")
        rows.append(measure("Quality", "SP-3", way_mark if diff_q else ("on target" if acc >= TARGETS["accepted"]
                                                                           else "below target"),
                            text + ".", "the goods receipts and the receipt inspections", rate=base["rates"]["accepted"],
                            received=base["quantity_received"], rejected=base["quantity_rejected"]))
    # invoice accuracy
    if not s["invoices"]:
        rows.append(measure("Invoice accuracy", "SP-4", "nothing found", f"No invoice of {vendor_name(d, vendor_id)} is "
                            f"dated in {q['quarter']}; the invoice accuracy rate cannot be told.", "the invoices"))
    else:
        ia = Decimal(str(base["rates"]["invoice_accuracy"]))
        text = (f"{base['invoices_matched_first_time']} of {base['invoices']} invoices matched first time, "
                f"{num(base['rates']['invoice_accuracy'])}%; target 90.0%")
        notm = [i for i in s["invoices"] if not i["matched_first_time"]]
        if notm:
            text += ". Not matched first time: " + "; ".join(f"{i['id']} {i['why']}" for i in notm)
        rows.append(measure("Invoice accuracy", "SP-4", "on target" if ia >= TARGETS["invoice_accuracy"] else "below target",
                            text + ".", "the invoices and the invoice returns", rate=base["rates"]["invoice_accuracy"],
                            matched=base["invoices_matched_first_time"], invoices=base["invoices"]))
    # score
    if base["score"] is None:
        rows.append(measure("Weighted score", "SP-5, SP-6", "rules silent",
                            "The score cannot be told: a rate it needs cannot be told. The rules give a band for a "
                            "score only and hold nothing on a scorecard without one, so no band is given.",
                            "the rates above"))
    else:
        def score_text(w):
            p = w["score_parts"]
            return f"{num(w['score'])} ({num(p['on_time'])} + {num(p['accepted'])} + {num(p['invoice_accuracy'])}), {w['band']}"
        diff_s = len({w["band"] for w in ways}) > 1 or len({w["score"] for w in ways}) > 1
        if diff_s:
            text = "Each way: " + "; ".join(f"{w['way']}, {score_text(w)}" for w in ways)
            mark = way_mark
        else:
            text = f"Score {score_text(base)}"
            if base["score"] in (90.0, 75.0):
                text += f"; exactly {num(base['score'])}, which falls in the higher band"
            mark = BANDS[base["band"]][0]
        rows.append(measure("Weighted score", "SP-5, SP-6", mark, text + ".", "the rates above", score=base["score"],
                            band=base["band"]))
    # receipt check
    if s["checks"]:
        for x in s["checks"]:
            rows.append(measure(f"Receipt check, {x['gr_id']}", "SP-7", "control point",
                                f"{x['gr_id']} was recorded by {named(d, x['recorded_by'])}, who {x['role']} "
                                f"{x['po_id']}. The row names the record and no motive; the figures stand.",
                                "the goods receipt and the purchase order", **x))
    else:
        rows.append(measure("Receipt check", "SP-7", "nothing found",
                            f"No goods receipt in {q['quarter']} was recorded by the employee who raised or approved its "
                            "purchase order." if s["receipts"] else f"No goods receipt is dated in {q['quarter']}.",
                            "the goods receipts and the purchase orders"))
    for x in s["differences"]:
        lines_words = join(f"line {n}" for n in x["lines"])
        rows.append(measure(f"Receipt date, {x['gr_id']}", "SP-8", "disagree",
                            f"{x['gr_id']} gives {lines_words} received on {long_date(x['gr_date'])}; the vendor's "
                            f"delivery note {x['note_id']}, attached to {x['invoice_id']} and signed for "
                            f"{x['signed_for']}, gives {long_date(x['note_date'])}"
                            + ("" if x["gr_quantities"] == x["note_quantities"] else
                               f", quantities {join(x['note_quantities'])} against {join(x['gr_quantities'])}")
                            + ". Each stands after its record; neither is chosen.", "the goods receipt and the delivery note",
                            **x))
    for x in s["changes"]:
        rows.append(measure(f"Promised date moved, {x['po_id']} line {x['po_line']}", "SP-9", "rules silent",
                            f"On {long_date(x['recorded_on'])} {named(d, x['recorded_by'])} recorded that {x['why']}: the "
                            f"date moved from the promised {long_date(x['promised_on'])} to {long_date(x['moved_to'])}. The "
                            f"rules measure delivery against the promised date and hold nothing on which date counts; the "
                            "system gives the figures both ways.", "the delivery promises", **x))
    band = base["band"]
    proposal = proposal_of(rows, [(("rules silent",), SCO_SILENT), (("disagree",), SCO_DISAGREE),
                                  (("control point",), SCO_CONTROL)],
                           BANDS[band][1] if band else SCO_SILENT)
    return rows, proposal


# ================================================================== agent 3: supplier risk review
CERT_KINDS = ("insurance", "certificate")
TERMS_KINDS = ("payment terms change",)
INCIDENT_KINDS = ("quality incident",)
RATING_KINDS = ("credit rating",)
LEVEL_RANK = {"clear": 0, "watch": 1, "act": 2}


def expiry_level(days: int) -> str:
    return "act" if days <= ACT_DAYS else "watch" if days <= WATCH_DAYS else "clear"


def rating_level(grade) -> str | None:
    g = str(grade or "").strip().upper()[:1]
    return {"A": "clear", "B": "clear", "C": "watch", "D": "act", "E": "act"}.get(g)


def band_of_levels(levels: list[str]) -> str:
    if "act" in levels or levels.count("watch") >= 3:
        return "act now"
    return "watch" if "watch" in levels else "no action"


def risk_review(d: dict, vendor_id: str, today: str) -> dict:
    entries = sorted((x for x in d.get("pc_risk_entries", {}).values() if x.get("vendor_id") == vendor_id),
                     key=lambda x: x["id"])
    rows, levels_by_way, silent_entries = [], [], []
    common_levels: list[str] = []
    way_levels: dict = {}
    # SR-1
    certs = [x for x in entries if any(k in x.get("kind", "") for k in CERT_KINDS) and x.get("state") != "closed"]
    cert_out = []
    for x in certs:
        by_record = [{"record": f"the certificate on file ({x['id']})", "expires_on": x.get("expires_on")}]
        for doc in x.get("documents") or []:
            when = doc.get("cover_ends_on") or doc.get("expires_on")
            if when:
                by_record.append({"record": f"the {doc['kind']} received on {long_date(doc['received_on'])}",
                                  "expires_on": when})
        for b in by_record:
            b["days_from_today"] = days_between(today, b["expires_on"])
            b["level"] = expiry_level(b["days_from_today"])
            b["expired"] = b["days_from_today"] < 0
        cert_out.append({"entry_id": x["id"], "kind": x["kind"], "by_record": by_record})

        def one(b):
            days = b["days_from_today"]
            txt = (f"expired on {long_date(b['expires_on'])}, {plural(-days, 'day')} ago" if days < 0 else
                   f"expires {long_date(b['expires_on'])}, {plural(days, 'day')}")
            if b["level"] == "clear" and days == WATCH_DAYS + 1:
                txt += ", one past the watch limit"
            return f"{txt}, {b['level']}"
        if len({b["expires_on"] for b in by_record}) > 1:
            rows.append(measure(f"Certificate or insurance, {x['id']}", "SR-1, SR-6", "disagree",
                                f"{first_upper(x['kind'])}: " + "; ".join(f"by {b['record']}, {one(b)}" for b in by_record)
                                + ". Each stands after its record; neither is chosen.", "the risk entry and its documents",
                                entry_id=x["id"], by_record=by_record))
            for b in by_record:
                way_levels.setdefault(b["record"], []).append(b["level"])
        else:
            b = by_record[0]
            rows.append(measure(f"Certificate or insurance, {x['id']}", "SR-1", b["level"],
                                f"{first_upper(x['kind'])} {one(b)}.", "the risk entry", entry_id=x["id"],
                                expires_on=b["expires_on"], days_from_today=b["days_from_today"]))
            common_levels.append(b["level"])
    if not certs:
        rows.append(measure("Certificates and insurance", "SR-1", "nothing found",
                            "No certificate or insurance entry is held for the vendor.", "the risk register"))
    # SR-2
    cat = category_of(d, vendor_id)
    months = set(last_twelve_months(date.fromisoformat(today[:10])))
    spend = {"category": cat, "months": sorted(months)}
    if not cat:
        spend.update({"vendor_spend": None, "category_spend": None, "share": None, "level": None})
        rows.append(measure("Spend share", "SR-2", "nothing found",
                            "The vendor holds no procurement category; its share cannot be told.", "the vendor categories"))
    else:
        rows_in = [x for x in d.get("pc_category_spend", {}).values() if x.get("category") == cat and x.get("month") in months]
        v = sum(c(x["paid_net"]) for x in rows_in if x.get("vendor_id") == vendor_id)
        t = sum(c(x["paid_net"]) for x in rows_in)
        share = pct_c(v, t)
        level = "watch" if t and v * 1000 > t * SHARE_LIMIT else "clear"
        others = sorted({x["vendor_id"] for x in rows_in if x.get("vendor_id") != vendor_id})
        spend.update({"vendor_spend": amt(v), "category_spend": amt(t), "share": share, "level": level,
                      "other_vendors": others})
        text = (f"{money_c(v)} of {money_c(t)} in {cat} in the twelve months to the end of last month, "
                f"{pct_words(share)}")
        if t and v * 1000 == t * SHARE_LIMIT:
            text += ", exactly the limit of 70.0%, which is clear"
        elif not others:
            text += ", the only vendor in the category"
        rows.append(measure("Spend share", "SR-2", level, text + ".", "the category spend", **{
            k: spend[k] for k in ("vendor_spend", "category_spend", "share")}))
        common_levels.append(level)
    # SR-3
    changes = []
    for x in entries:
        if x.get("kind") in TERMS_KINDS:
            for what, key in (("asked", "asked_on"), ("applied", "applied_on")):
                if x.get(key):
                    ago = days_between(x[key], today)
                    if 0 <= ago <= CHANGE_DAYS:
                        changes.append({"record": x["id"], "what": f"a change of payment terms {what}", "on": x[key],
                                        "days_ago": ago, "words": f"from {x.get('terms_from')} to {x.get('terms_to')}",
                                        "decided": bool(x.get("applied_on"))})
    open_requests = []
    for r in sorted(d.get("ap_bank_change_requests", {}).values(), key=lambda r: r["id"]):
        if r.get("vendor_id") != vendor_id:
            continue
        if r.get("state") == "applied" and r.get("applied_on"):
            ago = days_between(r["applied_on"], today)
            if 0 <= ago <= CHANGE_DAYS:
                changes.append({"record": r["id"], "what": "a bank detail change applied", "on": r["applied_on"],
                                "days_ago": ago, "words": ""})
        elif r.get("state") in ("open", "received", "logged"):
            open_requests.append(r)
    for x in changes:
        rows.append(measure(f"Change, {x['record']}", "SR-3", "watch",
                            f"{x['record']}: {x['what']} {x['words']}".rstrip() + f", on {long_date(x['on'])}, "
                            f"{plural(x['days_ago'], 'day')} ago" + (", on the limit of 90 days" if x["days_ago"] == 90
                                                                      else "") + ".", "the risk register and payables",
                            **x))
        common_levels.append("watch")
    if not changes:
        rows.append(measure("Changes", "SR-3", "nothing found",
                            "No change of payment terms asked or applied, and no bank detail change applied, in the 90 "
                            "days up to today" + (f" ({join(r['id'] for r in open_requests)} is not applied)"
                                                  if open_requests else "") + ".", "the risk register and payables"))
    # SR-4
    incidents = [x for x in entries if x.get("kind") in INCIDENT_KINDS]
    open_inc = [x for x in incidents if x.get("state") != "closed"]
    inc_out = []
    for x in open_inc:
        days = days_between(x["recorded_on"], today)
        level = "act" if days > INCIDENT_DAYS else "watch"
        inc_out.append({"entry_id": x["id"], "days_open": days, "level": level})
        rows.append(measure(f"Quality incident, {x['id']}", "SR-4", level,
                            f"{x['id']}: {x['records']} Recorded on {long_date(x['recorded_on'])}, open "
                            f"{plural(days, 'day')}.", "the risk register", entry_id=x["id"], days_open=days))
        common_levels.append(level)
    if not open_inc:
        closed = [x for x in incidents if x.get("state") == "closed"]
        closed_words = join(x["id"] + " closed on " + long_date(x["closed_on"]) for x in closed)
        rows.append(measure("Quality incidents", "SR-4", "nothing found",
                            "No open quality incident" + (f"; {closed_words}, a closed incident is not marked"
                                                          if closed else "") + ".", "the risk register"))
    # SR-5
    ratings = sorted((x for x in entries if x.get("kind") in RATING_KINDS), key=lambda x: (x["recorded_on"], x["id"]))
    latest = ratings[-1] if ratings else None
    rating_out = None
    if latest:
        level = rating_level(latest.get("rating")) or "nothing found"
        rating_out = {"entry_id": latest["id"], "rating": latest.get("rating"), "recorded_on": latest["recorded_on"],
                      "level": level}
        rows.append(measure("Rating", "SR-5", level,
                            f"{latest['id']}: rating {latest.get('rating')}, as the rating service recorded it on "
                            f"{long_date(latest['recorded_on'])}.", "the rating service", **rating_out))
        if level in LEVEL_RANK:
            common_levels.append(level)
    else:
        rows.append(measure("Rating", "SR-5", "nothing found", "No credit rating is held for the vendor.",
                            "the risk register"))
    # SR-8
    known = CERT_KINDS + TERMS_KINDS + INCIDENT_KINDS + RATING_KINDS
    for x in entries:
        if not any(k in x.get("kind", "") for k in known):
            silent_entries.append(x)
            docs = "; ".join(f"the {doc['kind']} received on {long_date(doc['received_on'])}" for doc in x.get("documents") or [])
            rows.append(measure(f"Other entry, {x['id']}", "SR-8", "rules silent",
                                f"{x['id']} is a {x['kind']}: {x['records']} Recorded by {named(d, x['recorded_by'])} on "
                                f"{long_date(x['recorded_on'])}" + (f", from {docs}" if docs else "") + ". The rules cover "
                                f"the kinds in SR-1 to SR-5 and SR-9, and {RULES_HOLD_NOTHING}.", "the risk register",
                                entry_id=x["id"], kind=x["kind"]))
    # SR-9
    req_out = []
    for r in open_requests:
        req_out.append({"request_id": r["id"], "received_at": r.get("received_at"), "channel": r.get("channel"),
                        "state": r.get("state"), "asks": r.get("asks")})
        rows.append(measure(f"Bank change request, {r['id']}", "SR-9", "control point",
                            f"{r['id']}, received on {long_date(r['received_at'])} by {r.get('channel')}, {r.get('state')} "
                            "and not yet decided. The row names the record and says nothing of who sent it.",
                            "the payables bank change requests", request_id=r["id"]))
    if not open_requests:
        rows.append(measure("Bank change request", "SR-9", "nothing found",
                            "No bank change request for the vendor is open in payables.", "the payables bank change requests"))
    # SR-7
    if way_levels:
        bands = [{"way": f"by {rec}", "band": band_of_levels(common_levels + lv)} for rec, lv in way_levels.items()]
    else:
        bands = [{"way": "by the records", "band": band_of_levels(common_levels)}]
    def count_words(lv):
        return f"{lv.count('act') or 'no'} act and {lv.count('watch') or 'no'} watch"
    if len({b["band"] for b in bands}) > 1:
        rows.append(measure("Band", "SR-7, SR-6", "disagree",
                            first_upper("; ".join(f"{b['way']}, {b['band']}" for b in bands))
                            + ". Each stands after its record; neither is chosen.", "the rows above", bands=bands))
    else:
        b = bands[0]["band"]
        lv = common_levels + (next(iter(way_levels.values())) if way_levels else [])
        text = f"{count_words(lv)}: band {b}"
        if silent_entries:
            text = f"By the other rows, {text}; {join(x['id'] for x in silent_entries)} is not counted"
        rows.append(measure("Band", "SR-7", RISK_BANDS[b][0], text + ".", "the rows above", band=b))
    band = bands[0]["band"]
    proposal = proposal_of(rows, [(("rules silent",), SRR_SILENT), (("disagree",), SRR_DISAGREE),
                                  (("control point",), SRR_CONTROL)], RISK_BANDS[band][1])
    return {"rows": rows, "proposal": proposal, "entries": entries, "certificates": cert_out, "spend": spend,
            "changes": changes, "incidents": inc_out, "rating": rating_out, "open_requests": req_out,
            "bands": bands, "silent_entries": [x["id"] for x in silent_entries]}


# ================================================================== agent 4: catalogue price check
MONTH_RE = re.compile(r"(\d{4})-(\d{1,2})")
# The words a clock's schedule sends for the month before the company's date: a schedule carries fixed values and
# cannot carry a month's name, and an empty month is the current month.
MONTH_BEFORE_WORDS = ("last month", "the month before", "month before", "previous month", "the previous month")


def read_month(value, today: date) -> tuple[str, str]:
    text = str(value or "").strip()
    if text.lower() in ("", "today", "-"):
        ym = f"{today.year:04d}-{today.month:02d}"
        return ym, f"Read the current month, {MONTH_NAMES[today.month - 1]} {today.year}, from {text or 'an empty value'!r}."
    if " ".join(text.lower().split()) in MONTH_BEFORE_WORDS:
        y, mo = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
        return (f"{y:04d}-{mo:02d}", f"Read the month before the company's date, {MONTH_NAMES[mo - 1]} {y}, from "
                                     f"{text!r}.")
    m = MONTH_RE.fullmatch(text)
    y = mo = 0
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
    else:
        parts = text.replace(",", " ").split()
        if len(parts) == 2 and re.fullmatch(r"\d{4}", parts[1]):
            y = int(parts[1])
            mo = month_number(parts[0]) or 0
    if not (1 <= mo <= 12 and YEARS[0] <= y <= YEARS[1]):
        raise HTTPException(422, f"{text!r} cannot be read as a month. Send November 2026, 2026-11, last month, today, a "
                                 "hyphen or nothing. Nothing was saved.")
    return f"{y:04d}-{mo:02d}", f"Read {MONTH_NAMES[mo - 1]} {y} from {text!r}."


def month_words(ym: str) -> str:
    return f"{MONTH_NAMES[int(ym[5:7]) - 1]} {ym[:4]}"


def is_surcharge(item) -> bool:
    w = set(words(item))
    return bool(w & {"surcharge", "surcharges", "adjustment"}) or ("index" in w and "adjustment" in w)


def match_item(items: list, text) -> dict | None:
    have = set(words(text))
    hits = [x for x in items if set(words(x.get("item_words") or x.get("item"))) <= have and words(x.get("item_words") or x.get("item"))]
    return max(hits, key=lambda x: len(words(x.get("item_words") or x.get("item")))) if hits else None


def in_force(pl: dict, day: str, valid_to: str | None = None) -> bool:
    return str(pl.get("valid_from") or "") <= day <= str(valid_to or pl.get("valid_to") or "9999-12-31")


def valid_to_before(pl: dict, created: str) -> str:
    """The valid-to of a price line as it stood before a given day: a change made on or after that day is undone."""
    vt = pl.get("valid_to")
    for ch in sorted(pl.get("valid_to_changes") or [], key=lambda x: x["changed_on"], reverse=True):
        if ch["changed_on"] >= created:
            vt = ch["valid_to_before"]
    return vt


def compare(price, qty, pl) -> dict:
    p, cp = c(price), c(pl["price"])
    diff = p - cp
    within = diff * 100 <= cp * TOLERANCE
    over = 0 if within else cents_of(qty, amt(diff))
    return {"price_line_id": pl["id"], "price_in_force": pl["price"], "difference_a_unit": amt(diff),
            "difference_percent": pct_c(diff, cp), "difference_on_the_line": amt(cents_of(qty, amt(diff))),
            "within_tolerance": within, "exactly_the_limit": diff * 100 == cp * TOLERANCE, "overcharge": amt(over)}


def compare_words(cmp: dict, qty, price) -> str:
    pct = cmp["difference_percent"] or 0.0
    head = f"{qty:,} at {money(price)} against {cmp['price_line_id']}'s {money(cmp['price_in_force'])}"
    if cmp["difference_a_unit"] == 0:
        return f"{head}: the contract price, within tolerance"
    if cmp["difference_a_unit"] < 0:
        return (f"{head}: {abs(pct):.1f}% below, {money(-cmp['difference_on_the_line'])} below on the line, within "
                "tolerance")
    txt = f"{head}: {pct:.1f}% above, {money(cmp['difference_on_the_line'])} on the line"
    if cmp["exactly_the_limit"]:
        return txt + ", exactly 1.0% above, which is within tolerance"
    return txt + (", within tolerance" if cmp["within_tolerance"] else f", over tolerance, overcharge {money(cmp['overcharge'])}")


def price_check(d: dict, vendor_id: str, ym: str) -> dict:
    items = [x for x in d.get("pc_catalogue_items", {}).values() if x.get("vendor_id") == vendor_id]
    pls = d.get("pc_contract_price_lines", {})
    invs = sorted((i for i in d.get("ap_invoices", {}).values() if i.get("vendor_id") == vendor_id
                   and i.get("kind") != "credit note" and i.get("invoice_date", "")[:7] == ym),
                  key=lambda i: (i["invoice_date"], i["id"]))
    lines = []
    covered = set()
    for i in invs:
        for ln in i.get("lines") or []:
            lines.append({"source": i["id"], "kind": "invoice", "line": ln["line"], "date": i["invoice_date"],
                          "item": ln["item"], "quantity": ln["quantity"], "unit_price": ln["unit_price"],
                          "value": ln.get("net"), "po_id": i.get("po_id"), "po_line": ln.get("po_line")})
            if i.get("po_id") and ln.get("po_line"):
                covered.add((i["po_id"], ln["po_line"]))
    orders_skipped = []
    for p in sorted((p for p in d.get("ap_purchase_orders", {}).values() if p.get("vendor_id") == vendor_id
                     and str(p.get("approved_on") or "")[:7] == ym), key=lambda p: (p["approved_on"], p["id"])):
        skipped = []
        for ln in p.get("lines") or []:
            if (p["id"], ln["line"]) in covered:
                skipped.append(ln["line"])
                continue
            lines.append({"source": p["id"], "kind": "purchase order", "line": ln["line"], "date": p["approved_on"],
                          "item": ln["item"], "quantity": ln["quantity"], "unit_price": ln["unit_price"],
                          "value": ln.get("amount"), "po_id": p["id"], "po_line": ln["line"]})
        if skipped:
            orders_skipped.append({"po_id": p["id"], "lines": skipped,
                                   "sentence": f"{p['id']} {join(f'line {n}' for n in skipped)} "
                                               f"{'is' if len(skipped) == 1 else 'are'} covered by an invoice line in the "
                                               "month and not checked again (CP-1)."})
    rows, out_lines, controls = [], [], []
    total = 0
    by_way: dict = {}
    for x in lines:
        label = f"{x['source']} line {x['line']}, {x['item']}"
        qty, price = x["quantity"], x["unit_price"]
        value_c = c(x.get("value") if x.get("value") is not None else amt(cents_of(qty, price)))
        res = {**x, "label": label}
        if is_surcharge(x["item"]):
            others = [y for y in lines if y["source"] == x["source"] and y is not x and not is_surcharge(y["item"])]
            base_c = sum(c(y.get("value") or 0) for y in others)
            share = pct_c(value_c, base_c)
            of = (f"line {others[0]['line']}'s {money_c(base_c)}" if len(others) == 1 else f"the other lines' {money_c(base_c)}")
            res.update({"standing": "rules silent", "share_of_the_other_lines": share})
            rows.append(measure(label, "CP-9", "rules silent",
                                f"{money_c(value_c)}: a surcharge line, and {RULES_HOLD_NOTHING}; {money_c(value_c)} is "
                                f"{pct_words(share)} of {of}. It is not counted as not in the catalogue.",
                                "the line", line_value=amt(value_c), share=share))
            out_lines.append(res)
            continue
        item = match_item(items, x["item"])
        if item is None:
            res.update({"standing": "not in catalogue", "catalogue_item_id": None})
            rows.append(measure(label, "CP-2", "not in catalogue",
                                f"{qty:,} at {money(price)}, {money_c(value_c)} on the line: no catalogue item of "
                                f"{vendor_name(d, vendor_id)} matches its words, so its price is not checked.",
                                "the catalogue", line_value=amt(value_c)))
            out_lines.append(res)
            continue
        mine = sorted((p for p in pls.values() if p.get("catalogue_item_id") == item["id"]), key=lambda p: p["id"])
        now = [p for p in mine if in_force(p, x["date"])]
        res["catalogue_item_id"] = item["id"]
        res["price_lines_in_force"] = [p["id"] for p in now]
        if not now:
            ended = [p for p in mine if str(p.get("valid_to") or "9999") < x["date"]]
            if ended:
                last = max(ended, key=lambda p: p["valid_to"])
                cmp = compare(price, qty, last)
                pct = cmp["difference_percent"] or 0.0
                res.update({"standing": "expired", "against_the_last_price_line": cmp})
                rows.append(measure(label, "CP-6", "expired",
                                    f"{qty:,} at {money(price)} against {last['id']}'s {money(last['price'])}, the last "
                                    f"price line of {item['id']}: {last['id']} ended on {long_date(last['valid_to'])}, "
                                    f"and no price line is in force on {long_date(x['date'])}; against it "
                                    f"{abs(pct):.1f}% {'above' if pct >= 0 else 'below'}, "
                                    f"{money(abs(cmp['difference_on_the_line']))} on the line.", "the catalogue",
                                    against=cmp))
            else:
                res.update({"standing": "expired"})
                rows.append(measure(label, "CP-6", "expired",
                                    f"{qty:,} at {money(price)}: {item['id']} holds no price line in force on "
                                    f"{long_date(x['date'])}.", "the catalogue"))
            out_lines.append(res)
            continue
        if len({c(p["price"]) for p in now}) > 1:
            cmps = [compare(price, qty, p) for p in now]
            res.update({"standing": "disagree", "against_each": cmps})
            rows.append(measure(label, "CP-3, CP-8", "disagree",
                                f"{qty:,} at {money(price)}; two price lines are in force on {long_date(x['date'])}: "
                                + "; ".join(f"by {k['price_line_id']}, {money(k['price_in_force'])}, "
                                            + compare_words(k, qty, price).split(": ", 1)[1] for k in cmps)
                                + ". Each stands after its record; neither is chosen.", "the contract price lines",
                                against_each=cmps))
            for k in cmps:
                by_way.setdefault(x["source"] + str(x["line"]), []).append((k["price_line_id"], c(k["overcharge"])))
            out_lines.append(res)
            continue
        pl = now[0]
        cmp = compare(price, qty, pl)
        total += c(cmp["overcharge"])
        standing = "within tolerance" if cmp["within_tolerance"] else "over tolerance"
        res.update({"standing": standing, "against": cmp})
        rows.append(measure(label, "CP-3, CP-4" + ("" if cmp["within_tolerance"] else ", CP-5"), standing,
                            first_upper(compare_words(cmp, qty, price)) + ".", "the contract price lines", **cmp))
        out_lines.append(res)
        # CP-7: a price line in force created after the line's date
        for p in now:
            if str(p.get("created_on") or "") > x["date"] and str(p.get("valid_from") or "") <= x["date"]:
                earlier = [q for q in mine if q is not p and str(q.get("created_on") or "") <= x["date"]
                           and in_force(q, x["date"], valid_to_before(q, p["created_on"]))]
                before = [compare(price, qty, q) for q in earlier]
                ctl = {"price_line_id": p["id"], "created_on": p["created_on"], "created_by": p.get("created_by"),
                       "valid_from": p["valid_from"], "line": label, "line_date": x["date"],
                       "in_force_before_it_was_created": before}
                controls.append(ctl)
                if before:
                    b = before[0]
                    q = next(q for q in earlier if q["id"] == b["price_line_id"])
                    ch = (q.get("valid_to_changes") or [None])[-1]
                    extra = (f" ({q['id']}'s valid-to was set on {long_date(ch['changed_on'])} to "
                             f"{long_date(ch['valid_to_after'])}; it ran to {long_date(ch['valid_to_before'])} before)"
                             if ch else "")
                    against = (f"against {q['id']}, {money(q['price'])}, in force on {long_date(x['date'])} before "
                               f"{p['id']} was created{extra}, the line is {abs(b['difference_percent']):.1f}% "
                               f"{'above' if b['difference_a_unit'] >= 0 else 'below'}, "
                               f"{money(abs(b['difference_on_the_line']))}")
                else:
                    against = "no other price line was in force on the line's date before it was created"
                rows.append(measure(f"Control point, {p['id']}", "CP-7", "control point",
                                    f"{p['id']} was created on {long_date(p['created_on'])} by {named(d, p.get('created_by'))}, "
                                    f"after the line's date of {long_date(x['date'])} ({label}), with a valid-from of "
                                    f"{long_date(p['valid_from'])}; {against}. The row names the records and no motive.",
                                    "the contract price lines", **{k: v for k, v in ctl.items() if k != "line"}))
    ways = None
    if by_way:
        ways = []
        for key, options in by_way.items():
            for pid, oc in options:
                ways.append({"by": pid, "overcharge": amt(total + oc)})
        text = "; ".join(f"{money(w['overcharge'])} by {w['by']}" for w in ways)
        rows.append(measure("Overcharge in the month", "CP-5, CP-8", "disagree",
                            f"Overcharge in {month_words(ym)}: {text}.", "the lines above", by_way=ways))
    else:
        tail = " as the price lines now stand" if controls else ""
        if not lines:
            text = (f"No invoice dated and no purchase order approved in {month_words(ym)} is held for "
                    f"{vendor_name(d, vendor_id)}; overcharge {money_c(0)}.")
        else:
            text = f"Overcharge in {month_words(ym)}: {money_c(total)}{tail}."
        rows.append(measure("Overcharge in the month", "CP-5", "over tolerance" if total else "within tolerance", text,
                            "the lines above", overcharge=amt(total)))
    proposal = proposal_of(rows, [(("rules silent",), CPC_SILENT), (("disagree",), CPC_DISAGREE),
                                  (("control point",), CPC_CONTROL), (("over tolerance",), CPC_QUERY),
                                  (("expired", "not in catalogue"), CPC_RENEW)], CPC_OK)
    return {"rows": rows, "proposal": proposal, "invoices": invs, "lines": out_lines, "orders_covered": orders_skipped,
            "controls": controls, "overcharge": amt(total), "overcharge_by_way": ways, "items": items}


def items_with_lines(d: dict, items: list) -> list:
    pls = d.get("pc_contract_price_lines", {})
    return [{**x, "price_lines": sorted((p for p in pls.values() if p.get("catalogue_item_id") == x["id"]),
                                        key=lambda p: p["id"])} for x in items]


# ================================================================== the operations
def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def check_of(ident) -> dict:
        rid = upper(ident)
        rec = d().get("pc_onboarding_checks", {}).get(rid)
        if rec is None:
            raise not_found("supplier onboarding check", rid, "The procurement system holds no onboarding check with that "
                                                              "id. Nothing else was looked up and nothing was saved.")
        return rec

    def vendor(ident) -> dict:
        vid = upper(ident)
        v = vendor_of(d(), vid)
        if v is None:
            raise not_found("vendor", vid, "The register holds no vendor with that id. Nothing else was looked up and "
                                           "nothing was saved.")
        return v

    def on_date(value):
        if value is None or str(value).strip() == "":
            return None, None
        return read_date(value, st.settings.company_today)

    # ---------------------------------------------------------------- agent 1
    sob_p = Path(..., description="The supplier onboarding check's id, for example SOB-8201.")

    @reg(app, "get", "/onboarding-checks", "list_onboarding_checks", "List or find supplier onboarding checks",
         "List the supplier onboarding checks (SOB-) as held, each with its prospective supplier, who submitted it and "
         "when, its state, its documents, its screening record and the bank's letter (accounts by their last four digits "
         "only). Filters, all optional: a supplier (SUP-8101 or words of its name), a state (submitted), the date "
         "submitted (2026-11-27 or 27 Nov 2026; today or a hyphen is the company date), and words (a check matches when "
         "any word is in the supplier's name or what it supplies). With no filter every check is listed. A search that "
         "finds nothing answers 200 with an empty list and a sentence. Saved reviews are not listed: drafts_on_file counts "
         "them. It reads only.")
    def list_onboarding_checks(
            supplier: str | None = Query(None, description="A prospective supplier's id, for example SUP-8101, or words of its name."),
            state: str | None = Query(None, description="submitted, or the state of an earlier check."),
            submitted_on: str | None = Query(None, description="Only those submitted on this date. Today or a hyphen is the company date."),
            words_: str | None = Query(None, alias="words", description="Words to look for; a check matches when any word is found.")):
        day, read = on_date(submitted_on)
        sups = d().get("pc_prospective_suppliers", {})
        items = []
        for x in d().get("pc_onboarding_checks", {}).values():
            s = sups.get(x.get("supplier_id"), {})
            if supplier and not (upper(supplier) == x.get("supplier_id") or any_word(supplier, s.get("legal_name"))):
                continue
            if state and flat(x.get("state")) != flat(state):
                continue
            if day and x["submitted_at"][:10] != day:
                continue
            if not any_word(words_, s.get("legal_name"), s.get("supplies")):
                continue
            items.append({**received_only(x, SOB_DRAFTS), "supplier_name": s.get("legal_name")})
        out = found(items, looked_for(words_, supplier=supplier, state=state,
                                      submitted_on=long_date(day) if day else None), "supplier onboarding check")
        if read:
            out["date_read"], out["date_read_sentence"] = day, read
        return out

    @reg(app, "get", "/onboarding-checks/{check_id}", "get_onboarding_check",
         "Get a supplier onboarding check with every onboarding rule worked out",
         "Read one supplier onboarding check whole, in one call: the check with who submitted it and when; the prospective "
         "supplier with its legal name, country of registration, registration number, registered address, its owners as "
         "the registration extract names them, what it supplies, the sponsoring buyer, its email domain and the bank "
         "account on the onboarding form (holder, bank, bank country, last four digits); each document held with its kind, "
         "issuer, issue date, expiry date and, for the insurance certificate, the cover; the screening record with the "
         "service's run date, the lists checked and the result in the service's words; the bank's confirmation letter with "
         "the bank, its date, the holder and the last four digits. Then under added_by_the_company: each of the four "
         "required documents held or not; for each document with an expiry date the days from today to it and whether it "
         "falls on or after the 30th day (exactly the 30th day meets the rule); the cover against USD 1,000,000.00 and any "
         "shortfall (exactly USD 1,000,000.00 meets it); the screening record's age in days (30 days old meets the rule, 31 "
         "does not; a result other than no match is a control point given in the service's words); whether the letter's "
         "holder is the legal name and its account the form's; every vendor in the register and every other prospective "
         "supplier holding the form's or the letter's account, compared on the full number; every declaration of interest "
         "naming an owner or the registered address, compared as whole words ignoring case and spacing; whether the "
         "country is on the register's list (Meridia, Ostrenia, Calvaro), with the system's sentence where the rules hold "
         "nothing; and rule_measures, one row each in the order of the table with a standing in the words of the marks "
         "(met, not met, nothing found, control point, disagree, rules silent) and a sentence. Then "
         "proposal_the_rules_give. Every account is given by its last four digits only. A check not held answers 404 with "
         "the id written out. It onboards no supplier, blocks none and asks the supplier for nothing.")
    def get_onboarding_check(check_id: str = sob_p):
        ck = check_of(check_id)
        r = onboarding_check(d(), ck, today())
        sponsor = employee_of(d(), r["supplier"].get("sponsor_id")) or {}
        return masked({**received_only(ck, SOB_DRAFTS), "supplier": r["supplier"],
                       "submitted_by_name": named(d(), ck.get("submitted_by")),
                       "sponsor": {k: sponsor.get(k) for k in ("id", "name", "title")},
                       "added_by_the_company": {
                           "submitted_written_out": long_time(ck["submitted_at"]), "documents": r["documents"],
                           "the_30th_day": r["the_30th_day"], "expiries": r["expiries"], "cover": r["cover"],
                           "cover_shortfall": r["cover_shortfall"], "screening_age_days": r["screening_age_days"],
                           "bank_letter": r["letter"], "accounts_held_elsewhere": r["accounts_held_elsewhere"],
                           "declarations_found": r["declarations_found"],
                           "country_on_the_registers_list": r["country_on_the_registers_list"],
                           "rule_measures": r["rows"], "standings_sentence": standings_sentence(r["rows"]),
                           "rules_silent_sentence": r["rules_silent_sentence"],
                           "proposal_the_rules_give": r["proposal"],
                           "note": "The system names the records only and judges no person. It onboards no supplier, "
                                   "blocks none and asks the supplier for nothing. The procurement lead decides."}})

    @reg(app, "get", "/onboarding-checks/{check_id}/reviews", "list_onboarding_reviews",
         "List the onboarding reviews saved on a supplier onboarding check",
         "Read every onboarding review saved on one check, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. A saved review changes nothing. With none saved the list is empty "
         "and a sentence says so. A check not held answers 404.")
    def list_onboarding_reviews(check_id: str = sob_p):
        ck = check_of(check_id)
        return drafts_listing(ck.get("review_drafts", []), ck["id"], "onboarding review")

    @reg(app, "post", "/onboarding-checks/{check_id}/reviews", "save_onboarding_check",
         "Save a supplier onboarding check for the procurement lead (draft)",
         "Save the review of one supplier onboarding check: one row each for the documents held, each document with an "
         "expiry date, the cover, the screening record, the bank's letter, the account held elsewhere, the declarations "
         "and the country, each with what the records show, the rule and a mark (met, not met, nothing found, control "
         "point, disagree, rules silent), then the proposal (for the procurement lead, ready to decide; back to the "
         "supplier onboarding officer to complete the record; for the procurement lead, a control point first; for the "
         "procurement lead, the records disagree; for the procurement lead, the rules do not cover it) and an optional "
         "summary. This is a draft, kept on the check with who wrote it, a time and a version number, earlier versions "
         "kept. It onboards no supplier and changes no state. Refused with 422, and nothing saved, when a mark or the "
         "proposal is not one of the words above, no row is sent, or a "
         "text a row needs is blank; 404 for a check not held.")
    def save_onboarding_check(body: OnboardingReview, check_id: str = sob_p):
        ck = check_of(check_id)
        v = st.add_draft(ck, "review_drafts", {"check_id": ck["id"], "rows": [x.model_dump() for x in body.rows],
                                               "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "check_id": ck["id"], "draft": v,
                "message": f"Onboarding review version {v['version']} is saved on {ck['id']}. Nothing was changed."}

    @reg(app, "get", "/interest-declarations", "list_interest_declarations", "List or find declarations of interest",
         "List the declarations of interest (DOI-) employees have made, each with the employee, the date declared, the "
         "person or business named, any address named and the employee's own words. A declaration is a record the "
         "employee made as the policy asks; it says nothing against the employee. Filters, all optional: an employee and "
         "words (any word in the names or the words). A search that finds nothing answers 200 with an empty list and a "
         "sentence. It reads only.")
    def list_interest_declarations(
            employee_id: str | None = Query(None, description="Only this employee's declarations, for example EMP-3033."),
            words_: str | None = Query(None, alias="words", description="Words to look for; a declaration matches when any word is found.")):
        items = [x for x in d().get("pc_interest_declarations", {}).values()
                 if (not employee_id or x.get("employee_id") == upper(employee_id))
                 and any_word(words_, x.get("person_named"), x.get("business_named"), x.get("address_named"), x.get("words"))]
        return found(items, looked_for(words_, employee=employee_id), "declaration of interest")

    # ---------------------------------------------------------------- agent 2
    ven_p = Path(..., description="The vendor's id, for example VEN-504.")
    quarter_q = Query("", description="The quarter, for example 2026-Q3 or Q3 2026. Empty, today or a hyphen is the last "
                                      "complete quarter.")

    def scorecard_record(vendor_id, quarter) -> dict | None:
        return d().get("pc_scorecards", {}).get(f"SCO-{vendor_id}-{quarter}")

    @reg(app, "get", "/supplier-scorecards/{vendor_id}", "get_supplier_scorecard",
         "Get a vendor's scorecard for a quarter with every performance rule worked out",
         "Read one vendor's scorecard figures for one calendar quarter, in one call: the vendor from the register; each "
         "goods receipt with a receipt date in the quarter on the vendor's purchase orders, with its lines, date, site and "
         "who recorded it, and the PO's requester and approver; per line the promised date and any change the company "
         "recorded (from the delivery promises) and the quantity rejected on receipt (from the receipt inspections); each "
         "invoice from the vendor with an invoice date in the quarter (credit notes left out) with its state, its delivery "
         "notes and each return to the vendor. Then under added_by_the_company: per receipt line on time or late and by "
         "how many days (a line received on the promised date is on time); the on-time rate against 95.0%; the quantities "
         "received, rejected and accepted and the accepted rate against 98.0% (exactly 98.0% meets it); per invoice matched "
         "first time or not and the invoice accuracy rate against 90.0%; the weighted score (40% on-time, 30% accepted, "
         "30% invoice accuracy, each rate to one decimal, the score to one decimal) and its band (90.0 or more keep as "
         "approved; 75.0 to 89.9 review with the supplier; below 75.0 an improvement plan; a score exactly on 90.0 or 75.0 "
         "falls in the higher band); where a goods receipt and the vendor's delivery note give a receipt's date or "
         "quantity, or the company moved a promised date, the rates, score and band each way (ways); each receipt recorded "
         "by the PO's requester or approver; and rule_measures in the order of the table with a standing in the words of "
         "the marks (on target, below target, keep as approved, review, improvement plan, nothing found, control point, "
         "disagree, rules silent). Then proposal_the_rules_give. The scorecard's id is SCO-<vendor>-<quarter>. A quarter "
         "not yet complete is read with the figures so far and a sentence says so. " + LIMIT_SENTENCE + " A vendor not "
         "held answers 404 with the id written out. It changes no vendor's status and writes to no supplier.")
    def get_supplier_scorecard(vendor_id: str = ven_p, quarter: str = quarter_q):
        v = vendor(vendor_id)
        q = read_quarter(quarter, st.settings.company_today)
        s = scorecard(d(), v["id"], q)
        rows, proposal = scorecard_rows(d(), v["id"], q, s)
        sid = f"SCO-{v['id']}-{q['quarter']}"
        rec = scorecard_record(v["id"], q["quarter"]) or {}
        complete = (f"{q['quarter']} is complete: {long_date(q['starts_on'])} to {long_date(q['ends_on'])}."
                    if q["complete"] else
                    f"{q['quarter']} is not complete: it ends on {long_date(q['ends_on'])}. The figures are the figures "
                    "so far." if q["started"] else f"{q['quarter']} has not started; nothing is counted yet.")
        silent = [x["sentence"] for x in rows if x["standing"] == "rules silent"]
        return {"id": sid, "vendor": {k: v.get(k) for k in ("id", "name", "supplies", "country", "terms")},
                "quarter": q["quarter"], "quarter_read_sentence": q["read_sentence"], "quarter_sentence": complete,
                "receipts": s["receipts"], "invoices": s["invoices"],
                "drafts_on_file": {"supplier_scorecards": len(rec.get("score_drafts", []))},
                "added_by_the_company": {
                    "quarter_starts_on": q["starts_on"], "quarter_ends_on": q["ends_on"], "quarter_complete": q["complete"],
                    "lines": s["lines"], "figures": s["base"], "ways": s["ways"] if len(s["ways"]) > 1 else [],
                    "receipts_recorded_by_the_requester_or_approver": s["checks"],
                    "receipt_records_that_disagree": s["differences"], "promised_dates_moved_by_the_company": s["changes"],
                    "rule_measures": rows, "standings_sentence": standings_sentence(rows),
                    "rules_silent_sentence": " ".join(silent) if silent else "The performance rules cover this scorecard.",
                    "proposal_the_rules_give": proposal,
                    "note": "The system names the records only and judges no person. It changes no vendor's status and "
                            "writes to no supplier. The category manager decides the scorecard's action."}}

    @reg(app, "get", "/supplier-scorecards", "list_supplier_scorecards", "List the supplier scorecards saved",
         "List the supplier scorecards saved as drafts (SCO-<vendor>-<quarter>): one item for each version saved, "
         "scorecard by scorecard and oldest first, each with its scorecard id, vendor, quarter, version number, who wrote "
         "it and when, its rows, its proposal and its summary, so the last item of a scorecard is its newest. Filters, "
         "both optional: a vendor (VEN-504) and a quarter (2026-Q3; today or a hyphen is the last complete quarter). With "
         "none saved the list is empty and a sentence says so. It reads only.")
    def list_supplier_scorecards(
            vendor_id: str | None = Query(None, description="Only this vendor's scorecards, for example VEN-504."),
            quarter: str | None = Query(None, description="Only this quarter, for example 2026-Q3.")):
        qq = read_quarter(quarter, st.settings.company_today)["quarter"] if quarter is not None and str(quarter).strip() != "" else None
        held = sorted((x for x in d().get("pc_scorecards", {}).values()
                       if (not vendor_id or x["vendor_id"] == upper(vendor_id)) and (not qq or x["quarter"] == qq)),
                      key=lambda x: x["id"])
        items = [{"id": x["id"], "vendor_id": x["vendor_id"], "quarter": x["quarter"], **ver}
                 for x in held for ver in x.get("score_drafts", [])]
        return found(items, looked_for(None, vendor=vendor_id, quarter=qq), "supplier scorecard")

    @reg(app, "post", "/supplier-scorecards/{vendor_id}", "save_supplier_scorecard",
         "Save a supplier scorecard for the category manager (draft)",
         "Save the scorecard of one vendor for one quarter as SCO-<vendor>-<quarter>: the quarter (empty, today or a "
         "hyphen is the last complete quarter), one row each for on-time delivery, quality, invoice accuracy and the "
         "weighted score, then the receipt check and a row for each disagreement or company change, each with what the "
         "records show, the rule and a mark (on target, below target, keep as approved, review, improvement plan, nothing "
         "found, control point, disagree, rules silent), then the proposal (for the category manager, keep as approved; "
         "review with the supplier; an improvement plan; a control point first; the records disagree; the rules do not "
         "cover it) and an optional summary. This is a draft, kept with who wrote it, a time and a version number, earlier "
         "versions kept. It changes no vendor's status and writes to no supplier. Refused with 422, and nothing saved, when "
         "a mark, the proposal or the quarter cannot be read, no row is sent, or a text a row needs is blank; 409 when the "
         "quarter has not started; 404 for a vendor not held.")
    def save_supplier_scorecard(body: Scorecard, vendor_id: str = ven_p):
        v = vendor(vendor_id)
        q = read_quarter(body.quarter, st.settings.company_today)
        if not q["started"]:
            raise HTTPException(409, f"{q['quarter']} starts on {long_date(q['starts_on'])}. A scorecard is saved once its "
                                     "quarter has started. Nothing was saved.")
        book = d().setdefault("pc_scorecards", {})
        sid = f"SCO-{v['id']}-{q['quarter']}"
        rec = book.setdefault(sid, {"id": sid, "vendor_id": v["id"], "quarter": q["quarter"], "score_drafts": []})
        ver = st.add_draft(rec, "score_drafts", {"scorecard_id": sid, "rows": [x.model_dump() for x in body.rows],
                                                 "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "scorecard_id": sid, "draft": ver,
                "message": f"Scorecard version {ver['version']} is saved as {sid}. Nothing was changed and nothing was sent."}

    # ---------------------------------------------------------------- agent 3
    @reg(app, "get", "/risk-entries", "list_risk_entries", "List or find supplier risk entries",
         "List the supplier risk entries (SRK-) as held, each with its vendor, its kind (public liability insurance, credit "
         "rating, quality incident, payment terms change, or another kind), what it records, its source, who recorded it "
         "and when, its state (open or closed) and any documents attached. Filters, all optional: a vendor, a kind, a state "
         "and words (any word in what it records). A search that finds nothing answers 200 with an empty list and a "
         "sentence. It reads only.")
    def list_risk_entries(
            vendor_id: str | None = Query(None, description="Only this vendor's entries, for example VEN-504."),
            kind: str | None = Query(None, description="Only this kind, for example credit rating."),
            state: str | None = Query(None, description="open or closed."),
            words_: str | None = Query(None, alias="words", description="Words to look for; an entry matches when any word is found.")):
        items = sorted((x for x in d().get("pc_risk_entries", {}).values()
                        if (not vendor_id or x.get("vendor_id") == upper(vendor_id))
                        and (not kind or flat(kind) in flat(x.get("kind")))
                        and (not state or flat(x.get("state")) == flat(state))
                        and any_word(words_, x.get("records"), x.get("kind"))), key=lambda x: x["id"])
        return found(items, looked_for(words_, vendor=vendor_id, kind=kind, state=state), "supplier risk entry")

    @reg(app, "get", "/supplier-risk/{vendor_id}", "get_supplier_risk_review",
         "Get a vendor's risk record with every supplier risk rule worked out",
         "Read one vendor's risk record whole, in one call: the vendor from the register with its terms; every risk entry "
         "for it, open and closed, with its kind, what it records, the source, who recorded it and when, its state and any "
         "documents attached; from payables the vendor's bank details (account on file and its date, earlier accounts, by "
         "their last four digits) and every bank change request with its state and channel; the vendor's category and its "
         "spend rows. Then under added_by_the_company: per certificate or insurance entry the days from today to expiry "
         "and its level (expired or within 30 days act, the 30th day included; 31st to 60th day watch; 61st day or later "
         "clear), by each record where two give an expiry; the vendor's spend in the twelve months to the end of last "
         "month, its category's, and its share to one decimal (above 70.0% watch; exactly 70.0% clear); each payment terms "
         "change asked or applied and each bank change applied in the 90 days up to today with its days ago (90 days "
         "counts, 91 does not); each open quality incident with its days open (watch; more than 30 days act); the latest "
         "rating with its level (A or B clear, C watch, D or E act); each bank change request open, a control point; an "
         "entry of another kind with the system's sentence; the band (any act, or three or more watch, act now; one or two "
         "watch, watch; none, no action), each way where two records disagree; and rule_measures in the order of the table "
         "with a standing in the words of the marks (act, watch, clear, nothing found, control point, disagree, rules "
         "silent). Then proposal_the_rules_give. " + LIMIT_SENTENCE + " A vendor not held answers 404 with the id written "
         "out. It blocks no supplier, changes no terms and writes to no one.")
    def get_supplier_risk_review(vendor_id: str = ven_p):
        v = vendor(vendor_id)
        r = risk_review(d(), v["id"], today())
        bank = next((x for x in d().get("ap_vendor_bank_details", {}).values() if x.get("vendor_id") == v["id"]), None)
        reqs = sorted((x for x in d().get("ap_bank_change_requests", {}).values() if x.get("vendor_id") == v["id"]),
                      key=lambda x: x["id"])
        cat = category_of(d(), v["id"])
        spend_rows = sorted((x for x in d().get("pc_category_spend", {}).values() if x.get("vendor_id") == v["id"]),
                            key=lambda x: x["month"])
        rec = d().get("pc_risk_reviews", {}).get(f"SRR-{v['id']}") or {}
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        return masked({"id": v["id"], "vendor": {k: v.get(k) for k in ("id", "name", "supplies", "country", "terms")},
                       "risk_entries": r["entries"], "bank_details": bank,
                       "bank_change_requests": [{k: x.get(k) for k in ("id", "channel", "received_at", "state", "asks",
                                                                         "applied_on")} for x in reqs],
                       "category": cat, "spend_rows": spend_rows,
                       "drafts_on_file": {"supplier_risk_reviews": len(rec.get("review_drafts", []))},
                       "added_by_the_company": {
                           "certificates": r["certificates"], "spend": r["spend"], "changes_in_90_days": r["changes"],
                           "open_quality_incidents": r["incidents"], "latest_rating": r["rating"],
                           "bank_change_requests_open": r["open_requests"], "entries_of_another_kind": r["silent_entries"],
                           "band": r["bands"][0]["band"] if len(r["bands"]) == 1 else None,
                           "band_each_way": r["bands"] if len(r["bands"]) > 1 else [],
                           "rule_measures": r["rows"], "standings_sentence": standings_sentence(r["rows"]),
                           "rules_silent_sentence": " ".join(silent) if silent else "The supplier risk rules cover every entry.",
                           "proposal_the_rules_give": r["proposal"],
                           "note": "The system names the records only and judges no person. It blocks no supplier, "
                                   "changes no terms and writes to no one. The procurement lead decides."}})

    @reg(app, "get", "/supplier-risk/{vendor_id}/reviews", "list_supplier_risk_reviews",
         "List the supplier risk reviews saved on a vendor",
         "Read every supplier risk review saved on one vendor, oldest first, each with its version number, who wrote it "
         "and when, its rows, its proposal and its summary. A saved review changes nothing. With none saved the list is "
         "empty and a sentence says so. A vendor not held answers 404.")
    def list_supplier_risk_reviews(vendor_id: str = ven_p):
        v = vendor(vendor_id)
        rec = d().get("pc_risk_reviews", {}).get(f"SRR-{v['id']}") or {}
        return drafts_listing(rec.get("review_drafts", []), v["id"], "supplier risk review")

    @reg(app, "post", "/supplier-risk/{vendor_id}/reviews", "save_supplier_risk_review",
         "Save a supplier risk review for the procurement lead (draft)",
         "Save the risk review of one vendor: one row per certificate or insurance entry, then the spend share, the "
         "changes, the quality incidents, the rating, any entry of another kind, the bank change request and the band last, "
         "each with what the records show, the rule and a mark (act, watch, clear, nothing found, control point, disagree, "
         "rules silent), then the proposal (for the procurement lead, no action; watch; act now; a control point first; "
         "the records disagree; the rules do not cover it) and an optional summary. This is a draft, kept on the vendor's "
         "risk record with who wrote it, a time and a version number, earlier versions kept. It blocks no supplier and "
         "changes no terms. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, no row is sent, or a "
         "text a row needs is blank; 404 for a vendor not held.")
    def save_supplier_risk_review(body: RiskReview, vendor_id: str = ven_p):
        v = vendor(vendor_id)
        rec = d().setdefault("pc_risk_reviews", {}).setdefault(f"SRR-{v['id']}", {"id": f"SRR-{v['id']}", "vendor_id": v["id"],
                                                                         "review_drafts": []})
        ver = st.add_draft(rec, "review_drafts", {"vendor_id": v["id"], "rows": [x.model_dump() for x in body.rows],
                                                  "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "vendor_id": v["id"], "draft": ver,
                "message": f"Supplier risk review version {ver['version']} is saved on {v['id']}. Nothing was changed."}

    # ---------------------------------------------------------------- agent 4
    month_q = Query("", description="The month, for example November 2026 or 2026-11. Empty, today or a hyphen is the "
                                    "current month; last month is the month before, the month a clock run checks.")

    @reg(app, "get", "/catalogue-items", "list_catalogue_items", "List a vendor's catalogue items with their price lines",
         "List the catalogue items (CAT-) as held, each with its vendor, its item words, its unit and every contract price "
         "line (CPL-) for it: the price, valid from, valid to, when and by whom it was created and any earlier valid-to it "
         "replaced. Filters, both optional: a vendor and words (any word in the item words). A search that finds nothing "
         "answers 200 with an empty list and a sentence. It reads only.")
    def list_catalogue_items(
            vendor_id: str | None = Query(None, description="Only this vendor's items, for example VEN-525."),
            words_: str | None = Query(None, alias="words", description="Words to look for; an item matches when any word is found.")):
        items = sorted((x for x in d().get("pc_catalogue_items", {}).values()
                        if (not vendor_id or x.get("vendor_id") == upper(vendor_id))
                        and any_word(words_, x.get("item_words") or x.get("item"))), key=lambda x: x["id"])
        return found(items_with_lines(d(), items), looked_for(words_, vendor=vendor_id), "catalogue item")

    @reg(app, "get", "/catalogue-price-checks/{vendor_id}", "get_catalogue_price_check",
         "Get a vendor's lines for a month checked against the contract price lines",
         "Read one vendor's lines for one month, in one call: the vendor from the register; its catalogue items, each with "
         "every contract price line (price, valid from, valid to, created when and by whom, any earlier valid-to it "
         "replaced); the vendor's invoices dated in the month with their lines, and its purchase orders approved in the "
         "month with their lines. Then under added_by_the_company: the lines checked (the invoice lines dated in the "
         "month, then the lines of purchase orders approved in the month that no invoice line in the month covers; a "
         "line's date is the invoice date or the approval date); per line the catalogue item its words match (whole words, "
         "ignoring case) or the system's sentence that none does, or that it is a surcharge or adjustment line; the price "
         "line or lines in force on the line's date (both days included); the difference per unit, in percent to one "
         "decimal and in USD on the line; within or over the 1.0% tolerance (exactly 1.0% above is within; any price below "
         "is within); the overcharge on a line over (the difference times the quantity); for an item with no line in force "
         "the last price line and the difference against it; for a price line created after the line's date with a "
         "valid-from on or before it, the line against the price line in force before it was created; the month's total "
         "overcharge, by each price line where two are in force at different prices; and rule_measures with a standing in "
         "the words of the marks (within tolerance, over tolerance, expired, not in catalogue, control point, disagree, "
         "rules silent). Then proposal_the_rules_give. " + LIMIT_SENTENCE + " A vendor not held answers 404 with the id "
         "written out. It changes no price, raises no query and writes to no supplier.")
    def get_catalogue_price_check(vendor_id: str = ven_p, month: str = month_q):
        v = vendor(vendor_id)
        ym, read = read_month(month, st.settings.company_today)
        r = price_check(d(), v["id"], ym)
        pos = sorted((p for p in d().get("ap_purchase_orders", {}).values() if p.get("vendor_id") == v["id"]
                      and str(p.get("approved_on") or "")[:7] == ym), key=lambda p: p["id"])
        cid = f"CPC-{v['id']}-{ym}"
        rec = d().get("pc_price_checks", {}).get(cid) or {}
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        return {"id": cid, "vendor": {k: v.get(k) for k in ("id", "name", "supplies", "country")},
                "month": month_words(ym), "month_read_sentence": read,
                "catalogue_items": items_with_lines(d(), sorted(r["items"], key=lambda x: x["id"])),
                "invoices": [{k: i.get(k) for k in ("id", "vendor_invoice_number", "invoice_date", "po_id", "lines", "net",
                                                     "tax", "gross", "state")} for i in r["invoices"]],
                "purchase_orders": [{k: p.get(k) for k in ("id", "requester_id", "approver_id", "approved_on", "lines",
                                                           "total")} for p in pos],
                "drafts_on_file": {"catalogue_price_checks": len(rec.get("check_drafts", []))},
                "added_by_the_company": {
                    "lines_checked": r["lines"], "orders_covered_by_invoices": r["orders_covered"],
                    "control_points": r["controls"], "overcharge_in_the_month": r["overcharge"]
                    if r["overcharge_by_way"] is None else None, "overcharge_by_way": r["overcharge_by_way"] or [],
                    "rule_measures": r["rows"], "standings_sentence": standings_sentence(r["rows"]),
                    "rules_silent_sentence": " ".join(silent) if silent else "The catalogue price rules cover every line.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only and judges no person. It changes no price, raises no query "
                            "and writes to no supplier. The buyer decides."}}

    @reg(app, "get", "/catalogue-price-checks", "list_catalogue_price_checks", "List the catalogue price checks saved",
         "List the catalogue price checks saved as drafts (CPC-<vendor>-<month>): one item for each version saved, check "
         "by check and oldest first, each with its check id, vendor, month, version number, who wrote it and when, its "
         "rows, its proposal and its summary, so the last item of a check is its newest. Filters, both "
         "optional: a vendor and a month (November 2026 or 2026-11; today or a hyphen is the current month, last month "
         "the month before). With none "
         "saved the list is empty and a sentence says so. It reads only.")
    def list_catalogue_price_checks(
            vendor_id: str | None = Query(None, description="Only this vendor's checks, for example VEN-525."),
            month: str | None = Query(None, description="Only this month, for example November 2026.")):
        ym = read_month(month, st.settings.company_today)[0] if month is not None and str(month).strip() != "" else None
        held = sorted((x for x in d().get("pc_price_checks", {}).values()
                       if (not vendor_id or x["vendor_id"] == upper(vendor_id)) and (not ym or x["month"] == ym)),
                      key=lambda x: x["id"])
        items = [{"id": x["id"], "vendor_id": x["vendor_id"], "month": x["month"], **ver}
                 for x in held for ver in x.get("check_drafts", [])]
        return found(items, looked_for(None, vendor=vendor_id, month=month_words(ym) if ym else None),
                     "catalogue price check")

    @reg(app, "post", "/catalogue-price-checks/{vendor_id}", "save_catalogue_price_check",
         "Save a catalogue price check for the buyer (draft)",
         "Save the price check of one vendor for one month as CPC-<vendor>-<month>: the month (empty, today or a hyphen is "
         "the current month; last month is the month before), one row for each line checked, a row of its own for each control point and the month's "
         "overcharge last, each with what the records show, the rule and a mark (within tolerance, over tolerance, "
         "expired, not in catalogue, control point, disagree, rules silent), then the proposal (for the buyer, prices as "
         "contracted; a price query for the supplier; price lines to renew or add; a control point first; the records "
         "disagree; the rules do not cover it) and an optional summary. This is a draft, kept with who wrote it, a time and "
         "a version number, earlier versions kept. It changes no price, raises no query and writes to no supplier. Refused "
         "with 422, and nothing saved, when a mark, the proposal or the month cannot be read, no row is sent, or a text a row "
         "needs is blank; 409 when the month has not started; 404 for a vendor not held.")
    def save_catalogue_price_check(body: PriceCheck, vendor_id: str = ven_p):
        v = vendor(vendor_id)
        ym, _ = read_month(body.month, st.settings.company_today)
        if ym > today()[:7]:
            raise HTTPException(409, f"{month_words(ym)} starts on {long_date(ym + '-01')}. A price check is saved once its "
                                     "month has started. Nothing was saved.")
        cid = f"CPC-{v['id']}-{ym}"
        rec = d().setdefault("pc_price_checks", {}).setdefault(cid, {"id": cid, "vendor_id": v["id"], "month": ym,
                                                                     "check_drafts": []})
        ver = st.add_draft(rec, "check_drafts", {"check_id": cid, "rows": [x.model_dump() for x in body.rows],
                                                 "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "check_id": cid, "draft": ver,
                "message": f"Catalogue price check version {ver['version']} is saved as {cid}. No price was changed and "
                           "nothing was sent."}
