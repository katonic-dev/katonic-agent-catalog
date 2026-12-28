"""Grants, the claims part: a recipient's claim for the next payment of a running grant, with its papers, read against the
grant agreement. The raw reads a reader checks a claim with, the operation that works out its sums and dates, and the
check drafts saved on it. Registered on the grants app by grants.build.

A reader reads a claim here, raw: the claim as received with its lines and the list of its papers, each paper's words
(the claim form, invoices, receipts, bank statements, timesheets, emails, letters), the agreement's words section by
section with its sections on costs, and the claims already paid under the agreement with the supplier, reference, date
and amount of each of their papers. None of these marks a line. One operation works out the figures: given, for each
line of the claim, the papers a reader ties to it with what each paper states, it gives each line's papers added up
against the amount claimed, any tax inside the amount claimed, each paper's date against the agreement and the claim's
period, a paper already used in an earlier claim, a paper claimed on more than one line, a timesheet's hours against its
amount, an approval's date against the purchase, each budget line's total to date against its budget and what may be
moved, the claim against the next payment of the schedule and the claim form's own total. Sums, dates and look-ups only:
it marks no line and decides no payment. Nothing here pays, withholds or recovers anything.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from fastapi import Body, HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, not_found, reg
from ..seed_common import days_between, long_date, usd
from ..seed_grants_claims import claim_sections
from ..seed_grants_monitoring import agreement_sections
from .given_text import DraftedBy, Figure, NeededText, SignedFigure, quoted_in
from .licensing_inspections import read_date
from .licensing_shared import clean_proposal
from .review_shared import plural

FIELD = "check_drafts"
ROLES = ("invoice", "receipt", "timesheet", "other", "payment", "quote", "approval")
COST_ROLES = ("invoice", "receipt", "timesheet", "other")
STANDINGS = ("on file", "supported", "not supported", "missing", "records disagree", "rules silent", "needs approval",
             "claimed before", "on plan", "off plan", "noted", "instruction in the paper")
PROPOSALS = ("for the grants officer, the claim and its papers disagree: settle them with the recipient before the payment "
             "is considered",
             "for the grants officer, costs are not supported: ask the recipient the questions listed before the payment is "
             "considered",
             "for the grants officer, the agreement is silent on some costs: decide them before the payment is considered",
             "for the grants officer, every cost claimed is supported: the payment can be considered")
HELD_ID = re.compile(r"\b(?:GCL|GCP|GAS|GAG|GCE)-\d{4}(?:-\d+)?\b")
CENT = Decimal("0.01")


def _dec(x) -> Decimal:
    return Decimal(str(x if x is not None else 0))


def _money(x: Decimal) -> float:
    return float(x.quantize(CENT, rounding=ROUND_HALF_UP))


def _flat(text) -> str:
    return " ".join(str(text or "").split())


def _key(text) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text or "").lower())


class Quote(ForgivingModel):
    source: str = Field(..., min_length=1, description=(
        "The paper of the claim (GCP-, for example GCP-8501-2) or the section of the agreement (GAS-, for example "
        "GAS-8302-7) the words are taken from."))
    words: str = Field(..., min_length=1, description="The words, copied exactly from that paper or section.")


class CheckRow(ForgivingModel):
    part: NeededText = Field(..., description=(
        "The part of the check the row is about: The grant; The payment claimed; The claim form's total; one row for each "
        "line of the claim (Line 1, Line 2 and on); one for each budget line; and any row for a place where the form and "
        "a paper differ, or words aimed at the reader."))
    what_the_papers_show: NeededText = Field(..., description=(
        "What the papers and the system's figures show for the part, in one line."))
    source: str = Field("-", description="The records the row rests on, by id. A hyphen when there is none.")
    standing: Literal[STANDINGS] = Field(..., description="One of: " + "; ".join(STANDINGS) + ".")
    quotes: list[Quote] = Field(default_factory=list, description=(
        "Optional. The words of the claim's papers or the agreement's sections the row rests on, each with the paper's or "
        "the section's id. Each must be in that paper or section, word for word."))


class CheckDraft(ForgivingModel):
    rows: list[CheckRow] = Field(..., min_length=1, description="One row for each part of the check, in order.")
    questions: list[str] = Field(default_factory=list, description=(
        "The questions for the recipient, in order, each one sentence. May be empty. They are not sent."))
    proposal: Literal[PROPOSALS] = Field(..., description=(
        "The first that applies: the claim and its papers disagree (any row is records disagree); costs are not supported "
        "(any row is not supported, missing, claimed before, needs approval or off plan); the agreement is silent (any row "
        "is rules silent); otherwise every cost claimed is supported. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the grants officer. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


# What a paper given a second time for a line may add to the first giving.
MORE_OF_A_PAPER = ("supplier", "reference", "tax_usd", "hours", "total_hours", "rate_usd")


class PaperFound(ForgivingModel):
    paper_id: str = Field(..., min_length=1, description="The paper of the claim, for example GCP-8501-2.")
    role: Literal[ROLES] = Field(..., description=(
        "What the paper is for this line: invoice, receipt, timesheet or other (a paper that shows a cost), payment (a "
        "line of a bank statement or a slip that shows a payment), quote (a quote, an estimate or a pro-forma), or "
        "approval (the grants officer's agreement in writing)."))
    supplier: str = Field("", description="Who the paper names as the supplier or the payee, as it writes it. Empty if none.")
    reference: str = Field("", description="The paper's own reference, as it writes it. Empty if none.")
    dated: str = Field(..., min_length=1, description="The date the paper gives, as it writes it, for example 2 November 2026.")
    amount_usd: Figure | None = Field(None, ge=0, description=(
        "The amount the paper states, in USD: the total of an invoice or receipt, the amount due of a timesheet, the "
        "amount of a payment. Empty for an approval."))
    tax_usd: Figure | None = Field(None, ge=0, description="The sales tax the paper states inside its amount, in USD, if any.")
    hours: list[SignedFigure] = Field(default_factory=list, description=(
        "For a timesheet, the hours of each day or session as it lists them."))
    total_hours: Figure | None = Field(None, ge=0, description="For a timesheet, the total hours it states.")
    rate_usd: Figure | None = Field(None, ge=0, description="For a timesheet, the rate an hour it states, in USD.")


class LineFound(ForgivingModel):
    line: int = Field(..., ge=1, description="The line of the claim form, for example 2.")
    papers: list[PaperFound] = Field(default_factory=list, description="The papers a reader ties to the line.")


class ClaimFiguresAsked(ForgivingModel):
    lines: list[LineFound] = Field(default_factory=list, description=(
        "For each line of the claim, the papers a reader ties to it with what each states. A line not given is taken as "
        "having no paper."))


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def claim_or_404(ident: str) -> dict:
        c = d().get("gr_claims", {}).get(ident.strip().upper())
        if c is None:
            raise not_found("grant claim", ident, "The grants system holds no claim with that id. Nothing else was looked "
                                                  "up and nothing was saved.")
        return c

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

    def trading_name(bid: str):
        return (d().get("rg_businesses", {}).get(bid) or {}).get("trading_name")

    def sections_of(g: dict) -> list[dict]:
        return agreement_sections(g) + claim_sections(g)

    def earlier_of(g: dict) -> list[dict]:
        return [e for e in d().get("gr_earlier_claims", {}).values() if e["agreement_id"] == g["id"]]

    def agreement_view(g: dict) -> dict:
        return {"id": g["id"], "title": g["title"], "recipient_id": g["recipient_organisation_id"],
                "recipient_name": trading_name(g["recipient_organisation_id"]), "round_id": g["round_id"],
                "amount_awarded_usd": g["amount_awarded_usd"], "begins_on": g["begins_on"], "ends_on": g["ends_on"],
                "budget_lines": [dict(x) for x in g["budget_lines"]], "sections": sections_of(g),
                "sentence": f"{g['id']} {g['title']}, with {len(sections_of(g))} sections."}

    def paper_view(p: dict, with_text: bool) -> dict:
        return {k: v for k, v in p.items() if k != "claim_id" and (with_text or k != "text")}

    claim_p = Path(..., description="The claim's id, for example GCL-8501.")
    agreement_p = Path(..., description="The grant agreement's id, for example GAG-8302.")

    # ------------------------------------------------------------ the raw reads
    @reg(app, "get", "/grant-claims/{claim_id}/file", "get_grant_claim_file",
         "Get one grant claim as received, with its lines and the list of its papers",
         "Read one claim a recipient sent for the next payment of its grant, as received: its id (GCL-), the grant "
         "agreement (GAG-), the recipient by id and trading name, the day it was received, the period of its costs, the "
         "instalment and the payment it claims, the total the claim form states, and each line of the form as the "
         "recipient filled it (the line's number, description, budget line, amount, note and the papers the recipient "
         "attached to it), then the list of its papers, each with its id (GCP-, the claim's number and the paper's place), "
         "its kind as the recipient listed it and its title. The first paper is the claim form itself. The words of each "
         "paper come with the read of the paper, or here with with_text set to true; with with_agreement set to true the "
         "read also gives the agreement section by section, with its sections on costs; with with_earlier set to true "
         "it also gives the claims already paid under the agreement. Nothing is worked out and no line is marked. Saved "
         "check drafts are not part of this read: drafts_on_file only counts them. An id the system does not hold answers "
         "404 with the id written out.")
    def get_grant_claim_file(
            claim_id: str = claim_p,
            with_text: bool = Query(False, description="True to give the words of every paper in the same read."),
            with_agreement: bool = Query(False, description="True to give the grant agreement, section by section, in the "
                                                            "same read."),
            with_earlier: bool = Query(False, description="True to give the claims already paid under the agreement.")):
        c = claim_or_404(claim_id)
        g = agreement_or_404(c["agreement_id"])
        papers = [paper_view(p, with_text) for p in c["papers"]]
        extra = {}
        if with_agreement:
            extra["agreement"] = agreement_view(g)
        if with_earlier:
            extra["earlier"] = [dict(e) for e in earlier_of(g)]
        return {**extra, "id": c["id"], "agreement_id": g["id"], "agreement_title": g["title"],
                "recipient_id": c["recipient_id"], "recipient_name": trading_name(c["recipient_id"]),
                "received_on": c["received_on"], "received_written_out": long_date(c["received_on"]),
                "period_from": c["period_from"], "period_to": c["period_to"], "instalment": c["instalment"],
                "payment_claimed_usd": c["payment_claimed_usd"], "stated_total_usd": c["stated_total_usd"],
                "lines": [dict(x) for x in c["lines"]], "papers": papers,
                "drafts_on_file": {"check drafts": len(c.get(FIELD, []))},
                "sentence": (f"{c['id']} as received, with {plural(len(c['lines']), 'line')} and "
                             f"{plural(len(papers), 'paper')}: " + "; ".join(f"{p['paper_id']} {p['kind']}" for p in papers)
                             + ".")}

    @reg(app, "get", "/grant-claim-papers/{paper_id}", "get_grant_claim_paper",
         "Get the words of one paper of a grant claim",
         "Read one paper of a grant claim as the recipient sent it: its id, the claim it belongs to, its kind as the "
         "recipient listed it (claim form, invoice, receipt, bank statement, timesheet, email, letter, notice), its title "
         "and its words as text. The words are the recipient's or a supplier's: the system reads nothing in them. A paper "
         "id the system does not hold answers 404 with the id written out.")
    def get_grant_claim_paper(paper_id: str = Path(..., description="The paper's id, for example GCP-8501-2.")):
        ident = paper_id.strip().upper()
        bits = ident.split("-")
        c = d().get("gr_claims", {}).get(f"GCL-{bits[1]}") if len(bits) == 3 and bits[0] == "GCP" else None
        found = next((p for p in (c or {}).get("papers", []) if p["paper_id"] == ident), None)
        if found is None:
            raise not_found("paper", paper_id, "The grants system holds no paper of a claim with that id. Nothing else "
                                               "was looked up.")
        return dict(found)

    @reg(app, "get", "/grant-agreements/{agreement_id}/sections", "get_grant_agreement_sections",
         "Get a grant agreement's words, section by section, with its sections on costs",
         "Read the words of one grant agreement, section by section, each with its id (GAS-, the agreement's number and "
         "the section's place) and heading: parties and dates; milestones; the budget, with how much may be moved between "
         "lines without asking; the payment schedule; the rules on reports; eligible costs, with the papers that show a "
         "cost and its payment, any rate an hour and the rule on tax; the costs the grant does not pay for; and claims, "
         "with the rule on quotes and on equipment that needs the grants officer's agreement first. Also the days the "
         "agreement begins and ends and its budget lines. Raw records: no cost is marked. An id the system does not hold "
         "answers 404 with the id written out.")
    def get_grant_agreement_sections(agreement_id: str = agreement_p):
        return agreement_view(agreement_or_404(agreement_id))

    @reg(app, "get", "/grant-agreements/{agreement_id}/claims", "list_earlier_grant_claims",
         "List the claims already paid under a grant agreement",
         "List the claims already paid under one grant agreement: id (GCE-), the instalment, the day each was received, "
         "the period of its costs, and each line (description, budget line, amount) with the papers it rested on, each "
         "with its reference (GCE-, the claim's number and the paper's place), the supplier, the paper's own reference, "
         "its date and its amount. Raw records: whether a paper of a new claim was used before is worked out by the "
         "operation that works out the figures of a claim. None answers 200 with an empty list and a sentence. An "
         "agreement id the system does not hold answers 404.")
    def list_earlier_grant_claims(agreement_id: str = agreement_p):
        g = agreement_or_404(agreement_id)
        items = [dict(e) for e in earlier_of(g)]
        return listing(items, agreement_id=g["id"], sentence=(
            f"{g['id']}: {plural(len(items), 'claim')} already paid." if items else
            f"The grants system holds no claim already paid under {g['id']}."))

    # ------------------------------------------------------------ the figures
    @reg(app, "post", "/grant-claims/{claim_id}/figures", "work_out_claim_figures",
         "Work out the sums and dates of a grant claim (reads only)",
         "Given a claim and, for each of its lines, the papers a reader ties to it (each paper's role: invoice, receipt, "
         "timesheet, other, payment, quote or approval; its supplier, reference and date as it writes them; its amount and "
         "any tax it states; for a timesheet the hours of each session, the total hours and the rate it states), work out "
         "the sums and dates. For each line: the papers that show a cost added up against the amount claimed, with any "
         "amount short; any tax inside the amount claimed; the payments added up; each paper's date against the days the "
         "agreement begins and ends and the period of the claim (a paper that shows a cost counts once for a "
         "line, given twice or in two roles, such as invoice and receipt, and so does a payment given twice in one "
         "amount); a paper already used in a claim paid before (the same "
         "reference, or the same supplier, date and amount); a timesheet's hours added up against its total and, at its "
         "rate, against its amount; an approval's date against the purchase. A paper that shows a cost tied to more than "
         "one line, with the amounts claimed on them against its amount. Each budget line's total claimed to date, with "
         "the claims paid before, against its budget and against what the agreement lets be moved without asking. The "
         "payment claimed against the next payment of the schedule. The claim form's lines added up against the total it "
         "states. Sums, dates and look-ups only: it marks no line, decides no payment, saves nothing and changes nothing. "
         "A line or a paper that is not the claim's, a paper that shows a cost given for one line with two amounts, or a "
         "date it cannot read, is refused with 422. A claim id the system "
         "does not hold answers 404.")
    def work_out_claim_figures(claim_id: str = claim_p, body: ClaimFiguresAsked | None = Body(None)):
        c = claim_or_404(claim_id)
        body = body or ClaimFiguresAsked()
        g = agreement_or_404(c["agreement_id"])
        lines = {x["line"]: x for x in c["lines"]}
        papers = {p["paper_id"]: p for p in c["papers"]}
        faults, found = [], {}

        def tie(line: int, got: list, pid: str, day: str, p: PaperFound) -> None:
            """Tie a paper to a line once. The roles that show a cost are one use of a paper: an invoice given again as a
            receipt is the same cost, and what the second giving adds is kept with the first."""
            use = "cost" if p.role in COST_ROLES else p.role
            for k, (held_pid, held_day, held) in enumerate(got):
                if held_pid != pid or use != ("cost" if held.role in COST_ROLES else held.role):
                    continue
                if held.amount_usd == p.amount_usd:
                    if use == "cost":
                        more = {f: getattr(p, f) for f in MORE_OF_A_PAPER if not getattr(held, f) and getattr(p, f)}
                        if p.role == "timesheet":
                            more["role"] = p.role
                        got[k] = (pid, held_day, held.model_copy(update=more))
                    return
                if use == "cost":
                    faults.append(f"{pid} is given for line {line} with two amounts, {usd(_dec(held.amount_usd))} and "
                                  f"{usd(_dec(p.amount_usd))}")
                    return
            got.append((pid, day, p))

        for x in body.lines:
            if x.line not in lines:
                faults.append(f"line {x.line} is not a line of {c['id']}")
                continue
            got = found.setdefault(x.line, [])
            for p in x.papers:
                pid = p.paper_id.strip().upper()
                day = read_date(p.dated)
                if pid not in papers:
                    faults.append(f"{pid} is not a paper of {c['id']}")
                elif day is None:
                    faults.append(f"the date given for {pid} is not a date the system can read")
                elif p.role != "approval" and p.amount_usd is None:
                    faults.append(f"{pid} is given as {p.role} with no amount")
                else:
                    tie(x.line, got, pid, day, p)
        if faults:
            raise HTTPException(422, "The figures were not worked out: " + "; ".join(dict.fromkeys(faults))
                                + ". Nothing was saved.")
        begins, ends, frm, to = g["begins_on"], g["ends_on"], c["period_from"], c["period_to"]
        earlier = earlier_of(g)
        earlier_papers = [(e["id"], ref) for e in earlier for x in e["lines"] for ref in x["papers"]]

        def used_before(p: PaperFound, day: str):
            for eid, ref in earlier_papers:
                if p.reference and _key(p.reference) == _key(ref["reference"]):
                    return eid, ref, "the same reference"
                if (_key(p.supplier) and _key(p.supplier) == _key(ref["supplier"]) and day == ref["dated"]
                        and _dec(p.amount_usd) == _dec(ref["amount_usd"])):
                    return eid, ref, "the same supplier, date and amount"
            return None

        out_lines, cost_use = [], {}
        for no, x in lines.items():
            claimed = _dec(x["amount_usd"])
            got = found.get(no, [])
            issues, out_papers, sheets, before_use = [], [], [], []
            cost, net, paid = Decimal(0), Decimal(0), Decimal(0)
            for pid, day, p in got:
                amount = _dec(p.amount_usd)
                item = {"paper_id": pid, "role": p.role, "dated": day, "amount_usd": _money(amount) if p.amount_usd is not None
                        else None, "before_agreement": day < begins, "after_agreement": day > ends,
                        "outside_claim_period": not (frm <= day <= to)}
                said = f"{pid}, {p.role}, dated {long_date(day)}"
                if day < begins:
                    said += f", {plural(days_between(day, begins), 'day')} before the agreement began on {long_date(begins)}"
                    issues.append({"code": "before agreement", "paper_id": pid, "sentence": said + "."})
                elif day > ends:
                    said += f", after the agreement ended on {long_date(ends)}"
                    issues.append({"code": "after agreement", "paper_id": pid, "sentence": said + "."})
                if p.role in COST_ROLES and not (frm <= day <= to):
                    issues.append({"code": "outside claim period", "paper_id": pid, "sentence": (
                        f"{pid} is dated {long_date(day)}, outside the period of the claim, {long_date(frm)} to "
                        f"{long_date(to)}.")})
                item["sentence"] = said + "."
                out_papers.append(item)
                if p.role in COST_ROLES:
                    cost += amount
                    net += amount - _dec(p.tax_usd)
                    cost_use.setdefault(pid, []).append((no, claimed, amount))
                    hit = used_before(p, day)
                    if hit:
                        eid, ref, how = hit
                        before_use.append({"paper_id": pid, "earlier_claim_id": eid, "earlier_paper_ref": ref["paper_ref"],
                                           "matched_on": how})
                        issues.append({"code": "claimed before", "paper_id": pid, "sentence": (
                            f"{pid} has {how} as {ref['paper_ref']} of {eid}, a claim already paid: {ref['supplier']}, "
                            f"{ref['reference']}, {long_date(ref['dated'])}, {usd(ref['amount_usd'])}.")})
                    if p.role == "timesheet":
                        hours = sum((_dec(h) for h in p.hours), Decimal(0))
                        worked = hours * _dec(p.rate_usd)
                        adds = (p.total_hours is None or hours == _dec(p.total_hours)) and worked == amount
                        sheet = {"paper_id": pid, "hours": float(hours), "total_hours": p.total_hours,
                                 "rate_usd": p.rate_usd, "worked_usd": _money(worked), "stated_usd": _money(amount),
                                 "adds_up": adds,
                                 "sentence": (f"{pid}: the hours listed add up to {hours.normalize():f}"
                                              + (f", against {Decimal(str(p.total_hours)).normalize():f} stated"
                                                 if p.total_hours is not None and hours != _dec(p.total_hours) else "")
                                              + f"; at {usd(_dec(p.rate_usd))} an hour that is {usd(worked)}, "
                                              + ("the amount it states." if worked == amount else
                                                 f"against {usd(amount)} it states."))}
                        sheets.append(sheet)
                        if not adds:
                            issues.append({"code": "hours do not add up", "paper_id": pid, "sentence": sheet["sentence"]})
                elif p.role == "payment":
                    paid += amount
            tax = max(Decimal(0), min(claimed, cost) - net)
            short = max(Decimal(0), claimed - cost)
            if short > 0:
                issues.append({"code": "papers short", "paper_id": "", "sentence": (
                    f"The papers that show a cost add up to {usd(cost)}, {usd(short)} less than the {usd(claimed)} "
                    "claimed.")})
            if tax > 0:
                issues.append({"code": "tax claimed", "paper_id": "", "sentence": (
                    f"The amount claimed holds {usd(tax)} of sales tax; before tax it is {usd(claimed - tax)}.")})
            approvals = [(pid, day) for pid, day, p in got if p.role == "approval"]
            bought = [day for pid, day, p in got if p.role in COST_ROLES]
            approval = None
            if approvals:
                apid, aday = approvals[0]
                first = min(bought) if bought else None
                approval = {"paper_id": apid, "dated": aday, "purchase_dated": first,
                            "before_purchase": bool(first) and aday <= first,
                            "sentence": (f"{apid} is dated {long_date(aday)}" + (
                                f", on or before the purchase on {long_date(first)}." if first and aday <= first else
                                f", after the purchase on {long_date(first)}." if first else
                                ", and no paper of the line shows a purchase."))}
                if not approval["before_purchase"]:
                    issues.append({"code": "approval after purchase", "paper_id": apid, "sentence": approval["sentence"]})
            sentence = (f"Line {no}, {x['budget_line']}: {usd(claimed)} claimed; "
                        + ("no paper that shows a cost is tied to it" if not any(p.role in COST_ROLES for _, _, p in got)
                           else f"the papers that show a cost add up to {usd(cost)}")
                        + (f"; {usd(paid)} shown paid" if paid else "") + ".")
            out_lines.append({"line": no, "description": x["description"], "budget_line": x["budget_line"],
                              "claimed_usd": _money(claimed), "costs_usd": _money(cost), "short_usd": _money(short),
                              "covered": short == 0 and cost > 0, "tax_claimed_usd": _money(tax),
                              "before_tax_usd": _money(claimed - tax), "paid_usd": _money(paid), "papers": out_papers,
                              "timesheets": sheets, "used_before": before_use, "approval": approval, "issues": issues,
                              "sentence": sentence})

        shared = []
        for pid, uses in cost_use.items():
            if len({u[0] for u in uses}) > 1:
                claimed = sum((u[1] for u in uses), Decimal(0))
                amount = uses[0][2]
                over = max(Decimal(0), claimed - amount)
                item = {"paper_id": pid, "lines": [u[0] for u in uses], "claimed_usd": _money(claimed),
                        "paper_usd": _money(amount), "over_usd": _money(over),
                        "sentence": (f"{pid}, for {usd(amount)}, is tied to lines "
                                     + " and ".join(str(u[0]) for u in uses) + f", which claim {usd(claimed)} on it"
                                     + (f": {usd(over)} more than the paper." if over > 0 else "."))}
                shared.append(item)
                if over > 0:
                    for row in out_lines:
                        if row["line"] in item["lines"]:
                            row["issues"].append({"code": "paper on another line", "paper_id": pid,
                                                  "sentence": item["sentence"]})

        allowance = _dec(g["move_without_asking_usd"])
        before = {}
        for e in earlier:
            for x in e["lines"]:
                before[x["budget_line"]] = before.get(x["budget_line"], Decimal(0)) + _dec(x["amount_usd"])
        now = {}
        for x in c["lines"]:
            now[x["budget_line"]] = now.get(x["budget_line"], Decimal(0)) + _dec(x["amount_usd"])
        budget_lines, over_all = [], Decimal(0)
        for b in g["budget_lines"]:
            agreed = _dec(b["agreed_usd"])
            then, this = before.get(b["line"], Decimal(0)), now.get(b["line"], Decimal(0))
            total = then + this
            over = max(Decimal(0), total - agreed)
            over_all += over
            budget_lines.append({"line": b["line"], "agreed_usd": _money(agreed), "earlier_usd": _money(then),
                                 "this_claim_usd": _money(this), "to_date_usd": _money(total), "over_usd": _money(over),
                                 "over_the_line": over > 0,
                                 "sentence": (f"{b['line'][:1].upper()}{b['line'][1:]}: {usd(this)} in this claim and "
                                              f"{usd(then)} in the claims paid before, {usd(total)} of {usd(agreed)} agreed"
                                              + (f": {usd(over)} over the line." if over > 0 else "."))})
        beyond = max(Decimal(0), over_all - allowance)
        budget = {"lines": budget_lines, "allowance_usd": _money(allowance), "over_in_all_usd": _money(over_all),
                  "beyond_allowance_usd": _money(beyond), "within_allowance": over_all <= allowance,
                  "sentence": ("No budget line goes over what was agreed." if over_all == 0 else
                               f"The lines go over what was agreed by {usd(over_all)} in all; the agreement lets "
                               f"{usd(allowance)} be moved without asking"
                               + (f": {usd(beyond)} beyond it." if beyond > 0 else ", which it is within."))}

        nxt = next((s for s in g["schedule"] if s["instalment"] > len(g["payments"])), None)
        is_next = bool(nxt) and nxt["instalment"] == c["instalment"]
        same = bool(nxt) and _dec(nxt["amount_usd"]) == _dec(c["payment_claimed_usd"])
        payment = {"claimed_instalment": c["instalment"], "claimed_usd": c["payment_claimed_usd"],
                   "next_instalment": nxt["instalment"] if nxt else None, "next_usd": nxt["amount_usd"] if nxt else None,
                   "condition": nxt["condition"] if nxt else None, "is_next": is_next, "same_amount": same,
                   "sentence": (f"The claim asks for instalment {c['instalment']}, {usd(c['payment_claimed_usd'])}. "
                                + (f"Next in the schedule is instalment {nxt['instalment']}, {usd(nxt['amount_usd'])}, "
                                   f"paid {nxt['condition']}." if nxt else "Every instalment of the schedule is paid.")
                                + ("" if is_next and same else " The claim is not for the next payment as the schedule "
                                                               "gives it."))}
        lines_sum = sum((_dec(x["amount_usd"]) for x in c["lines"]), Decimal(0))
        stated = _dec(c["stated_total_usd"])
        form = {"lines_sum_usd": _money(lines_sum), "stated_total_usd": _money(stated),
                "difference_usd": _money(lines_sum - stated), "adds_up": lines_sum == stated,
                "sentence": (f"The lines of the form add up to {usd(lines_sum)}, the total it states."
                             if lines_sum == stated else
                             f"The lines of the form add up to {usd(lines_sum)}, and the form states a total of "
                             f"{usd(stated)}: {usd(abs(lines_sum - stated))} apart.")}
        return {"claim_id": c["id"], "agreement_id": g["id"], "agreement_begins_on": begins, "agreement_ends_on": ends,
                "period_from": frm, "period_to": to, "lines": out_lines, "shared_papers": shared, "budget": budget,
                "payment": payment, "form": form,
                "sentence": "Sums, dates and look-ups only. No line is marked, no payment is decided and nothing was saved."}

    # ------------------------------------------------------------ the drafts
    @reg(app, "get", "/grant-claims/{claim_id}/drafts", "list_claim_checks",
         "List the check drafts saved on a grant claim",
         "Read every check draft saved on one grant claim, oldest first, each with its version number, who wrote it and "
         "when, its rows (part, what the papers show, source, standing, and any quotes), its questions for the recipient, "
         "its proposal and its summary. A saved check draft is a proposal for a person, not a decision. With none saved "
         "the list is empty and a sentence says so. An id the system does not hold answers 404 with the id written out.")
    def list_claim_checks(claim_id: str = claim_p):
        c = claim_or_404(claim_id)
        items = c.get(FIELD, [])
        return listing(items, claim_id=c["id"], sentence=(
            f"{len(items)} saved check draft{'' if len(items) == 1 else 's'} on {c['id']}." if items else
            f"No check draft is saved on {c['id']}."))

    @reg(app, "post", "/grant-claims/{claim_id}/drafts", "save_claim_check",
         "Save the check of a grant claim for the grants officer (draft)",
         "Save the check of one grant claim: one row for each part, each with what the papers show, the source and the "
         "standing (on file, supported, not supported, missing, records disagree, rules silent, needs approval, claimed "
         "before, on plan, off plan, noted, instruction in the paper), the questions for the recipient, then the proposal "
         "(for the grants officer: the claim and its papers disagree, settle them with the recipient before the payment "
         "is considered; costs are not supported, ask the recipient the questions listed before the payment is "
         "considered; the agreement is silent on some costs, decide them before the payment is considered; or every cost "
         "claimed is supported, the payment can be considered) and an optional summary. A row may carry the words it "
         "rests on (quotes, each with the id of a paper of the claim or a section of its agreement). This is a draft: "
         "stored with who wrote it, a time and a version number, with earlier versions kept. It pays, withholds and "
         "recovers nothing and writes to no one. Refused with 422, and nothing saved, when a standing or the proposal is "
         "not one of the words above, no row is sent, a quote is not in the paper or section it names, or a row's source "
         "names an id the system does not hold for this claim. A claim the system does not hold answers 404 and nothing "
         "is saved.")
    def save_claim_check(body: CheckDraft, claim_id: str = claim_p):
        c = claim_or_404(claim_id)
        g = agreement_or_404(c["agreement_id"])
        texts = {p["paper_id"]: _flat(p["text"]) for p in c["papers"]}
        texts.update({s["section_id"]: _flat(s["text"]) for s in sections_of(g)})
        held = set(texts) | {c["id"], g["id"]}
        for e in earlier_of(g):
            held.add(e["id"])
            held.update(ref["paper_ref"] for x in e["lines"] for ref in x["papers"])
        wrong = []
        for row in body.rows:
            for ident in HELD_ID.findall(row.source.upper()):
                if ident not in held:
                    wrong.append(f"{ident} is not held for {c['id']}")
            for q in row.quotes:
                src = q.source.strip().upper()
                if src not in texts:
                    wrong.append(f"{src} is not a paper of {c['id']} or a section of {g['id']}")
                elif not quoted_in(q.words, texts[src]):
                    wrong.append(f"the words given for {src} are not in it")
        if wrong:
            raise HTTPException(422, "The check draft was not saved: " + "; ".join(dict.fromkeys(wrong))
                                + ". Nothing was saved.")
        rows = [{k: v for k, v in x.model_dump().items() if k != "quotes" or v} for x in body.rows]
        v = st.add_draft(c, FIELD, {"claim_id": c["id"], "rows": rows, "questions": list(body.questions),
                                    "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "claim_id": c["id"], "draft": v,
                "message": (f"Check draft version {v['version']} is saved on {c['id']} as a draft. No payment is made, "
                            "withheld or recovered, and nothing is sent to the recipient.")}
