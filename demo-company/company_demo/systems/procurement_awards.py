"""Procurement, part 9: Contract Award Recommendation (AW-1 to AW-7).

A tender evaluation (TEV-) with its scores and due-diligence results, each bidder ranked and checked, the approver named
by the contract's value, and the award paper saved as a draft for the approver. Nothing here awards a contract or writes
to a bidder.

register(app, ctx) adds the operations to the procurement app.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_registry import cost_centre_of, named, vendor_of
from .procurement_checks_shared import (AUTHOR, NOTE, SUMMARY, cents, helpers, mark_validator, proposal_validator, qty,
                                        result, sentences_of, vendor_name)
from .procurement_contracts import read_review_month, review_line
from .procurement_shared import (Author, NeededText,
                                 amt, c, days_between, dec, flat, found, join, long_date, long_time, looked_for, measure,
                                 money, money_c, plural, received_only, standings_sentence, two, upper)
from .procurement_suppliers import month_words

# ------------------------------------------------------------------ words of the area file
AWD_MARK = Literal["recommended", "ranked", "failed check", "cannot tell", "control point"]
AWD_CANNOT = "for the approver, the records cannot tell"
AWD_CONTROL = "for the approver, a control point first"
AWD_NEXT = "for the approver, award to the next-ranked bidder that passed"
AWD_TOP = "for the approver, award to the highest-ranked bidder"
AWD_PROPOSAL = Literal["for the approver, the records cannot tell", "for the approver, a control point first",
                       "for the approver, award to the next-ranked bidder that passed",
                       "for the approver, award to the highest-ranked bidder"]
AWD_ORDER = [(("cannot tell",), AWD_CANNOT), (("control point",), AWD_CONTROL), (("failed check",), AWD_NEXT)]
APPROVAL_ROWS = ("AL-3", "AL-4", "AL-5", "AL-6", "AL-8")   # AW-7, the rows that approve purchase orders, lowest first


# ------------------------------------------------------------------ request body
class AwardRow(ForgivingModel):
    bidder: NeededText = Field(..., min_length=1, description="The bidder the row is about, or the control point. Never a hyphen.")
    score_and_due_diligence: NeededText = Field(..., min_length=1, description="The weighted score, the rank and the checks, as the system gave them.")
    rule: str = Field("-", description="The rule, AW-1 to AW-7.")
    mark: AWD_MARK = Field(..., description="One of: recommended, ranked, failed check, cannot tell, control point.")
    check_mark = mark_validator(AWD_MARK.__args__)


class AwardPaper(ForgivingModel):
    rows: list[AwardRow] = Field(..., min_length=1, description="One row per bidder in rank order, then each control point.")
    proposal: AWD_PROPOSAL = Field(..., description=(
        "The first that applies: for the approver, the records cannot tell; a control point first; award to the "
        "next-ranked bidder that passed; award to the highest-ranked bidder."))
    summary: str = SUMMARY
    drafted_by: Author = AUTHOR
    check_proposal = proposal_validator(AWD_PROPOSAL.__args__)



# ------------------------------------------------------------------ the rules worked out
def approver_for(d: dict, value: float) -> dict:
    rows = d.get("rg_approval_limits", {})
    for lid in APPROVAL_ROWS:
        row = rows.get(lid) or {}
        most = (row.get("limits_by_kind") or {}).get("purchase orders", "absent")
        if most is None or (most != "absent" and c(value) <= c(most)):
            return {"id": lid, "held_by": row.get("held_by"), "up_to": row.get("up_to")}
    return {"id": None, "held_by": None, "up_to": None}


def award_recommendation(d: dict, ev: dict) -> dict:
    weights = {x["criterion"]: x["weight"] for x in ev["criteria"]}
    scored = []
    for b in ev["bidders"]:
        total = sum(dec(two(b["scores"][k])) * dec(w) / 100 for k, w in weights.items())
        scored.append({**b, "weighted": two(total)})
    ranked = sorted(scored, key=lambda b: (-dec(b["weighted"]), dec(b["bid_total"])))
    ties = {b["vendor_id"] for b in ranked for o in ranked if o is not b and o["weighted"] == b["weighted"]}
    recommended, blocked = None, False
    for b in ranked:
        results = {x["result"] for x in b["due_diligence"]}
        if "pending" in results:
            blocked = True
            break
        if results == {"passed"}:
            recommended = b["vendor_id"]
            break
    if blocked:
        recommended = None
    rows = []
    for rank, b in enumerate(ranked, start=1):
        name = f"{vendor_name(d, b['vendor_id'])} ({b['vendor_id']})"
        parts = ", ".join(f"{k} {b['scores'][k]} at {w}%" for k, w in weights.items())
        tie = (" Tied to two decimals; the lower bid total ranks first (AW-2)." if b["vendor_id"] in ties else "")
        failed = [x for x in b["due_diligence"] if x["result"] == "failed"]
        pending = [x for x in b["due_diligence"] if x["result"] == "pending"]
        checks_words = "; ".join(f"{x['check']} {x['result']} ({x['detail']})" for x in b["due_diligence"])
        head = (f"Rank {rank}: weighted score {b['weighted']:.2f} ({parts}), bid {money(b['bid_total'])}.{tie} "
                f"Due diligence: {checks_words}.")
        if failed:
            mark, rule, tail = "failed check", "AW-3, AW-4", f" {join(x['check'] for x in failed).capitalize()} failed: not recommended (AW-4)."
        elif pending:
            mark, rule, tail = "cannot tell", "AW-5", (f" {join(x['check'] for x in pending).capitalize()} pending: whether the bidder "
                                                       "can be recommended cannot be told, and no bidder ranked below can be "
                                                       "recommended until it is settled (AW-5).")
        elif b["vendor_id"] == recommended:
            mark, rule, tail = "recommended", "AW-1, AW-2, AW-3", " Every check passed; the highest-ranked bidder that passed every check (AW-3)."
        elif blocked:
            mark, rule, tail = "ranked", "AW-2, AW-5", (" Every check passed; not recommended while a bidder ranked above "
                                                        "it has a check pending (AW-5).")
        else:
            mark, rule, tail = "ranked", "AW-1, AW-2", " Every check passed; ranked below the recommendation (AW-2)."
        rows.append(measure(name, rule, mark, head + tail, "the evaluation and the due-diligence results",
                            vendor_id=b["vendor_id"], rank=rank, weighted=b["weighted"]))
    for x in ev.get("interests_declared") or []:
        if x["evaluator_id"] in ev["evaluators"]:
            rows.append(measure(f"Interest declared, evaluator {x['evaluator_id']}", "AW-6", "control point",
                                f"{named(d, x['evaluator_id'])} declared on {long_date(x['declared_on'])} an interest in "
                                f"{vendor_name(d, x['vendor_id'])} ({x['vendor_id']}): {x['interest']}; and is among the "
                                f"evaluators who scored {ev['id']}. The row names the records and no motive.",
                                "the declaration and the evaluation", evaluator_id=x["evaluator_id"],
                                vendor_id=x["vendor_id"]))
    approver = approver_for(d, ev["contract_value"])
    out = result(rows, AWD_ORDER, AWD_TOP)
    out.update({"ranked": [{"vendor_id": b["vendor_id"], "weighted_score": b["weighted"], "bid_total": b["bid_total"]}
                           for b in ranked],
                "recommended_vendor_id": recommended, "approver": approver,
                "approver_sentence": (f"The contract's value of {money(ev['contract_value'])} is within {approver['id']}: "
                                      f"{approver['held_by']}, {approver['up_to']} (AW-7).")})
    return out



# ================================================================== the operations
def register(app, ctx: Ctx) -> None:
    st = ctx.store
    d, today, held, closed, versions = helpers(st)

    # ---------------------------------------------------------------- agent 6
    tev_p = Path(..., description="The tender evaluation's id, for example TEV-9201.")
    TEV_DRAFTS = {"paper_drafts": "award_papers"}

    @reg(app, "get", "/award-recommendations/{evaluation_id}", "get_award_recommendation",
         "Get a tender evaluation's scores and due-diligence results, with every award rule worked out",
         "Read one tender evaluation whole, in one call: the evaluation (TEV-) with its title, category, category manager, "
         "the contract's value, the criteria and their weights, the evaluators, any interest an evaluator declared, and "
         "each bidder with its bid total, its score on each criterion and its due-diligence checks (financial standing, "
         "insurance and certificates, references, screening) with their results. Then under added_by_the_company: each "
         "bidder's weighted score and rank (AW-1, AW-2: a tie to two decimals goes to the lower bid total), the bidder "
         "recommended (AW-3: the highest-ranked that passed every check; AW-5: none while a bidder ranked above it has a "
         "check pending), the approver by the contract's value (AW-7), rule_measures, one row per bidder in rank order and "
         "a control point row for each evaluator who declared an interest (AW-6), each with a standing (recommended, "
         "ranked, failed check, cannot tell, control point) and a sentence, then proposal_the_rules_give. An evaluation "
         "not held answers 404 with the id written out. It awards nothing and writes to no bidder.")
    def get_award_recommendation(evaluation_id: str = tev_p):
        ev = held("pc_tender_evaluations", "tender evaluation", evaluation_id)
        r = award_recommendation(d(), ev)
        return {**received_only(ev, TEV_DRAFTS),
                "category_manager_name": named(d(), ev["category_manager_id"]),
                "evaluated_on_written_out": long_date(ev["evaluated_on"]),
                "contract_value_written_out": money(ev["contract_value"]),
                "evaluators_named": [named(d(), e) for e in ev["evaluators"]],
                "bidders_named": [f"{vendor_name(d(), b['vendor_id'])} ({b['vendor_id']})" for b in ev["bidders"]],
                "added_by_the_company": {
                    "ranked": r["ranked"], "recommended_vendor_id": r["recommended_vendor_id"], "approver": r["approver"],
                    "approver_sentence": r["approver_sentence"], "rule_measures": r["rows"],
                    "standings_sentence": r["standings_sentence"], "proposal_the_rules_give": r["proposal_the_rules_give"],
                    "note": NOTE + " It awards nothing and writes to no bidder. The approver decides."}}

    @reg(app, "get", "/award-recommendations/{evaluation_id}/papers", "list_award_papers",
         "List the award papers saved on a tender evaluation",
         "Read every award paper saved on one tender evaluation, oldest first, each with its version number, who wrote it "
         "and when, its rows, its proposal and its summary. A saved paper awards nothing. With none saved the list is empty "
         "and a sentence says so. An evaluation not held answers 404. It reads only.")
    def list_award_papers(evaluation_id: str = tev_p):
        ev = held("pc_tender_evaluations", "tender evaluation", evaluation_id)
        return {"count": len(ev["paper_drafts"]), "items": ev["paper_drafts"], "id": ev["id"],
                "sentence": (f"{plural(len(ev['paper_drafts']), 'award paper')} saved on {ev['id']}."
                             if ev["paper_drafts"] else f"No award paper is saved on {ev['id']}.")}

    @reg(app, "post", "/award-recommendations/{evaluation_id}/papers", "save_award_paper",
         "Save a contract award paper for the approver (draft)",
         "Save the award paper of one tender evaluation: one row per bidder in rank order and a row for each control point, "
         "each with the bidder, the score and due diligence, the rule and a mark (recommended, ranked, failed check, cannot "
         "tell, control point), then the proposal (for the approver, the records cannot tell; a control point first; award "
         "to the next-ranked bidder that passed; award to the highest-ranked bidder) and an optional summary. This is a "
         "draft, kept on the evaluation with who wrote it, a time and a version number, earlier versions kept. It awards "
         "nothing and writes to no bidder. Refused with 422, and nothing saved, when a mark or the proposal is not one of "
         "the words above, no row is sent, or a "
         "text a row needs is blank; 404 for an evaluation not held.")
    def save_award_paper(body: AwardPaper, evaluation_id: str = tev_p):
        ev = held("pc_tender_evaluations", "tender evaluation", evaluation_id)
        ver = st.add_draft(ev, "paper_drafts", {"evaluation_id": ev["id"], "rows": [x.model_dump() for x in body.rows],
                                                "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "evaluation_id": ev["id"], "draft": ver,
                "message": f"Award paper version {ver['version']} is saved on {ev['id']}. Nothing was awarded and no bidder "
                           "was written to."}
