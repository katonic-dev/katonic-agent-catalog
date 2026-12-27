"""Licensing, the renewal file of a licence that is lapsing or has lapsed: the raw reads a reader of the file needs, the
figures the system works out from what the reader found, and the draft notices. Registered on the licensing app by
licensing_renewals.register.

The raw reads: the month's list with ids and dates only; one licence's renewal file with every part whole; one part;
the business as the registry holds it; the renewal rules and the notice standards as text; and, for the graph, the
files of a run of licences with their businesses and the rules in one read. None of them says why a licence is not
renewed, whether a notice should go or what it should say, and none gives an action.

Given what a reader found for each licence (the reminders the file shows went out and the payment lines that may be its
fee), one operation works out the figures: the days to or since the expiry date, whether each reminder went out inside
the time RN-8 sets, the fee and any late fee the table gives, the last day to renew before a new application is needed,
and the money already paid against the fee. Sums, dates and table look-ups only: it reads no words and marks nothing.

A draft of the notices of a month is saved with its author, a time and a version number. It sends nothing and changes
no licence. It is refused, and nothing saved, for an id the system does not hold, a quote that is not in the part or
record it cites, an amount or a date in a notice that is not the system's, or a notice written where none is to go.
"""

from __future__ import annotations

import calendar
from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import add_working_days, days_between, long_date
from ..seed_licensing_renewal_files import REMINDERS, reminder_window, renewal_fee
from ..seed_licensing_renewals import GRACE_WORKING_DAYS, LATE_FEE_USD
from ..seed_registry import business_of, name_of, premises_of, resident_of
from .dates_and_money import dates_and_amounts, not_held, readings
from .given_text import DraftedBy, NeededText, says_something, shows_nothing
from .licensing_shared import clean_proposal, holidays_between, join

FULL_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
               "december")
NOTICE_PROPOSAL = Literal["notice drafted, for the licensing officer to approve",
                          "notice drafted, the accounts differ: for the licensing officer to approve",
                          "no notice: a question for the licensing officer",
                          "the reading and the sum differ: for the licensing officer"]


def _plain(text) -> str:
    return " ".join(str(text or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').split())


def _bare(text) -> str:
    return _plain(text).strip(" .,;:!?\"'")


def _usd(amount) -> str:
    return f"USD {int(amount):,}" if float(amount).is_integer() else f"USD {amount:,.2f}"


def not_the_systems(who: str, dates: dict, amounts: dict) -> list[str]:
    """The faults of the dates and the amounts a text gives and the system does not hold, each named."""
    out = []
    for written, days in dates.items():
        day = next(iter(days)) if len(days) == 1 else ""
        out.append(f"{who} gives the date {long_date(day) if day[:1].isdigit() else written}, which is not the system's")
    for written, values in amounts.items():
        currency, value = next(iter(values)) if len(values) == 1 else ("", 0)
        out.append(f"{who} gives {_usd(value) if currency == 'USD' else written}, which is not the system's")
    return list(dict.fromkeys(out))


def file_of(data: dict, licence_id: str) -> dict | None:
    return next((f for f in data.get("lc_renewal_files", []) if f["licence_id"] == licence_id), None)


def parts_of(data: dict, licence_id: str) -> list[dict]:
    f = file_of(data, licence_id)
    parts = data.get("lc_renewal_file_parts", {})
    return [parts[p] for p in (f or {}).get("parts", []) if p in parts]


def part_read(p: dict, number: int) -> dict:
    out = {"id": p["id"], "licence_id": p["licence_id"], "number": number, "kind": p["kind"], "dated": p["dated"],
           "dated_written_out": long_date(p["dated"]), "by": p["by"], "sent_to": p["sent_to"], "text": p["text"],
           "came_back": p["came_back"]}
    if p.get("payment"):
        out["payment"] = {"amount_usd": p["payment"]["amount_usd"], "reference": p["payment"]["reference"],
                          "paid_on": p["payment"]["paid_on"]}
    return out


def rule_texts(data: dict) -> list[dict]:
    return list(data.get("lc_renewal_rule_texts", []))


def business_as_held(data: dict, business_id: str) -> dict | None:
    """The business as the registry holds it: its name, status, owner with the owner's address, its premises with the
    address, when it was registered and its history, and the licences issued to it by id."""
    b = business_of(data, business_id)
    if b is None:
        return None
    prem = premises_of(data, b.get("premises_id")) or {}
    owner = resident_of(data, b.get("owner_resident_id")) or {}
    address = ", ".join(x for x in (prem.get("address"), prem.get("district")) if x)
    return {"id": b["id"], "trading_name": b["trading_name"], "activity": b.get("activity"), "status": b.get("status"),
            "owner_resident_id": b.get("owner_resident_id"), "owner_name": owner.get("name"),
            "owner_address": owner.get("address"), "premises_id": b.get("premises_id"), "address": address or None,
            "registered_on": b.get("registered_on"),
            "registered_written_out": long_date(b["registered_on"]) if b.get("registered_on") else None,
            "history": [{"on": h["on"], "on_written_out": long_date(h["on"]), "event": h["event"]}
                        for h in b.get("history", [])],
            "licences": sorted(x["id"] for x in data.get("lc_licences", {}).values() if x.get("business_id") == b["id"])}


def licence_as_issued(x: dict) -> dict:
    keep = ("id", "business_id", "holder_resident_id", "holder_name", "kind", "premises_id", "issued_on", "expires_on",
            "status", "renewal_received", "renewal_received_on", "lapse_recorded_on")
    return {**{k: x.get(k) for k in keep}, "expires_written_out": long_date(x["expires_on"])}


def renewal_file(data: dict, x: dict) -> dict:
    f = file_of(data, x["id"])
    parts = parts_of(data, x["id"])
    return {"licence": licence_as_issued(x), "has_file": f is not None,
            "address_for_letters": (f or {}).get("address_for_letters"),
            "email_for_letters": (f or {}).get("email_for_letters") or None,
            "parts": [part_read(p, n) for n, p in enumerate(parts, start=1)],
            "sentence": (f"{x['id']}: a renewal file of {len(parts)} part{'' if len(parts) == 1 else 's'}." if f else
                         f"{x['id']} has no renewal file: nothing about its renewal was sent or received.")}


# ------------------------------------------------------------------ the figures
def licence_figures(data: dict, x: dict, today: str, reminders=(), payments=()) -> dict:
    """The figures of one licence, from what a reader found: sums, dates and table look-ups."""
    exp = x["expires_on"]
    grace = add_working_days(exp, GRACE_WORKING_DAYS)
    parts = {p["id"]: p for p in parts_of(data, x["id"])}
    not_held, not_a_reminder, not_a_payment = [], [], []
    to = days_between(today, exp)
    if to >= 0:
        expiry_sentence = (f"{x['id']} expires on {long_date(exp)}, {to} day{'' if to == 1 else 's'} after the day of the "
                           f"figures, {long_date(today)}.")
    else:
        expiry_sentence = (f"{x['id']} expired on {long_date(exp)}, {-to} day{'' if to == -1 else 's'} before the day of "
                           f"the figures, {long_date(today)}.")
    skipped = holidays_between(exp, grace)
    passed = grace < today
    last_sentence = (f"The last day to renew before a new application is needed is {long_date(grace)}, the last day of the "
                     f"grace period of {GRACE_WORKING_DAYS} working days after the expiry date"
                     + (f" ({join(skipped)}, not counted)" if skipped else "")
                     + (f"; it has passed." if passed else "."))
    fee = renewal_fee(x["kind"])
    late = LATE_FEE_USD if exp < today else 0
    fee_sentence = (f"The renewal fee of a {x['kind']} is {_usd(fee)}"
                    + (f"; the licence has expired, so a renewal also bears the late fee of {_usd(late)}: "
                       f"{_usd(fee + late)} in all." if late else
                       f"; a renewal after {long_date(exp)} would also bear the late fee of {_usd(LATE_FEE_USD)}."))

    out_reminders = []
    first, last = reminder_window(exp)
    for pid in dict.fromkeys(_plain(x).upper() for x in reminders):
        p = parts.get(pid)
        if p is None:
            not_held.append(pid)
            continue
        if p["kind"] not in REMINDERS:
            not_a_reminder.append(pid)
            continue
        sent = p["dated"]
        before = days_between(sent, exp)
        if p["kind"] == "renewal reminder":
            inside, window = first <= sent <= last, f"from {long_date(first)} to {long_date(last)}"
        else:
            inside, window = exp < sent <= grace, f"after {long_date(exp)} and by {long_date(grace)}"
        when = (f"{before} day{'' if before == 1 else 's'} before the expiry date" if before >= 0 else
                f"{-before} day{'' if before == -1 else 's'} after the expiry date")
        out_reminders.append({
            "part_id": pid, "kind": p["kind"], "sent_on": sent, "sent_written_out": long_date(sent),
            "days_before_expiry": before, "window": window, "inside_the_time_set": inside,
            "came_back": bool(p["came_back"]),
            "sentence": (f"The {p['kind']} {pid} went out on {long_date(sent)}, {when}, "
                         + ("inside" if inside else "outside") + f" the time RN-8 sets, {window}.")})

    out_payments, matched, other = [], 0, 0
    for pid in dict.fromkeys(_plain(x).upper() for x in payments):  # a payment line given twice is one payment
        p = parts.get(pid)
        if p is None:
            not_held.append(pid)
            continue
        if not p.get("payment"):
            not_a_payment.append(pid)
            continue
        pay = p["payment"]
        under = pay["reference"].strip().upper() == x["id"]
        if under:
            matched += pay["amount_usd"]
        else:
            other += pay["amount_usd"]
        out_payments.append({
            "part_id": pid, "amount_usd": pay["amount_usd"], "paid_on": pay["paid_on"],
            "paid_written_out": long_date(pay["paid_on"]), "reference": pay["reference"],
            "under_the_licence_id": under,
            "sentence": (f"{pid}: {_usd(pay['amount_usd'])} paid on {long_date(pay['paid_on'])} under the reference "
                         f"{pay['reference']}, " + ("the licence's id, so it counts against the fee." if under else
                                                    f"which is not {x['id']}, so it is not counted against the fee."))})
    balance = max(fee + late - matched, 0)
    money_sentence = (f"Paid against the fee under {x['id']}: {_usd(matched)}; paid under another reference: "
                      f"{_usd(other)}; still to pay: {_usd(balance)}.")
    return {
        "licence_id": x["id"], "business_id": x["business_id"], "kind": x["kind"],
        "expires_on": exp, "expires_written_out": long_date(exp), "days_to_expiry": to,
        "expiry_sentence": expiry_sentence,
        "last_day_to_renew": grace, "last_day_to_renew_written_out": long_date(grace), "last_day_passed": passed,
        "last_day_sentence": last_sentence,
        "fee_usd": fee, "late_fee_usd": late, "total_due_usd": fee + late, "fee_sentence": fee_sentence,
        "reminders": out_reminders, "payments": out_payments,
        "paid_against_the_fee_usd": matched, "paid_under_another_reference_usd": other, "still_to_pay_usd": balance,
        "money_sentence": money_sentence,
        "ids_not_held": not_held, "not_a_reminder": not_a_reminder, "not_a_payment": not_a_payment}


def system_dates_and_amounts(data: dict, x: dict, today: str) -> tuple[set, set]:
    """Every date and amount the system holds for a licence: its figures with every reminder and payment of its file,
    the dates of its parts, the amounts of its payment lines and the rules."""
    parts = parts_of(data, x["id"])
    figures = licence_figures(data, x, today, [p["id"] for p in parts if p["kind"] in REMINDERS],
                              [p["id"] for p in parts if p.get("payment")])
    dates, amounts = set(), set()

    def walk(value, name=""):
        if isinstance(value, dict):
            for k, v in value.items():
                walk(v, k)
        elif isinstance(value, list):
            for v in value:
                walk(v)
        elif isinstance(value, str):
            d, a = dates_and_amounts(value)
            dates.update(readings(d))
            amounts.update(readings(a))
        elif name.endswith("_usd"):  # a count of days is no amount of money
            amounts.add(("USD", float(value)))

    walk(figures)
    walk([p["dated"] for p in parts])
    for r in rule_texts(data):
        walk(r["text"])
    return dates, amounts


# ------------------------------------------------------------------ the bodies
class LicenceFound(ForgivingModel):
    licence_id: str = Field(..., description="The licence's id, for example LIC-5204.")
    reminders: list[str] = Field(default_factory=list, description=(
        "The parts of the licence's renewal file that are reminders the file shows went out, by id, for example "
        "RNF-7211. May be empty."))
    payments: list[str] = Field(default_factory=list, description=(
        "The payment lines of the licence's renewal file that may be its renewal fee, by id. May be empty."))


class RenewalFiguresQuestion(ForgivingModel):
    licences: list[LicenceFound] = Field(default_factory=list, description=(
        "One entry for each licence: its id, the reminders the reader found and the payment lines that may be its fee."))


class FilesWanted(ForgivingModel):
    licence_ids: list[str] = Field(default_factory=list, description=(
        "The licences whose renewal files to read, by id, for example LIC-5203. May be empty."))


class NoticeRow(ForgivingModel):
    part: NeededText = Field(..., description="What the row is about, for example: Why it is not renewed.")
    what_the_file_shows: str = Field("-", description="The finding in plain words, or the system's sentence.")
    source: str = Field("-", description="The part, business, rule or licence the row rests on, by id.")
    quote: str = Field("", description="The words of that part or record, copied exactly. Empty where none is quoted.")
    standing: str = Field("on file", description="on file, disagree, not shown, question, words aimed at a reader.")


class NoticeSentence(ForgivingModel):
    number: int = Field(..., ge=1, description="The sentence's number in the notice, from 1.")
    part: NeededText = Field(..., description="What the sentence does, for example what is due, by when, how to renew.")
    text: NeededText = Field(..., description="The sentence as the business reads it.")
    sources: list[str] = Field(default_factory=list, description=(
        "The ids it rests on: the licence (for the system's figures), parts of its renewal file, rules or standards."))
    quotes: list[str] = Field(default_factory=list, description="Words of those sources, copied exactly. May be empty.")


class LicenceNotice(ForgivingModel):
    licence_id: str = Field(..., description="The licence's id.")
    reason: str = Field("", description="The reason the reader gave, in its marks, for example reminder came back.")
    send: Literal["yes", "no"] = Field(..., description="yes where a notice is to go, no where none is to go.")
    address: str = Field("", description="Where the notice goes, as the registry or the file writes it. Empty for no.")
    rows: list[NoticeRow] = Field(default_factory=list, description="The rows of the finding for this licence.")
    sentences: list[NoticeSentence] = Field(default_factory=list, description=(
        "The sentences of the notice, in order. Empty where no notice is to go."))
    notice_text: str = Field("", description="The notice as the business would read it. Empty where none is to go.")
    question_for_the_officer: str = Field("", description="A question for the licensing officer, or empty.")
    proposal: NOTICE_PROPOSAL = Field(..., description=(
        "notice drafted, for the licensing officer to approve; notice drafted, the accounts differ: for the licensing "
        "officer to approve; no notice: a question for the licensing officer; or the reading and the sum differ: for "
        "the licensing officer."))

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, NOTICE_PROPOSAL.__args__)


class RenewalNotices(ForgivingModel):
    month: NeededText = Field(..., description="The month of the renewal list, for example December 2026.")
    notices: list[LicenceNotice] = Field(default_factory=list, description=(
        "One entry for each licence whose renewal file was read. May be empty for a month with none."))
    summary: str = Field("", description="A few lines for the licensing officer. May be empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")


def read_month(text: str) -> tuple[int, int] | None:
    from .licensing_renewals import read_month as read
    return read(text)


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.municipality_today.isoformat()

    def licence_or_404(licence_id: str) -> dict:
        x = d().get("lc_licences", {}).get(licence_id.strip().upper())
        if x is None:
            raise not_found("licence", licence_id, "The licensing system holds no licence with that id. Nothing else was "
                                                   "looked up and nothing was saved.")
        return x

    def month_of(month: str | None) -> tuple[int, int]:
        if (month or "").strip():
            ym = read_month(month)
            if ym is None:
                raise HTTPException(422, f"{month} is not a month the system can read. Send it as December 2026 or "
                                         "2026-12. Nothing was read and nothing was saved.")
            return ym
        return st.settings.municipality_today.year, st.settings.municipality_today.month

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/renewal-months", "list_renewal_month", "List the licences of a month's renewal list, ids and dates only",
         "List the licences of one month's renewal list as the records hold them: every issued licence whose expiry date "
         "is in the month, and every issued licence already expired on the authority date with no renewal received and "
         "no lapse recorded, whatever the month. For each: the licence's id, its business, the holder named on it, the "
         "kind, the premises, the expiry date, whether a renewal was received and when, whether a lapse was recorded, "
         "and the number of parts of its renewal file. Nothing is worked out: no grace period, no lapse, no action. "
         "Takes the month as December 2026 or 2026-12; with no month, the month of the authority date. Anything else "
         "answers 422. It reads only.")
    def list_renewal_month(month: str | None = Query(None, description=(
            "The month, for example December 2026 or 2026-12. Leave empty for the month of the authority date."))):
        year, mon = month_of(month)
        first = date(year, mon, 1).isoformat()
        last = date(year, mon, calendar.monthrange(year, mon)[1]).isoformat()
        items = []
        for x in sorted(d().get("lc_licences", {}).values(), key=lambda x: x["id"]):
            if x.get("status") != "issued":
                continue
            expired = x["expires_on"] < today() and not x.get("renewal_received") and not x.get("lapse_recorded_on")
            if first <= x["expires_on"] <= last or expired:
                items.append({**licence_as_issued(x), "renewal_file_parts": len(parts_of(d(), x["id"]))})
        title = f"{FULL_MONTHS[mon - 1].capitalize()} {year}"
        return listing(items, month=title, first_day=first, last_day=last, day_of_the_list=long_date(today()),
                       sentence=f"{len(items)} licence{'' if len(items) == 1 else 's'} on the list of {title}.")

    @reg(app, "get", "/renewal-files/{licence_id}", "get_renewal_file", "Get one licence's renewal file with its parts",
         "Read the renewal file of one licence: the licence as issued, the address and the email for letters the licence "
         "file holds, and every part of the file whole, in date order, each with its id, number, kind (renewal reminder, "
         "late reminder, letter from the business, email from the business, phone note, payment record, file note), "
         "date, who wrote it, where it was sent, its text in the words of whoever wrote it, the note of what came back "
         "where something came back, and for a payment line the amount, the reference and the day paid. A licence with "
         "no file gives no parts and a sentence. Nothing is worked out or marked here. An id the system does not hold "
         "answers 404 with the id written out. It reads only.")
    def get_renewal_file(licence_id: str = Path(..., description="The licence's id, for example LIC-5204.")):
        return renewal_file(d(), licence_or_404(licence_id))

    @reg(app, "get", "/renewal-file-parts/{part_id}", "get_renewal_file_part", "Get one part of a renewal file",
         "Read one part of a renewal file as it was written: its id, the licence, number, kind, date, who wrote it, where "
         "it was sent, its text, the note of what came back and, for a payment line, the amount, reference and day paid. "
         "A quote is taken from the text or from the note of what came back. An id the system does not hold answers 404 "
         "with the id written out. It reads only.")
    def get_renewal_file_part(part_id: str = Path(..., description="The part's id, for example RNF-7211.")):
        p = d().get("lc_renewal_file_parts", {}).get(part_id.strip().upper())
        if p is None:
            raise not_found("part of a renewal file", part_id, "The licensing system holds no part with that id. Nothing "
                                                               "else was looked up.")
        number = [x["id"] for x in parts_of(d(), p["licence_id"])].index(p["id"]) + 1
        return part_read(p, number)

    @reg(app, "get", "/renewal-businesses/{business_id}", "get_renewal_business",
         "Get a business as the registry holds it, for a renewal",
         "Read one business as the registry holds it: its trading name, activity and status, the owner of record with "
         "the owner's address, the premises and its address, when it was registered, its history in the registry's "
         "words, and the licences issued to it by id. Nothing is compared with the licence file here. An id the "
         "registry does not hold answers 404 with the id written out. It reads only.")
    def get_renewal_business(business_id: str = Path(..., description="The business's id, for example BUS-2136.")):
        b = business_as_held(d(), business_id.strip().upper())
        if b is None:
            raise not_found("business", business_id, "The registry holds no business with that id. Nothing else was "
                                                     "looked up.")
        return b

    @reg(app, "get", "/renewal-rules/text", "get_renewal_rules_text", "Get the renewal rules and the notice standards as text",
         "Read the renewal rules RN-1 to RN-10 and the notice standards NS-1 to NS-10, each with its id, title and words: "
         "the last day to renew, the grace period and the late fee, a lapse, conditions, money owed, food inspection, "
         "holder and owner, when reminders go out, the renewal fee of each kind, how to renew, and what a renewal notice "
         "holds, where it goes and what it never says. Nothing is worked out here. It reads only.")
    def get_renewal_rules_text():
        items = rule_texts(d())
        return listing(items, sentence="The renewal rules RN-1 to RN-10 and the notice standards NS-1 to NS-10.")

    @reg(app, "post", "/renewal-files/read", "read_renewal_files",
         "Read the renewal files of several licences, with their businesses and the rules (reads only)",
         "Read in one call, for each licence named, its renewal file as the read of one file gives it and its business "
         "as the registry holds it; then the renewal rules and the notice standards as text. A licence with no file is "
         "listed under without_a_file, and an id the system does not hold under ids_not_held. Nothing is worked out or "
         "marked, and nothing is saved.")
    def read_renewal_files(body: FilesWanted):
        items, without, not_held = [], [], []
        for raw in body.licence_ids:
            lid = _plain(raw).upper()
            x = d().get("lc_licences", {}).get(lid)
            if x is None:
                not_held.append(lid)
                continue
            if file_of(d(), lid) is None:
                without.append(lid)
                continue
            items.append({**renewal_file(d(), x), "business": business_as_held(d(), x["business_id"])})
        return {"items": items, "count": len(items), "without_a_file": without, "ids_not_held": not_held,
                "rules": rule_texts(d()),
                "sentence": (f"{len(items)} renewal file{'' if len(items) == 1 else 's'} read"
                             + (f"; no file for {join(without)}" if without else "")
                             + (f"; not held: {join(not_held)}" if not_held else "") + ".")}

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/renewal-figures", "work_out_renewal_figures",
         "Work out the dates and sums of the renewal of one or more licences (reads only)",
         "Given what a reader found for each licence (the reminders its file shows went out and the payment lines that "
         "may be its renewal fee), work out the figures: the days to or since the expiry date on the authority date; for "
         "each reminder the day it went out, the days before or after the expiry date and whether it went out inside the "
         "time RN-8 sets (a renewal reminder from 60 to 30 days before the expiry date, a late reminder after it and by "
         "the last day of the grace period); the renewal fee the table RN-9 gives for the kind and the late fee of RN-2 "
         "where the licence has expired; the last day to renew before a new application is needed (the last day of the "
         "grace period of 10 working days, the holidays of Meridia passed over) and whether it has passed; and for each "
         "payment line its amount, day and reference, whether the reference is the licence's id, the money paid "
         "against the fee under that id, the money paid under another reference and what is still to pay. A payment line or a "
         "reminder given twice for a licence counts once. A part that "
         "is not of the licence's file is listed under ids_not_held, a part given as a reminder that is not one under "
         "not_a_reminder, and one given as a payment that is not one under not_a_payment. Sums, dates and table "
         "look-ups only: it reads no words, marks nothing and saves nothing. A licence the system does not hold is "
         "listed under ids_not_held.")
    def work_out_renewal_figures(body: RenewalFiguresQuestion):
        out, not_held = [], []
        for entry in body.licences:
            lid = _plain(entry.licence_id).upper()
            x = d().get("lc_licences", {}).get(lid)
            if x is None:
                not_held.append(lid)
                continue
            out.append(licence_figures(d(), x, today(), entry.reminders, entry.payments))
        return {"day_of_the_figures": today(), "day_of_the_figures_written_out": long_date(today()),
                "licences": out, "ids_not_held": not_held,
                "sentence": (f"Figures for {join([x['licence_id'] for x in out])}."
                             + (f" Not held: {join(not_held)}." if not_held else ""))}

    # ------------------------------------------------------------ the draft notices
    @reg(app, "get", "/renewal-notice-drafts", "list_renewal_notice_drafts", "List the draft notices saved for a month",
         "Read every draft of the renewal notices saved for one month, oldest first, each with its version, who wrote it "
         "and when, and for each licence the reason, whether a notice is to go, the address, the rows of the finding, "
         "the sentences of the notice with what each rests on, the notice as the business would read it, any question "
         "for the licensing officer and the proposal. A draft is for the licensing officer to approve: nothing is sent. "
         "With none saved the list is empty and a sentence says so.")
    def list_renewal_notice_drafts(month: str = Query(..., description="The month, for example December 2026 or 2026-12.")):
        year, mon = month_of(month)
        items = d().get("lc_renewal_notice_drafts", {}).get(f"{year:04d}-{mon:02d}", [])
        title = f"{FULL_MONTHS[mon - 1].capitalize()} {year}"
        return listing(items, sentence=(f"{len(items)} draft{'' if len(items) == 1 else 's'} of the notices for {title}."
                                        if items else f"No draft of the notices is saved for {title}."))

    @reg(app, "post", "/renewal-notice-drafts", "save_renewal_notices", "Save the draft renewal notices of a month (draft)",
         "Save the draft renewal notices of one month for the licensing officer: for each licence whose renewal file was "
         "read, the reason, whether a notice is to go, the address, the rows of the finding with their quotes, the "
         "sentences of the notice with the ids they rest on and their quotes, the notice whole, any question for the "
         "licensing officer and the proposal. This is a draft: stored with who wrote it, a time and a version number, "
         "with earlier versions kept. It sends nothing, renews no licence, records no lapse and waives no fee. Refused "
         "with 422, and nothing saved, for a licence, part, business or rule the system does not hold; a quote that is "
         "not in the part or record its row or sentence cites; a date or an amount in a notice that is not one the "
         "system holds for the licence or that a sentence quotes, in a sentence or in the notice whole. "
         "A date is read in each of these forms: 4 Jan 2027, 4th day of January 2027, January 4, 2027, 2027 January 4, "
         "4-Jan-27, 4/Jan/2027, 2027-01-04, 20270104, 04/01/2027 and 4.1.27 (day or month first), with a year of four "
         "figures also with a space beside a mark (2027 - 01 - 04), a day and a month with "
         "no year, and each day of a list joined by and, or or & before one month (3 and 4 January 2027). December 21 and "
         "4 January 2027 are two dates. An amount is a figure directly beside a currency's sign, code or name, before or "
         "after it, with nothing, a space, a hyphen, = or brackets between them, and : after the currency too: USD 260, "
         "$260.00, USD (260), 260-dollar. A space between groups of three figures on one line parts thousands: USD 260 000 "
         "is 260,000; a figure at the end of a line ends there. Marks of emphasis are no part of "
         "either. An amount in another currency than USD is refused, unless a sentence quotes it. The currencies known "
         "by code are USD, EUR, GBP, CHF, JPY, CNY, INR, AUD, CAD, NZD, SGD, HKD, TWD, MXN, BRL, KRW, SEK, NOK, DKK, "
         "PLN, CZK, HUF, RON, RUB, UAH, TRY, ILS, AED, SAR, QAR, KWD, EGP, PKR, THB, IDR, MYR, PHP, VND, CLP, COP, "
         "ARS, ZAR, NGN, KES, USDT, USDC and BTC; other codes are not read. Not read: a date or an amount in words; a "
         "month with no day; the first day of a range of days; a list of days with no joining word, or after its month "
         "with no year; the days before the last of a list whose last is written 4th day of, with slashes, with full "
         "stops, or with hyphens and a year of two figures (3 and 4/Jan/2027); a day and then a month with no year "
         "before a word an address ends in (5 January close of business); a year after the word in (4 January in 2028, "
         "where 4 January is read); figures with the year first, a space after the first mark and none beside the second "
         "(2027. 01.03); with no year, an ordinal outside a list, or of, day or a the between the month and its day, "
         "written with a capital letter (5TH JANUARY, JANUARY THE 5TH), except March and May in full after a day with "
         "such an ordinal or of (5TH MARCH, 5 OF MAY); a figure with no currency beside it, such as the second of USD "
         "260-270; a figure of one or two characters in brackets before its currency, (99) USD; a hyphen after a figure "
         "that does not touch the currency (270- USD), or inside a currency's name other than after US, U.S., American "
         "or United States and in pound-sterling, which is read as pounds; k, m or bn after a space (USD 260 k), or with "
         "a currency's code or name touching it (260kUSD); slang or a slip in typing; and every other form: the "
         "licensing officer reads the draft for it. "
         "Refused too are a notice written where no notice is to go, or none written where one is; a licence given twice; "
         "or a month the system cannot read.")
    def save_renewal_notices(body: RenewalNotices):
        year, mon = month_of(body.month)
        faults = []
        rules = {r["id"]: r for r in rule_texts(d())}
        seen = set()
        for n in body.notices:
            lid = _plain(n.licence_id).upper()
            if lid in seen:
                faults.append(f"{lid} is given twice")
                continue
            seen.add(lid)
            x = d().get("lc_licences", {}).get(lid)
            if x is None:
                faults.append(f"{lid} is not a licence the system holds")
                continue
            parts = {p["id"]: p for p in parts_of(d(), lid)}
            business = business_as_held(d(), x["business_id"]) or {}

            def texts_of(source: str) -> list[str] | None:
                s = _plain(source).upper()
                if s in parts:
                    return [_plain(parts[s]["text"]), _plain(parts[s]["came_back"]), _plain(parts[s]["sent_to"])]
                if s in rules:
                    return [_plain(rules[s]["text"])]
                if s == x["business_id"]:
                    return [_plain(v) for v in (business.get("address"), business.get("trading_name"),
                                                business.get("owner_name"), business.get("status")) if v] + \
                        [_plain(h["event"]) for h in business.get("history", [])]
                if s == lid:
                    return []
                return None

            for row in n.rows:
                given, quote = _plain(row.quote), _bare(row.quote)
                held = None
                for s in [y.strip() for y in row.source.split(",")]:
                    if not given and s in ("", "-"):
                        continue
                    t = texts_of(s)
                    if t is None:
                        faults.append(f"{lid}: the row {row.part!r} cites {s}, which the system does not hold")
                    else:
                        held = (held or []) + t
                if given and held is not None and not (says_something(quote) and any(quote in t for t in held)):
                    faults.append(f"{lid}: the words {quote or given!r} of the row {row.part!r} are not in {row.source}")
            if n.send == "no" and (n.sentences or _plain(n.notice_text)):
                faults.append(f"{lid}: a notice is written, and no notice is to go")
            if n.send == "yes" and (not n.sentences or shows_nothing(n.notice_text)):
                faults.append(f"{lid}: no notice is written, and one is to go")
            dates, amounts = system_dates_and_amounts(d(), x, today())
            all_dates, all_amounts = set(dates), set(amounts)
            for s in n.sentences:
                held = []
                for src in s.sources:
                    t = texts_of(src)
                    if t is None:
                        faults.append(f"{lid}: sentence {s.number} rests on {src}, which the system does not hold")
                    else:
                        held += t
                for q in s.quotes:
                    if _plain(q) and not (says_something(_bare(q)) and any(_bare(q) in t for t in held)):
                        faults.append(f"{lid}: the words {_bare(q) or _plain(q)!r} of sentence {s.number} are not in its sources")
                quoted = [dates_and_amounts(q) for q in s.quotes]
                quoted_dates = {r for found, _ in quoted for r in readings(found)}
                quoted_amounts = {r for _, found in quoted for r in readings(found)}
                said_dates, said_amounts = dates_and_amounts(s.text)
                faults += not_the_systems(f"{lid}: sentence {s.number}", not_held(said_dates, dates | quoted_dates),
                                          not_held(said_amounts, amounts | quoted_amounts))
                all_dates |= quoted_dates
                all_amounts |= quoted_amounts
            notice_dates, notice_amounts = dates_and_amounts(n.notice_text)
            faults += not_the_systems(f"{lid}: the notice", not_held(notice_dates, all_dates),
                                      not_held(notice_amounts, all_amounts))
        if faults:
            raise HTTPException(422, "The draft notices are refused, and nothing was saved: " + "; ".join(faults) + ".")
        key = f"{year:04d}-{mon:02d}"
        title = f"{FULL_MONTHS[mon - 1].capitalize()} {year}"
        holder = {"versions": d().setdefault("lc_renewal_notice_drafts", {}).setdefault(key, [])}
        payload = {"month": title, "notices": [n.model_dump() for n in body.notices], "summary": body.summary}
        v = st.add_draft(holder, "versions", payload, body.drafted_by)
        return {"applied": True, "kind": "draft", "month": key, "draft": v,
                "message": (f"Draft notices version {v['version']} are saved for {title}. Nothing was sent and no "
                            "licence was changed.")}


OPERATIONS = {"list_renewal_month", "get_renewal_file", "get_renewal_file_part", "get_renewal_business",
              "get_renewal_rules_text", "read_renewal_files", "work_out_renewal_figures", "list_renewal_notice_drafts",
              "save_renewal_notices"}
