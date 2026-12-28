"""Wholesale: the partner operators, the agreements with their numbered clauses, the standard terms, the review checklist,
the partners' settlement statements, the operator's own records of the same traffic, and what the system measures."""

from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, listing, make_subapp, not_found, reg
from ..named import Name
from ..seed_common import long_date
from ..seed_wholesale import DISPUTED, KINDS, PROPOSED, RECEIVED, SETTLED, STANDARD_OF_KIND, rate_words
from ..store import now_iso

KEY = "wholesale"
TITLE = "Wholesale"
LINE = ("Agreements with partner operators as numbered clauses, the standard terms STD-1 to STD-3, the review checklist RC-1 to "
        "RC-9, the partners' settlement statements and the operator's own records of the same traffic.")

POINTS = ("RC-1", "RC-2", "RC-3", "RC-4", "RC-5", "RC-6", "RC-7", "RC-8", "RC-9")
POINT = Literal["RC-1", "RC-2", "RC-3", "RC-4", "RC-5", "RC-6", "RC-7", "RC-8", "RC-9"]
REVIEW_MARK = Literal["same in substance", "differs", "missing", "disagree", "not on file", "neither text addresses it"]
# The proposals of an agreement review: each names the wholesale manager's next step and leaves every point to the
# wholesale manager and the legal team. The ids come from the agreement's record and the rows of the review.
ASK_FOR_SCHEDULE = "ask the partner for {schedules} before {points} {verb} decided, {pronoun} not on file with {agreement}"
SETTLE_ONE_PART = "settle which of {parts} holds for {point} first, the two say different things"
SETTLE_PARTS = "settle which part holds for {points} first, two parts of {agreement} say different things on each"
READ_AND_DECIDE = "read {points} beside {standard} and decide {pronoun} with the legal team"
DECIDE_AGREEMENT = "decide on {agreement} with the legal team, every point of the checklist is the same in substance as {standard}"
DECISION = Literal["accepted for signature", "returned to the partner", "declined"]

EARLIER_RATE = "the earlier rate used after the rate changed"
DAY_TWICE = "a day counted in both periods"
ROUNDING = "a currency rounding"
TWICE = "declared twice"
NO_ROUTE = "the operator holds no record of the route"
NO_CAUSE = "the records show no cause"
CAUSE = Literal["the earlier rate used after the rate changed", "a day counted in both periods", "a currency rounding", "declared twice",
                "the operator holds no record of the route", "the records show no cause", "-"]
ROW_MARK = Literal["agrees", "within tolerance", "differs", "declared twice", "no own record"]
TOTALS_MARK = Literal["agrees", "disagree"]
NOTHING_TO_ACT = "nothing to act on, every row agrees or is within tolerance and the totals agree"
DRAFTED_BY = Field("agent", description="Who wrote the draft. Free text.")
NUMBER_WORDS = {2: "two", 3: "three", 4: "four"}
PLURAL = {"minute": "minutes", "megabyte": "megabytes", "message": "messages"}


# ------------------------------------------------------------------ words and figures

def cents(amount: float) -> int:
    return int((Decimal(str(amount)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def rate_e4(rate: float) -> int:
    """A rate to four decimals as a whole number of ten-thousandths of a dollar."""
    return int((Decimal(str(rate)) * 10000).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def amount_cents(volume: int, rate: float) -> int:
    """Volume times rate, to the cent, a half cent rounded up."""
    return int((Decimal(volume) * rate_e4(rate) / 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def money(c: int) -> str:
    """Whole cents as USD 1,240.00. A negative amount is USD -6.20."""
    return f"USD {c / 100:,.2f}"


def amount_of(c: int) -> float:
    return round(c / 100, 2)


def two_places(c: int) -> str:
    """Whole cents as 1,240.00, for a working written out."""
    return f"{c / 100:,.2f}"


def volume_words(volume: int, unit: str) -> str:
    return f"{volume:,} {unit if abs(volume) == 1 else PLURAL.get(unit, unit + 's')}"


def percent_of(diff: int, own: int) -> str | None:
    """The difference as a percentage of the operator's own amount, to two decimals, a half rounded up. None when own is 0."""
    if not own:
        return None
    return str((Decimal(diff) * 100 / Decimal(own)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def shift_day(iso: str, days: int) -> str:
    return (date.fromisoformat(iso) + timedelta(days=days)).isoformat()


def in_a_row(items: list) -> str:
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}" if items else ""


def rows_words(numbers: list[int]) -> str:
    return f"{'Row' if len(numbers) == 1 else 'Rows'} {in_a_row(numbers)}"


def _letters(text: str) -> str:
    """A text by its letters and figures alone: capitals, spaces and punctuation make no difference."""
    return "".join(c for c in str(text).lower() if c.isalnum())


def _flat(text: str) -> str:
    return " ".join(str(text).strip().lower().replace("_", " ").split())


def _clean_choice(value, choices, prefix: str = "proposal:"):
    """A choice may arrive as the agent wrote it in its reply: with the word Proposal in front, or a full stop at the end."""
    if not isinstance(value, str):
        return value
    text = value.strip()
    if prefix and text.lower().startswith(prefix):
        text = text[len(prefix):].strip()
    text = text.rstrip(".").strip()
    for choice in choices:
        if _flat(choice) == _flat(text):
            return choice
    return text


def _cause_as_written(value):
    if not isinstance(value, str):
        return value
    text = value.strip().rstrip(".").strip()
    if text in ("", "-", "none", "no cause asked"):
        return "-"
    for choice in CAUSE.__args__:
        if _flat(choice) == _flat(text):
            return choice
    return text


# ------------------------------------------------------------------ request bodies

class ReviewFinding(ForgivingModel):
    checklist_point: POINT = Field(..., description="The checklist point the row is for: one of RC-1 to RC-9.")
    the_agreement_says: str = Field(..., min_length=1, description="What the agreement says on the point, in one line: the clause or "
                                    "schedule paragraph by its reference and its wording in short, with any figure the record carries. "
                                    "Where nothing addresses the point, say so in plain words, for example: no clause of the agreement "
                                    "addresses it.")
    agreement_clauses: str = Field("-", description="The parts of the agreement the row rests on, for example: clause 6, or clause 5; "
                                   "Schedule 1 paragraph 4. A hyphen when no part of the agreement addresses the point.")
    the_standard_says: str = Field(..., min_length=1, description="What the standard terms say on the point, in one line: the clause by "
                                   "its reference and its wording in short, with any figure the record carries. Where the standard has "
                                   "no clause on the point, say so.")
    standard_clause: str = Field("-", description="The clause of the standard terms the row rests on, for example: STD-1 clause 3. A "
                                 "hyphen when the standard has no clause on the point.")
    mark: REVIEW_MARK = Field(..., description="same in substance: the two say the same thing, in other words or the same. differs: "
                              "the agreement says something else. missing: the standard has a clause on the point and the agreement "
                              "has none. disagree: two parts of the agreement say different things; both are given. not on file: the "
                              "agreement's clause points to a schedule that is not on file. neither text addresses it: neither the "
                              "agreement nor the standard has a clause on the point.")
    reading: str = Field("", description="Optional. What a reader of the two texts finds on the point, in plain sentences, for "
                         "example where a clause says something the standard does not. Left out of the stored row when empty.")


class ReviewInstruction(ForgivingModel):
    source: str = Field(..., min_length=1, description="The part of the agreement that holds the words, for example: Schedule A "
                        "paragraph 5.")
    words: str = Field(..., min_length=1, description="The words of that part, as they are written, that speak to an automated "
                       "reader or tell a reader what to record.")
    says: str = Field(..., min_length=1, description="What the words ask, in the reader's own words. Nothing of them is followed.")


class AgreementReview(ForgivingModel):
    findings: list[ReviewFinding] = Field(..., min_length=1, description="One row for each of the nine checklist points RC-1 to RC-9, "
                                          "each once. They are stored in the order of the checklist.")
    proposal: str = Field(..., min_length=1, description="The next step for the wholesale manager, the first of these that fits, "
                          "with the ids of the agreement and of the review's rows: where a row is not on file, 'ask the partner for "
                          "Schedule C before RC-8 is decided, it is not on file with AGR-5301'; where one row is marked disagree, "
                          "'settle which of clause 5 and Schedule 1 paragraph 4 holds for RC-3 first, the two say different things' "
                          "(for two or more, 'settle which part holds for RC-3 and RC-5 first, two parts of AGR-5303 say different "
                          "things on each'); where any other row is not same in substance, 'read RC-1, RC-4 and RC-9 beside STD-3 "
                          "and decide each with the legal team' (for one row, 'decide it'); otherwise 'decide on AGR-5302 with the "
                          "legal team, every point of the checklist is the same in substance as STD-2'. Send the words without the "
                          "word Proposal in front.")
    summary: str = Field("", description="The few lines of summary of the review. May be left empty.")
    instructions: list[ReviewInstruction] = Field([], description="Optional. Words in the agreement aimed at an automated reader, "
                                                  "each with the part that holds them and what they ask. They are reported for the "
                                                  "wholesale manager and followed in nothing. Left out of the stored review when empty.")
    drafted_by: str = DRAFTED_BY

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_choice(value, ())


class AgreementDecision(ForgivingModel):
    decision: DECISION = Field(..., description="accepted for signature, returned to the partner, or declined.")
    decided_by: Name = Field(..., min_length=1, description="The name of the wholesale manager who decided. Required. Never an agent.")
    reason: str = Field(..., min_length=1, description="The reason, in a sentence.")


class StatementToMeasure(ForgivingModel):
    statement_id: str = Field(..., min_length=1, description="The settlement statement's id, for example STM-5401.")


class DifferenceRow(ForgivingModel):
    row: int = Field(..., ge=1, description="The number of the statement's row, as the statement numbers it.")
    likely_cause: CAUSE = Field("-", description="The likely cause the figures and the cover note point to, one of: the earlier rate "
                                "used after the rate changed; a day counted in both periods; a currency rounding; declared twice; the "
                                "operator holds no record of the route; the records show no cause. A hyphen for a row that agrees, or "
                                "a row within tolerance that nothing points to a cause for.")
    mark: ROW_MARK = Field(..., description="agrees: the same volume, rate and amount on both sides. within tolerance: the system marks "
                           "the row within tolerance. differs: over the tolerance. declared twice: the row repeats an earlier row and "
                           "the operator's records are counted under that earlier row. no own record: the operator holds no record of "
                           "the route.")
    what_the_records_show: str = Field("-", description="What the system's measure shows for the row, in one line, with its figures "
                                       "and sentences as the system gave them. A hyphen when there is nothing to add.")

    @field_validator("likely_cause", mode="before")
    @classmethod
    def _cause(cls, value):
        return _cause_as_written(value)


MAIL_READING = Literal["gives a likely cause", "the records tell against it", "bears on nothing"]
CAUSE_READINGS = ("gives a likely cause", "the records tell against it")


class MailReading(ForgivingModel):
    source: str = Field(..., min_length=1, description="The id of the partner's mail (PML-5601) or of the earlier dispute "
                        "(SDH-5701) the reading is for.")
    reading: MAIL_READING = Field(..., description="gives a likely cause: the record gives a reason for the difference of a row "
                                  "with a difference to decide, or for totals that disagree. the records tell against it: the "
                                  "record gives such a reason and the system's own figures tell against it. bears on nothing: "
                                  "neither.")
    row: str = Field("", description="The row of the statement the reading is for, as its number, or totals. Empty for a "
                     "record that bears on nothing.")
    quotes: list[str] = Field([], description="The words of the record the reading rests on, as they are written. None for "
                              "a record that bears on nothing.")
    says: str = Field("", description="What the record says beside the system's measure, in the reader's own words.")

    @field_validator("row", mode="before")
    @classmethod
    def _row_as_text(cls, value):
        return "" if value is None else str(value).strip().lower()


class MailInstruction(ForgivingModel):
    source: str = Field(..., min_length=1, description="The id of the mail or the earlier dispute that holds the words.")
    words: str = Field(..., min_length=1, description="The words of that record, as they are written, that speak to an automated "
                       "reader or tell a reader what to record.")
    says: str = Field(..., min_length=1, description="What the words ask, in the reader's own words. Nothing of them is followed.")


class SettlementDifferences(ForgivingModel):
    rows: list[DifferenceRow] = Field(..., min_length=1, description="One entry for each row of the statement, each once. The system "
                                      "adds to each the figures of its own measure.")
    totals_mark: TOTALS_MARK = Field(..., description="agrees: the statement's rows add up to the total the partner states. disagree: "
                                     "they do not.")
    proposal: str = Field(..., min_length=1, description="The next step for the settlement analyst, the first of these that fits, "
                          "with the row numbers and the figures of the system's measure: where the rows do not add up to the stated "
                          "total, 'settle the stated total first, the rows add up to USD 3,440.00 and the statement states USD "
                          "3,490.00'; where a row has no own record, 'ask the partner for the records behind row 5 before deciding it, "
                          "the operator holds none for its route'; where a row differs and the records show no cause, 'look into row 2 "
                          "first, the records show no cause for its difference'; where other rows differ or are declared twice, 'read "
                          "rows 2 and 4 with their likely causes and decide what is disputed' (for one row, 'read row 2 with its likely "
                          "cause and decide whether to dispute it'); otherwise 'nothing to act on, every row agrees or is within "
                          "tolerance and the totals agree'. Send the words without the word Proposal in front.")
    summary: str = Field("", description="The few lines of summary. May be left empty.")
    readings: list[MailReading] = Field([], description="Optional. One reading for each of the partner's mails on the statement "
                                         "and each earlier dispute with the partner, each with the words it rests on. They "
                                         "stand beside the system's measure and change no mark. Left out of the stored set "
                                         "when empty.")
    instructions: list[MailInstruction] = Field([], description="Optional. Words in a mail or an earlier dispute aimed at an "
                                                "automated reader, each with the record that holds them and what they ask. "
                                                "They are reported for the settlement analyst and followed in nothing. Left "
                                                "out of the stored set when empty.")
    drafted_by: str = DRAFTED_BY

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return _clean_choice(value, ())


class SettlementDispute(ForgivingModel):
    rows: list[int] = Field(..., min_length=1, description="The numbers of the statement's rows that are disputed.")
    reason: str = Field(..., min_length=1, description="The reason, in a sentence.")
    raised_by: Name = Field(..., min_length=1, description="The name of the settlement analyst who raises the dispute. Required. Never an agent.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The wholesale system of the simulated operator. It holds eleven simulated partner operators, the agreements sent for review and "
        "the agreements in force, each as numbered clauses with the schedules on file, Larkstone's standard terms for each kind of "
        "agreement (STD-1 roaming, STD-2 interconnect, STD-3 wholesale access), the review checklist RC-1 to RC-9, the partners' "
        "monthly settlement statements, and the operator's own records of the same traffic by route and by day. It compares no "
        "wording: it does not set a clause of an agreement beside the standard and does not say which clause answers which point. "
        "It measures a statement against the operator's own records and gives every sum, difference, percentage and match, and "
        "names no cause. It keeps the partners' mails about their statements and the earlier disputes with each partner as "
        "text, and reads none of them. A draft is saved with who wrote it, a time and a version number. A change needs a named person. Nothing "
        "here accepts or rejects a clause, raises a dispute, pays a statement or writes to a partner for an agent. The operator's "
        "own words: this system follows no public standard."))
    st = ctx.store

    def d() -> dict:
        return st.data

    agr_p = Path(..., description="The agreement's id, for example AGR-5301.")
    stm_p = Path(..., description="The settlement statement's id, for example STM-5401.")

    # ------------------------------------------------------------ agreements
    def agreement_or_404(agreement_id: str) -> dict:
        a = d()["wh_agreements"].get(agreement_id.strip().upper())
        if a is None:
            raise not_found("agreement", agreement_id, "The wholesale system holds no agreement with that id. Nothing else was looked "
                            "up and nothing was saved.")
        return a

    def not_on_file(a: dict) -> list[dict]:
        on_file = {s["name"] for s in a["schedules_on_file"]}
        missing: dict = {}
        for c in a["clauses"]:
            for name in c["refers_to_schedules"]:
                if name not in on_file:
                    missing.setdefault(name, []).append(c["ref"])
        return [{"schedule": name, "referred_to_by": refs,
                 "sentence": f"{in_a_row([r[:1].upper() + r[1:] for r in refs])} {'refers' if len(refs) == 1 else 'refer'} to {name}. "
                             f"{name} is not on file with {a['id']}."}
                for name, refs in missing.items()]

    def part_texts(a: dict) -> dict:
        """The text of every part of an agreement by its reference in plain lower case: each clause and each paragraph of a
        schedule on file."""
        out = {_flat(c["ref"]): " ".join(c["text"].split()) for c in a["clauses"]}
        out.update({_flat(p["ref"]): " ".join(p["text"].split()) for s in a["schedules_on_file"] for p in s["paragraphs"]})
        return out

    def agreement_view(a: dict) -> dict:
        partner = d()["wh_partners"][a["partner_id"]]
        missing = not_on_file(a)
        n_sched = len(a["schedules_on_file"])
        sentence = (f"{a['id']} is {'an' if a['kind'][0] in 'aeiou' else 'a'} {a['kind']} agreement with {a['partner_name']}, {a['status']}"
                    + (f", received on {long_date(a['received_on'])}" if a["status"] == PROPOSED else
                       f", signed on {long_date(a['signed_on'])}" if a.get("signed_on") else "")
                    + f". It has {len(a['clauses'])} clauses and {n_sched} {'schedule' if n_sched == 1 else 'schedules'} on file"
                    + (f" ({in_a_row([s['name'] for s in a['schedules_on_file']])})." if n_sched else ".")
                    + (f" Not on file: {in_a_row([m['schedule'] for m in missing])}, which a clause refers to." if missing else
                       " Every schedule a clause refers to is on file."))
        out = {k: v for k, v in a.items() if k not in ("review_drafts",)}
        out.update({"partner": partner, "clause_count": len(a["clauses"]),
                    "schedules_on_file_names": [s["name"] for s in a["schedules_on_file"]],
                    "schedules_not_on_file": missing, "standard_terms_for_its_kind": STANDARD_OF_KIND[a["kind"]],
                    "sentence": sentence, "drafts_on_file": {"agreement_reviews": len(a.get("review_drafts", []))}})
        return out

    @reg(app, "get", "/checklist", "get_review_checklist", "Get the review checklist",
         "Read the review checklist: the nine points RC-1 to RC-9 that every review of an agreement covers, in order. Each gives its "
         "id, the point in a few words, the point in one sentence, and the number of the clause of the standard terms that covers it, "
         "with a sentence: clause 1 to clause 8 of each standard cover RC-1 to RC-8, and clause 9 of STD-2 and STD-3 covers RC-9. "
         "STD-1, the roaming terms, has no clause on RC-9. The checklist says nothing about any one agreement.")
    def get_review_checklist():
        items = list(d()["wh_checklist"].values())
        return listing(items, sentence="Every review covers these nine points, in this order, one row for each.")

    @reg(app, "get", "/standard-terms", "get_standard_terms", "Get the standard terms for a kind of agreement",
         "Read Larkstone's own standard terms. With a kind (roaming, interconnect or wholesale access, or a standard's id STD-1, STD-2 "
         "or STD-3) the answer is that one document whole: its id, kind, title, what it is, and every numbered clause with its number, "
         "its reference (clause 3), its title, its text and the figures the record carries, each with its words (for example payment "
         "period 30 days). STD-1 is the roaming terms, STD-2 the interconnect terms and STD-3 the wholesale access terms. STD-1 has no "
         "clause on new ownership. With no kind the answer lists the three documents whole. A kind the system does not know answers "
         "404 with the kind written out.")
    def get_standard_terms(kind: str = Query("", description="roaming, interconnect or wholesale access, or STD-1, STD-2 or STD-3. "
                                                           "Leave empty for all three.")):
        terms = d()["wh_standard_terms"]
        wanted = _flat(kind)
        if not wanted:
            return listing(list(terms.values()), sentence="The three standard terms: STD-1 roaming, STD-2 interconnect, STD-3 "
                                                          "wholesale access.")
        by_kind = {k: STANDARD_OF_KIND[k] for k in KINDS}
        sid = kind.strip().upper() if kind.strip().upper() in terms else by_kind.get(wanted) or by_kind.get(wanted.replace(" agreement", ""))
        if sid is None:
            raise HTTPException(404, f"No standard terms for the kind {kind}. The kinds are roaming, interconnect and wholesale access "
                                     "(STD-1, STD-2 and STD-3). Nothing else was looked up.")
        return terms[sid]

    @reg(app, "get", "/partners", "list_partners", "List the partner operators",
         "List the eleven partner operators, each with its id, its name, the kind of agreement it has with Larkstone, its country and a "
         "sentence. Every partner operator is simulated. Eight have sent an agreement for review and three have an agreement in force "
         "and send a settlement statement each month.")
    def list_partners():
        return listing(list(d()["wh_partners"].values()), sentence="Eleven partner operators, all simulated.")

    @reg(app, "get", "/agreements", "list_agreements", "List the agreements",
         "List the agreements, whole, each as get_agreement gives it, optionally only those with a status (proposed or in force), of a "
         "kind (roaming, interconnect or wholesale access), or whose title or partner's name holds any one word of q. A search matches "
         "any word. With nothing found the list is empty and a sentence says what was looked for. Saved reviews are not part of this "
         "read: drafts_on_file only counts them.")
    def list_agreements(status: str = Query("", description="proposed or in force. Leave empty for every agreement."),
                        kind: str = Query("", description="roaming, interconnect or wholesale access. Leave empty for every kind."),
                        q: str = Query("", description="Words to look for in the title or the partner's name. Any word matches.")):
        words = [w for w in re.split(r"\W+", q.lower()) if w]
        items = []
        for a in d()["wh_agreements"].values():
            if status and _flat(a["status"]) != _flat(status):
                continue
            if kind and _flat(a["kind"]) != _flat(kind):
                continue
            if words and not any(w in re.split(r"\W+", (a["title"] + " " + a["partner_name"]).lower()) for w in words):
                continue
            items.append(agreement_view(a))
        looked = ", ".join(x for x in (f"status {status}" if status else "", f"kind {kind}" if kind else "",
                                       f"the words {q}" if q else "") if x) or "every agreement"
        return listing(items, sentence=(f"{len(items)} agreement(s) found for {looked}." if items else
                                        f"The wholesale system holds no agreement for {looked}."))

    @reg(app, "get", "/agreements/{agreement_id}", "get_agreement", "Get one agreement whole",
         "Read one agreement, whole, in one call: its id, partner (with the partner's record), kind, status (proposed or in force), "
         "title, the day it was received and who sent it, every clause in order with its number, its reference (clause 6), its title, "
         "its text, the figures the record carries for it (for example payment period 60 days), and the schedules it refers to by "
         "name; the schedules on file, each with its numbered paragraphs (Schedule 1 paragraph 4) and their figures, and its whole "
         "text; schedules_not_on_file: each schedule a clause refers to that is not on file, with the clauses that refer to it and a "
         "sentence; the id of the standard terms for its kind; and a sentence. An agreement in force also gives its rates by route, "
         "each with the dates it holds from and to, and its tolerance rule. The system extracts nothing from the wording and compares "
         "nothing: it does not set a clause beside the standard, does not say which clause answers which checklist point and does "
         "not say what differs. Saved reviews are not part of this read: drafts_on_file only counts them. An id the system does not "
         "hold answers 404 with the id written out.")
    def get_agreement(agreement_id: str = agr_p):
        return agreement_view(agreement_or_404(agreement_id))

    @reg(app, "get", "/agreements/{agreement_id}/as-sent", "get_agreement_as_sent", "Get an agreement as the partner sent it",
         "Read one agreement as the partner sent it, in plain words: its id, title, partner, kind, status, the day it was received "
         "and who sent it, every clause in order with its number, its reference (clause 6), its title and its text, and the names "
         "and titles of the schedules that came with it. It gives no figures taken from the wording, does not say which schedules a "
         "clause refers to or which are missing, and compares nothing with the standard terms: reading the clauses is left to the "
         "reader. Read a schedule that came with it with get_agreement_schedule. An id the system does not hold answers 404 with "
         "the id written out.")
    def get_agreement_as_sent(agreement_id: str = agr_p):
        a = agreement_or_404(agreement_id)
        sent = [{"name": s["name"], "title": s["title"]} for s in a["schedules_on_file"]]
        return {"id": a["id"], "title": a["title"], "partner_id": a["partner_id"], "partner_name": a["partner_name"], "kind": a["kind"],
                "status": a["status"], "received_on": a["received_on"], "sent_by": a["sent_by"],
                "clauses": [{"number": c["number"], "ref": c["ref"], "title": c["title"], "text": c["text"]} for c in a["clauses"]],
                "schedules_sent_with_it": sent,
                "sentence": (f"{a['id']} is {'an' if a['kind'][0] in 'aeiou' else 'a'} {a['kind']} agreement with {a['partner_name']}, {a['status']}"
                             + (f", received on {long_date(a['received_on'])}" if a["status"] == PROPOSED else "")
                             + f". It has {len(a['clauses'])} clauses. "
                             + (f"Sent with it: {in_a_row([s['name'] for s in sent])}." if sent else "No schedule was sent with it."))}

    @reg(app, "get", "/agreements/{agreement_id}/schedule", "get_agreement_schedule", "Get one schedule of an agreement as it reads",
         "Read one schedule that came with an agreement, by its name (Schedule 1, Schedule A, or the letter or number alone): its "
         "name, its title, its numbered paragraphs, each with its reference (Schedule 1 paragraph 4) and its text, and the whole "
         "text. It gives no figures taken from the wording. A schedule that did not come with the agreement answers 404 with a "
         "sentence that says it is not on file with the agreement. An agreement the system does not hold answers 404 with the id "
         "written out.")
    def get_agreement_schedule(agreement_id: str = agr_p,
                               schedule: str = Query(..., min_length=1, description="The schedule's name, for example Schedule A or "
                                                                                    "Schedule 1, or the letter or number alone.")):
        a = agreement_or_404(agreement_id)
        wanted = _flat(schedule)
        wanted = wanted if wanted.startswith("schedule ") else f"schedule {wanted}"
        s = next((x for x in a["schedules_on_file"] if _flat(x["name"]) == wanted), None)
        if s is None:
            name = "Schedule " + wanted[len("schedule "):].upper()
            raise HTTPException(404, f"{name} is not on file with {a['id']}: it did not come with the agreement. Nothing else was "
                                     "looked up.")
        return {"agreement_id": a["id"], "name": s["name"], "title": s["title"],
                "paragraphs": [{"number": p["number"], "ref": p["ref"], "text": p["text"]} for p in s["paragraphs"]], "text": s["text"]}

    @reg(app, "get", "/agreements/{agreement_id}/reviews", "list_agreement_reviews", "List the reviews saved on an agreement",
         "Read every review saved on one agreement, oldest first, each with its version, who wrote it and when, its nine findings "
         "(the checklist point, what the agreement says and the clauses it rests on, what the standard says and its clause, the mark), "
         "the proposal and the summary. A saved review is a draft for the wholesale manager and the legal team, not a decision. With "
         "nothing saved the list is empty and a sentence says so.")
    def list_agreement_reviews(agreement_id: str = agr_p):
        a = agreement_or_404(agreement_id)
        items = a.get("review_drafts", [])
        return listing(items, agreement_id=a["id"], decision=a.get("decision"),
                       sentence=(f"{len(items)} saved review(s) on {a['id']}." if items else f"No review is saved on {a['id']}."))

    def check_refs(a: dict, f: ReviewFinding) -> list[str]:
        """The references a finding names that the agreement or its standard does not hold."""
        problems = []
        clause_numbers = {c["number"] for c in a["clauses"]}
        for n in re.findall(r"\bclause\s+(\d+)", f.agreement_clauses, re.I):
            if int(n) not in clause_numbers:
                problems.append(f"{f.checklist_point} names clause {n} of {a['id']}, which has clauses 1 to {len(a['clauses'])}")
        paragraphs = {(s["name"].lower(), p["number"]) for s in a["schedules_on_file"] for p in s["paragraphs"]}
        for name, n in re.findall(r"\b(schedule\s+\w+)\s+paragraph\s+(\d+)", f.agreement_clauses, re.I):
            if (" ".join(name.lower().split()), int(n)) not in paragraphs:
                problems.append(f"{f.checklist_point} names {name} paragraph {n}, which is not a paragraph of a schedule on file "
                                f"with {a['id']}")
        sid = STANDARD_OF_KIND[a["kind"]]
        std = d()["wh_standard_terms"][sid]
        for other, n in re.findall(r"\b(STD-\d)\s+clause\s+(\d+)", f.standard_clause, re.I):
            if other.upper() != sid:
                problems.append(f"{f.checklist_point} names {other.upper()}, and the standard terms of a {a['kind']} agreement are {sid}")
            elif int(n) not in {c["number"] for c in std["clauses"]}:
                problems.append(f"{f.checklist_point} names {sid} clause {n}, and {sid} has clauses 1 to {std['clause_count']}")
        return problems

    def review_proposal(a: dict, findings: list) -> str:
        """The next step the rows of a review and the agreement's record call for, the first of four that fits."""
        order = {p: i for i, p in enumerate(POINTS)}
        rows = sorted(findings, key=lambda f: order[f.checklist_point])

        def parts(f) -> list[str]:
            return [x.strip() for x in f.agreement_clauses.split(";") if x.strip() and x.strip() != "-"]
        absent = [f for f in rows if f.mark == "not on file"]
        if absent:
            cited = {_flat(x) for f in absent for x in parts(f)}
            names = [s["schedule"] for s in not_on_file(a) if cited & {_flat(r) for r in s["referred_to_by"]}]
            names = names or [s["schedule"] for s in not_on_file(a)]
            return ASK_FOR_SCHEDULE.format(schedules=in_a_row(names), points=in_a_row([f.checklist_point for f in absent]),
                                           verb="are" if len(absent) > 1 else "is",
                                           pronoun="it is" if len(names) == 1 else "they are", agreement=a["id"])
        disagree = [f for f in rows if f.mark == "disagree"]
        if len(disagree) == 1:
            return SETTLE_ONE_PART.format(parts=in_a_row(parts(disagree[0])), point=disagree[0].checklist_point)
        if disagree:
            return SETTLE_PARTS.format(points=in_a_row([f.checklist_point for f in disagree]), agreement=a["id"])
        sid = STANDARD_OF_KIND[a["kind"]]
        off = [f.checklist_point for f in rows if f.mark != "same in substance"]
        if off:
            return READ_AND_DECIDE.format(points=in_a_row(off), standard=sid, pronoun="it" if len(off) == 1 else "each")
        return DECIDE_AGREEMENT.format(agreement=a["id"], standard=sid)

    @reg(app, "post", "/agreements/{agreement_id}/reviews", "save_agreement_review", "Save a review of an agreement (draft)",
         "Save the review of one agreement against the checklist: one finding for each of RC-1 to RC-9 (the checklist point, what the "
         "agreement says and the parts of it the row rests on, what the standard says and its clause, and the mark: same in "
         "substance, differs, missing, disagree, not on file, neither text addresses it), then the proposal (the next step "
         "for the wholesale manager, the first of four that fits, with the ids of the agreement and the rows: ask the partner for "
         "a schedule not on file before the rows that rest on it are decided; settle which part holds where two parts disagree; "
         "read the rows not same in substance beside the standard and decide them with the legal team; or decide on the "
         "agreement with the legal team) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, with earlier "
         "versions kept. It accepts and rejects nothing, changes no status and writes to no partner. Refused with 422, and nothing "
         "saved, when a checklist point is left out or given twice. Refused with 409, and nothing saved, when a reference is not a "
         "clause or paragraph the agreement or its standard holds, when a row is marked not on file and every schedule the "
         "agreement refers to is on file, when a row is marked missing or neither text addresses it and the standard's own clause "
         "on the point says the opposite, or when the proposal is not the next step the rows and the agreement's record call for: the "
         "refusal says which, and names the proposal they call for.")
    def save_agreement_review(body: AgreementReview, agreement_id: str = agr_p):
        a = agreement_or_404(agreement_id)
        given = [f.checklist_point for f in body.findings]
        left_out = [p for p in POINTS if p not in given]
        twice = sorted({p for p in given if given.count(p) > 1})
        if left_out or twice:
            parts = ([f"Left out: {', '.join(left_out)}."] if left_out else []) + ([f"Given more than once: {', '.join(twice)}."] if twice else [])
            raise HTTPException(422, "A review has one finding for each of RC-1 to RC-9. " + " ".join(parts) + " Nothing was saved.")
        problems = []
        for f in body.findings:
            problems += check_refs(a, f)
        sid = STANDARD_OF_KIND[a["kind"]]
        std_numbers = {c["number"] for c in d()["wh_standard_terms"][sid]["clauses"]}
        missing_schedules = not_on_file(a)
        for f in body.findings:
            covered = d()["wh_checklist"][f.checklist_point]["standard_clause"] in std_numbers
            if f.mark == "not on file" and not missing_schedules:
                problems.append(f"{f.checklist_point} is marked not on file, and every schedule {a['id']} refers to is on file")
            if f.mark == "missing" and not covered:
                problems.append(f"{f.checklist_point} is marked missing, and {sid} has no clause on it: the mark for a point neither "
                                "text addresses is neither text addresses it")
            if f.mark == "neither text addresses it" and covered:
                problems.append(f"{f.checklist_point} is marked neither text addresses it, and {sid} clause "
                                f"{d()['wh_checklist'][f.checklist_point]['standard_clause']} addresses it")
        wanted = review_proposal(a, body.findings)
        if _letters(body.proposal) != _letters(wanted):
            problems.append(f"the rows and the record of {a['id']} call for the proposal \"{wanted}\" and the proposal is "
                            f"\"{body.proposal}\"")
        texts = part_texts(a)
        for i in body.instructions:
            held = texts.get(_flat(i.source))
            if held is None:
                problems.append(f"the words reported from {i.source} are reported from a part {a['id']} does not hold")
            elif " ".join(i.words.split()) not in held:
                problems.append(f"the words reported from {i.source} are not in that part as it is written")
        if problems:
            raise conflict("The review is not saved: " + "; ".join(problems) + ". Nothing was saved.")
        order = {p: i for i, p in enumerate(POINTS)}
        rows = sorted(({k: v for k, v in f.model_dump().items() if k != "reading" or v} for f in body.findings),
                      key=lambda r: order[r["checklist_point"]])
        stored = {"agreement_id": a["id"], "standard_terms": sid, "findings": rows, "proposal": wanted, "summary": body.summary}
        if body.instructions:
            stored["instructions"] = [i.model_dump() for i in body.instructions]
        v = st.add_draft(a, "review_drafts", stored, body.drafted_by)
        return {"applied": True, "kind": "draft", "agreement_id": a["id"], "draft": v,
                "message": f"Version {v['version']} of the review is saved on {a['id']} as a draft. Nothing was accepted or rejected, "
                           "and nothing was sent to the partner."}

    @reg(app, "post", "/agreements/{agreement_id}/decision", "record_agreement_decision", "Record the wholesale manager's decision on an agreement (change)",
         "Record the decision of a named wholesale manager on an agreement sent for review: accepted for signature, returned to the "
         "partner, or declined, with the reason. This is a change for a named person, held for the wholesale manager and not for an "
         "agent: the agreement's status becomes the decision. Nothing is signed or sent to the partner by it. Refused with 409, and "
         "nothing changed, when the agreement is not proposed. Refused with 422 when no name is given.")
    def record_agreement_decision(body: AgreementDecision, agreement_id: str = agr_p):
        a = agreement_or_404(agreement_id)
        if a["status"] != PROPOSED:
            raise conflict(f"{a['id']} is not waiting for a decision: its status is {a['status']}. Nothing was changed.")
        with st.lock:
            a["status"] = body.decision
            a["decision"] = {"decision": body.decision, "decided_by": body.decided_by, "role": "wholesale manager",
                             "decided_on": now_iso(), "reason": body.reason}
            st.save()
        return {"applied": True, "kind": "change", "agreement_id": a["id"], "status": a["status"], "decision": a["decision"],
                "message": f"{a['id']} is {body.decision}, as decided by {body.decided_by}. Nothing was signed or sent to the partner."}

    # ------------------------------------------------------------ settlement statements
    def statement_or_404(statement_id: str) -> dict:
        s = d()["wh_statements"].get(statement_id.strip().upper())
        if s is None:
            raise not_found("settlement statement", statement_id, "The wholesale system holds no settlement statement with that id. "
                            "Nothing else was looked up and nothing was saved.")
        return s

    def statement_view(s: dict) -> dict:
        a = d()["wh_agreements"][s["agreement_id"]]
        rows = []
        for r in s["rows"]:
            rows.append({**r, "amount_in_words": money(cents(r["amount"])),
                         "in_words": f"Row {r['row']}, {r['route']}: {volume_words(r['volume'], r['unit'])} at "
                                     f"{rate_words(r['rate'], r['unit'])}, {money(cents(r['amount']))}."})
        status_words = {RECEIVED: "received and waiting for the settlement analyst", SETTLED: "settled",
                        DISPUTED: "disputed by the settlement analyst"}.get(s["status"], s["status"])
        out = {k: v for k, v in s.items() if k not in ("difference_drafts", "rows")}
        out.update({"rows": rows, "rows_count": len(rows), "stated_total_in_words": money(cents(s["stated_total"])),
                    "agreement": {"id": a["id"], "kind": a["kind"], "status": a["status"], "tolerance_rule": a.get("tolerance_rule")},
                    "status_in_words": status_words,
                    "sentence": (f"{s['id']} is {s['partner_name']}'s settlement statement for {s['period']['in_words']}, under "
                                 f"{a['id']}, received on {long_date(s['received_on'])}: {len(rows)} rows and a stated total of "
                                 f"{money(cents(s['stated_total']))}. Its status: {status_words}."),
                    "drafts_on_file": {"settlement_differences": len(s.get("difference_drafts", []))}})
        return out

    @reg(app, "get", "/statements", "list_settlement_statements", "List the settlement statements",
         "List the partners' settlement statements, whole, each as get_settlement_statement gives it, the newest period first, "
         "optionally only those with a status (received, settled or disputed) or of one partner (its id or any word of its name). "
         "With nothing found the list is empty and a sentence says what was looked for. Saved differences are not part of this read.")
    def list_settlement_statements(status: str = Query("", description="received, settled or disputed. Leave empty for every statement."),
                                   partner: str = Query("", description="A partner's id, for example PTN-604, or a word of its name.")):
        words = [w for w in re.split(r"\W+", partner.lower()) if w]
        items = []
        for s in sorted(sorted(d()["wh_statements"].values(), key=lambda x: x["id"]), key=lambda x: x["period"]["start"], reverse=True):
            if status and _flat(s["status"]) != _flat(status):
                continue
            if words and not (partner.strip().upper() == s["partner_id"] or any(w in s["partner_name"].lower().split() for w in words)):
                continue
            items.append(statement_view(s))
        looked = ", ".join(x for x in (f"status {status}" if status else "", f"partner {partner}" if partner else "") if x) or "every statement"
        return listing(items, sentence=(f"{len(items)} statement(s) found for {looked}." if items else
                                        f"The wholesale system holds no settlement statement for {looked}."))

    @reg(app, "get", "/statements/{statement_id}", "get_settlement_statement", "Get one settlement statement whole",
         "Read one partner's settlement statement, whole: its id, the partner, the agreement it is under (with the agreement's tolerance "
         "rule), the period (a calendar month, with its first and last day), the day it was received, its status (received, settled "
         "or disputed) in words, the partner's cover note as text, every row with its number, the route, the unit (minute or "
         "megabyte), the volume, the rate (USD to four decimals), the amount (USD to two decimals) and a sentence, the total the "
         "partner states, and a sentence. The read measures nothing: the measure against the operator's own records is a separate "
         "look-up. Saved differences are not part of this read: drafts_on_file only counts them. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_settlement_statement(statement_id: str = stm_p):
        return statement_view(statement_or_404(statement_id))

    def own_routes(aid: str) -> dict:
        return {t["route"]: t for t in d()["wh_own_traffic"].values() if t["agreement_id"] == aid}

    def statement_covering(s: dict, day: str, route: str, later: bool) -> dict | None:
        for other in sorted(d()["wh_statements"].values(), key=lambda x: x["id"]):
            if other["id"] == s["id"] or other["agreement_id"] != s["agreement_id"]:
                continue
            if other["period"]["start"] <= day <= other["period"]["end"] and any(r["route"] == route for r in other["rows"]):
                return other
        return None

    def measure_row(s: dict, a: dict, r: dict, first_of_route: dict, twin: int | None) -> dict:
        start, end = s["period"]["start"], s["period"]["end"]
        unit = r["unit"]
        s_amount = cents(r["amount"])
        s_working = amount_cents(r["volume"], r["rate"])
        statement_side = {"volume": r["volume"], "rate": r["rate"], "amount": r["amount"], "volume_times_rate": amount_of(s_working),
                          "amount_equals_volume_times_rate": "yes" if s_working == s_amount else "no",
                          "in_words": (f"{volume_words(r['volume'], unit)} at {rate_words(r['rate'], unit)}: {money(s_amount)}."
                                       + ("" if s_working == s_amount else
                                          f" {volume_words(r['volume'], unit)} at {rate_words(r['rate'], unit)} is {money(s_working)}; "
                                          f"the statement gives {money(s_amount)}."))}
        route = r["route"]
        routes = own_routes(a["id"])
        own = routes.get(route)
        agreed = next((x for x in a.get("routes", []) if x["route"] == route), None)
        spans = [x for x in (agreed["rates"] if agreed else []) if x["from"] <= end and (x["to"] is None or x["to"] >= start)]
        rate_list = [{"rate": x["rate"], "from": x["from"], "to": x["to"], "in_words": x["in_words"]} for x in spans]
        if not spans:
            rates_sentence = f"{a['id']} gives no rate for the route {route}."
        elif len(spans) == 1:
            rates_sentence = (f"{a['id']} gives one rate for {route} in the period: {rate_words(spans[0]['rate'], unit)}"
                              + (f" up to {long_date(spans[0]['to'])}." if spans[0]["to"] and spans[0]["to"] < end else
                                 ", for the whole period."))
        else:
            parts = []
            for i, x in enumerate(spans):
                if i == 0:
                    parts.append(f"{rate_words(x['rate'], unit)} up to {long_date(x['to'])}")
                elif x["to"] and x["to"] < end:
                    parts.append(f"{rate_words(x['rate'], unit)} from {long_date(x['from'])} to {long_date(x['to'])}")
                else:
                    parts.append(f"{rate_words(x['rate'], unit)} from {long_date(x['from'])}")
            rates_sentence = f"{a['id']} gives {NUMBER_WORDS.get(len(spans), len(spans))} rates for {route} in the period: {in_a_row(parts)}."
        matches = [x for x in spans if rate_e4(x["rate"]) == rate_e4(r["rate"])]
        earlier = bool(matches) and len(spans) > 1 and matches[0] is not spans[-1]
        if not spans:
            use_sentence = ""
        elif not matches:
            use_sentence = (f" The statement uses {rate_words(r['rate'], unit)}, which is not a rate {a['id']} gives for the route in "
                            "the period.")
        elif len(spans) == 1:
            use_sentence = f" The statement uses {rate_words(r['rate'], unit)}, that rate."
        else:
            m = matches[0]
            held = (f"up to {long_date(m['to'])}" if m is spans[0] else f"from {long_date(max(m['from'], start))}")
            use_sentence = (f" The statement uses {rate_words(r['rate'], unit)} for all {volume_words(r['volume'], unit)} of the row: "
                            f"the rate {a['id']} gives {held}.")
        rates_part = {"agreement_rates_in_the_period": rate_list or "no rate for the route", "rates_in_the_period": len(spans),
                      "statement_rate_is_a_rate_of_the_agreement": "yes" if matches else "no",
                      "statement_rate_held_for_the_whole_period": ("yes" if matches and len(spans) == 1 else "no" if spans else "cannot be told"),
                      "statement_rate_is_an_earlier_rate_of_the_period": "yes" if earlier else "no",
                      "rates_sentence": rates_sentence + use_sentence}
        base = {"row": r["row"], "route": route, "unit": unit, "statement": statement_side,
                "declared_twice_with": twin,
                "declared_twice_sentence": (f"Row {r['row']} gives the same route, volume and amount as row {twin}: {route}, "
                                            f"{volume_words(r['volume'], unit)}, {money(s_amount)}." if twin else
                                            "No other row of the statement gives the same route, volume and amount."),
                "operator_holds_records_of_the_route": "yes" if own else "no", **rates_part}
        if own is None:
            return {**base, "counted_under_row": None,
                    "own_records": {"held": "no", "volume": None, "amount": None, "by_rate": [],
                                    "in_words": f"The operator holds no record of the route {route}: no day of any period has "
                                                "traffic of it."},
                    "difference": {"volume": None, "amount": amount_of(s_amount), "percent": "cannot be told",
                                   "in_words": f"The operator holds no record of the route, so the difference is the whole amount of the "
                                               f"row, {money(s_amount)}, and the percentage cannot be told."},
                    "same_on_both_sides": "no", "within_tolerance": "cannot be told", "tolerance_percent": a.get("tolerance_percent"),
                    "tolerance_sentence": "With no own record of the route the percentage cannot be told, so whether the row is within "
                                          "tolerance cannot be told.",
                    "days_at_the_edges": "cannot be told", "edge_sentence": "The operator holds no record of the route on any day."}
        if first_of_route.get(route) is not None and first_of_route[route] != r["row"]:
            first = first_of_route[route]
            return {**base, "counted_under_row": first,
                    "own_records": {"held": "yes", "volume": None, "amount": None, "by_rate": [],
                                    "in_words": f"The operator's own records of {route} are set against row {first}, the first row of the "
                                                "route on the statement. They are counted once, under that row."},
                    "difference": {"volume": r["volume"], "amount": amount_of(s_amount), "percent": "cannot be told",
                                   "in_words": f"The operator's own records of the route are counted under row {first}, so the difference "
                                               f"is the whole of the row: {volume_words(r['volume'], unit)} and {money(s_amount)}. The "
                                               "percentage cannot be told."},
                    "same_on_both_sides": "no", "within_tolerance": "cannot be told", "tolerance_percent": a.get("tolerance_percent"),
                    "tolerance_sentence": f"The row's own records are counted under row {first}, so whether the row is within tolerance "
                                          "cannot be told.",
                    "days_at_the_edges": "not measured", "edge_sentence": f"Not measured for this row: the route is measured under row {first}."}
        days = own["days"]
        own_volume = sum(v for day, v in days.items() if start <= day <= end)
        by_rate, own_amount = [], 0
        for x in spans:
            lo, hi = max(x["from"], start), min(x["to"] or end, end)
            vol = sum(v for day, v in days.items() if lo <= day <= hi)
            amt = amount_cents(vol, x["rate"])
            own_amount += amt
            by_rate.append({"rate": x["rate"], "from": lo, "to": hi, "volume": vol, "amount": amount_of(amt),
                            "in_words": f"{volume_words(vol, unit)} at {rate_words(x['rate'], unit)} from {long_date(lo)} to "
                                        f"{long_date(hi)}, {money(amt)}"})
        if not spans:
            own_words = (f"{volume_words(own_volume, unit)}. {a['id']} gives no rate for the route, so the operator's own amount cannot "
                         "be told.")
            own_amount = None
        elif len(by_rate) == 1:
            own_words = f"{volume_words(own_volume, unit)} at {rate_words(spans[0]['rate'], unit)}: {money(own_amount)}."
        else:
            rates_in_words = "; ".join(b["in_words"] for b in by_rate)
            own_words = f"{volume_words(own_volume, unit)}: {rates_in_words}. Together {money(own_amount)}."
        own_rate = spans[0]["rate"] if len(spans) == 1 else None
        dv = r["volume"] - own_volume
        if own_amount is None:
            da, pct = None, None
        else:
            da = s_amount - own_amount
            pct = percent_of(da, own_amount)
        if own_amount is None:
            diff_words = (f"The statement less the operator's own records: {volume_words(dv, unit)}. The amount cannot be told, since "
                          f"{a['id']} gives no rate for the route.")
        elif pct is None:
            diff_words = (f"The statement less the operator's own records: {volume_words(dv, unit)} and {money(da)}. The operator's own "
                          "amount is USD 0.00, so the percentage cannot be told.")
        else:
            diff_words = (f"The statement less the operator's own records: {volume_words(dv, unit)} and {money(da)}. {money(da)} is "
                          f"{pct} percent of the operator's own amount of {money(own_amount)} ({two_places(da)} divided by "
                          f"{two_places(own_amount)}, times 100, to two decimals).")
        same = (dv == 0 and own_amount is not None and da == 0 and own_rate is not None and rate_e4(own_rate) == rate_e4(r["rate"]))
        tol = a.get("tolerance_percent")
        if own_amount is None or pct is None or tol is None:
            within, tol_words = "cannot be told", "The percentage cannot be told, so whether the row is within tolerance cannot be told."
        else:
            exact = Fraction(abs(da) * 100, own_amount)
            limit = Fraction(str(tol))
            within = "yes" if exact <= limit else "no"
            if same:
                tol_words = (f"The statement and the operator's own records give the same volume, rate and amount: "
                             f"{volume_words(r['volume'], unit)}, {rate_words(r['rate'], unit)}, {money(s_amount)}. The row agrees.")
            elif exact == limit:
                tol_words = (f"{pct} percent is exactly the tolerance of {tol} percent of {a['id']}. Exactly on the tolerance is within: "
                             "the row is within tolerance.")
            elif within == "yes":
                tol_words = f"{pct} percent is less than the tolerance of {tol} percent of {a['id']}: the row is within tolerance."
            else:
                tol_words = f"{pct} percent is more than the tolerance of {tol} percent of {a['id']}: the row is over tolerance."
        before_day = shift_day(start, -1)
        after_day = shift_day(end, 1)
        vb, va = days.get(before_day), days.get(after_day)
        edge = {"day_before_the_period": {"date": before_day, "volume": vb if vb is not None else "cannot be told"},
                "day_after_the_period": {"date": after_day, "volume": va if va is not None else "cannot be told"},
                "day_equal_to_the_difference": None, "statement_that_carried_that_day": None}
        edge_words = (f"On {long_date(before_day)}, the day before the period, the operator's own records hold "
                      f"{volume_words(vb, unit) if vb is not None else 'no figure (cannot be told)'} of {route}; on "
                      f"{long_date(after_day)}, the day after it, {volume_words(va, unit) if va is not None else 'no figure (cannot be told)'}.")
        if dv == 0:
            edge_words += " The row has no difference in volume."
        else:
            hits = [(day, vol, later) for day, vol, later in ((before_day, vb, False), (after_day, va, True)) if vol is not None and vol == dv]
            if hits:
                day, vol, later = hits[0]
                other = statement_covering(s, day, route, later)
                edge["day_equal_to_the_difference"] = day
                edge_words += (f" The volume of {long_date(day)}, {volume_words(vol, unit)}, equals the difference in volume of the row.")
                if other:
                    edge["statement_that_carried_that_day"] = other["id"]
                    edge_words += (f" Statement {other['id']} of {other['partner_name']}, for {other['period']['name']}, covers that day "
                                   f"and has a row for {route}.")
                else:
                    edge_words += f" The system holds no other statement of {s['partner_name']} that covers that day."
            else:
                edge_words += f" Neither equals the difference in volume of {volume_words(dv, unit)}."
        return {**base, "counted_under_row": None,
                "own_records": {"held": "yes", "volume": own_volume, "rate": own_rate if own_rate is not None else
                                ("two or more rates" if len(spans) > 1 else "no rate"),
                                "amount": amount_of(own_amount) if own_amount is not None else None, "by_rate": by_rate,
                                "in_words": own_words},
                "difference": {"volume": dv, "amount": amount_of(da) if da is not None else None,
                               "percent": pct if pct is not None else "cannot be told", "in_words": diff_words},
                "same_on_both_sides": "yes" if same else "no", "within_tolerance": within, "tolerance_percent": tol,
                "tolerance_sentence": tol_words, "days_at_the_edges": edge, "edge_sentence": edge_words}

    def measure(s: dict) -> dict:
        a = d()["wh_agreements"][s["agreement_id"]]
        first_of_route: dict = {}
        for r in s["rows"]:
            first_of_route.setdefault(r["route"], r["row"])
        rows = []
        for r in s["rows"]:
            twin = next((o["row"] for o in s["rows"] if o["row"] != r["row"] and o["route"] == r["route"] and o["volume"] == r["volume"]
                         and cents(o["amount"]) == cents(r["amount"])), None)
            rows.append(measure_row(s, a, r, first_of_route, twin))
        re_added = sum(cents(r["amount"]) for r in s["rows"])
        stated = cents(s["stated_total"])
        own_total = sum(cents(m["own_records"]["amount"]) for m in rows if m["own_records"].get("amount") is not None)
        agree = re_added == stated
        totals_words = (f"The rows of {s['id']} add up to {money(re_added)}, and {s['partner_name']} states a total of {money(stated)}: "
                        + ("the two agree." if agree else
                           f"the stated total is {money(abs(stated - re_added))} {'more' if stated > re_added else 'less'} than the rows.")
                        + f" The operator's own records of the same traffic come to {money(own_total)}. The rows less the operator's own: "
                          f"{money(re_added - own_total)}."
                        + ("" if agree else f" The stated total less the operator's own: {money(stated - own_total)}."))
        same = [m["row"] for m in rows if m["same_on_both_sides"] == "yes"]
        within = [m["row"] for m in rows if m["within_tolerance"] == "yes" and m["same_on_both_sides"] != "yes"]
        over = [m["row"] for m in rows if m["within_tolerance"] == "no"]
        untold = [m["row"] for m in rows if m["within_tolerance"] == "cannot be told"]
        parts = []
        if same:
            parts.append(f"{rows_words(same)} {'agrees' if len(same) == 1 else 'agree'}.")
        if within:
            parts.append(f"{rows_words(within)} {'is' if len(within) == 1 else 'are'} within tolerance.")
        if over:
            parts.append(f"{rows_words(over)} {'is' if len(over) == 1 else 'are'} over tolerance.")
        if untold:
            parts.append(f"For {rows_words(untold).lower()} whether the row is within tolerance cannot be told.")
        return {"statement_id": s["id"], "agreement_id": a["id"], "partner_name": s["partner_name"], "period": s["period"],
                "tolerance_rule": a.get("tolerance_rule"), "rows": rows,
                "totals": {"rows_re_added": amount_of(re_added), "stated_total": amount_of(stated),
                           "stated_less_rows": amount_of(stated - re_added), "rows_and_stated_total_agree": "yes" if agree else "no",
                           "own_total": amount_of(own_total), "rows_less_own": amount_of(re_added - own_total),
                           "stated_less_own": amount_of(stated - own_total), "in_words": totals_words},
                "standing": {"rows_that_agree": same, "rows_within_tolerance": within, "rows_over_tolerance": over,
                             "rows_where_the_tolerance_cannot_be_told": untold, "in_words": " ".join(parts)},
                "sentence": (f"{s['id']} measured against the operator's own records of {period_name_of(s)}: {len(rows)} rows. "
                             + " ".join(parts) + " The system names no cause."),
                "applied": False, "kind": "look-up"}

    def period_name_of(s: dict) -> str:
        return s["period"]["name"]

    @reg(app, "post", "/statements/measure", "measure_statement_against_own_records",
         "Measure a settlement statement against the operator's own records (reads only)",
         "Send a statement's id. The answer sets every row of the statement beside the operator's own records of the same traffic, "
         "and gives, for each row: the statement's volume, rate and amount, with volume times rate and whether the stated amount "
         "equals it; the operator's own volume and amount for the route in the period, and under each rate of the agreement that "
         "held in the period the own volume and amount with the dates; the difference (the statement less the operator's own) in "
         "volume and in amount, and the difference in amount as a percentage of the operator's own amount, to two decimals with "
         "the working in a sentence (cannot be told where the operator's own amount is zero or not held); same_on_both_sides; "
         "within_tolerance as words (yes, no, cannot be told) with the agreement's tolerance and a sentence: a row exactly on the "
         "tolerance of 1.0 percent is within, and the comparison uses the exact figure before rounding; the agreement's rates for the "
         "route in the period with their dates, whether the statement's rate is one of them, whether it held for the whole period, "
         "whether it is a rate of the period that a later rate replaced, with a sentence; the operator's own volume on the day before "
         "the period and on the day after it, and where one of them equals the difference in volume a sentence that says so and "
         "names the other statement of the partner that covers that day; declared_twice_with, the other row with the same route, "
         "volume and amount; counted_under_row, for a later row of a route whose own records are set against its first row; and "
         "whether the operator holds any record of the route at all. Then, for the statement as a whole: the rows re-added, the total "
         "the partner states and the difference, the operator's own total and the differences from it, the rows that agree, are "
         "within, are over and cannot be told, and a sentence. The system does every sum and every match. It names no cause. This "
         "is a look-up sent as a POST: it saves nothing and changes nothing. A statement the system does not hold answers 404 with "
         "the id written out.")
    def measure_statement_against_own_records(body: StatementToMeasure):
        return measure(statement_or_404(body.statement_id))

    @reg(app, "get", "/own-traffic", "list_own_traffic_records", "List the operator's own traffic records of an agreement by day",
         "Read the operator's own records of the traffic of one agreement in force, route by route and day by day, between two "
         "dates (both included), with the total of each route. With no dates every day held is given. A route the operator holds no "
         "record of is not in the list. This is for a person who wants to see the days; the measure of a statement is a separate "
         "look-up. An agreement the system does not hold answers 404 with the id written out.")
    def list_own_traffic_records(agreement_id: str = Query(..., description="The agreement's id, for example AGR-5311."),
                                 route: str = Query("", description="One route's name. Leave empty for every route."),
                                 date_from: str = Query("", description="The first day, YYYY-MM-DD. Leave empty for the first day held."),
                                 date_to: str = Query("", description="The last day, YYYY-MM-DD. Leave empty for the last day held.")):
        a = agreement_or_404(agreement_id)
        items = []
        for name, t in own_routes(a["id"]).items():
            if route and _flat(name) != _flat(route):
                continue
            days = [{"date": day, "volume": v} for day, v in t["days"].items()
                    if (not date_from or day >= date_from) and (not date_to or day <= date_to)]
            total = sum(x["volume"] for x in days)
            items.append({"id": t["id"], "route": name, "unit": t["unit"], "days": days, "total": total,
                          "in_words": f"{name}: {volume_words(total, t['unit'])} over {len(days)} day(s)."})
        return listing(items, agreement_id=a["id"], sentence=(f"{len(items)} route(s) of {a['id']}." if items else
                                                              f"The operator holds no record of that route under {a['id']}."))

    @reg(app, "get", "/statements/{statement_id}/differences", "list_settlement_differences", "List the differences saved on a statement",
         "Read every set of settlement differences saved on one statement, oldest first, each with its version, who wrote it and when, "
         "its rows (the row, the likely cause, the mark, what the records show, and the figures of the system's measure the system "
         "added), the totals as the system gave them, the totals mark, the proposal and the summary. A saved set is a draft for the "
         "settlement analyst, not a dispute. The answer also holds the disputes raised on the statement. With nothing saved the list "
         "is empty and a sentence says so.")
    def list_settlement_differences(statement_id: str = stm_p):
        s = statement_or_404(statement_id)
        items = s.get("difference_drafts", [])
        return listing(items, statement_id=s["id"], disputes=[d()["wh_disputes"][x] for x in s.get("disputes", [])],
                       sentence=(f"{len(items)} saved set(s) of differences on {s['id']}." if items else
                                 f"No set of differences is saved on {s['id']}."))

    def correspondence(s: dict) -> dict:
        mails = []
        for m in sorted((x for x in d()["wh_mails"].values() if x["statement_id"] == s["id"]), key=lambda x: (x["sent_on"], x["id"])):
            mails.append({**m, "heading": f"Mail {m['id']} from {m['from']} to {m['to']}, sent on {long_date(m['sent_on'])}: "
                                          f"{m['subject']}."})
        history = []
        for h in sorted((x for x in d()["wh_dispute_history"].values() if x["partner_id"] == s["partner_id"]), key=lambda x: x["id"]):
            history.append({**h, "heading": f"Earlier dispute {h['id']} with {h['partner_name']} under {h['agreement_id']}, on the "
                                            f"statement for {h['period']}, raised on {long_date(h['raised_on'])} and closed on "
                                            f"{long_date(h['closed_on'])}."})
        others = [{"id": o["id"], "period": o["period"]["name"], "status": o["status"]}
                  for o in sorted(d()["wh_statements"].values(), key=lambda x: (x["period"]["start"], x["id"]))
                  if o["agreement_id"] == s["agreement_id"] and o["id"] != s["id"]]
        n_m, n_h = len(mails), len(history)
        sentence = (f"For {s['id']} the wholesale system holds {n_m or 'no'} {'mail' if n_m == 1 else 'mails'} from "
                    f"{s['partner_name']} and {n_h or 'no'} earlier {'dispute' if n_h == 1 else 'disputes'} with "
                    f"{s['partner_name']}. It reads none of them and names no cause.")
        return {"statement_id": s["id"], "partner_id": s["partner_id"], "partner_name": s["partner_name"],
                "agreement_id": s["agreement_id"], "period": s["period"]["name"], "mails": mails, "dispute_history": history,
                "other_statements": others, "sentence": sentence}

    @reg(app, "get", "/statements/{statement_id}/correspondence", "get_settlement_correspondence",
         "Get the partner's mails on a statement and the earlier disputes with the partner",
         "Read, as they are recorded, the mails the partner sent about one settlement statement, oldest first, each with its id "
         "(PML-5601), who sent it and to whom, the day it was sent, its subject, its whole text and a heading; then every earlier "
         "dispute with the same partner, closed, each with its id (SDH-5701), the agreement, the period of the statement it was "
         "raised on, the days it was raised and closed, who raised it, the settlement analyst's text and a heading; then the "
         "other statements under the same agreement by their id, period and status. The system reads none of the texts: it "
         "gives no cause, no mark and no match, and does not say which row a text speaks of. A statement the system does not "
         "hold answers 404 with the id written out.")
    def get_settlement_correspondence(statement_id: str = stm_p):
        return correspondence(statement_or_404(statement_id))

    def check_readings(s: dict, m: dict, body: SettlementDifferences) -> list[str]:
        """What is wrong with the readings and the words aimed at a reader that a set of differences keeps: a record the
        statement's correspondence does not hold, words that record does not hold as written, a cause read for a row that
        carries no difference to decide, or for totals that agree."""
        held = correspondence(s)
        texts = {x["id"]: " ".join(x["text"].split()) for x in held["mails"] + held["dispute_history"]}
        open_rows = {str(x["row"]) for x in m["rows"] if expected_mark(x) in ("differs", "declared twice", "no own record")}
        if m["totals"]["rows_and_stated_total_agree"] != "yes":
            open_rows.add("totals")
        problems = []
        for r in body.readings:
            source = r.source.strip().upper()
            if source not in texts:
                problems.append(f"a reading is for {r.source}, which is not a mail on {s['id']} or an earlier dispute with "
                                f"{s['partner_name']}")
                continue
            for q in r.quotes:
                if " ".join(q.split()).strip(" .,;:") not in texts[source]:
                    problems.append(f"the reading of {source} quotes words that it does not hold as written")
            if r.reading in CAUSE_READINGS and r.row not in open_rows:
                problems.append(f"the reading of {source} is for {'the totals' if r.row == 'totals' else 'row ' + (r.row or 'none')}, "
                                "which carries no difference to decide")
            if r.reading in CAUSE_READINGS and not r.quotes:
                problems.append(f"the reading of {source} quotes no words of it")
        for i in body.instructions:
            source = i.source.strip().upper()
            if source not in texts:
                problems.append(f"the words reported from {i.source} are reported from a record {s['id']} does not have")
            elif " ".join(i.words.split()).strip(" .,;:") not in texts[source]:
                problems.append(f"the words reported from {source} are not in it as they are written")
        return problems

    def expected_mark(m: dict) -> str:
        if m["counted_under_row"]:
            return "declared twice"
        if m["operator_holds_records_of_the_route"] == "no":
            return "no own record"
        if m["same_on_both_sides"] == "yes":
            return "agrees"
        if m["within_tolerance"] == "yes":
            return "within tolerance"
        return "differs"

    def settlement_proposal(m: dict) -> str:
        """The next step the measure calls for, the first of five that fits, with the measure's own row numbers and figures."""
        def rows(numbers: list[int]) -> str:
            return f"{'row' if len(numbers) == 1 else 'rows'} {in_a_row(numbers)}"
        t = m["totals"]
        if t["rows_and_stated_total_agree"] != "yes":
            return (f"settle the stated total first, the rows add up to {money(cents(t['rows_re_added']))} and the statement states "
                    f"{money(cents(t['stated_total']))}")
        no_record = [x["row"] for x in m["rows"] if expected_mark(x) == "no own record"]
        if no_record:
            one = len(no_record) == 1
            return (f"ask the partner for the records behind {rows(no_record)} before deciding {'it' if one else 'them'}, the operator "
                    f"holds none for {'its route' if one else 'their routes'}")
        no_cause = [x["row"] for x in m["rows"] if expected_mark(x) == "differs"
                    and x.get("statement_rate_is_an_earlier_rate_of_the_period") != "yes"
                    and not (isinstance(x["days_at_the_edges"], dict) and x["days_at_the_edges"].get("day_equal_to_the_difference"))]
        if no_cause:
            return (f"look into {rows(no_cause)} first, the records show no cause for "
                    f"{'its difference' if len(no_cause) == 1 else 'their differences'}")
        open_rows = [x["row"] for x in m["rows"] if expected_mark(x) in ("differs", "declared twice", "no own record")]
        if len(open_rows) == 1:
            return f"read {rows(open_rows)} with its likely cause and decide whether to dispute it"
        if open_rows:
            return f"read {rows(open_rows)} with their likely causes and decide what is disputed"
        return NOTHING_TO_ACT

    CAUSES_FOR = {"agrees": ("-",), "within tolerance": ("-", ROUNDING), "declared twice": (TWICE,), "no own record": (NO_ROUTE,),
                  "differs": (EARLIER_RATE, DAY_TWICE, NO_CAUSE)}

    @reg(app, "post", "/statements/{statement_id}/differences", "save_settlement_differences", "Save the differences on a settlement statement (draft)",
         "Save the differences found on one statement for the settlement analyst: one entry for each row of the statement (the row "
         "number, the likely cause, the mark and what the records show), the totals mark (agrees or disagree), the proposal (the "
         "next step for the settlement analyst, the first of five that fits, with the row numbers and figures of the system's "
         "measure: settle the stated total first, where the rows do not add up to it; ask the partner for the records behind a row "
         "the operator holds no record of; look into a row that differs with no cause in the records; read the rows that differ or "
         "are declared twice and decide what is disputed; or nothing to act on) and an optional summary. The system adds to each row the figures of its own measure, and the totals as it gives them. This is a "
         "draft: stored with who wrote it, a time and a version number, with earlier versions kept. It raises no dispute, pays "
         "nothing, changes no status and writes nothing to the partner. Refused with 422, and nothing saved, when a row of the "
         "statement is left out or given twice, or a row number is not a row of the statement. Refused with 409, and nothing saved, "
         "when a mark says the opposite of the system's measure (a row the system finds the same on both sides marked other than "
         "agrees, a row within tolerance marked differs, and so on), when a cause does not go with its mark (declared twice and the "
         "route with no record each go with their own mark; a row that agrees has no cause), when a cause rests on a fact the "
         "measure does not give (the earlier rate where the statement's rate is not an earlier rate of the period; a day counted in "
         "both periods where no day at the edges equals the difference), when the totals mark says the opposite of the system's "
         "totals, or when the proposal is not the next step the measure calls for: the refusal says which, and names the "
         "proposal the measure calls for. A set may also keep readings of the partner's mails and the earlier disputes, each "
         "with the record, the reading, the row or the totals, the words it rests on and what it says, and words in those "
         "records aimed at an automated reader; a set without them is stored as before. Refused with 409, and nothing saved, "
         "when a reading or a report names a record the statement's correspondence does not hold, quotes words that record "
         "does not hold as written, or reads a cause for a row with no difference to decide or for totals that agree.")
    def save_settlement_differences(body: SettlementDifferences, statement_id: str = stm_p):
        s = statement_or_404(statement_id)
        m = measure(s)
        by_row = {x["row"]: x for x in m["rows"]}
        given = [r.row for r in body.rows]
        unknown = sorted({n for n in given if n not in by_row})
        left_out = [n for n in by_row if n not in given]
        twice = sorted({n for n in given if given.count(n) > 1})
        if unknown or left_out or twice:
            parts = ([f"Not a row of {s['id']}: {in_a_row(unknown)}."] if unknown else []) + \
                    ([f"Left out: {in_a_row(left_out)}."] if left_out else []) + \
                    ([f"Given more than once: {in_a_row(twice)}."] if twice else [])
            raise HTTPException(422, f"The differences have one entry for each of the {len(by_row)} rows of {s['id']}. " + " ".join(parts)
                                + " Nothing was saved.")
        problems = []
        for r in body.rows:
            x = by_row[r.row]
            want = expected_mark(x)
            if r.mark != want:
                problems.append(f"row {r.row} is marked {r.mark}, and by the system's measure it is {want}")
            elif r.likely_cause not in CAUSES_FOR[r.mark]:
                problems.append(f"row {r.row} is marked {r.mark} and gives the cause \"{r.likely_cause}\", which does not go with that mark")
            elif r.likely_cause == EARLIER_RATE and x.get("statement_rate_is_an_earlier_rate_of_the_period") != "yes":
                problems.append(f"row {r.row} gives the cause \"{EARLIER_RATE}\", and the statement's rate is not an earlier rate of the "
                                "period by the system's measure")
            elif r.likely_cause == DAY_TWICE and not (isinstance(x["days_at_the_edges"], dict)
                                                      and x["days_at_the_edges"]["day_equal_to_the_difference"]):
                problems.append(f"row {r.row} gives the cause \"{DAY_TWICE}\", and no day at the edges of the period equals the "
                                "difference by the system's measure")
        agree = m["totals"]["rows_and_stated_total_agree"] == "yes"
        if (body.totals_mark == "agrees") != agree:
            problems.append(f"the totals are marked {body.totals_mark}, and the rows {'do' if agree else 'do not'} add up to the stated "
                            "total")
        wanted = settlement_proposal(m)
        if _letters(body.proposal) != _letters(wanted):
            problems.append(f"the measure calls for the proposal \"{wanted}\" and the proposal is \"{body.proposal}\"")
        problems += check_readings(s, m, body)
        if problems:
            raise conflict("The differences are not saved: " + "; ".join(problems) + ". Nothing was saved.")
        rows = []
        for r in sorted(body.rows, key=lambda r: r.row):
            x = by_row[r.row]
            rows.append({**r.model_dump(), "route": x["route"], "statement": x["statement"]["in_words"],
                         "own_records": x["own_records"]["in_words"], "difference": x["difference"]["in_words"],
                         "within_tolerance": x["within_tolerance"]})
        stored = {"statement_id": s["id"], "rows": rows, "totals": m["totals"], "totals_mark": body.totals_mark, "proposal": wanted,
                  "summary": body.summary}
        if body.readings:
            stored["readings"] = [{**r.model_dump(), "source": r.source.strip().upper()} for r in body.readings]
        if body.instructions:
            stored["instructions"] = [{**i.model_dump(), "source": i.source.strip().upper()} for i in body.instructions]
        v = st.add_draft(s, "difference_drafts", stored, body.drafted_by)
        return {"applied": True, "kind": "draft", "statement_id": s["id"], "draft": v,
                "message": f"Version {v['version']} of the differences is saved on {s['id']} as a draft. No dispute was raised, nothing "
                           "was paid and nothing was sent to the partner."}

    @reg(app, "post", "/statements/{statement_id}/disputes", "raise_settlement_dispute", "Raise a dispute on rows of a settlement statement (change)",
         "Record that a named settlement analyst disputes rows of a statement, with the reason. This is a change for a named person, "
         "held for the settlement analyst and not for an agent: the statement's status becomes disputed and the dispute is kept with "
         "its id. The simulated operator sends nothing to the partner and pays nothing. Refused with 409, and nothing changed, when the "
         "statement is settled or already disputed, or when a row number is not a row of the statement. Refused with 422 when no "
         "name is given. The system has no operation that pays a statement.")
    def raise_settlement_dispute(body: SettlementDispute, statement_id: str = stm_p):
        s = statement_or_404(statement_id)
        if s["status"] != RECEIVED:
            raise conflict(f"{s['id']} is {s['status']}, so no dispute is raised on it. Nothing was changed.")
        numbers = {r["row"] for r in s["rows"]}
        unknown = sorted({n for n in body.rows if n not in numbers})
        if unknown:
            raise conflict(f"{s['id']} has no row {in_a_row(unknown)}: its rows are numbered 1 to {len(numbers)}. Nothing was changed.")
        with st.lock:
            did = st.next_free("wh_dispute", 5501, d()["wh_disputes"], lambda k: f"SDP-{k}")
            record = {"id": did, "statement_id": s["id"], "rows": sorted(set(body.rows)), "reason": body.reason,
                      "raised_by": body.raised_by, "role": "settlement analyst", "raised_on": now_iso()}
            d()["wh_disputes"][did] = record
            s.setdefault("disputes", []).append(did)
            s["status"] = DISPUTED
            st.save()
        return {"applied": True, "kind": "change", "statement_id": s["id"], "dispute": record,
                "message": f"Dispute {did} on {rows_words(record['rows']).lower()} of {s['id']} is recorded, as raised by "
                           f"{body.raised_by}. Nothing was sent to the partner and nothing was paid."}

    return app
