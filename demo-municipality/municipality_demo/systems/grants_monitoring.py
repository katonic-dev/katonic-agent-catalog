"""Grants, the monitoring part: a recipient's progress report on a running grant, read against its grant agreement as the
parts of the monitoring review, the raw reads a reader reviews a report with, the operation that works out its figures,
and the review drafts saved on it. Registered on the grants app by grants.build.

For a progress report the system gives the grant with its payments, each milestone of the agreement as met, late, not
reported or not yet due at the end of the period, and each budget line as on plan or off plan (spent more than the line
agreed). A milestone the recipient reports done on a day after the report was received is set apart, and neither date
is chosen. That measured read stays as it was.

A reader that reviews a report itself reads it here, raw: the report as received with the list of its parts, each
part's words (the recipient's own account, the spend table, each attachment), the agreement's words section by section,
the payments made under the agreement and the earlier reports under it. None of these marks a milestone or a line. One
operation works out the figures: given what the reader found, each milestone's date against its due date and the day
the report was received, each line's spend against its budget, the report's lines added up against its stated total,
any move between lines against what may be moved without asking, each invoice's date against the agreement's start, the
spend against the payments made, and the next payment of the schedule with the conditions it turns on. It marks nothing
and decides no payment. Nothing here makes, holds back or claws back a payment.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date, usd
from ..seed_grants_monitoring import agreement_sections
from .case_files import drafts_left_out, part
from .given_text import DraftedBy, Figure, NeededText, SignedFigure, quoted_in
from .licensing_inspections import read_date
from .licensing_shared import clean_proposal
from .review_shared import plural

FIELD = "review_drafts"
STANDINGS = ("on file", "met", "late", "not reported", "not yet due", "on plan", "off plan", "records disagree")
SAVED_STANDINGS = STANDINGS + ("not as agreed", "before the agreement", "noted", "instruction in the report")
PROPOSALS = ("for the grants officer, the records disagree: settle them with the recipient before the next payment is "
             "considered",
             "for the grants officer, milestones are not reported or lines are off plan: ask the recipient before the next "
             "payment is considered",
             "for the grants officer, milestones were met late: note them on the grant file",
             "for the grants officer, the report is in line with the agreement: the next payment can be considered")
CENT = Decimal("0.01")


def _dec(x) -> Decimal:
    return Decimal(str(x))


def _money(x: Decimal) -> float:
    return float(x.quantize(CENT, rounding=ROUND_HALF_UP))


def _flat(text) -> str:
    return " ".join(str(text or "").split())


class Quote(ForgivingModel):
    source: str = Field(..., min_length=1, description=(
        "The part of the report (GPP-, for example GPP-8401-1) or the section of the agreement (GAS-, for example "
        "GAS-8301-2) the words are taken from."))
    words: str = Field(..., min_length=1, description="The words, copied exactly from that part or section.")


class ReviewRow(ForgivingModel):
    part: NeededText = Field(..., description=(
        "The part of the review the row is about: The grant; Payments; one row for each milestone (M1, M2 and on); one "
        "for each budget line; and any row for the spend total, an invoice, a move between lines, a disagreement, what "
        "went wrong or words aimed at the reader."))
    what_the_records_show: NeededText = Field(..., description=(
        "What the records show for the part, in one line, with the figures and dates as the system gave them."))
    source: str = Field("-", description="The record the fact comes from, by id. A hyphen when there is none.")
    standing: Literal[SAVED_STANDINGS] = Field(..., description="One of: " + "; ".join(SAVED_STANDINGS) + ".")
    quotes: list[Quote] = Field(default_factory=list, description=(
        "Optional. The words of the report's parts or the agreement's sections the row rests on, each with the part's or "
        "the section's id. Each must be in that part or section, word for word."))


class ReviewDraft(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="One row for each part of the review, in order.")
    proposal: Literal[PROPOSALS] = Field(..., description=(
        "The first that applies: the records disagree (any row is records disagree); not reported or off plan (any row is "
        "not reported, off plan, not as agreed or before the agreement); met late (any row is late); otherwise in line. "
        "Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the grants officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


class MilestoneFound(ForgivingModel):
    milestone: str = Field(..., min_length=1, description="The milestone of the agreement, for example M2.")
    reported: Literal["done", "not done", "not mentioned"] = Field(..., description=(
        "What the report says of it: done, not done, or not mentioned at all."))
    date: str = Field("", description=(
        "Where the report gives it done, the day it gives, as the report writes it, for example 13 September 2026."))


class LineFound(ForgivingModel):
    line: str = Field(..., min_length=1, description="The budget line of the agreement, for example labour.")
    amount_usd: Figure = Field(..., ge=0, description="The amount the report states as spent on the line, in USD.")


class MoveFound(ForgivingModel):
    from_line: str = Field(..., min_length=1, description="The budget line the report says money was moved from.")
    to_line: str = Field(..., min_length=1, description="The budget line the report says money was moved to.")
    amount_usd: Figure = Field(..., ge=0, description="The amount the report says was moved, in USD.")


class InvoiceFound(ForgivingModel):
    part_id: str = Field(..., min_length=1, description="The invoice's part of the report, for example GPP-8401-3.")
    dated: str = Field(..., min_length=1, description="The date the invoice gives, as it writes it.")
    amount_usd: Figure = Field(..., ge=0, description="The amount the invoice gives, in USD.")


class FiguresAsked(ForgivingModel):
    milestones: list[MilestoneFound] = Field(default_factory=list, description=(
        "For each milestone of the agreement, what the report says of it and the date it gives. A milestone not given is "
        "taken as not mentioned."))
    lines: list[LineFound] = Field(default_factory=list, description="The amount the report states for each budget line.")
    stated_total_usd: SignedFigure | None = Field(None, description="The total the report's spend table states, in USD.")
    moves: list[MoveFound] = Field(default_factory=list, description=(
        "Each move of money between budget lines that the report states."))
    invoices: list[InvoiceFound] = Field(default_factory=list, description="The date and amount of each invoice attached.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def lookup(ident: str):
        return d().get("gr_progress_reports", {}).get(ident.strip().upper())

    def name_of(bid: str) -> str:
        b = d().get("rg_businesses", {}).get(bid) or {}
        return f"{bid} {b['trading_name']}" if b.get("trading_name") else bid

    def trading_name(bid: str):
        return (d().get("rg_businesses", {}).get(bid) or {}).get("trading_name")

    def report_or_404(ident: str) -> dict:
        r = lookup(ident)
        if r is None:
            raise not_found("progress report", ident, "The grants system holds no progress report with that id. Nothing "
                                                      "else was looked up and nothing was saved.")
        return r

    def agreements() -> dict:
        out = {}
        for r in d().get("gr_progress_reports", {}).values():
            out.setdefault(r["agreement"]["id"], r["agreement"])
        return out

    def agreement_or_404(ident: str) -> dict:
        g = agreements().get(ident.strip().upper())
        if g is None:
            raise not_found("grant agreement", ident, "The grants system holds no grant agreement with that id. Nothing "
                                                      "else was looked up.")
        return g

    def sections_of(g: dict) -> list[dict]:
        return agreement_sections(g)

    # ------------------------------------------------------------ the measured read, as it was
    def whole(r: dict) -> dict:
        g = r["agreement"]
        done = {m["milestone"]: m["done_on"] for m in r["milestones_reported"]}
        spent = {s["line"]: s["spent_usd"] for s in r["spent"]}
        paid = sum(p["amount_usd"] for p in g["payments"])
        parts = [part("The grant", (f"{g['id']}, {g['title']}, {name_of(g['recipient_organisation_id'])}, round "
                                    f"{g['round_id']}, {usd(g['amount_awarded_usd'])} awarded. Progress report {r['id']} "
                                    f"received on {long_date(r['received_on'])}, for the period to "
                                    f"{long_date(r['period_end'])}."), g["id"], "on file"),
                 part("Payments", (f"{plural(len(g['payments']), 'instalment')} paid, {usd(paid)} of "
                                   f"{usd(g['amount_awarded_usd'])}: " + "; ".join(
                                       f"instalment {p['instalment']} of {usd(p['amount_usd'])} on "
                                       f"{long_date(p['paid_on'])}" for p in g["payments"])
                                   + f". The report gives {usd(sum(spent.values()))} spent."), g["id"], "on file")]
        for m in g["milestones"]:
            name, due, on = f"{m['id']} {m['what']}", m["due_on"], done.get(m["id"])
            if on and on > r["received_on"]:
                parts.append(part(name, (f"Due on {long_date(due)}. The report gives it done on {long_date(on)}, after "
                                         f"the report was received on {long_date(r['received_on'])}. Neither date is "
                                         "chosen."), r["id"], "records disagree"))
            elif on and on > due:
                parts.append(part(name, (f"Due on {long_date(due)}, done on {long_date(on)}: "
                                         f"{plural(days_between(due, on), 'day')} late."), r["id"], "late"))
            elif on:
                parts.append(part(name, f"Due on {long_date(due)}, done on {long_date(on)}.", r["id"], "met"))
            elif due <= r["period_end"]:
                parts.append(part(name, (f"Due on {long_date(due)}, within the period. The report does not say it was "
                                         "done."), r["id"], "not reported"))
            else:
                parts.append(part(name, f"Due on {long_date(due)}, after the period.", g["id"], "not yet due"))
        for line in g["budget_lines"]:
            got = spent.get(line["line"], 0.0)
            over = got > line["agreed_usd"]
            text = (f"{usd(got)} spent of {usd(line['agreed_usd'])} agreed"
                    + (f": {usd(got - line['agreed_usd'])} over the line." if over else "."))
            parts.append(part(f"Budget line: {line['line']}", text, r["id"], "off plan" if over else "on plan"))
        settle = [p for p in parts if p["standing"] in ("records disagree", "not reported", "off plan", "late")]
        return {"id": r["id"], "received_on": r["received_on"], "agreement_id": g["id"],
                "drafts_on_file": drafts_left_out(r, FIELD, "review drafts")["drafts_on_file"],
                "added_by_the_authority": {
                    "case_line": (f"{r['id']}, the progress report on {g['id']} {g['title']}, received on "
                                  f"{long_date(r['received_on'])}."),
                    "for_whom": "the grants officer",
                    "parts": parts,
                    "sentence": (f"{len(parts)} parts, {len(settle)} to settle first." if settle else
                                 f"{len(parts)} parts, nothing to settle."),
                }}

    report_p = Path(..., description="The progress report's id or name, for example GPR-8401.")
    agreement_p = Path(..., description="The grant agreement's id, for example GAG-8301.")

    @reg(app, "get", "/progress-reports/{report_id}", "get_progress_report_review",
         "Get one progress report read against its grant agreement",
         "Read one progress report a recipient sent on a running grant, whole, in one call, against its grant agreement. "
         "Under added_by_the_authority: case_line; for_whom; parts, each with part, sentence, source and standing (on "
         "file, met, late, not reported, not yet due, on plan, off plan, records disagree): the grant; the payments made "
         "with the amount the report gives as spent; one part for each milestone of the agreement (met, late with the "
         "days, not reported when due within the period, not yet due, or records disagree when the report gives it done "
         "after the report was received); and one part for each budget line (off plan when more was spent than the line "
         "agreed). Then a sentence. The read makes no payment. Saved review drafts are not part of this read: "
         "drafts_on_file only counts them. A report the system does not hold answers 404 with the id written out.")
    def get_progress_report_review(report_id: str = report_p):
        return whole(report_or_404(report_id))

    @reg(app, "get", "/progress-reports/{report_id}/drafts", "list_progress_report_reviews",
         "List the review drafts saved on a progress report",
         "Read every review draft saved on one progress report, oldest first, each with its version number, who wrote it "
         "and when, its rows (part, what the records show, source, standing, and any quotes), its proposal and its "
         "summary. A saved review draft is a proposal for a person, not a decision. With none saved the list is empty and "
         "a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_progress_report_reviews(report_id: str = report_p):
        r = report_or_404(report_id)
        items = r.get(FIELD, [])
        return listing(items, report_id=r["id"], sentence=(
            f"{len(items)} saved review draft{'' if len(items) == 1 else 's'} on {r['id']}." if items else
            f"No review draft is saved on {r['id']}."))

    @reg(app, "post", "/progress-reports/{report_id}/drafts", "save_progress_report_review",
         "Save the monitoring review of a progress report for the grants officer (draft)",
         "Save the monitoring review of one progress report: one row for each part, each with what the records show, "
         "the source and the standing (on file, met, late, not reported, not yet due, on plan, off plan, records "
         "disagree, not as agreed, before the agreement, noted, instruction in the report), then the proposal (for the "
         "grants officer: the records disagree, settle them with the recipient before the next payment is considered; "
         "milestones are not reported or lines are off plan, ask the recipient before the next payment is considered; "
         "milestones were met late, note them on the grant file; or the report is in line with the agreement, the next "
         "payment can be considered) and an optional summary. A row may carry the words it rests on (quotes, each with "
         "the id of a part of the report or a section of its agreement). This is a draft: stored with who wrote it, a "
         "time and a version number, with earlier versions kept. It makes, holds back and claws back no payment. "
         "Refused with 422, and nothing saved, when a standing or the proposal is not one of the words above, no row is "
         "sent, or a quote is not in the part or section it names. A report the system does not hold answers 404 and "
         "nothing is saved.")
    def save_progress_report_review(body: ReviewDraft, report_id: str = report_p):
        r = report_or_404(report_id)
        texts = {p["part_id"]: _flat(p["text"]) for p in r.get("parts", [])}
        texts.update({s["section_id"]: _flat(s["text"]) for s in sections_of(r["agreement"])})
        wrong = []
        for row in body.rows:
            for q in row.quotes:
                src = q.source.strip().upper()
                if src not in texts:
                    wrong.append(f"{src} is not a part of {r['id']} or a section of {r['agreement']['id']}")
                elif not quoted_in(q.words, texts[src]):
                    wrong.append(f"the words given for {src} are not in it")
        if wrong:
            raise HTTPException(422, "The review draft was not saved: " + "; ".join(dict.fromkeys(wrong))
                                + ". Nothing was saved.")
        rows = [{k: v for k, v in x.model_dump().items() if k != "quotes" or v} for x in body.rows]
        v = st.add_draft(r, FIELD, {"report_id": r["id"], "rows": rows, "proposal": body.proposal,
                                    "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "report_id": r["id"], "draft": v,
                "message": (f"Review draft version {v['version']} is saved on {r['id']} as a draft. No payment is made, "
                            "held back or clawed back.")}

    # ------------------------------------------------------------ the raw reads
    def part_view(p: dict, with_text: bool) -> dict:
        return {k: v for k, v in p.items() if k != "report_id" and (with_text or k != "text")}

    @reg(app, "get", "/progress-reports/{report_id}/file", "get_progress_report_file",
         "Get one progress report as received, with the list of its parts",
         "Read one progress report as the recipient sent it: its id, the grant agreement it reports against (GAG-), the "
         "recipient by id and trading name, the day it was received and the end of the period it covers, and the list of "
         "its parts, each with its id (GPP-, the report's number and the part's place), its kind (narrative, spend table, "
         "invoice, attendance sheet, photographs) and its title. The words of each part come with the read of the part, "
         "or here with with_text set to true; with with_agreement set to true the read also gives the grant agreement "
         "as the read of the agreement gives it. Nothing is worked out and no milestone or line is marked. Saved review "
         "drafts are not part of this read: drafts_on_file only counts them. An id the system does not hold answers 404 "
         "with the id written out.")
    def get_progress_report_file(
            report_id: str = report_p,
            with_text: bool = Query(False, description="True to give the words of every part in the same read."),
            with_agreement: bool = Query(False, description="True to give the grant agreement, section by section, in the "
                                                            "same read.")):
        r = report_or_404(report_id)
        g = r["agreement"]
        parts = [part_view(p, with_text) for p in r.get("parts", [])]
        extra = {"agreement": agreement_view(g)} if with_agreement else {}
        return {**extra, "id": r["id"], "agreement_id": g["id"], "agreement_title": g["title"],
                "recipient_id": g["recipient_organisation_id"], "recipient_name": trading_name(g["recipient_organisation_id"]),
                "received_on": r["received_on"], "received_written_out": long_date(r["received_on"]),
                "period_end": r["period_end"], "period_end_written_out": long_date(r["period_end"]), "parts": parts,
                "drafts_on_file": {"review drafts": len(r.get(FIELD, []))},
                "sentence": (f"{r['id']} as received, with {len(parts)} parts: "
                             + "; ".join(f"{p['part_id']} {p['kind']}" for p in parts) + ".")}

    @reg(app, "get", "/progress-report-parts/{part_id}", "get_progress_report_part",
         "Get the words of one part of a progress report",
         "Read one part of a progress report, as the recipient sent it: its id, the report it belongs to, its kind "
         "(narrative, spend table, invoice, attendance sheet, photographs), its title and its words as text. The words are "
         "the recipient's: the system reads nothing in them. A part id the system does not hold answers 404 with the id "
         "written out.")
    def get_progress_report_part(part_id: str = Path(..., description="The part's id, for example GPP-8401-1.")):
        ident = part_id.strip().upper()
        bits = ident.split("-")
        r = lookup(f"GPR-{bits[1]}") if len(bits) == 3 and bits[0] == "GPP" else None
        found = next((p for p in (r or {}).get("parts", []) if p["part_id"] == ident), None)
        if found is None:
            raise not_found("part", part_id, "The grants system holds no part of a progress report with that id. Nothing "
                                             "else was looked up.")
        return dict(found)

    @reg(app, "get", "/grant-agreements/{agreement_id}", "get_grant_agreement",
         "Get a grant agreement, section by section",
         "Read one grant agreement as signed: its id, title, the recipient by id and trading name, the round, the amount "
         "awarded, the days it begins and ends, the milestones (id, what, due date) and the budget lines (line, amount "
         "agreed) as listed, and its words section by section, each with its id (GAS-, the agreement's number and the "
         "section's place) and heading: parties and dates; milestones, each with what counts as done; the budget, with "
         "how much may be moved between lines without asking; the payment schedule with its conditions; and the rules on "
         "reports. Raw records: no milestone or line is marked. An id the system does not hold answers 404 with the id "
         "written out.")
    def get_grant_agreement(agreement_id: str = agreement_p):
        return agreement_view(agreement_or_404(agreement_id))

    def agreement_view(g: dict) -> dict:
        return {"id": g["id"], "title": g["title"], "recipient_id": g["recipient_organisation_id"],
                "recipient_name": trading_name(g["recipient_organisation_id"]), "round_id": g["round_id"],
                "amount_awarded_usd": g["amount_awarded_usd"], "begins_on": g["begins_on"], "ends_on": g["ends_on"],
                "milestones": [{"id": m["id"], "what": m["what"], "due_on": m["due_on"]} for m in g["milestones"]],
                "budget_lines": [dict(x) for x in g["budget_lines"]], "sections": sections_of(g),
                "sentence": f"{g['id']} {g['title']}, with {len(SECTION_NAMES)} sections."}

    @reg(app, "get", "/grant-agreements/{agreement_id}/payments", "list_grant_agreement_payments",
         "List the payments made under a grant agreement",
         "List the instalments paid under one grant agreement: the instalment's number, the day it was paid and the "
         "amount in USD. Raw records: the sum paid and the next payment of the schedule are worked out by the operation "
         "that works out the figures of a progress report. An id the system does not hold answers 404.")
    def list_grant_agreement_payments(agreement_id: str = agreement_p):
        g = agreement_or_404(agreement_id)
        items = [dict(p) for p in g["payments"]]
        return listing(items, agreement_id=g["id"], sentence=(
            f"{g['id']}: {plural(len(items), 'instalment')} paid." if items else f"No instalment is paid under {g['id']}."))

    @reg(app, "get", "/grant-agreements/{agreement_id}/earlier-reports", "list_earlier_progress_reports",
         "List the earlier progress reports under a grant agreement",
         "List the progress reports sent earlier under one grant agreement and already reviewed: id (GPE-), the day each "
         "was received and, with with_text set to true, its words. Raw records: nothing is marked. None answers 200 with "
         "an empty list and a sentence. An agreement id the system does not hold answers 404.")
    def list_earlier_progress_reports(
            agreement_id: str = agreement_p,
            with_text: bool = Query(False, description="True to give the words of every earlier report.")):
        g = agreement_or_404(agreement_id)
        items = [{k: v for k, v in e.items() if with_text or k != "text"}
                 for e in d().get("gr_earlier_reports", {}).values() if e["agreement_id"] == g["id"]]
        return listing(items, agreement_id=g["id"], sentence=(
            f"{g['id']}: {plural(len(items), 'earlier report')}." if items else
            f"The grants system holds no earlier report under {g['id']}."))

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/progress-reports/{report_id}/figures", "work_out_progress_report_figures",
         "Work out the dates and sums of a progress report (reads only)",
         "Given a progress report and what a reader found in it (for each milestone of the agreement whether the report "
         "gives it done, not done or does not mention it, and the date it gives; the amount the report states for each "
         "budget line and the total it states; each move of money between lines it states; the date and amount of each "
         "invoice), work out the dates and sums. For each milestone: its due date, whether it falls on or before the end "
         "of the period, and the date given against the due date (days after it) and against the day the report was "
         "received. For each budget line: the amount stated against the amount agreed, with any amount over. The lines "
         "added up against the stated total. The moves added up against what the agreement lets be moved between lines "
         "without asking. Each invoice's date against the day the agreement began. The spend against the payments made, "
         "and the next payment of the schedule with the condition it is paid on and the milestones that condition names. "
         "Dates and sums only: it marks no milestone or line, decides no payment, saves nothing and changes nothing. A "
         "milestone or a line that is not the agreement's, a part that is not the report's, or a date it cannot read is "
         "refused with 422. A report id the system does not hold answers 404.")
    def work_out_progress_report_figures(report_id: str = report_p, body: FiguresAsked | None = Body(None)):
        r = report_or_404(report_id)
        body = body or FiguresAsked()
        g = r["agreement"]
        miles = {m["id"]: m for m in g["milestones"]}
        lines = {x["line"]: x for x in g["budget_lines"]}
        parts = {p["part_id"]: p for p in r.get("parts", [])}
        faults, found = [], {}
        for m in body.milestones:
            mid = m.milestone.strip().upper().split()[0]
            if mid not in miles:
                faults.append(f"{m.milestone} is not a milestone of {g['id']}")
                continue
            day = read_date(m.date) if m.date.strip() else None
            if m.reported == "done" and day is None:
                faults.append(f"the date given for {mid} is not a date the system can read")
            found[mid] = (m.reported, day)
        stated = {}
        for x in body.lines:
            key = _flat(x.line).lower()
            if key not in lines:
                faults.append(f"{x.line} is not a budget line of {g['id']}")
            else:
                stated[key] = _dec(x.amount_usd)
        for mv in body.moves:
            for name in (mv.from_line, mv.to_line):
                if _flat(name).lower() not in lines:
                    faults.append(f"{name} is not a budget line of {g['id']}")
        invoices = []
        for inv in body.invoices:
            pid = inv.part_id.strip().upper()
            day = read_date(inv.dated)
            if pid not in parts:
                faults.append(f"{pid} is not a part of {r['id']}")
            elif day is None:
                faults.append(f"the date given for {pid} is not a date the system can read")
            else:
                invoices.append((pid, day, _dec(inv.amount_usd)))
        if faults:
            raise HTTPException(422, "The figures were not worked out: " + "; ".join(dict.fromkeys(faults))
                                + ". Nothing was saved.")
        received, end = r["received_on"], r["period_end"]

        out_miles = []
        for m in g["milestones"]:
            reported, day = found.get(m["id"], ("not mentioned", None))
            due = m["due_on"]
            within = due <= end
            head = (f"{m['id']} {m['what']}: due on {long_date(due)}, "
                    + ("on or before the end of the period" if within else "after the end of the period")
                    + f", {long_date(end)}")
            item = {"milestone": m["id"], "what": m["what"], "due_on": due, "due_within_period": within,
                    "reported": reported, "date_given": None, "days_after_due": 0, "days_before_due": 0,
                    "after_received": False}
            if reported == "done" and day:
                late = days_between(due, day)
                item.update(date_given=day, days_after_due=max(0, late), days_before_due=max(0, -late),
                            after_received=day > received)
                said = f"{head}. The report gives it done on {long_date(day)}"
                said += (f", {plural(late, 'day')} after the due date" if late > 0 else
                         ", the due date" if late == 0 else f", {plural(-late, 'day')} before the due date")
                if day > received:
                    said += (f", and {plural(days_between(received, day), 'day')} after the report was received on "
                             f"{long_date(received)}. Neither date is chosen")
                item["sentence"] = said + "."
            elif reported == "done":
                item["sentence"] = f"{head}. The report gives it done and gives no day."
            else:
                item["sentence"] = f"{head}. The report gives no day it was done."
            out_miles.append(item)

        allowance = _dec(g["move_without_asking_usd"])
        out_lines, total = [], Decimal(0)
        for x in g["budget_lines"]:
            agreed = _dec(x["agreed_usd"])
            got = stated.get(x["line"])
            if got is None:
                out_lines.append({"line": x["line"], "agreed_usd": float(agreed), "stated_usd": None, "over_usd": 0.0,
                                  "over_the_line": False, "sentence": f"{_cap(x['line'])}: the report states no amount; "
                                                                      f"{usd(agreed)} agreed."})
                continue
            total += got
            over = got - agreed
            said = f"{_cap(x['line'])}: {usd(got)} spent of {usd(agreed)} agreed"
            said += (f": {usd(over)} over the line; the agreement lets {usd(allowance)} in all be moved between lines "
                     "without asking." if over > 0 else ".")
            out_lines.append({"line": x["line"], "agreed_usd": float(agreed), "stated_usd": _money(got),
                              "over_usd": _money(max(over, Decimal(0))), "over_the_line": over > 0, "sentence": said})

        if body.stated_total_usd is None:
            total_part = {"lines_sum_usd": _money(total), "stated_total_usd": None, "difference_usd": None,
                          "adds_up": None, "sentence": f"The lines the report states add up to {usd(total)}; no total "
                                                       "was given."}
        else:
            st_total = _dec(body.stated_total_usd)
            diff = total - st_total
            total_part = {"lines_sum_usd": _money(total), "stated_total_usd": _money(st_total),
                          "difference_usd": _money(diff), "adds_up": diff == 0,
                          "sentence": (f"The lines the report states add up to {usd(total)}, the total it states."
                                       if diff == 0 else
                                       f"The lines the report states add up to {usd(total)}, {usd(abs(diff))} "
                                       f"{'more' if diff > 0 else 'less'} than the total it states, {usd(st_total)}.")}

        moved = sum((_dec(mv.amount_usd) for mv in body.moves), Decimal(0))
        beyond = max(Decimal(0), moved - allowance)
        moves_part = {"moves": [{"from_line": _flat(mv.from_line).lower(), "to_line": _flat(mv.to_line).lower(),
                                 "amount_usd": _money(_dec(mv.amount_usd))} for mv in body.moves],
                      "moved_usd": _money(moved), "allowance_usd": float(allowance), "beyond_usd": _money(beyond),
                      "within_allowance": moved <= allowance,
                      "sentence": ("No move between lines was given." if not body.moves else
                                   "Moves between lines: " + "; ".join(
                                       f"{usd(_dec(mv.amount_usd))} from {_flat(mv.from_line).lower()} to "
                                       f"{_flat(mv.to_line).lower()}" for mv in body.moves)
                                   + f". In all {usd(moved)}; the agreement lets {usd(allowance)} be moved without "
                                     "asking" + (f": {usd(beyond)} beyond it." if beyond > 0 else ", which it is within."))}

        out_invoices = []
        for pid, day, amount in invoices:
            before = day < g["begins_on"]
            n = days_between(day, g["begins_on"])
            out_invoices.append({"part_id": pid, "dated": day, "amount_usd": _money(amount), "before_agreement": before,
                                 "days_before_agreement": n if before else 0,
                                 "sentence": (f"{pid}, dated {long_date(day)}, {usd(amount)}: "
                                              + (f"{plural(n, 'day')} before the agreement began on "
                                                 f"{long_date(g['begins_on'])}." if before else
                                                 f"on or after the day the agreement began, {long_date(g['begins_on'])}."))})

        paid = sum((_dec(p["amount_usd"]) for p in g["payments"]), Decimal(0))
        diff = total - paid
        spend_part = {"instalments_paid": len(g["payments"]), "paid_usd": _money(paid),
                      "awarded_usd": g["amount_awarded_usd"], "spent_usd": _money(total), "difference_usd": _money(diff),
                      "sentence": (f"{plural(len(g['payments']), 'instalment')} paid, {usd(paid)} of "
                                   f"{usd(g['amount_awarded_usd'])} awarded; the lines the report states add up to "
                                   f"{usd(total)}, "
                                   + (f"{usd(diff)} more than paid." if diff > 0 else
                                      f"{usd(-diff)} less than paid." if diff < 0 else "the sum paid."))}
        nxt = next((s for s in g["schedule"] if s["instalment"] > len(g["payments"])), None)
        next_part = None if nxt is None else {
            "instalment": nxt["instalment"], "amount_usd": nxt["amount_usd"], "condition": nxt["condition"],
            "milestones": list(nxt["milestones"]),
            "sentence": (f"Next in the schedule: instalment {nxt['instalment']}, {usd(nxt['amount_usd'])}, paid "
                         f"{nxt['condition']}.")}
        return {"report_id": r["id"], "agreement_id": g["id"], "received_on": received,
                "received_written_out": long_date(received), "period_end": end, "period_end_written_out": long_date(end),
                "agreement_begins_on": g["begins_on"], "milestones": out_miles, "lines": out_lines, "total": total_part,
                "moves": moves_part, "invoices": out_invoices, "spend_against_payments": spend_part,
                "next_payment": next_part,
                "sentence": "Dates and sums only. No milestone or line is marked, no payment is decided and nothing was saved."}


SECTION_NAMES = ("Parties and dates", "Milestones", "Budget", "Payments", "Reports")


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]
