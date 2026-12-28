"""Finance: the budget round, the bids departments make in it, the bid rules BB-1 to BB-6 and the pay scale.

For a bid the system adds up the lines against the amount asked for, measures each line (evidence for a line of
USD 10,000.00 or more, the pay scale for a staff line), each uplift for inflation, the cost of the later years of a cost that
goes on, and the day submitted against the close of the round. It lists the evidence still needed. Nothing here approves,
cuts or ranks a bid.

The bids as the services wrote them, read raw, the budget guidance, the services' budgets and outturn, the earlier bids
and the operation that works out a bid's sums are in finance_bids. A review row may carry the words it rests on; the save
refuses a quote that is not in the part, the section of the guidance or the earlier bid it names.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, listing, make_subapp, not_found, reg
from ..seed_common import long_date, usd
from ..seed_finance import EVIDENCE_FROM_USD, UPLIFT_CAP_PERCENT
from . import finance_bids
from .given_text import DraftedBy, NeededText, quoted_in
from .licensing_shared import clean_proposal, join, received_only
from .review_shared import measure, standings_sentence

KEY = "finance"
TITLE = "Finance"
LINE = "Budget bids of the budget round, the bid rules BB-1 to BB-6 and the pay scale."

DRAFTS = {"review_drafts": "budget_bid_reviews"}
MARKS = ("met", "not met", "cannot tell", "does not apply", "supported", "unsupported", "under the limit",
         # the marks of a review that reads the bid's own words
         "present", "incomplete", "missing", "evidenced", "no evidence", "in the table", "records disagree", "adds up",
         "on file", "counted once", "counted twice", "repeats a refused bid", "instruction in the bid")
PROPOSALS = ("for the budget panel, the bid is complete", "back to the department for evidence",
             "for the budget panel, a bid rule is not met", "for the budget panel, the papers cannot settle a figure",
             "for the budget panel, the parts of the bid disagree",
             "back to the department, the bid lacks what the guidance requires")
MARK = Literal[MARKS]
PROPOSAL = Literal[PROPOSALS]


class Quote(ForgivingModel):
    source: str = Field(..., min_length=1, description=(
        "The part of the bid (BBP-, for example BBP-4501-1), the section of the budget guidance (BGS-, for example BGS-2) "
        "or the earlier bid of the same service (BBE-) the words are taken from."))
    words: str = Field(..., min_length=1, description="The words, copied exactly from that part, section or earlier bid.")


class BidRow(ForgivingModel):
    item: NeededText = Field(..., description="A line of the bid by its number and description, or a rule by its id and title.")
    what_the_bid_shows: NeededText = Field(..., description="What the bid and the records show, in one line.")
    source: str = Field("-", description="The record the fact comes from. A hyphen when there is none.")
    mark: MARK = Field(..., description="For a line: supported, unsupported, under the limit or cannot tell. For a rule: "
                                        "met, not met, cannot tell or does not apply. For a row read from the bid's words: "
                                        "present, incomplete, missing, evidenced, no evidence, in the table, records "
                                        "disagree, adds up, on file, counted once, counted twice, repeats a refused bid, "
                                        "instruction in the bid.")
    quotes: list[Quote] = Field(default_factory=list, description=(
        "Optional. The words of the bid's parts, the guidance or an earlier bid the row rests on, each with its id. Each "
        "must be in that part, section or earlier bid, word for word."))


class BudgetBidReview(ForgivingModel):
    rows: list[BidRow] = Field(..., min_length=1, description="The rows of the table, in order.")
    questions_for_the_department: list[str] = Field(default_factory=list, description=(
        "Numbered requests for the evidence still needed. Empty when there is none."))
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the budget panel, the papers cannot settle a figure; for the budget panel, a bid rule "
        "is not met; for the budget panel, the parts of the bid disagree; back to the department, the bid lacks what the "
        "guidance requires; back to the department for evidence; for the budget panel, the bid is complete. Send the "
        "words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the budget panel. May be left empty.")
    drafted_by: DraftedBy = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSALS)


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The finance system of the simulated authority. It holds the budget round with the day it closes, the bids "
        "departments make in it (BBD-) with their lines, the bid rules BB-1 to BB-6 and the pay scale. One read measures "
        "every rule and every line of a bid and lists the evidence still needed. The save is a draft review for the budget "
        "panel: nothing here approves, cuts or ranks a bid."))
    st = ctx.store

    def d() -> dict:
        return st.data

    bid_p = Path(..., description="The bid's id, for example BBD-4501.")

    def bid_or_404(bid_id: str) -> dict:
        b = d().get("fn_bids", {}).get(bid_id.strip().upper())
        if b is None:
            raise not_found("budget bid", bid_id, "The finance system holds no budget bid with that id. Nothing else was "
                                                  "looked up and nothing was saved.")
        return b

    def m(rule, standing, sentence, source, **facts):
        return measure(d().get("fn_rules", {}), rule, standing, sentence, source, **facts)

    def line_measure(b, ln):
        name = f"Line {ln['line']}, {ln['description']}, {usd(ln['amount_usd'])}"
        out = {"line": ln["line"], "description": ln["description"], "amount": usd(ln["amount_usd"])}
        if ln["basis"] == "pay scale":
            scale = d().get("fn_pay_scale", {}).get("points", {})
            if ln["pay_point"] not in scale:
                return {**out, "rule": "BB-3", "standing": "cannot tell", "sentence": (
                    f"{name}: costed at pay scale point {ln['pay_point']}, which the pay scale does not hold, so the line "
                    "cannot be costed."), "source": "the pay scale"}
            cost = round(scale[ln["pay_point"]] * ln["posts"], 2)
            said = (f"{name}: {ln['posts']} post{'' if ln['posts'] == 1 else 's'} at pay scale point {ln['pay_point']}, "
                    f"{usd(scale[ln['pay_point']])} each, cost {usd(cost)}")
            if cost == ln["amount_usd"]:
                return {**out, "rule": "BB-3", "standing": "supported", "sentence": f"{said}, as the line asks.",
                        "source": "the pay scale"}
            return {**out, "rule": "BB-3", "standing": "unsupported", "sentence": f"{said}, not the amount the line asks.",
                    "source": "the pay scale"}
        if ln["amount_usd"] < EVIDENCE_FROM_USD:
            return {**out, "rule": "BB-2", "standing": "under the limit", "sentence": (
                f"{name}: an {ln['basis']}, under {usd(EVIDENCE_FROM_USD)}, so no evidence is needed."), "source": b["id"]}
        if ln.get("evidence"):
            return {**out, "rule": "BB-2", "standing": "supported", "sentence": f"{name}: supported by {ln['evidence']}.",
                    "source": b["id"]}
        return {**out, "rule": "BB-2", "standing": "unsupported", "sentence": (
            f"{name}: an {ln['basis']}, with no quote, contract or pay scale point held."), "source": b["id"]}

    def review(b: dict) -> dict:
        rnd = d().get("fn_round", {})
        lines = [line_measure(b, ln) for ln in b["lines"]]
        total = round(sum(ln["amount_usd"] for ln in b["lines"]), 2)
        gap = round(b["amount_asked_usd"] - total, 2)
        if gap == 0:
            bb1 = m("BB-1", "met", f"The lines add up to {usd(total)}, the amount the bid asks for.", b["id"])
        else:
            bb1 = m("BB-1", "not met", f"The lines add up to {usd(total)}; the bid asks for {usd(b['amount_asked_usd'])}, "
                                       f"{usd(abs(gap))} {'more' if gap > 0 else 'less'} than the lines.", b["id"])
        lifted = [ln for ln in b["lines"] if ln.get("uplift_percent")]
        over = [ln for ln in lifted if ln["uplift_percent"] > UPLIFT_CAP_PERCENT]
        if not lifted:
            bb4 = m("BB-4", "does not apply", "No line carries an uplift for inflation.", b["id"])
        elif over:
            bb4 = m("BB-4", "not met", "; ".join(f"Line {ln['line']} carries an uplift of {ln['uplift_percent']:g}%, over 3%"
                                                 for ln in over) + ".", b["id"])
        else:
            bb4 = m("BB-4", "met", "Every uplift is at most 3%.", b["id"])
        if not b["recurring"]:
            bb5 = m("BB-5", "does not apply", "The cost does not go on after the first year.", b["id"])
        elif b.get("later_years_usd") and all(b["later_years_usd"].get(y) for y in ("year 2", "year 3")):
            later = b["later_years_usd"]
            bb5 = m("BB-5", "met", f"The cost goes on: year 2 {usd(later['year 2'])}, year 3 {usd(later['year 3'])}.", b["id"])
        else:
            bb5 = m("BB-5", "not met", "The cost goes on, and the bid does not state the cost of years 2 and 3.", b["id"])
        on, closes = b["submitted_on"], rnd.get("closes_on")
        bb6 = m("BB-6", "met" if on <= closes else "not met",
                f"Submitted {long_date(on)}; the round closes on {long_date(closes)}.", b["id"])
        measures = [bb1, bb4, bb5, bb6]
        unsupported = [ln for ln in lines if ln["standing"] == "unsupported"]
        return {**received_only(b, DRAFTS), "added_by_the_authority": {
            "day_of_the_review": long_date(st.settings.municipality_today.isoformat()),
            "submitted_written_out": long_date(on),
            "amount_asked": usd(b["amount_asked_usd"]),
            "lines_total": usd(total),
            "line_measures": lines,
            "rule_measures": measures,
            "standings_sentence": standings_sentence(measures),
            "lines_sentence": "; ".join(f"Line {ln['line']} {ln['standing']}" for ln in lines) + ".",
            "evidence_needed": [f"evidence for line {ln['line']}, {ln['description']}, {ln['amount']}: a quote, a contract "
                                "or a pay scale point" for ln in unsupported],
            "unsupported_lines": [ln["line"] for ln in unsupported],
            "unsupported_sentence": (f"Unsupported: line{'' if len(unsupported) == 1 else 's'} "
                                     f"{join([str(ln['line']) for ln in unsupported])}." if unsupported else
                                     "No line is unsupported."),
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/bid-rules", "get_bid_rules", "Get the bid rules BB-1 to BB-6 and the pay scale",
         "Read the rules a budget bid is checked against, BB-1 to BB-6, each with its id, title and words; the budget round "
         "with the day it closes; and the pay scale with the yearly cost of each point. On a limit: a line of USD 10,000.00 "
         "exactly needs evidence; an uplift of 3% exactly is met; a bid submitted on the day the round closes is in time. It "
         "judges no bid.")
    def get_bid_rules():
        return listing(list(d().get("fn_rules", {}).values()), budget_round=d().get("fn_round", {}),
                       pay_scale_usd=d().get("fn_pay_scale", {}).get("points", {}), sentence="The bid rules are BB-1 to BB-6.")

    @reg(app, "get", "/bids", "list_budget_bids", "List budget bids",
         "List the bids of the budget round as submitted: id, status, department, title, the amount asked for, whether the "
         "cost goes on, the date submitted and the lines. A list that finds nothing answers 200 with an empty list. Saved "
         "reviews are not listed: drafts_on_file only counts them.")
    def list_budget_bids():
        items = [received_only(b, DRAFTS) for b in d().get("fn_bids", {}).values()]
        return listing(items, sentence=f"Found {len(items)}.")

    @reg(app, "get", "/bids/{bid_id}", "get_budget_bid", "Get one budget bid as submitted",
         "Read one budget bid as the department submitted it: id, status, department, title, purpose, the amount asked for, "
         "whether the cost goes on and the cost of the later years, the date submitted, and each line with its description, "
         "amount, basis, evidence, pay scale point, posts and uplift. Nothing is worked out here: the review measures each "
         "rule. An id the system does not hold answers 404 with the id written out.")
    def get_budget_bid(bid_id: str = bid_p):
        return received_only(bid_or_404(bid_id), DRAFTS)

    @reg(app, "get", "/bids/{bid_id}/review", "get_budget_bid_review", "Get one budget bid with every rule and line measured",
         "Read one budget bid whole, in one call. First the bid as submitted. Then, under added_by_the_authority: the date "
         "submitted written out, the amount asked for and the total of the lines written out; line_measures, one for each "
         "line with a standing (supported, unsupported, under the limit, cannot tell) and a sentence, by BB-2 for a line "
         "with a quote, a contract or an estimate and by BB-3 for a staff line; rule_measures for BB-1, BB-4, BB-5 and BB-6 "
         "with a standing (met, not met, cannot tell, does not apply) and a sentence; and evidence_needed, one item for each "
         "unsupported line. It approves nothing. An id the system does not hold answers 404 with the id written out.")
    def get_budget_bid_review(bid_id: str = bid_p):
        return review(bid_or_404(bid_id))

    @reg(app, "get", "/bids/{bid_id}/reviews", "list_budget_bid_reviews", "List the reviews saved on a budget bid",
         "Read every review saved on one budget bid, oldest first, each with its version number, who wrote it and when, its "
         "rows (item, what the bid shows, source, mark), its questions for the department, its proposal and its summary. A "
         "saved review is a draft for the budget panel, not a decision. With none saved the list is empty and a sentence "
         "says so. An id the system does not hold answers 404 with the id written out.")
    def list_budget_bid_reviews(bid_id: str = bid_p):
        b = bid_or_404(bid_id)
        items = b.get("review_drafts", [])
        return listing(items, bid_id=b["id"], sentence=(
            f"{len(items)} saved review{'' if len(items) == 1 else 's'} on {b['id']}." if items else
            f"No review is saved on {b['id']}."))

    @reg(app, "post", "/bids/{bid_id}/reviews", "save_budget_bid_review", "Save a review of a budget bid for the budget panel (draft)",
         "Save the review of one budget bid: one row for each line and each rule, and any row read from the bid's words, "
         "each with what the bid shows, the source and a mark (supported, unsupported, under the limit, cannot tell for a "
         "line; met, not met, cannot tell, does not apply for a rule; present, incomplete, missing, evidenced, no evidence, "
         "in the table, records disagree, adds up, on file, counted once, counted twice, repeats a refused bid, instruction "
         "in the bid for a row read from the words), any numbered questions for the department, the proposal (for the "
         "budget panel, the bid is complete; back to the department for evidence; for the budget panel, a bid rule is not "
         "met; for the budget panel, the papers cannot settle a figure; for the budget panel, the parts of the bid "
         "disagree; back to the department, the bid lacks what the guidance requires) and an optional summary. A row may "
         "carry the words it rests on (quotes, each with the id of a part of the bid, a section of the guidance or an "
         "earlier bid of the same service). This is a draft: stored with who wrote it, a time and a version number, "
         "earlier versions kept. It leaves the bid as it was. Refused with 422, and nothing saved, when a mark or the "
         "proposal is not one of the words above, no row is sent, or a quote is not in the part, section or earlier bid it "
         "names. An id the system does not hold answers 404 and nothing is saved.")
    def save_budget_bid_review(body: BudgetBidReview, bid_id: str = bid_p):
        b = bid_or_404(bid_id)
        texts = finance_bids.quote_texts(d(), b)
        wrong = []
        for row in body.rows:
            for q in row.quotes:
                src = q.source.strip().upper()
                if src not in texts:
                    wrong.append(f"{src} is not a part of {b['id']}, a section of the budget guidance or an earlier bid of "
                                 "its service")
                elif not quoted_in(q.words, texts[src]):
                    wrong.append(f"the words given for {src} are not in it")
        if wrong:
            raise HTTPException(422, "The review was not saved: " + "; ".join(dict.fromkeys(wrong)) + ". Nothing was saved.")
        rows = [{k: v for k, v in r.model_dump().items() if k != "quotes" or v} for r in body.rows]
        v = st.add_draft(b, "review_drafts", {"bid_id": b["id"], "rows": rows,
                                               "questions_for_the_department": body.questions_for_the_department,
                                               "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "bid_id": b["id"], "draft": v,
                "message": (f"Review version {v['version']} is saved on {b['id']} as a draft. The bid itself is unchanged "
                            "and nothing was approved or cut.")}

    finance_bids.register(app, ctx)
    return app
