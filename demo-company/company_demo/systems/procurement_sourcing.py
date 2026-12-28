"""Procurement, part 1: the requisitions and sourcing desk.

Four agents read here. Purchase Requisition Check (the requisition rules PU-1 to PU-9), Quote Comparison (the sourcing
rules SO-1 to SO-9, and the one change of the pack, record_award, for the category manager after approval), Sole-Source
Justification Check (SS-1 to SS-9) and Purchase Order Change Review (CO-1 to CO-9). For each case one read works out every
rule; each review is saved as a draft on its record. Nothing here approves a requisition, raises or changes a purchase
order, approves a sole source or writes to a supplier. register(app, ctx) adds the operations to the procurement app.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, conflict, not_found, reg
from ..seed_registry import approver_limit, covers, employee_of, management_line, named, vendor_of
from ..store import now_iso
from .procurement_shared import (Author, NeededText, blank_or_hyphen,
                                 LIMIT_SENTENCE, amt, any_word, c, cents_of, clean_proposal, days_between, dec,
                                 drafts_listing, first_that_applies, flat, found, join, long_date, long_time, looked_for,
                                 measure, minutes_between, money, money_c, pct_c, pct_words, plural, read_date,
                                 received_only, standings_sentence, two, upper, months_before, first_upper)


# ------------------------------------------------------------------ words of the area file
PRQ_DRAFTS = {"check_drafts": "requisition_checks"}
RFQ_DRAFTS = {"comparison_drafts": "quote_comparisons"}
SSR_DRAFTS = {"check_drafts": "sole_source_checks"}
POC_DRAFTS = {"review_drafts": "po_change_reviews"}

PRQ_MARK = Literal["met", "within", "not met", "over", "control point", "nothing found", "does not apply", "disagree",
                   "rules silent"]
PRQ_READY = "for the approver, ready to approve"
PRQ_BACK = "back to the requester for corrections"
PRQ_CONTROL = "for the approver, a control point first"
PRQ_DISAGREE = "for the approver, the records disagree"
PRQ_SILENT = "for the approver, the rules do not cover it"
PRQ_PROPOSAL = Literal["for the approver, ready to approve", "back to the requester for corrections",
                       "for the approver, a control point first", "for the approver, the records disagree",
                       "for the approver, the rules do not cover it"]

RFQ_MARK = Literal["scored", "highest score", "recommended", "not compliant", "control point", "reached", "not reached",
                   "disagree", "rules silent"]
RFQ_AWARD = "for the category manager to approve, an award is drafted"
RFQ_FEW = "back to the buyer, too few compliant quotes"
RFQ_CONTROL = "for the category manager, a control point first"
RFQ_DISAGREE = "for the category manager, the records disagree"
RFQ_SILENT = "for the category manager, the rules do not cover it"
RFQ_PROPOSAL = Literal["for the category manager to approve, an award is drafted", "back to the buyer, too few compliant quotes",
                       "for the category manager, a control point first", "for the category manager, the records disagree",
                       "for the category manager, the rules do not cover it"]

SSR_MARK = Literal["met", "not met", "over the limit", "control point", "nothing found", "does not apply", "disagree",
                   "rules silent"]
SSR_COMPLETE = "for the category manager, the justification is complete"
SSR_EVIDENCE = "back to the requester for evidence"
SSR_RFQ = "to the buyer for a request for quotation"
SSR_CONTROL = "for the category manager, a control point first"
SSR_DISAGREE = "for the category manager, the records disagree"
SSR_SILENT = "for the category manager, the rules do not cover it"
SSR_PROPOSAL = Literal["for the category manager, the justification is complete", "back to the requester for evidence",
                       "to the buyer for a request for quotation", "for the category manager, a control point first",
                       "for the category manager, the records disagree", "for the category manager, the rules do not cover it"]

POC_MARK = Literal["met", "not met", "within the threshold", "re-approval needed", "control point", "nothing found",
                   "does not apply", "disagree", "rules silent"]
POC_WITHIN = "for the buyer, within the buyer's authority"
POC_REAPPROVE = "for the approver, re-approval needed"
POC_BACK = "back to the requester for corrections"
POC_CONTROL = "for the buyer, a control point first"
POC_DISAGREE = "for the buyer, the records disagree"
POC_SILENT = "for the buyer, the rules do not cover it"
POC_PROPOSAL = Literal["for the buyer, within the buyer's authority", "for the approver, re-approval needed",
                       "back to the requester for corrections", "for the buyer, a control point first",
                       "for the buyer, the records disagree", "for the buyer, the rules do not cover it"]

PO_KIND = "purchase orders"
SPLIT_LIMIT = 500000          # USD 5,000.00 in cents (PU-4, PU-7)
THREE_QUOTES_LIMIT = 2500000  # USD 25,000.00 in cents (PU-4)
SPLIT_DAYS = 14
SOLE_LIMIT = 10000000         # USD 100,000.00 (SS-4, SS-6)
URGENT_LIMIT = 2500000        # USD 25,000.00 (SS-4)
LETTER_DAYS = 365
INCIDENT_DAYS = 10
CHANGE_PERCENT = 10           # CO-3
CHANGE_AMOUNT = 1000000       # USD 10,000.00 in cents (CO-3)
REASONS = ("sole maker or rights", "fit with equipment installed", "urgent need", "continuation of work under way")
RULES_HOLD_NOTHING = "the rules hold nothing on it"


# ------------------------------------------------------------------ request bodies
class RequisitionRow(ForgivingModel):
    line_or_check: NeededText = Field(..., min_length=1, description=(
        "The line or check the row is about: Line 1, Line 2 and so on, then Budget, Quotes, Approver's limit, Approver, "
        "Split check, Supplier. Never a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with amounts and dates as the system gave them. Where nothing was found, say "
        "so in plain words."))
    rule: str = Field("-", description="The rule, PU-1 to PU-9. A hyphen when there is none.")
    mark: PRQ_MARK = Field(..., description=(
        "One of: met, within, not met, over, control point, nothing found, does not apply, disagree, rules silent."))
    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, PRQ_MARK.__args__)


class RequisitionCheck(ForgivingModel):
    rows: list[RequisitionRow] = Field(..., min_length=1, description=(
        "One row for each line of the requisition, then one each for the budget, the quotes, the approver's limit, the "
        "approver, the split check and the supplier."))
    proposal: PRQ_PROPOSAL = Field(..., description=(
        "The first that applies: for the approver, the rules do not cover it; for the approver, the records disagree; for "
        "the approver, a control point first; back to the requester for corrections; for the approver, ready to approve. "
        "Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the approver. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")
    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PRQ_PROPOSAL.__args__)


class QuoteRow(ForgivingModel):
    quote_or_check: NeededText = Field(..., min_length=1, description=(
        "The quote the row is about, named by the supplier and the quote (Lowmoor Metals, QTE-7803), in the order "
        "received; the last row is Required number. Never a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with times, totals and scores as the system gave them. Where nothing was "
        "found, say so in plain words."))
    rule: str = Field("-", description="The rule, SO-1 to SO-9. A hyphen when there is none.")
    mark: RFQ_MARK = Field(..., description=(
        "One of: scored, highest score, recommended, not compliant, control point, reached, not reached, disagree, rules "
        "silent."))
    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, RFQ_MARK.__args__)


class QuoteComparison(ForgivingModel):
    rows: list[QuoteRow] = Field(..., min_length=1, description=(
        "One row for each quote received, in the order received, then one for the required number."))
    proposal: RFQ_PROPOSAL = Field(..., description=(
        "The first that applies: for the category manager, the rules do not cover it; for the category manager, the records "
        "disagree; for the category manager, a control point first; back to the buyer, too few compliant quotes; for the "
        "category manager to approve, an award is drafted. Send the words without the word Proposal in front."))
    award_quote_id: str = Field("", description=(
        "Only when the proposal is the award: the quote recommended, for example QTE-7803. It is needed then. Leave it "
        "empty otherwise."))
    award_notice: str = Field("", description=(
        "Only when the proposal is the award: the award notice to the supplier, as written under the heading The award "
        "notice. It is needed then. Leave it empty otherwise."))
    summary: str = Field("", description="The few lines of summary for the category manager. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")
    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, RFQ_PROPOSAL.__args__)


class AwardBody(ForgivingModel):
    awarded_by: str = Field("", description=(
        "The name of the category manager of the request who approved the award, for example Imelda Garrow, or the "
        "employee id. Any other name, or none, is refused with 409 and nothing is recorded."))
    draft_version: int | None = Field(None, description="The version of the saved draft to record. Leave it out for the latest.")


class SoleSourceRow(ForgivingModel):
    check: NeededText = Field(..., min_length=1, description=(
        "The check the row is about, in this order: Reason, Evidence, Market check, Value, Independence, Earlier sole "
        "sources, Supplier. Never a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with amounts, days and dates as the system gave them. Where nothing was "
        "found, say so in plain words."))
    rule: str = Field("-", description="The rule, SS-1 to SS-9. A hyphen when there is none.")
    mark: SSR_MARK = Field(..., description=(
        "One of: met, not met, over the limit, control point, nothing found, does not apply, disagree, rules silent."))
    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, SSR_MARK.__args__)


class SoleSourceCheck(ForgivingModel):
    rows: list[SoleSourceRow] = Field(..., min_length=1, description=(
        "One row each for the reason, the evidence, the market check, the value, the independence check, the earlier sole "
        "sources and the supplier."))
    proposal: SSR_PROPOSAL = Field(..., description=(
        "The first that applies: for the category manager, the rules do not cover it; for the category manager, the records "
        "disagree; for the category manager, a control point first; to the buyer for a request for quotation; back to the "
        "requester for evidence; for the category manager, the justification is complete. Send the words without the word "
        "Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the category manager. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")
    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, SSR_PROPOSAL.__args__)


class ChangeRow(ForgivingModel):
    line_or_check: NeededText = Field(..., min_length=1, description=(
        "The line or check the row is about: each line changed (Line 1, Line 2), then Cumulative change, Re-approval, Who "
        "decides, Award, Contract price. Never a hyphen."))
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with quantities, amounts and percentages as the system gave them. Where "
        "nothing was found, say so in plain words."))
    rule: str = Field("-", description="The rule, CO-1 to CO-9. A hyphen when there is none.")
    mark: POC_MARK = Field(..., description=(
        "One of: met, not met, within the threshold, re-approval needed, control point, nothing found, does not apply, "
        "disagree, rules silent."))
    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, POC_MARK.__args__)


class ChangeReview(ForgivingModel):
    rows: list[ChangeRow] = Field(..., min_length=1, description=(
        "One row for each line changed, then one each for the cumulative change, the re-approval, who decides, the award "
        "check and the contract price check."))
    proposal: POC_PROPOSAL = Field(..., description=(
        "The first that applies: for the buyer, the rules do not cover it; for the buyer, the records disagree; for the "
        "buyer, a control point first; back to the requester for corrections; for the approver, re-approval needed; for "
        "the buyer, within the buyer's authority. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the buyer. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")
    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, POC_PROPOSAL.__args__)


# ------------------------------------------------------------------ small helpers
def vname(d: dict, vendor_id) -> str:
    return named(d, vendor_id) if vendor_id else "no supplier named"


def supplier_known(d: dict, vendor_id) -> tuple[bool, str]:
    """A vendor in the register, or a prospective supplier whose onboarding check is passed (group 2's records)."""
    if vendor_of(d, vendor_id):
        return True, f"{named(d, vendor_id)} is a vendor in the register."
    passed = [x for x in d.get("pc_onboarding_checks", {}).values()
              if x.get("supplier_id") == vendor_id and str(x.get("state", "")).lower() == "passed"]
    if passed:
        return True, f"{vendor_id} is a prospective supplier whose onboarding check {passed[0]['id']} is passed."
    return False, f"{vendor_id or 'The supplier'} is not a vendor in the register and holds no passed onboarding check."


def is_buyer(d: dict, employee_id) -> bool:
    return (employee_of(d, employee_id) or {}).get("title") == "buyer"


def is_person(d: dict, employee_id, text) -> bool:
    """Whether a name or an id given is this employee."""
    emp = employee_of(d, employee_id) or {}
    t = flat(text)
    return bool(t) and t in (flat(emp.get("name")), flat(emp.get("id")))


def units(quantity, unit: str) -> str:
    """40 drums, 1 drum, 40 users a month."""
    head, _, rest = str(unit).partition(" ")
    if quantity != 1 and not head.endswith("s"):
        head += "es" if head.endswith(("x", "ch", "sh")) else "s"
    return f"{quantity:,} {head}" + (f" {rest}" if rest else "")


def proposal_rows(rows, order, otherwise) -> str:
    return first_that_applies([r["standing"] for r in rows], order, otherwise)


# ================================================================== agent 1: purchase requisition check
def req_total(lines_out, way: str) -> int:
    return sum(x["value_term" if way == "term" else "value_one_period"] for x in lines_out)


def requisition_check(d: dict, rq: dict) -> dict:
    cat, cpl = d.get("pc_catalogue_items", {}), d.get("pc_contract_price_lines", {})
    submitted = rq["submitted_at"][:10]
    rows, lines_out = [], []
    recurring = any(ln.get("recurring") for ln in rq["lines"])
    for ln in rq["lines"]:
        qty, price = ln["quantity"], ln["unit_price"]
        rec = ln.get("recurring")
        one = cents_of(qty, price)
        term = one * (rec.get("term_months") or 1) if rec else one
        held = []
        if ln.get("catalogue_item_id") in cat:
            held.append(("catalogue price", cat[ln["catalogue_item_id"]]))
        if ln.get("contract_price_line_id") in cpl:
            held.append(("contract price", cpl[ln["contract_price_line_id"]]))
        for x in cat.values():
            if flat(x.get("item")) == flat(ln["item"]) and x["id"] not in [h[1]["id"] for h in held]:
                held.append(("catalogue price", x))
        for x in cpl.values():
            if (flat(x.get("item")) == flat(ln["item"]) and x["id"] not in [h[1]["id"] for h in held]
                    and str(x.get("valid_from") or "") <= submitted <= str(x.get("valid_to") or "9999")):
                held.append(("contract price", x))
        by_record = []
        for kind, x in held:
            diff = c(price) - c(x["price"])
            by_record.append({"record_id": x["id"], "kind": kind, "contract_id": x.get("contract_id"),
                              "price": x["price"], "difference_a_unit": amt(diff),
                              "difference_percent": pct_c(diff, c(x["price"])),
                              "difference_on_the_line": amt(cents_of(qty, amt(diff))), "met": diff <= 0,
                              "supplier_id": x.get("vendor_id")})
        contract = [b for b in by_record if b["kind"] == "contract price"]
        contract_supplier = all(b["supplier_id"] == rq.get("supplier_id") for b in contract) if contract else None
        named_ids = [i for i in (ln.get("catalogue_item_id"), ln.get("contract_price_line_id")) if i]
        not_held = [i for i in named_ids if i not in cat and i not in cpl]
        label = f"Line {ln['line']}, {ln['item']}"
        what = f"{units(ln['quantity'], ln['unit'])} at {money(price)}" + (f" ({', '.join(named_ids)})" if named_ids else "")
        out = {"line": ln["line"], "item": ln["item"], "value_one_period": one, "value_term": term,
               "priced_by_quote": not by_record, "by_record": by_record, "from_the_contracts_supplier": contract_supplier}
        lines_out.append(out)
        if rec:
            rows.append(measure(label, "PU-9", "rules silent",
                                f"{what}: a charge by the {rec['period']} for {rec['term_months']} months; the rules hold "
                                f"nothing on whether one period or the whole term counts. One {rec['period']} "
                                f"{money_c(one)}; the term {money_c(term)}.", "the requisition",
                                one_period=amt(one), term=amt(term), term_months=rec["term_months"]))
            continue
        if not by_record:
            rows.append(measure(label, "PU-1", "does not apply",
                                f"{what}, {money_c(one)}: no catalogue item or contract price line is held for the item"
                                + (f" ({', '.join(not_held)} is not held)" if not_held else "")
                                + ", so it is priced by quote.", "the requisition and the catalogue", line_value=amt(one)))
            continue
        parts = []
        for b in by_record:
            under = f" under {b['contract_id']}" if b.get("contract_id") else ""
            diff_c = c(b["difference_a_unit"])
            if diff_c == 0:
                parts.append(f"by {b['record_id']}{under} the {b['kind']} {money(b['price'])}, equal, met")
            elif diff_c < 0:
                parts.append(f"by {b['record_id']}{under} the {b['kind']} {money(b['price'])}: {money_c(-diff_c)} a unit "
                             "below, met")
            else:
                parts.append(f"by {b['record_id']}{under} the {b['kind']} {money(b['price'])}: {money_c(diff_c)} a unit "
                             f"above, {pct_words(b['difference_percent'])}, {money(b['difference_on_the_line'])} on the "
                             "line, not met")
        results = {b["met"] for b in by_record}
        if contract_supplier is False:
            mark = "not met"
        elif results == {True}:
            mark = "met"
        elif results == {False}:
            mark = "not met"
        else:
            mark = "disagree"
        sup = ""
        if contract:
            sup = ("; from the contract's supplier " + named(d, contract[0]["supplier_id"]) + " (PU-2 met)"
                   if contract_supplier else
                   f"; the contract's supplier is {named(d, contract[0]['supplier_id'])}, not the supplier proposed "
                   f"{vname(d, rq.get('supplier_id'))} (PU-2 not met)")
        tail = "; each after its record, neither chosen" if mark == "disagree" else ""
        rows.append(measure(label, "PU-1, PU-2", mark, f"{what}, {money_c(one)}: " + "; ".join(parts) + sup + tail + ".",
                            "the requisition, the catalogue and the contract price lines", line_value=amt(one),
                            by_record=by_record, from_the_contracts_supplier=contract_supplier))
    ways = ["one period", "term"] if recurring else ["one period"]
    totals = {w: req_total(lines_out, w) for w in ways}

    def label_of(w):
        return {"one period": "by the month", "term": "by the term"}[w] if recurring else ""

    # PU-3 budget
    cc = rq["cost_centre_id"]
    bid = f"PB-{cc}-{submitted[:4]}"
    b = d.get("pc_budgets", {}).get(bid)
    budget_facts = {}
    if b is None:
        rows.append(measure("Budget", "PU-3", "nothing found", f"No purchasing budget {bid} is held for {cc}.", "the budgets"))
        left = None
    else:
        left = c(b["budget"]) - c(b["committed"]) - c(b["spent"])
        res = {}
        for w in ways:
            t = totals[w]
            res[w] = {"total": amt(t), "within": t <= left, "left_after": amt(left - t) if t <= left else None,
                      "amount_over": amt(t - left) if t > left else None, "exactly_the_budget_left": t == left}
        budget_facts = {"budget_id": bid, "budget": b["budget"], "committed": b["committed"], "spent": b["spent"],
                        "left_before": amt(left), "by_way": res}

        def btext(w):
            r = res[w]
            pre = f"{label_of(w)} " if recurring else ""
            if r["within"]:
                return (f"{pre}within, {money(r['left_after'])} after"
                        + (", exactly the budget left, which is within" if r["exactly_the_budget_left"] else ""))
            return f"{pre}over by {money(r['amount_over'])}"
        outcomes = {res[w]["within"] for w in ways}
        mark = ("within" if outcomes == {True} else "over") if len(outcomes) == 1 else "rules silent"
        rows.append(measure("Budget", "PU-3", mark,
                            f"{bid}: budget {money(b['budget'])}, committed {money(b['committed'])}, spent "
                            f"{money(b['spent'])}; {money_c(left)} left before the requisition; "
                            + "; ".join(btext(w) for w in ways) + ".", "the purchasing budget", **budget_facts))
    # PU-4 quotes
    quotes_held = len(rq.get("quotes", []))
    quote_facts = {}

    def need(amount):
        if amount <= 0:
            return 0
        if amount <= SPLIT_LIMIT:
            return 1
        if amount <= THREE_QUOTES_LIMIT:
            return 3
        return None  # a request for quotation
    by_quote = {w: sum((x["value_term"] if w == "term" else x["value_one_period"]) for x in lines_out if x["priced_by_quote"])
                for w in ways}
    q_out = {}
    for w in ways:
        n = need(by_quote[w])
        q_out[w] = {"priced_by_quote": amt(by_quote[w]), "quotes_needed": n, "quotes_held": quotes_held,
                    "request_for_quotation_needed": n is None,
                    "met": (n is not None and quotes_held >= n)}
    quote_facts = {"by_way": q_out, "quotes_attached": rq.get("quotes", [])}
    if all(by_quote[w] == 0 for w in ways):
        rows.append(measure("Quotes", "PU-4", "does not apply",
                            "Every line is priced from the catalogue or a contract; no quote is needed.", "the requisition",
                            **quote_facts))
    else:
        def qtext(w):
            r = q_out[w]
            pre = f"{label_of(w)} " if recurring else ""
            if r["quotes_needed"] is None:
                return (f"{pre}{money(r['priced_by_quote'])} priced by quote is above USD 25,000.00 and needs a request "
                        f"for quotation run by a buyer; {plural(quotes_held, 'quote')} held, not met")
            return (f"{pre}{money(r['priced_by_quote'])} priced by quote needs {plural(r['quotes_needed'], 'quote')}; "
                    f"{quotes_held} held, {'met' if r['met'] else 'not met'}")
        outcomes = {q_out[w]["met"] for w in ways}
        mark = ("met" if outcomes == {True} else "not met") if len(outcomes) == 1 else "rules silent"
        refs = "; ".join(f"{q['reference']} from {named(d, q['supplier_id'])}, dated {long_date(q['dated'])}"
                         for q in rq.get("quotes", [])) or "none"
        rows.append(measure("Quotes", "PU-4", mark, "; ".join(qtext(w) for w in ways) + f". Quotes attached: {refs}.",
                            "the requisition", **quote_facts))
    # PU-5 approver's limit
    lim = approver_limit(d, rq["approver_id"], PO_KIND, submitted)
    lim_out = {}
    for w in ways:
        t = totals[w]
        ok = covers(lim, amt(t))
        lim_out[w] = {"total": amt(t), "covered": ok,
                      "amount_over": None if ok or lim.get("no_upper_limit") else amt(t - c(lim.get("up_to") or 0))}
    up = "no upper limit" if lim.get("no_upper_limit") else money(lim.get("up_to"))

    def ltext(w):
        r = lim_out[w]
        pre = f"{label_of(w)} " if recurring else ""
        return (f"{pre}{money(r['total'])} against {up}, {'met' if r['covered'] else 'over by ' + money(r['amount_over'])}")
    outcomes = {lim_out[w]["covered"] for w in ways}
    mark = ("met" if outcomes == {True} else "over") if len(outcomes) == 1 else "rules silent"
    rows.append(measure("Approver's limit", "PU-5", mark,
                        f"{named(d, rq['approver_id'])} holds {lim.get('limit_id') or 'no limit'} for purchase orders on "
                        f"{long_date(submitted)}: " + "; ".join(ltext(w) for w in ways) + ".", "the approval matrix",
                        limit=lim, by_way=lim_out))
    # PU-6 approver
    requester = employee_of(d, rq["requester_id"]) or {}
    line_ids = [m["id"] for m in management_line(d, rq["requester_id"])]
    same = rq["approver_id"] == rq["requester_id"]
    in_line = rq["approver_id"] in line_ids
    manager = requester.get("manager_id")
    if same:
        rows.append(measure("Approver", "PU-6", "control point",
                            f"The approver named, {named(d, rq['approver_id'])}, is the requester; the manager in the "
                            f"register is {named(d, manager)}. The row names the records and no motive.",
                            "the requisition and the register", approver_is_requester=True, manager_id=manager))
    elif not in_line:
        rows.append(measure("Approver", "PU-6", "control point",
                            f"The approver named, {named(d, rq['approver_id'])}, is not in the requester's management line "
                            f"({join(named(d, x) for x in line_ids)}). The row names the records and no motive.",
                            "the requisition and the register", approver_in_management_line=False))
    else:
        rel = "the manager" if rq["approver_id"] == manager else "in the management line above the manager"
        rows.append(measure("Approver", "PU-6", "met",
                            f"{named(d, rq['approver_id'])} is {rel} of {named(d, rq['requester_id'])}, not the requester.",
                            "the requisition and the register", approver_is_requester=False, approver_in_management_line=True))
    # PU-7 split check
    others = []
    for r in d.get("pc_requisitions", {}).values():
        if (r["id"] != rq["id"] and r.get("cost_centre_id") == cc and rq.get("supplier_id")
                and r.get("supplier_id") == rq.get("supplier_id") and r.get("state") not in ("cancelled", "declined")):
            gap = days_between(r["submitted_at"], submitted)
            if 0 <= gap <= SPLIT_DAYS - 1:
                t = sum(cents_of(x["quantity"], x["unit_price"]) for x in r["lines"])
                others.append({"id": r["id"], "total": amt(t), "state": r.get("state"),
                               "submitted_on": r["submitted_at"][:10], "days_apart": gap})
    this_total = totals["one period"]
    group = [{"id": rq["id"], "total": amt(this_total), "state": "this requisition", "submitted_on": submitted,
              "days_apart": 0}] + sorted(others, key=lambda x: x["submitted_on"], reverse=True)
    together = sum(c(x["total"]) for x in group)
    split = len(group) >= 2 and all(c(x["total"]) <= SPLIT_LIMIT for x in group) and together > SPLIT_LIMIT
    split_facts = {"requisitions": group, "together": amt(together), "split": split}
    if not others:
        rows.append(measure("Split check", "PU-7", "nothing found",
                            f"No other requisition from {cc} to {vname(d, rq.get('supplier_id'))} was submitted in the 14 "
                            f"days up to {long_date(submitted)}.", "the requisitions", **split_facts))
    else:
        listed = " and ".join(f"{x['id']} {money(x['total'])} (submitted {long_date(x['submitted_on'])}, {x['state']})"
                              for x in group)
        apart = max(x["days_apart"] for x in group)
        if split:
            rows.append(measure("Split check", "PU-7", "control point",
                                f"{listed}: same cost centre {cc} and supplier {rq['supplier_id']}, {plural(apart, 'day')} "
                                f"apart, each at or under USD 5,000.00, together {money_c(together)}, "
                                f"{money_c(together - SPLIT_LIMIT)} above USD 5,000.00. The row names the records and no "
                                "motive.", "the requisitions", **split_facts))
        else:
            rows.append(measure("Split check", "PU-7", "met",
                                f"{listed}: together {money_c(together)}; not a split requisition under PU-7.",
                                "the requisitions", **split_facts))
    # PU-8 supplier
    proposed = rq.get("supplier_id")
    ok = bool(vendor_of(d, proposed))
    rows.append(measure("Supplier", "PU-8", "met" if ok else "not met" if proposed else "does not apply",
                        f"{named(d, proposed)} is a vendor in the register." if ok else
                        "No supplier is proposed on the requisition." if not proposed else
                        f"{proposed} is not a vendor in the register; it goes to the supplier "
                        "desk before a purchase order is raised.", "the register"))
    proposal = proposal_rows(rows, [(("rules silent",), PRQ_SILENT), (("disagree",), PRQ_DISAGREE),
                                    (("control point",), PRQ_CONTROL), (("not met", "over"), PRQ_BACK)], PRQ_READY)
    return {"rows": rows, "proposal": proposal, "lines": lines_out, "totals": {w: amt(t) for w, t in totals.items()},
            "budget": budget_facts, "quotes": quote_facts, "split": split_facts, "recurring": recurring}


# ================================================================== agent 2: quote comparison
def rfq_quotes(d: dict, rid: str) -> list[dict]:
    return sorted((q for q in d.get("pc_quotes", {}).values() if q.get("rfq_id") == rid), key=lambda q: q["received_at"])


def quote_misses(r: dict, q: dict) -> list[str]:
    misses = []
    by_line = {x["line"]: x for x in q.get("lines", [])}
    for ln in r["lines"]:
        got = by_line.get(ln["line"])
        if got is None:
            misses.append(f"line {ln['line']} ({ln['item']}) is not quoted")
        elif dec(got["quantity"]) < dec(ln["quantity"]):
            misses.append(f"line {ln['line']}: {got['quantity']:,} {ln['unit']}s quoted against {ln['quantity']:,}")
    for req in r.get("mandatory_requirements", []):
        if not q.get("requirements_met", {}).get(req, False):
            misses.append(f"the mandatory requirement '{req}' is not met")
    return misses


def score_set(r: dict, pool: list[dict], totals: dict) -> list[dict]:
    """SO-4 to SO-6 over the quotes of the pool, each at the total given. Ranked by weighted score, a tie to the lower total."""
    if not pool:
        return []
    lowest = min(totals[q["id"]] for q in pool)
    leads = [q["lead_time_days"] for q in pool if q.get("lead_time_days")]
    shortest = min(leads) if leads else None
    out = []
    for q in pool:
        scores, weighted = {}, dec(0)
        for crit in r["criteria"]:
            k, w = crit["criterion"], crit["weight"]
            if k == "price":
                s = dec(lowest) / dec(totals[q["id"]]) * 100
            elif k == "delivery":
                s = dec(shortest) / dec(q["lead_time_days"]) * 100 if shortest and q.get("lead_time_days") else dec(0)
            else:
                s = dec(q.get("panel_scores", {}).get(k, 0))
            s = dec(two(s))
            scores[k] = float(s)
            weighted += s * dec(w) / 100
        out.append({"quote_id": q["id"], "vendor_id": q["vendor_id"], "total": amt(totals[q["id"]]), "scores": scores,
                    "weighted": two(weighted)})
    out.sort(key=lambda x: (-dec(x["weighted"]), c(x["total"])))
    return out


def comparison(d: dict, r: dict) -> dict:
    quotes = rfq_quotes(d, r["id"])
    closes = r["closes_at"]
    needed = r.get("compliant_quotes_needed") or 3
    info = {}
    pool = []
    for q in quotes:
        in_time = q["received_at"] <= closes
        misses = quote_misses(r, q)
        known, known_text = supplier_known(d, q["vendor_id"])
        info[q["id"]] = {"quote_id": q["id"], "vendor_id": q["vendor_id"], "in_time": in_time,
                         "exactly_at_the_closing_time": q["received_at"] == closes,
                         "minutes_after_the_closing_time": None if in_time else minutes_between(closes, q["received_at"]),
                         "compliant": not misses, "misses": misses, "supplier_held": known, "supplier_sentence": known_text}
        if in_time and not misses and known:
            pool.append(q)
    silent_q = [q for q in pool if q.get("price_basis", "fixed") != "fixed" or q.get("offers_another_item")]
    disagree_q = [q for q in pool if len({c(x["total"]) for x in q.get("records", [])}) > 1]
    base = {q["id"]: c(q["total"]) for q in pool}
    if silent_q:
        ids = join(q["id"] for q in silent_q)
        scenarios = [(f"with {ids} at its price today", pool, base),
                     (f"without {ids}", [q for q in pool if q not in silent_q], base)]
        kind = "rules silent"
    elif disagree_q:
        n = max(len(q["records"]) for q in disagree_q)
        scenarios = []
        for i in range(n):
            tot = dict(base)
            names = []
            for q in disagree_q:
                rec = q["records"][min(i, len(q["records"]) - 1)]
                tot[q["id"]] = c(rec["total"])
                names.append(rec["record"])
            scenarios.append((f"by {join(sorted(set(names)))}", pool, tot))
        kind = "disagree"
    else:
        scenarios = [("", pool, base)]
        kind = None
    worked = []
    for label, sub, tot in scenarios:
        ranked = score_set(r, sub, tot)
        lowest = min((tot[q["id"]] for q in sub), default=None)
        leads = [q["lead_time_days"] for q in sub if q.get("lead_time_days")]
        worked.append({"way": label or "as held", "ranked": ranked, "highest": ranked[0] if ranked else None,
                       "lowest_compliant_price_in_time": amt(lowest) if lowest is not None else None,
                       "shortest_lead_time_days": min(leads) if leads else None,
                       "compliant_in_time": len(sub), "needed": needed, "reached": len(sub) >= needed})
    main = worked[0]
    late = [q for q in quotes if not info[q["id"]]["in_time"]]
    marks = []
    if silent_q:
        proposal = RFQ_SILENT
    elif disagree_q:
        proposal = RFQ_DISAGREE
    elif late:
        proposal = RFQ_CONTROL
    elif not main["reached"]:
        proposal = RFQ_FEW
    else:
        proposal = RFQ_AWARD
    rows = []
    best_id = main["highest"]["quote_id"] if main["highest"] and len(worked) == 1 else None
    for q in quotes:
        i = info[q["id"]]
        who = f"{(vendor_of(d, q['vendor_id']) or {}).get('name', q['vendor_id'])}, {q['id']}"
        got = f"received {long_time(q['received_at'])}, {money(q['total'])}"
        if q.get("lead_time_days"):
            got += f", {plural(q['lead_time_days'], 'day')}"
        if not i["in_time"]:
            low = main["lowest_compliant_price_in_time"]
            rel = ""
            if low is not None:
                diff = c(q["total"]) - c(low)
                rel = (f", {money_c(abs(diff))} {'below' if diff < 0 else 'above'} the lowest compliant quote in time "
                       f"({money(low)})" if diff else ", equal to the lowest compliant quote in time")
            rows.append(measure(who, "SO-1", "control point",
                                f"Received {long_time(q['received_at'])}, {i['minutes_after_the_closing_time']} minutes after "
                                f"the closing time of {long_time(closes)}, {money(q['total'])}{rel}; not scored. The row "
                                "names the record and no person or motive.", "the quote", **i))
            continue
        if i["misses"]:
            rows.append(measure(who, "SO-2", "not compliant", f"{first_upper(got)}: {'; '.join(i['misses'])}; not scored.",
                                "the quote", **i))
            continue
        if not i["supplier_held"]:
            rows.append(measure(who, "SO-7", "not compliant", f"{first_upper(got)}: {i['supplier_sentence']} Not scored.",
                                "the quote and the register", **i))
            continue
        per_way = []
        for w in worked:
            hit = next((x for x in w["ranked"] if x["quote_id"] == q["id"]), None)
            if hit is None:
                per_way.append(f"{w['way']}: left out")
                continue
            sc = ", ".join(f"{k} {v:.2f}" if k in ("price", "delivery") else f"{k} {v:g}" for k, v in hit["scores"].items())
            top = ", the highest" if w["highest"] and w["highest"]["quote_id"] == q["id"] and len(worked) > 1 else ""
            per_way.append((f"{w['way']}: " if len(worked) > 1 else "") + f"{sc}, weighted {hit['weighted']:.2f}{top}")
        exact = (", received exactly at the closing time, which is in time" if i["exactly_at_the_closing_time"] else "")
        text = f"{first_upper(got)}{exact}; " + "; ".join(per_way)
        if q in silent_q:
            mark, rule = "rules silent", "SO-9"
            text = (f"{first_upper(got)}: \"{q.get('price_terms')}\"; a price that may change after the award, and the "
                    f"rules hold nothing on scoring it. " + first_upper("; ".join(per_way)))
        elif q in disagree_q:
            mark, rule = "disagree", "SO-8"
            recs = "; ".join(f"by {x['record']} {money(x['total'])} ({money(x['unit_price'])} a unit)" for x in q["records"])
            text = f"Received {long_time(q['received_at'])}: {recs}; each after its record, neither chosen. " + first_upper("; ".join(per_way))
        elif q["id"] == best_id:
            mark, rule = ("recommended" if proposal == RFQ_AWARD else "highest score"), "SO-6"
            diff = c(q["total"]) - c(main["lowest_compliant_price_in_time"])
            text += (f"; {money_c(diff)} above the lowest compliant price" if diff > 0 else "; the lowest compliant price")
        else:
            mark, rule = "scored", "SO-4 to SO-6"
        rows.append(measure(who, rule, mark, text + ".", "the quote and the evaluation sheet", **i))
        marks.append(mark)
    reached = {w["reached"] for w in worked}
    if len(reached) == 1:
        rmark = "reached" if reached == {True} else "not reached"
    else:
        rmark = kind or "rules silent"
    exact = (", exactly the number" if len(worked) == 1 and main["compliant_in_time"] == needed else "")
    rtext = "; ".join((f"{w['way']}: " if len(worked) > 1 else "")
                      + f"{w['compliant_in_time']} of {needed} compliant quotes in time, "
                      + ("reached" if w["reached"] else "not reached") for w in worked)
    rows.append(measure("Required number", "SO-3", rmark, rtext + exact + ".", "the request and the quotes",
                        needed=needed, by_way=[{"way": w["way"], "count": w["compliant_in_time"], "reached": w["reached"]}
                                               for w in worked]))
    award = None
    if proposal == RFQ_AWARD and main["highest"]:
        q = d["pc_quotes"][main["highest"]["quote_id"]]
        ent = d.get("rg_entities", {}).get(r["entity_id"], {})
        ln = r["lines"][0]
        award = {"quote_id": q["id"], "vendor_id": q["vendor_id"], "vendor": (vendor_of(d, q["vendor_id"]) or {}).get("name"),
                 "total": q["total"], "received_on_written_out": long_date(q["received_at"]),
                 "lines": [{"item": x["item"], "quantity": x["quantity"], "unit": x["unit"],
                            "unit_price": next((y["unit_price"] for y in q["lines"] if y["line"] == x["line"]), None)}
                           for x in r["lines"]],
                 "quantity": ln["quantity"], "unit": ln["unit"], "unit_price": q["lines"][0]["unit_price"],
                 "lead_time_days": q.get("lead_time_days"), "mandatory_requirements": r.get("mandatory_requirements", []),
                 "from": f"{ent.get('name', r['entity_id'])}, {ent.get('town', '')}".strip(", "),
                 "category_manager": named(d, r["category_manager_id"])}
    return {"rows": rows, "proposal": proposal, "quotes": quotes, "info": info, "worked": worked, "pool": [q["id"] for q in pool],
            "award": award}


def closing_ahead(r: dict, today: str) -> bool:
    """A request whose closing date is after the company date is still open. The company keeps no clock, so a request
    closing on the company date counts as closed."""
    return r["closes_at"][:10] > today


# ================================================================== agent 3: sole-source justification check
def po_open_work(d: dict, po_id: str) -> tuple[bool | None, str]:
    po = d.get("ap_purchase_orders", {}).get(po_id)
    if not po:
        return None, f"{po_id} is not held"
    got: dict = {}
    for g in d.get("ap_goods_receipts", {}).values():
        if g.get("po_id") == po_id:
            for x in g.get("lines", []):
                got[x["po_line"]] = got.get(x["po_line"], 0) + x["quantity"]
    open_lines = [x for x in po["lines"] if got.get(x["line"], 0) < x["quantity"]]
    grs = sorted(g["id"] for g in d.get("ap_goods_receipts", {}).values() if g.get("po_id") == po_id)
    if open_lines:
        return True, f"{po_id} is open, with work not yet received in full"
    return False, f"{po_id} is received in full" + (f" by {join(grs)}" if grs else "")


def sole_source_check(d: dict, s: dict) -> dict:
    rows = []
    submitted = s["submitted_at"][:10]
    reason = s.get("reason_ticked")
    silent = reason not in REASONS
    urgent = reason == "urgent need"
    ev = s.get("evidence", [])
    ev_facts = []
    for e in ev:
        ev_facts.append({**e, "days_before_the_request": days_between(e["dated"], submitted) if e.get("dated") else None})
    # SS-1 / SS-9 reason
    if silent:
        rows.append(measure("Reason", "SS-9", "rules silent",
                            f"The reason given, \"{s['reason_given']}\", is not one of the four reasons of SS-1; the rules "
                            "hold nothing on it, and the evidence of SS-2 cannot be applied.", "the request"))
    else:
        given = s["reason_given"].rstrip(".")
        rows.append(measure("Reason", "SS-1", "met", f"{first_upper(reason)}: \"{given}\".", "the request"))
    # SS-2 evidence
    attached = "; ".join(f"{e['kind']} {e['reference']}" + (f", dated {long_date(e['dated'])}" if e.get("dated") else "")
                         for e in ev) or "none"
    if silent:
        rows.append(measure("Evidence", "SS-9", "does not apply",
                            f"Attached: {attached}. The evidence of SS-2 cannot be applied to this reason.", "the request",
                            evidence=ev_facts))
    elif reason == "sole maker or rights":
        letters = [e for e in ev_facts if e["kind"] == "maker's letter" and e["days_before_the_request"] is not None]
        good = [e for e in letters if 0 <= e["days_before_the_request"] <= LETTER_DAYS]
        if good:
            e = good[0]
            exact = (", exactly on the limit, which is within" if e["days_before_the_request"] == LETTER_DAYS else "")
            rows.append(measure("Evidence", "SS-2", "met",
                                f"The maker's letter {e['reference']}, dated {long_date(e['dated'])}, "
                                f"{plural(e['days_before_the_request'], 'day')} before the request{exact}: \"{e['states']}\"",
                                "the request", evidence=ev_facts))
        else:
            why = (f"the maker's letter {letters[0]['reference']} is {plural(letters[0]['days_before_the_request'], 'day')} "
                   "old, more than 365" if letters else "no maker's letter is held")
            rows.append(measure("Evidence", "SS-2", "not met", f"Attached: {attached}; {why}.", "the request",
                                evidence=ev_facts))
    elif reason == "fit with equipment installed":
        equipment = [e for e in ev if e["kind"] == "equipment list"]
        statement = [e for e in ev if e["kind"] == "maker's statement"]
        if equipment and statement:
            rows.append(measure("Evidence", "SS-2", "met",
                                f"The equipment is named ({equipment[0]['reference']}) and the maker's statement "
                                f"{statement[0]['reference']} says only those parts fit.", "the request", evidence=ev_facts))
        else:
            parts = []
            parts.append(f"the equipment is named ({equipment[0]['reference']}: {equipment[0]['states']})" if equipment
                         else "the equipment is not named")
            parts.append("the maker's statement that only those parts fit is held" if statement
                         else "the maker's statement that only those parts fit is not held")
            rows.append(measure("Evidence", "SS-2", "not met", first_upper("; ".join(parts)) + ".", "the request",
                                evidence=ev_facts))
    elif urgent:
        inc = [e for e in ev_facts if e["kind"] == "incident record" and e["days_before_the_request"] is not None]
        good = [e for e in inc if 0 <= e["days_before_the_request"] <= INCIDENT_DAYS]
        if good:
            e = good[0]
            exact = ", exactly on the limit, which is within" if e["days_before_the_request"] == INCIDENT_DAYS else ""
            rows.append(measure("Evidence", "SS-2", "met",
                                f"Incident record {e['reference']}, dated {long_date(e['dated'])}, "
                                f"{plural(e['days_before_the_request'], 'day')} before the request{exact}: \"{e['states']}\"",
                                "the request", evidence=ev_facts))
        else:
            why = (f"incident record {inc[0]['reference']} is {plural(inc[0]['days_before_the_request'], 'day')} before the "
                   "request, more than 10" if inc else "no incident record is held")
            rows.append(measure("Evidence", "SS-2", "not met", f"Attached: {attached}; {why}.", "the request",
                                evidence=ev_facts))
    else:  # continuation
        found_open, texts = False, []
        for e in ev:
            if e.get("po_id"):
                po = d.get("ap_purchase_orders", {}).get(e["po_id"], {})
                state, text = po_open_work(d, e["po_id"])
                same = po.get("vendor_id") == s["vendor_id"]
                texts.append(f"{text}" + ("" if same or not po else f"; it is with {named(d, po.get('vendor_id'))}"))
                found_open = found_open or (bool(state) and same)
            elif e.get("contract_id"):
                ctr = d.get("pc_contracts", {}).get(e["contract_id"], {})
                live = bool(ctr) and ctr.get("vendor_id") == s["vendor_id"] and str(ctr.get("ends_on", "")) >= submitted
                texts.append(f"{e['contract_id']} " + ("is open with the same supplier" if live else "is not open"))
                found_open = found_open or live
        if found_open:
            rows.append(measure("Evidence", "SS-2", "met", first_upper("; ".join(texts)) + ".", "the request and payables",
                                evidence=ev_facts))
        else:
            rows.append(measure("Evidence", "SS-2", "not met",
                                first_upper("; ".join(texts) or "no purchase order or contract is attached")
                                + "; no open order for work under way is held.", "the request and payables",
                                evidence=ev_facts))
    # SS-3 market check
    mc = s.get("market_check")
    mc_facts = {"held": bool(mc)}
    if urgent:
        rows.append(measure("Market check", "SS-3", "does not apply", "An urgent need needs no market check.",
                            "the request", **mc_facts))
    elif not mc:
        rows.append(measure("Market check", "SS-3", "not met", "No market check is recorded.", "the request", **mc_facts))
    else:
        asked = mc.get("asked", [])
        answered = [a for a in asked if str(a.get("answer", "")).strip()]
        buyer = is_buyer(d, mc.get("recorded_by"))
        ok = buyer and len(answered) >= 2 and len(asked) == len(answered) and bool(mc.get("recorded_on"))
        mc_facts.update(recorded_by=mc.get("recorded_by"), recorded_by_a_buyer=buyer, suppliers_asked=len(asked))
        listing = "; ".join(f"{a['supplier']}, {a['answer']}" for a in asked)
        rows.append(measure("Market check", "SS-3", "met" if ok else "not met",
                            f"Recorded by {named(d, mc.get('recorded_by'))} on {long_date(mc['recorded_on'])}: "
                            f"{plural(len(asked), 'supplier')} asked ({listing})"
                            + ("" if buyer else "; not recorded by a buyer")
                            + ("" if len(answered) >= 2 else "; fewer than two other suppliers with an answer") + ".",
                            "the request", **mc_facts))
    # SS-4 value, SS-8 two records
    limit = URGENT_LIMIT if urgent else SOLE_LIMIT
    vals = s.get("value_records") or [{"record": "the request form", "value": s["value"]}]
    distinct = {c(v["value"]) for v in vals}
    lim_words = "the urgent-need limit of USD 25,000.00" if urgent else "USD 100,000.00"

    def vtext(v):
        x = c(v["value"])
        if x <= limit:
            return f"{money_c(x)}, within {lim_words}" + (", exactly the limit" if x == limit else "")
        return f"{money_c(x)}, {money_c(x - limit)} over {lim_words}"
    value_facts = {"limit": amt(limit), "by_record": [{"record": v["record"], "value": v["value"],
                                                       "within": c(v["value"]) <= limit,
                                                       "amount_over": amt(max(c(v["value"]) - limit, 0))} for v in vals]}
    if len(distinct) > 1:
        rows.append(measure("Value", "SS-8", "disagree",
                            "; ".join(f"by {v['record']} {vtext(v)}" for v in vals) + "; each after its record, neither "
                            "chosen.", "the request and the quote attached", **value_facts))
    else:
        x = c(vals[0]["value"])
        if x <= limit:
            rows.append(measure("Value", "SS-4", "met", f"{first_upper(s['term'])}, {vtext(vals[0])}" +
                                (", which is within." if x == limit else "."), "the request", **value_facts))
        else:
            rows.append(measure("Value", "SS-4", "over the limit",
                                f"{first_upper(s['term'])}, {vtext(vals[0])}; the purchase goes to a request for quotation "
                                "under the SO rules.", "the request", **value_facts))
    # SS-5 independence
    req = s["requester_id"]
    points = []
    if mc and mc.get("recorded_by") == req:
        points.append(f"the market check was recorded by the requester {named(d, req)}")
    if s["category_manager_id"] == req:
        points.append(f"the requester {named(d, req)} is the category manager who decides")
    if points:
        rows.append(measure("Independence", "SS-5", "control point",
                            first_upper("; ".join(points)) + ". The row names the records and no motive.", "the request"))
    else:
        first = (f"Recorded by {named(d, mc['recorded_by'])}, not the requester" if mc else "No market check to weigh")
        rows.append(measure("Independence", "SS-5", "met",
                            f"{first}; the category manager {named(d, s['category_manager_id'])} is not the requester.",
                            "the request"))
    # SS-6 earlier sole sources
    since = months_before(submitted, 24)
    earlier = sorted(({"id": x["id"], "approved_on": x["approved_on"], "value": x["value"], "what": x.get("what")}
                      for x in d.get("pc_sole_source_requests", {}).values()
                      if x["id"] != s["id"] and x.get("vendor_id") == s["vendor_id"] and x.get("approved_on")
                      and since < x["approved_on"] <= submitted), key=lambda x: x["approved_on"])
    together = sum(c(x["value"]) for x in earlier) + c(vals[0]["value"])
    e_facts = {"earlier": earlier, "together": amt(together), "since": since}
    if not earlier:
        rows.append(measure("Earlier sole sources", "SS-6", "nothing found",
                            f"No sole source to {named(d, s['vendor_id'])} was approved in the 24 months up to the request.",
                            "the sole-source requests", **e_facts))
    else:
        listed = " and ".join(f"{x['id']} of {long_date(x['approved_on'])}, {money(x['value'])}" for x in earlier)
        if together > SOLE_LIMIT:
            rows.append(measure("Earlier sole sources", "SS-6", "control point",
                                f"{listed}; with this one {money_c(together)}, {money_c(together - SOLE_LIMIT)} above USD "
                                "100,000.00. The row names the records and no person or motive.", "the sole-source requests",
                                **e_facts))
        else:
            rows.append(measure("Earlier sole sources", "SS-6", "met",
                                f"{listed}; with this one {money_c(together)}, not above USD 100,000.00.",
                                "the sole-source requests", **e_facts))
    # SS-7 supplier
    known, text = supplier_known(d, s["vendor_id"])
    rows.append(measure("Supplier", "SS-7", "met" if known else "not met",
                        text if known else text + " It goes to the supplier desk first.", "the register"))
    proposal = proposal_rows(rows, [(("rules silent",), SSR_SILENT), (("disagree",), SSR_DISAGREE),
                                    (("control point",), SSR_CONTROL), (("over the limit",), SSR_RFQ),
                                    (("not met",), SSR_EVIDENCE)], SSR_COMPLETE)
    return {"rows": rows, "proposal": proposal, "evidence": ev_facts, "value": value_facts, "earlier": e_facts}


# ================================================================== agent 4: purchase order change review
def _take(parts: list, qty) -> None:
    """Take a quantity off the end of the priced parts of a line (the latest units first)."""
    left = dec(qty)
    while left > 0 and parts:
        q, p = parts[-1]
        if dec(q) <= left:
            left -= dec(q)
            parts.pop()
        else:
            parts[-1] = [float(dec(q) - left), p]
            left = dec(0)


def _qty(parts) -> float:
    return float(sum(dec(q) for q, _ in parts))


def _value(parts) -> int:
    return sum(cents_of(q, p) for q, p in parts)


def apply_change(lines: dict, ch: dict) -> None:
    k = ch.get("kind")
    ln = lines.get(ch.get("line"))
    if k == "quantity" and ln is not None:
        now = _qty(ln["parts"])
        delta = dec(ch["new_quantity"]) - dec(now)
        if delta > 0:
            last = ln["parts"][-1][1] if ln["parts"] else ln["unit_price"]
            ln["parts"].append([float(delta), last])
        elif delta < 0:
            _take(ln["parts"], -delta)
    elif k == "unit price" and ln is not None:
        q = ch.get("applies_to_quantity") or _qty(ln["parts"])
        _take(ln["parts"], q)
        ln["parts"].append([q, ch["new_unit_price"]])
    elif k == "new line":
        n = max(lines) + 1 if lines else 1
        lines[n] = {"line": n, "item": ch.get("item"), "unit_price": ch["unit_price"],
                    "parts": [[ch["quantity"], ch["unit_price"]]], "contract_price_line_id": ch.get("contract_price_line_id")}


def po_lines(po: dict) -> dict:
    return {x["line"]: {"line": x["line"], "item": x["item"], "unit_price": x["unit_price"],
                        "parts": [[x["quantity"], x["unit_price"]]], "contract_price_line_id": x.get("contract_price_line_id")}
            for x in po.get("lines", [])}


def total_of(lines: dict) -> int:
    return sum(_value(x["parts"]) for x in lines.values())


def parts_text(parts) -> str:
    return " and ".join(f"{q:,g} at {money(p)}" for q, p in parts)


def change_review(d: dict, ch: dict) -> dict:
    po = d.get("ap_purchase_orders", {}).get(ch["po_id"])
    rows = []
    if po is None:
        return {"rows": [measure("Order", "CO-1", "nothing found", f"The purchase order {ch['po_id']} is not held.",
                                 "payables")], "proposal": POC_BACK, "po": None}
    pid = po["id"]
    received: dict = {}
    for g in d.get("ap_goods_receipts", {}).values():
        if g.get("po_id") == pid:
            for x in g.get("lines", []):
                received[x["po_line"]] = received.get(x["po_line"], 0) + x["quantity"]
    invoiced: dict = {}
    invoices = [i for i in d.get("ap_invoices", {}).values() if i.get("po_id") == pid and i.get("kind", "invoice") == "invoice"]
    for i in invoices:
        for x in i.get("lines", []):
            if x.get("po_line"):
                invoiced[x["po_line"]] = invoiced.get(x["po_line"], 0) + x["quantity"]
    notes = [n for n in d.get("pc_delivery_notes", {}).values() if n.get("po_id") == pid]
    notes += [n for i in invoices for n in i.get("delivery_notes", [])]
    by_note: dict = {}
    for n in notes:
        for x in n.get("lines", []):
            by_note[x["po_line"]] = by_note.get(x["po_line"], 0) + x["quantity"]
    approved = sorted((x for x in d.get("pc_po_changes", {}).values()
                       if x.get("po_id") == pid and x["id"] != ch["id"] and x.get("state") == "approved"
                       and str(x.get("decided_on") or "") <= ch["requested_at"][:10]), key=lambda x: x.get("decided_on") or "")
    first = po_lines(po)
    first_total = total_of(first)
    before = po_lines(po)
    for a in approved:
        for x in a["changes"]:
            apply_change(before, x)
    before_total = total_of(before)
    after = po_lines(po)
    for a in approved:
        for x in a["changes"]:
            apply_change(after, x)
    cpl = d.get("pc_contract_price_lines", {})
    contract_rows = []
    silent = []
    line_facts = []
    for x in ch["changes"]:
        k = x.get("kind")
        n = x.get("line")
        if k in ("quantity", "unit price"):
            ln_before = before.get(n)
            if ln_before is None:
                rows.append(measure(f"Line {n}", "CO-1", "not met", f"Line {n} is not a line of {pid}.", "the order"))
                continue
            v_before = _value(ln_before["parts"])
            q_before = _qty(ln_before["parts"])
            apply_change(after, x)
            ln_after = after[n]
            v_after = _value(ln_after["parts"])
            got, billed = received.get(n, 0), invoiced.get(n, 0)
            note = by_note.get(n)
            two_records = note is not None and note != got
            label = f"Line {n}, {ln_before['item']}"
            facts = {"line": n, "value_before": amt(v_before), "value_after": amt(v_after), "quantity_before": q_before,
                     "quantity_after": _qty(ln_after["parts"]), "received_by_the_goods_receipts": got,
                     "received_by_the_delivery_notes": note, "invoiced": billed,
                     "not_yet_received": float(dec(q_before) - dec(got))}
            line_facts.append(facts)
            if k == "quantity":
                newq = x["new_quantity"]
                ok_gr = dec(newq) >= dec(got)
                if two_records:
                    ok_dn = dec(newq) >= dec(note)
                    rec_words = lambda ok, q, src, verb="received": (f"by {src}, {q:,} {verb}, {newq:,} is "
                                                    + (f"above it, met" if ok and newq != q else "equal to it, met" if ok
                                                       else f"{q - newq:,} below it, not met"))
                    rows.append(measure(label, "CO-4, CO-8", "disagree",
                                        f"Quantity {q_before:,g} to {newq:,}: "
                                        + rec_words(ok_gr, got, join(g['id'] for g in d.get('ap_goods_receipts', {}).values()
                                                                     if g.get('po_id') == pid))
                                        + "; " + rec_words(ok_dn, note, join(nn['id'] for nn in notes), "delivered")
                                        + f"; each after its record, neither chosen. {money_c(v_before)} to "
                                          f"{money_c(v_after)}.", "the order, the goods receipt and the delivery note",
                                        **facts))
                else:
                    rows.append(measure(label, "CO-4", "met" if ok_gr else "not met",
                                        f"Quantity {q_before:,g} to {newq:,}, "
                                        + (f"above the {got:,} received" if ok_gr and newq > got else
                                           f"equal to the {got:,} received" if ok_gr else
                                           f"below the {got:,} received; a return or a credit note is the route")
                                        + f"; {money_c(v_before)} to {money_c(v_after)}.", "the order and the receipts",
                                        **facts))
            else:
                applies = x.get("applies_to_quantity") or q_before
                open_qty = dec(q_before) - dec(max(got, billed))
                ok = dec(applies) <= open_qty
                cp = cpl.get(ln_before.get("contract_price_line_id") or "")
                if cp:
                    contract_rows.append((n, cp, x["new_unit_price"]))
                if ok:
                    rows.append(measure(label, "CO-4", "met",
                                        f"New unit price {money(x['new_unit_price'])} on the {applies:,g} not received; "
                                        f"{parts_text(ln_after['parts'])}, {money_c(v_before)} to {money_c(v_after)}; this "
                                        f"change {'up' if v_after >= v_before else 'down'} {money_c(abs(v_after - v_before))}.",
                                        "the order and the receipts", **facts))
                else:
                    rows.append(measure(label, "CO-4", "not met",
                                        f"New unit price {money(x['new_unit_price'])} on {applies:,g}, of which "
                                        f"{min(got, applies):,g} received and {min(billed, applies):,g} invoiced: a price "
                                        f"change on a quantity already received or invoiced; a return or a credit note is "
                                        f"the route. {money_c(v_before)} to {money_c(v_after)}.",
                                        "the order, the receipts and the invoices", **facts))
        elif k == "new line":
            apply_change(after, x)
            n2 = max(after)
            v = _value(after[n2]["parts"])
            rows.append(measure(f"New line {n2}, {x.get('item')}", "CO-1", "met",
                                f"{x['quantity']:,} at {money(x['unit_price'])}, {money_c(v)}.", "the change request"))
        elif k == "delivery date":
            rows.append(measure("Delivery date", "CO-2", "does not apply",
                                f"The delivery date of {x.get('what') or 'the line'} from {long_date(x['from_date'])} to "
                                f"{long_date(x['to_date'])}; a delivery date counts nothing in the change.",
                                "the change request"))
        else:
            silent.append(x)
            what = (f"move {x.get('what')}, {money(x.get('amount'))}, from {named(d, x.get('from_entity_id'))} to "
                    f"{named(d, x.get('to_entity_id'))}" if k == "entity" else f"a change of {k}")
            rows.append(measure("Change asked", "CO-9", "rules silent",
                                f"{what[0].upper()}{what[1:]}: a change of the {k}; the rules cover a change of unit price, "
                                "quantity, delivery date or a new line, and hold nothing on this.", "the change request"))
    after_total = total_of(after)
    diff = after_total - first_total
    pct = pct_c(diff, first_total)
    exact = diff > 0 and (diff * 100 == first_total * CHANGE_PERCENT or diff == CHANGE_AMOUNT)
    needed = diff > 0 and (diff * 100 > first_total * CHANGE_PERCENT or diff > CHANGE_AMOUNT)
    counted = (f"; {join(a['id'] for a in approved)} counted" if approved else "")
    either = " either way" if silent else ""
    if diff >= 0:
        cum = (f"{money_c(after_total)} against {money_c(first_total)} first approved{either}, up {money_c(diff)}, "
               f"{pct_words(pct)}{counted}")
        cum += (", exactly the threshold, which is within" if exact else "") + (
            "; above 10.0% or USD 10,000.00, re-approval needed" if needed else
            "" if exact else "; within the threshold, the buyer decides")
    else:
        cum = (f"{money_c(after_total)} against {money_c(first_total)} first approved, down {money_c(-diff)}, "
               f"{pct_words(-pct)}{counted}; a decrease, no re-approval")
    rows.append(measure("Cumulative change", "CO-2, CO-3", "re-approval needed" if needed else "within the threshold",
                        cum[0].upper() + cum[1:] + ".", "the order and the changes approved",
                        first_approved=amt(first_total), after_changes_approved=amt(before_total),
                        after_this_change=amt(after_total), change=amt(diff), percent=pct, re_approval_needed=needed))
    approver = ch.get("approver_named") or po.get("approver_id")
    if needed:
        lim = approver_limit(d, approver, PO_KIND, ch["requested_at"][:10])
        ok = covers(lim, amt(after_total))
        up = "no upper limit" if lim.get("no_upper_limit") else money(lim.get("up_to"))
        rows.append(measure("Re-approval", "CO-3", "met" if ok else "not met",
                            f"{named(d, approver)} holds {lim.get('limit_id') or 'no limit'}, {up}, "
                            + (f"covering {money_c(after_total)}." if ok else
                               f"not covering {money_c(after_total)}."), "the approval matrix", limit=lim))
        decider = approver
    else:
        rows.append(measure("Re-approval", "CO-3", "does not apply",
                            "A decrease never needs re-approval." if diff < 0 else
                            "At or under the threshold, no re-approval; the buyer decides.", "the change rules"))
        decider = po.get("buyer_id")
    if not decider:
        rows.append(measure("Who decides", "CO-5", "nothing found", f"{pid} names no buyer.", "the order"))
    elif decider == ch["requested_by"]:
        role = "the approver named" if needed else "the buyer"
        rows.append(measure("Who decides", "CO-5", "control point",
                            f"The change was requested by {named(d, decider)}, {role} who decides it. The row names the "
                            "records and no motive.", "the change request and the order"))
    else:
        role = "the approver named" if needed else "the buyer"
        rows.append(measure("Who decides", "CO-5", "met",
                            f"{first_upper(role)} {named(d, decider)} decides; the change was requested by "
                            f"{named(d, ch['requested_by'])}.", "the change request and the order"))
    # CO-6 award
    rfq = next((r for r in d.get("pc_rfqs", {}).values() if r.get("po_id") == pid), None)
    award_facts = {}
    if rfq is None:
        rows.append(measure("Award", "CO-6", "does not apply", f"{pid} was not raised from an award.", "the requests"))
    else:
        cmp = comparison(d, rfq)
        ranked = cmp["worked"][0]["ranked"]
        awarded = (rfq.get("award") or {}).get("quote_id")
        nxt = next((x for x in ranked if x["quote_id"] != awarded), None)
        award_facts = {"rfq_id": rfq["id"], "awarded_quote_id": awarded,
                       "next_ranked": nxt}
        if nxt is None:
            rows.append(measure("Award", "CO-6", "nothing found",
                                f"{pid} was raised from the award of {rfq['id']}; no other compliant quote in time is held.",
                                "the request", **award_facts))
        else:
            gap = after_total - c(nxt["total"])
            vn = (vendor_of(d, nxt["vendor_id"]) or {}).get("name", nxt["vendor_id"])
            if gap > 0:
                rows.append(measure("Award", "CO-6", "control point",
                                    f"{money_c(after_total)} is {money_c(gap)} above {nxt['quote_id']}'s "
                                    f"{money(nxt['total'])}, {vn}, ranked second on {rfq['id']}. The row names the records "
                                    "and no motive.", "the request and its quotes", **award_facts))
            else:
                rows.append(measure("Award", "CO-6", "met",
                                    f"{money_c(after_total)} is not above {nxt['quote_id']}'s {money(nxt['total'])}, {vn}, "
                                    f"ranked second on {rfq['id']}.", "the request and its quotes", **award_facts))
    # CO-7 contract price
    if not contract_rows:
        rows.append(measure("Contract price", "CO-7", "does not apply", "No line changed is priced from a contract price line.",
                            "the order"))
    else:
        bad = [(n, cp, p) for n, cp, p in contract_rows if c(p) > c(cp["price"])]
        rows.append(measure("Contract price", "CO-7", "not met" if bad else "met",
                            "; ".join(f"line {n}: {money(p)} against {cp['id']}'s {money(cp['price'])}" for n, cp, p in
                                      contract_rows) + ".", "the contract price lines"))
    proposal = proposal_rows(rows, [(("rules silent",), POC_SILENT), (("disagree",), POC_DISAGREE),
                                    (("control point",), POC_CONTROL), (("not met",), POC_BACK),
                                    (("re-approval needed",), POC_REAPPROVE)], POC_WITHIN)
    return {"rows": rows, "proposal": proposal, "po": po, "approved": approved, "lines": line_facts,
            "first_total": amt(first_total), "before_total": amt(before_total), "after_total": amt(after_total),
            "change": amt(diff), "percent": pct, "re_approval_needed": needed, "decider": decider, "award": award_facts,
            "received": received, "invoiced": invoiced, "notes": notes}


# ================================================================== the operations
def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def one(set_name: str, kind: str, ident: str) -> dict:
        rid = upper(ident)
        rec = d().get(set_name, {}).get(rid)
        if rec is None:
            raise not_found(kind, rid, f"The procurement system holds no {kind} with that id. Nothing else was looked up "
                                       "and nothing was saved.")
        return rec

    def on_date(value):
        if value is None or str(value).strip() == "":
            return None, None
        return read_date(value, st.settings.company_today)

    def with_date(out, day, read):
        if read:
            out["date_read"], out["date_read_sentence"] = day, read
        return out

    # ---------------------------------------------------------------- agent 1
    prq_p = Path(..., description="The purchase requisition's id, for example PRQ-7601.")

    @reg(app, "get", "/requisitions", "list_purchase_requisitions", "List or find purchase requisitions",
         "List the purchase requisitions (PRQ-) as held, each with its requester, cost centre, entity, the time submitted, "
         "the approver named, the supplier proposed, the reason, its lines, the quotes attached and its state (submitted, "
         "approved, ordered, passed to a buyer). Filters, all optional: a requester, a cost centre, a supplier, a state, the "
         "date submitted (2026-11-28 or 28 Nov 2026; today or a hyphen is the company date), and words (a requisition "
         "matches when any word is in its reason or its lines). With no filter every requisition is listed. A search that "
         "finds nothing answers 200 with an empty list and a sentence. Saved checks are not listed: drafts_on_file counts "
         "them. It reads only.")
    def list_purchase_requisitions(
            requester_id: str | None = Query(None, description="Only this requester's requisitions, for example EMP-3025."),
            cost_centre_id: str | None = Query(None, description="Only this cost centre's, for example CC-109."),
            supplier_id: str | None = Query(None, description="Only those to this supplier, for example VEN-510."),
            state: str | None = Query(None, description="submitted, approved, ordered or passed to a buyer."),
            submitted_on: str | None = Query(None, description="Only those submitted on this date. Today or a hyphen is the company date."),
            words: str | None = Query(None, description="Words to look for; a requisition matches when any word is found.")):
        day, read = on_date(submitted_on)
        items = [received_only(x, PRQ_DRAFTS) for x in d().get("pc_requisitions", {}).values()
                 if (not requester_id or x["requester_id"] == upper(requester_id))
                 and (not cost_centre_id or x["cost_centre_id"] == upper(cost_centre_id))
                 and (not supplier_id or x.get("supplier_id") == upper(supplier_id))
                 and (not state or flat(x["state"]) == flat(state))
                 and (not day or x["submitted_at"][:10] == day)
                 and any_word(words, x.get("reason"), " ".join(ln["item"] for ln in x["lines"]))]
        out = found(items, looked_for(words, requester=requester_id, cost_centre=cost_centre_id, supplier=supplier_id,
                                      state=state, submitted_on=long_date(day) if day else None),
                    "purchase requisition")
        return with_date(out, day, read)

    @reg(app, "get", "/requisitions/{requisition_id}/check", "get_purchase_requisition_check",
         "Get a purchase requisition with every requisition rule worked out",
         "Read one purchase requisition whole, in one call: the requisition (requester with grade, manager, cost centre and "
         "entity from the register, the time submitted, the approver named, the supplier proposed, the reason, each line "
         "with its item, the catalogue item or contract price line it names, the quantity, the unit price asked and any "
         "charge that recurs with its period and term, each quote attached with its supplier and date). Then under "
         "added_by_the_company: per line the line value, every catalogue price and contract price held for the item with the "
         "difference from the price asked in USD a unit, in percent to one decimal and on the line (by each record where "
         "both are held), and whether the supplier proposed is the contract's supplier; the requisition total (one period "
         "and the whole term where a charge recurs); the cost centre's purchasing budget PB-<cost centre>-<year> with the "
         "budget left (budget less committed less spent) before and after the requisition, or the amount over (a total "
         "equal to the budget left is within); the lines priced by quote, the quotes they need (up to and including USD "
         "5,000.00 one, up to and including USD 25,000.00 three, above that a request for quotation) and the quotes held; "
         "the approver's purchase order limit on the date submitted against the total (equal is within); whether the "
         "approver is the requester and whether the approver is in the requester's management line; every other "
         "requisition from the same cost centre to the same supplier submitted in the 14 calendar days up to and including "
         "this one's date, with its total, its state and the totals together (each at or under USD 5,000.00 and together "
         "above it is a split requisition); whether the supplier is a vendor in the register; and rule_measures, one row "
         "for each line (PU-1 and PU-2, or PU-9 for a charge that recurs) then budget (PU-3), quotes (PU-4), approver's "
         "limit (PU-5), approver (PU-6), split check (PU-7) and supplier (PU-8), each with a standing in the words of the "
         "marks (met, within, not met, over, control point, nothing found, does not apply, disagree, rules silent) and a "
         "sentence. Then proposal_the_rules_give. " + LIMIT_SENTENCE + " A requisition not held answers 404 with the id "
         "written out. It approves nothing and changes nothing.")
    def get_purchase_requisition_check(requisition_id: str = prq_p):
        rq = one("pc_requisitions", "purchase requisition", requisition_id)
        r = requisition_check(d(), rq)
        emp = employee_of(d(), rq["requester_id"]) or {}
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        return {**received_only(rq, PRQ_DRAFTS),
                "requester": {k: emp.get(k) for k in ("id", "name", "title", "grade", "manager_id", "cost_centre_id",
                                                      "entity_id")},
                "approver": named(d(), rq["approver_id"]), "supplier": vname(d(), rq.get("supplier_id")),
                "added_by_the_company": {
                    "submitted_written_out": long_time(rq["submitted_at"]), "lines": r["lines"] and [
                        {**x, "value_one_period": amt(x["value_one_period"]), "value_term": amt(x["value_term"])}
                        for x in r["lines"]],
                    "requisition_total": r["totals"]["one period"],
                    "requisition_total_over_the_term": r["totals"].get("term"),
                    "budget": r["budget"], "quotes": r["quotes"], "split_check": r["split"],
                    "rule_measures": r["rows"], "standings_sentence": standings_sentence(r["rows"]),
                    "rules_silent_sentence": " ".join(silent) if silent else "The requisition rules cover this requisition.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only and judges no person. It approves no requisition, raises no "
                            "purchase order and asks no supplier for anything. The approver named on the requisition "
                            "decides."}}

    @reg(app, "get", "/requisitions/{requisition_id}/checks", "list_purchase_requisition_checks",
         "List the requisition checks saved on a purchase requisition",
         "Read every requisition check saved on one purchase requisition, oldest first, each with its version number, who "
         "wrote it and when, its rows, its proposal and its summary. A saved check changes nothing. With none saved the "
         "list is empty and a sentence says so. A requisition not held answers 404.")
    def list_purchase_requisition_checks(requisition_id: str = prq_p):
        rq = one("pc_requisitions", "purchase requisition", requisition_id)
        return drafts_listing(rq.get("check_drafts", []), rq["id"], "requisition check")

    @reg(app, "post", "/requisitions/{requisition_id}/checks", "save_purchase_requisition_check",
         "Save a purchase requisition check for the approver (draft)",
         "Save the check of one purchase requisition: one row for each line, then budget, quotes, approver's limit, "
         "approver, split check and supplier, each with what the records show, the rule and a mark (met, within, not met, "
         "over, control point, nothing found, does not apply, disagree, rules silent), then the proposal (for the approver, "
         "ready to approve; back to the requester for corrections; for the approver, a control point first; for the "
         "approver, the records disagree; for the approver, the rules do not cover it) and an optional summary. This is a "
         "draft, kept on the requisition with who wrote it, a time and a version number, earlier versions kept. It approves "
         "nothing and changes no state. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
         "words above, no row is sent, or a "
         "text a row needs is blank; 404 for a requisition not held.")
    def save_purchase_requisition_check(body: RequisitionCheck, requisition_id: str = prq_p):
        rq = one("pc_requisitions", "purchase requisition", requisition_id)
        v = st.add_draft(rq, "check_drafts", {"requisition_id": rq["id"], "rows": [x.model_dump() for x in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "requisition_id": rq["id"], "draft": v,
                "message": f"Requisition check version {v['version']} is saved on {rq['id']}. Nothing was approved."}

    # ---------------------------------------------------------------- agent 2
    rfq_p = Path(..., description="The request for quotation's id, for example RFQ-7701.")

    @reg(app, "get", "/rfqs", "list_requests_for_quotation", "List or find requests for quotation",
         "List the requests for quotation (RFQ-) as held, each with its entity, the requisition behind it, the category "
         "manager, the buyer, the date issued, the closing date and time, the suppliers invited, the lines, the mandatory "
         "requirements, the criteria with their weights, the number of compliant quotes it needs, its state (open, closed "
         "or awarded) and, once awarded, the award with who recorded it and when. Quotes are not listed here. Filters, all "
         "optional: a category manager, a buyer, a state, the closing date (2026-11-27 or 27 Nov 2026; today or a hyphen is "
         "the company date), and words (any word in the title or the lines). A search that finds nothing answers 200 with "
         "an empty list and a sentence. It reads only.")
    def list_requests_for_quotation(
            category_manager_id: str | None = Query(None, description="Only this category manager's, for example EMP-3300."),
            buyer_id: str | None = Query(None, description="Only this buyer's, for example EMP-3021."),
            state: str | None = Query(None, description="open, closed or awarded."),
            closes_on: str | None = Query(None, description="Only those closing on this date. Today or a hyphen is the company date."),
            words: str | None = Query(None, description="Words to look for; a request matches when any word is found.")):
        day, read = on_date(closes_on)
        items = [received_only(x, RFQ_DRAFTS) for x in d().get("pc_rfqs", {}).values()
                 if (not category_manager_id or x["category_manager_id"] == upper(category_manager_id))
                 and (not buyer_id or x["buyer_id"] == upper(buyer_id))
                 and (not state or flat(x["state"]) == flat(state))
                 and (not day or x["closes_at"][:10] == day)
                 and any_word(words, x["title"], " ".join(ln["item"] for ln in x["lines"]))]
        out = found(items, looked_for(words, category_manager=category_manager_id, buyer=buyer_id, state=state,
                                      closes_on=long_date(day) if day else None), "request for quotation")
        return with_date(out, day, read)

    @reg(app, "get", "/rfqs/{rfq_id}/comparison", "get_quote_comparison",
         "Get a request for quotation with its quotes compared under every sourcing rule",
         "Read one request for quotation whole, in one call: the request (entity, the requisition behind it, the category "
         "manager, the buyer, the date issued, the closing date and time, the suppliers invited, the lines and quantities, "
         "the mandatory requirements, the criteria with their weights, the number of compliant quotes it needs, its state "
         "with any award), and each quote in the order received with its supplier from the register, the time received, "
         "the lines and quantities quoted, the total, the lead time in calendar days, how the price is fixed, each "
         "requirement met or not, the panel's scores and every record of the quote with its figures. Then under "
         "added_by_the_company: per quote whether it came by the closing time (a quote received exactly at the closing time "
         "is in time) and by how many minutes it missed it, whether it is compliant and what it misses, whether its "
         "supplier is held; for each way the scores are worked out (one way, or each record's way where two records of a "
         "quote disagree, or with and without a quote whose price may change) each criterion's score to two decimals and "
         "the weighted score, the ranking (a tie goes to the lower total), the lowest compliant price in time, the shortest "
         "lead time, the count of compliant quotes in time against the number needed (exactly the number is reached); the "
         "quote with the highest weighted score and its difference from the lowest price; where an award is drafted, "
         "award_notice_figures (the supplier, the quote, the date received, the total, quantity and unit price, the lead "
         "time, the mandatory requirements, the entity and its town, the company date written out); and rule_measures, one "
         "row per quote in the order received then the required number, each with a standing in the words of the marks "
         "(scored, highest score, recommended, not compliant, control point, reached, not reached, disagree, rules silent). "
         "Then proposal_the_rules_give. A request whose closing time is ahead answers 200 with the sentence that quotes are "
         "compared once it closes, and no quote. A request not held answers 404 with the id written out. It awards nothing.")
    def get_quote_comparison(rfq_id: str = rfq_p):
        r = one("pc_rfqs", "request for quotation", rfq_id)
        base = {**received_only(r, RFQ_DRAFTS), "category_manager": named(d(), r["category_manager_id"]),
                "buyer": named(d(), r["buyer_id"])}
        if closing_ahead(r, today()):
            return {**base, "closed": False, "quotes": [],
                    "sentence": f"{r['id']} closes on {long_time(r['closes_at'])}. Quotes are compared once it closes."}
        cmp = comparison(d(), r)
        main = cmp["worked"][0]
        silent = [x["sentence"] for x in cmp["rows"] if x["standing"] == "rules silent"]
        highest = main["highest"]
        return {**base, "closed": True,
                "quotes": [{**q, "supplier": named(d(), q["vendor_id"]), "received_written_out": long_time(q["received_at"])}
                           for q in cmp["quotes"]],
                "added_by_the_company": {
                    "closes_written_out": long_time(r["closes_at"]), "quotes_worked_out": list(cmp["info"].values()),
                    "ways": cmp["worked"], "lowest_compliant_price_in_time": main["lowest_compliant_price_in_time"],
                    "shortest_lead_time_days": main["shortest_lead_time_days"],
                    "compliant_quotes_in_time": main["compliant_in_time"], "compliant_quotes_needed": main["needed"],
                    "highest_weighted": None if not highest else {
                        **highest, "difference_from_the_lowest_price": amt(c(highest["total"])
                                                                           - c(main["lowest_compliant_price_in_time"]))},
                    "award_notice_figures": None if not cmp["award"] else {
                        **cmp["award"], "dated_written_out": long_date(today())},
                    "rule_measures": cmp["rows"], "standings_sentence": standings_sentence(cmp["rows"]),
                    "rules_silent_sentence": " ".join(silent) if silent else "The sourcing rules cover this request.",
                    "proposal_the_rules_give": cmp["proposal"],
                    "note": "The system names the records only and judges no person. It awards nothing, raises no purchase "
                            "order and writes to no supplier. The category manager approves an award before it is "
                            "recorded."}}

    @reg(app, "get", "/rfqs/{rfq_id}/comparisons", "list_quote_comparisons",
         "List the quote comparisons saved on a request for quotation",
         "Read every quote comparison saved on one request for quotation, oldest first, each with its version number, who "
         "wrote it and when, its rows, its proposal, the quote it recommends for award and the award notice where one was "
         "drafted, and its summary. A saved comparison changes nothing. With none saved the list is empty and a sentence "
         "says so. A request not held answers 404.")
    def list_quote_comparisons(rfq_id: str = rfq_p):
        r = one("pc_rfqs", "request for quotation", rfq_id)
        return drafts_listing(r.get("comparison_drafts", []), r["id"], "quote comparison")

    @reg(app, "post", "/rfqs/{rfq_id}/comparisons", "save_quote_comparison",
         "Save a quote comparison for the category manager (draft)",
         "Save the comparison of one closed request for quotation: one row for each quote in the order received, then the "
         "required number, each with what the records show, the rule and a mark (scored, highest score, recommended, not "
         "compliant, control point, reached, not reached, disagree, rules silent), then the proposal (for the category "
         "manager to approve, an award is drafted; back to the buyer, too few compliant quotes; for the category manager, a "
         "control point first; for the category manager, the records disagree; for the category manager, the rules do not "
         "cover it). When the proposal is the award, give the quote recommended and the award notice. This is a draft, kept "
         "on the request with who wrote it, a time and a version number, earlier versions kept. It awards nothing and sends "
         "nothing. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above, no row is "
         "sent, a text a row needs is blank, or the proposal is the award and it names no quote, names a quote not received for "
         "the request or carries no award notice; 409 when the request has not closed, or when the proposal is the award "
         "and the request is already awarded; 404 for a request not held.")
    def save_quote_comparison(body: QuoteComparison, rfq_id: str = rfq_p):
        r = one("pc_rfqs", "request for quotation", rfq_id)
        if closing_ahead(r, today()):
            raise conflict(f"{r['id']} closes on {long_time(r['closes_at'])}. Quotes are compared once it closes. Nothing was "
                           "saved.")
        qid = upper(body.award_quote_id)
        if body.proposal == RFQ_AWARD and not qid:
            raise HTTPException(422, "The proposal is the award, and no quote is named in award_quote_id. Nothing was saved.")
        if body.proposal == RFQ_AWARD:
            if qid not in {x["id"] for x in rfq_quotes(d(), r["id"])}:
                raise HTTPException(422, f"{qid} is not a quote received for {r['id']}. Nothing was saved.")
            if blank_or_hyphen(body.award_notice):
                raise HTTPException(422, "The proposal is the award, and award_notice holds no award notice. Nothing was "
                                         "saved.")
            if r.get("award"):
                raise conflict(f"{r['id']} was awarded on {long_date(r['award']['awarded_on'])}. Nothing was saved.")
        v = st.add_draft(r, "comparison_drafts", {
            "rfq_id": r["id"], "rows": [x.model_dump() for x in body.rows], "proposal": body.proposal,
            "award_quote_id": qid if body.proposal == RFQ_AWARD else "",
            "award_notice": body.award_notice if body.proposal == RFQ_AWARD else "", "summary": body.summary},
            body.drafted_by)
        return {"applied": True, "kind": "draft", "rfq_id": r["id"], "draft": v,
                "message": f"Quote comparison version {v['version']} is saved on {r['id']}. Nothing was awarded or sent."}

    @reg(app, "post", "/rfqs/{rfq_id}/award", "record_award",
         "Record the award of a request for quotation after the category manager approved it (change)",
         "Record that the category manager of the request approved the award drafted in the latest saved quote comparison "
         "(or the version given). This is a change for a named person, held for the category manager and not for an agent; "
         "the wrapper of Quote Comparison calls it only after the category manager approves. It works the comparison out "
         "again and records the request's state as awarded, with the quote, the supplier and the value, who awarded and the "
         "company date, and the award notice as sent to the supplier with its text from the draft. The simulated company "
         "sends nothing real, and no purchase order is raised: the buyer raises it under the approval matrix. Refused with "
         "409, and nothing recorded, when the request is already awarded (\"RFQ-7711 was awarded on 1 Oct 2026. Nothing was "
         "recorded.\"), when its closing time is ahead, when no draft is saved for it (\"No draft award is saved for "
         "RFQ-7702. Nothing was recorded.\") or none with the version given, when the latest draft, or the version given, holds "
         "no award or no award notice, when the quote named is not a compliant quote received by the closing time, when the "
         "request holds fewer compliant quotes in time than it needs, when the sourcing rules, worked out again at the call, "
         "propose no award or recommend another quote (the sentence gives the proposal or the quote), and when "
         "awarded_by is empty or is not the request's category manager (\"The category manager "
         "of RFQ-7701 records its award. Nothing was recorded.\"). 404 for a request not held.")
    def record_award(body: AwardBody, rfq_id: str = rfq_p):
        r = one("pc_rfqs", "request for quotation", rfq_id)
        rid = r["id"]
        if r.get("state") == "awarded" or r.get("award"):
            raise conflict(f"{rid} was awarded on {long_date(r['award']['awarded_on'])}. Nothing was recorded.")
        if closing_ahead(r, today()):
            raise conflict(f"{rid} closes on {long_time(r['closes_at'])}. Nothing was recorded.")
        drafts = r.get("comparison_drafts", [])
        if not drafts:
            raise conflict(f"No draft award is saved for {rid}. Nothing was recorded.")
        asked = body.draft_version
        draft = drafts[-1] if asked is None else next((x for x in drafts if x["version"] == asked), None)
        if draft is None:
            raise conflict(f"{rid} holds no comparison version {asked}. Nothing was recorded.")
        which = f"The latest draft for {rid}" if asked is None else f"Comparison version {asked} of {rid}"
        qid = draft.get("award_quote_id")
        if draft.get("proposal") != RFQ_AWARD or not qid:
            raise conflict(f"{which} holds no award. Nothing was recorded.")
        if blank_or_hyphen(draft.get("award_notice")):
            raise conflict(f"{which} holds no award notice. Nothing was recorded.")
        cmp = comparison(d(), r)
        info = cmp["info"].get(qid)
        if info is None:
            raise conflict(f"{qid} is not a quote received for {rid}. Nothing was recorded.")
        if not info["in_time"]:
            raise conflict(f"{qid} was received after the closing time. Nothing was recorded.")
        if not info["compliant"] or not info["supplier_held"]:
            raise conflict(f"{qid} is not a compliant quote. Nothing was recorded.")
        main = cmp["worked"][0]
        if not main["reached"]:
            raise conflict(f"{rid} holds {main['compliant_in_time']} of the {main['needed']} compliant quotes in time it "
                           "needs. Nothing was recorded.")
        if not cmp["award"]:
            raise conflict(f"The sourcing rules propose no award for {rid}: {cmp['proposal']}. Nothing was recorded.")
        if cmp["award"]["quote_id"] != qid:
            raise conflict(f"The sourcing rules recommend {cmp['award']['quote_id']} for {rid}, not {qid}. Nothing was "
                           "recorded.")
        if not is_person(d(), r["category_manager_id"], body.awarded_by):
            raise conflict(f"The category manager of {rid} records its award. Nothing was recorded.")
        q = d()["pc_quotes"][qid]
        with st.lock:
            award = {"quote_id": qid, "vendor_id": q["vendor_id"], "value": q["total"], "awarded_by": body.awarded_by.strip(),
                     "awarded_by_id": r["category_manager_id"], "awarded_on": today(), "recorded_at": now_iso(),
                     "from_draft_version": draft["version"],
                     "notice": {"sent_on": today(), "sent_by": body.awarded_by.strip(), "text": draft.get("award_notice", "")}}
            r["award"] = award
            r["state"] = "awarded"
            st.save()
        return {"applied": True, "kind": "change", "rfq_id": rid, "award": award,
                "message": f"{rid} is recorded as awarded to {qid}, {named(d(), q['vendor_id'])}, {money(q['total'])}, by "
                           f"{body.awarded_by.strip()}, with the award notice as sent. Nothing real was sent: the company is "
                           "simulated. No purchase order was raised."}

    # ---------------------------------------------------------------- agent 3
    ssr_p = Path(..., description="The sole-source request's id, for example SSR-7901.")

    @reg(app, "get", "/sole-source-requests", "list_sole_source_requests", "List or find sole-source requests",
         "List the sole-source requests (SSR-) as held, each with its requester, cost centre, the time submitted, the "
         "category manager, the supplier, what is to be bought, the value and the term, the reason given, the evidence "
         "attached, the market check, and its state (submitted, or approved with who approved and when). Filters, all "
         "optional: a supplier, a requester, a category manager, a state, the date submitted (2026-11-30 or 30 Nov 2026; "
         "today or a hyphen is the company date), and words (any word in what is bought or the reason). A search that "
         "finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_sole_source_requests(
            supplier_id: str | None = Query(None, description="Only those to this supplier, for example VEN-517."),
            requester_id: str | None = Query(None, description="Only this requester's, for example EMP-3033."),
            category_manager_id: str | None = Query(None, description="Only this category manager's, for example EMP-3301."),
            state: str | None = Query(None, description="submitted, or the state of an earlier request."),
            submitted_on: str | None = Query(None, description="Only those submitted on this date. Today or a hyphen is the company date."),
            words: str | None = Query(None, description="Words to look for; a request matches when any word is found.")):
        day, read = on_date(submitted_on)
        items = [received_only(x, SSR_DRAFTS) for x in d().get("pc_sole_source_requests", {}).values()
                 if (not supplier_id or x["vendor_id"] == upper(supplier_id))
                 and (not requester_id or x["requester_id"] == upper(requester_id))
                 and (not category_manager_id or x["category_manager_id"] == upper(category_manager_id))
                 and (not state or flat(x["state"]) == flat(state))
                 and (not day or x["submitted_at"][:10] == day)
                 and any_word(words, x.get("what"), x.get("reason_given"))]
        out = found(items, looked_for(words, supplier=supplier_id, requester=requester_id,
                                      category_manager=category_manager_id, state=state,
                                      submitted_on=long_date(day) if day else None), "sole-source request")
        return with_date(out, day, read)

    @reg(app, "get", "/sole-source-requests/{request_id}/check", "get_sole_source_check",
         "Get a sole-source request with every sole-source rule worked out",
         "Read one sole-source request whole, in one call: the request with the requester from the register, the cost "
         "centre, the time submitted, the category manager, the supplier, what is to be bought, the value over the whole "
         "term and the term, the reason given, each piece of evidence with its kind, its date and what it states, every "
         "record that gives the value with its figure, and the market check with who recorded it, when, the suppliers asked "
         "and each answer. Then under added_by_the_company: whether the reason is one of the four of SS-1; the evidence the "
         "reason needs and whether each piece is held; the days from each dated piece of evidence to the request (a maker's "
         "letter 365 days old, or an incident record 10 days old, is within); the value against the limit for the reason "
         "(USD 25,000.00 for an urgent need, USD 100,000.00 otherwise; equal is within) and the amount over, each way where "
         "two records give the value; whether the market check is needed and held and recorded by a buyer; whether the "
         "market check was recorded by the requester and whether the requester is the category manager; each sole source to "
         "the same supplier approved in the 24 months up to the request with its date and value and the total with this one "
         "(a total equal to USD 100,000.00 is not above); whether the supplier is held; and rule_measures, one row each for "
         "reason, evidence, market check, value, independence, earlier sole sources and supplier, each with a standing in "
         "the words of the marks (met, not met, over the limit, control point, nothing found, does not apply, disagree, "
         "rules silent). Then proposal_the_rules_give. A request not held answers 404 with the id written out. It approves "
         "nothing.")
    def get_sole_source_check(request_id: str = ssr_p):
        s = one("pc_sole_source_requests", "sole-source request", request_id)
        r = sole_source_check(d(), s)
        emp = employee_of(d(), s["requester_id"]) or {}
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        return {**received_only(s, SSR_DRAFTS),
                "requester": {k: emp.get(k) for k in ("id", "name", "title", "grade", "manager_id", "cost_centre_id")},
                "category_manager": named(d(), s["category_manager_id"]), "supplier": named(d(), s["vendor_id"]),
                "added_by_the_company": {
                    "submitted_written_out": long_time(s["submitted_at"]),
                    "reason_is_one_of_the_four": s.get("reason_ticked") in REASONS, "evidence": r["evidence"],
                    "value": r["value"], "earlier_sole_sources": r["earlier"],
                    "rule_measures": r["rows"], "standings_sentence": standings_sentence(r["rows"]),
                    "rules_silent_sentence": " ".join(silent) if silent else "The sole-source rules cover this request.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only and judges no person. It approves nothing and asks no "
                            "supplier for anything. The category manager decides."}}

    @reg(app, "get", "/sole-source-requests/{request_id}/checks", "list_sole_source_checks",
         "List the sole-source checks saved on a sole-source request",
         "Read every sole-source check saved on one request, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. A saved check changes nothing. With none saved the list is empty "
         "and a sentence says so. A request not held answers 404.")
    def list_sole_source_checks(request_id: str = ssr_p):
        s = one("pc_sole_source_requests", "sole-source request", request_id)
        return drafts_listing(s.get("check_drafts", []), s["id"], "sole-source check")

    @reg(app, "post", "/sole-source-requests/{request_id}/checks", "save_sole_source_check",
         "Save a sole-source check for the category manager (draft)",
         "Save the check of one sole-source request: one row each for reason, evidence, market check, value, independence, "
         "earlier sole sources and supplier, each with what the records show, the rule and a mark (met, not met, over the "
         "limit, control point, nothing found, does not apply, disagree, rules silent), then the proposal (for the category "
         "manager, the justification is complete; back to the requester for evidence; to the buyer for a request for "
         "quotation; for the category manager, a control point first; for the category manager, the records disagree; for "
         "the category manager, the rules do not cover it) and an optional summary. This is a draft, kept on the request "
         "with who wrote it, a time and a version number, earlier versions kept. It approves nothing. Refused with 422, and "
         "nothing saved, when a mark or the proposal is not one of the words above, no row is sent, or a "
         "text a row needs is blank; 404 for a request not "
         "held.")
    def save_sole_source_check(body: SoleSourceCheck, request_id: str = ssr_p):
        s = one("pc_sole_source_requests", "sole-source request", request_id)
        v = st.add_draft(s, "check_drafts", {"request_id": s["id"], "rows": [x.model_dump() for x in body.rows],
                                             "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "request_id": s["id"], "draft": v,
                "message": f"Sole-source check version {v['version']} is saved on {s['id']}. Nothing was approved."}

    # ---------------------------------------------------------------- agent 4
    poc_p = Path(..., description="The purchase order change request's id, for example POC-8001.")

    @reg(app, "get", "/po-change-requests", "list_po_change_requests", "List or find purchase order change requests",
         "List the purchase order change requests (POC-) as held, each with its order, who requested it and when, the "
         "reason, the approver named for re-approval, each change asked (a new unit price with the quantity it applies to, "
         "a new quantity, a new delivery date, a new line, or anything else) and its state (logged, approved or declined, "
         "with who decided and when). Filters, all optional: an order, a vendor (the order's), a buyer (the order's), a "
         "state, the date requested (2026-11-29 or 29 Nov 2026; today or a hyphen is the company date), and words (any word "
         "in the reason). A search that finds nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_po_change_requests(
            po_id: str | None = Query(None, description="Only those on this order, for example PO-7161."),
            vendor_id: str | None = Query(None, description="Only those on this vendor's orders, for example VEN-505."),
            buyer_id: str | None = Query(None, description="Only those on this buyer's orders, for example EMP-3022."),
            state: str | None = Query(None, description="logged, approved or declined."),
            requested_on: str | None = Query(None, description="Only those requested on this date. Today or a hyphen is the company date."),
            words: str | None = Query(None, description="Words to look for; a request matches when any word is found.")):
        day, read = on_date(requested_on)
        pos = d().get("ap_purchase_orders", {})
        items = [received_only(x, POC_DRAFTS) for x in d().get("pc_po_changes", {}).values()
                 if (not po_id or x["po_id"] == upper(po_id))
                 and (not vendor_id or pos.get(x["po_id"], {}).get("vendor_id") == upper(vendor_id))
                 and (not buyer_id or pos.get(x["po_id"], {}).get("buyer_id") == upper(buyer_id))
                 and (not state or flat(x["state"]) == flat(state))
                 and (not day or x["requested_at"][:10] == day)
                 and any_word(words, x.get("reason"))]
        out = found(items, looked_for(words, order=po_id, vendor=vendor_id, buyer=buyer_id, state=state,
                                      requested_on=long_date(day) if day else None), "purchase order change request")
        return with_date(out, day, read)

    @reg(app, "get", "/po-change-requests/{change_id}/review", "get_po_change_review",
         "Get a purchase order change request with every change rule worked out",
         "Read one purchase order change request whole, in one call: the request (who requested it, when, the reason, the "
         "approver named for re-approval, each change asked), the purchase order from payables with its entity, vendor, "
         "requester, buyer, approver, date approved and lines, every change already approved on it, every goods receipt and "
         "invoice on its lines and any delivery note the vendor sent. Then under added_by_the_company: per line changed the "
         "value before and after, the quantity received (by the goods receipts and by the delivery notes where they give "
         "another figure), invoiced and not yet received; the order's total as first approved, after the changes already "
         "approved and after this one; the cumulative change in USD and in percent to one decimal (changes not yet decided "
         "count nothing; a delivery date counts nothing); whether re-approval is needed (an increase of more than 10.0% or "
         "more than USD 10,000.00; exactly either is not more; a decrease never) and the approver's purchase order limit "
         "against the new total; who decides and whether that person requested the change; for an order raised from an "
         "award, the next-ranked compliant quote in time and the difference; and rule_measures, one row per change asked "
         "(CO-1, CO-4, CO-8, or CO-9 for a change the rules do not cover) then cumulative change, re-approval, who decides, "
         "award and contract price, each with a standing in the words of the marks (met, not met, within the threshold, "
         "re-approval needed, control point, nothing found, does not apply, disagree, rules silent). Then "
         "proposal_the_rules_give. A request not held answers 404 with the id written out. It changes no order.")
    def get_po_change_review(change_id: str = poc_p):
        ch = one("pc_po_changes", "purchase order change request", change_id)
        r = change_review(d(), ch)
        po = r["po"] or {}
        pid = po.get("id")
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        return {**received_only(ch, POC_DRAFTS),
                "purchase_order": po, "requested_by_name": named(d(), ch["requested_by"]),
                "changes_already_approved": [received_only(x, POC_DRAFTS) for x in r.get("approved", [])],
                "goods_receipts": [g for g in d().get("ap_goods_receipts", {}).values() if pid and g.get("po_id") == pid],
                "invoices": [i for i in d().get("ap_invoices", {}).values() if pid and i.get("po_id") == pid],
                "delivery_notes": r.get("notes", []),
                "added_by_the_company": {
                    "requested_written_out": long_time(ch["requested_at"]), "lines": r.get("lines", []),
                    "total_as_first_approved": r.get("first_total"), "total_after_changes_approved": r.get("before_total"),
                    "total_after_this_change": r.get("after_total"), "cumulative_change": r.get("change"),
                    "cumulative_change_percent": r.get("percent"), "re_approval_needed": r.get("re_approval_needed"),
                    "who_decides": named(d(), r["decider"]) if r.get("decider") else None, "award_check": r.get("award"),
                    "rule_measures": r["rows"], "standings_sentence": standings_sentence(r["rows"]),
                    "rules_silent_sentence": " ".join(silent) if silent else "The change rules cover this request.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system names the records only and judges no person. It changes no order and asks no "
                            "supplier for anything. The buyer decides, or the approver named where re-approval is needed."}}

    @reg(app, "get", "/po-change-requests/{change_id}/reviews", "list_po_change_reviews",
         "List the change reviews saved on a purchase order change request",
         "Read every change review saved on one request, oldest first, each with its version number, who wrote it and when, "
         "its rows, its proposal and its summary. A saved review changes nothing. With none saved the list is empty and a "
         "sentence says so. A request not held answers 404.")
    def list_po_change_reviews(change_id: str = poc_p):
        ch = one("pc_po_changes", "purchase order change request", change_id)
        return drafts_listing(ch.get("review_drafts", []), ch["id"], "change review")

    @reg(app, "post", "/po-change-requests/{change_id}/reviews", "save_po_change_review",
         "Save a purchase order change review for the buyer (draft)",
         "Save the review of one purchase order change request: one row for each change asked, then cumulative change, "
         "re-approval, who decides, award and contract price, each with what the records show, the rule and a mark (met, "
         "not met, within the threshold, re-approval needed, control point, nothing found, does not apply, disagree, rules "
         "silent), then the proposal (for the buyer, within the buyer's authority; for the approver, re-approval needed; "
         "back to the requester for corrections; for the buyer, a control point first; for the buyer, the records disagree; "
         "for the buyer, the rules do not cover it) and an optional summary. This is a draft, kept on the request with who "
         "wrote it, a time and a version number, earlier versions kept. It changes no order and no request. Refused with "
         "422, and nothing saved, when a mark or the proposal is not one of the words above, no row is sent, or a "
         "text a row needs is blank; 404 for a "
         "request not held.")
    def save_po_change_review(body: ChangeReview, change_id: str = poc_p):
        ch = one("pc_po_changes", "purchase order change request", change_id)
        v = st.add_draft(ch, "review_drafts", {"change_id": ch["id"], "rows": [x.model_dump() for x in body.rows],
                                               "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "change_id": ch["id"], "draft": v,
                "message": f"Change review version {v['version']} is saved on {ch['id']}. No order was changed."}

    # ---------------------------------------------------------------- the budgets
    @reg(app, "get", "/budgets/{budget_id}", "get_purchasing_budget", "Get one purchasing budget of a cost centre",
         "Read one purchasing budget, PB-<cost centre>-<year> (for example PB-CC-113-2026): the cost centre, the year, the "
         "budget for bought goods and services, the amount committed (open purchase orders not yet invoiced, and approved "
         "requisitions not yet ordered) and the amount spent (invoiced), and under added_by_the_company the budget left "
         "(the budget less committed less spent) and the requisitions submitted against it and not yet approved, which are "
         "not committed. A budget not held answers 404 with the id written out. It reads only.")
    def get_purchasing_budget(budget_id: str = Path(..., description="The budget's id, for example PB-CC-113-2026.")):
        b = one("pc_budgets", "purchasing budget", budget_id)
        left = c(b["budget"]) - c(b["committed"]) - c(b["spent"])
        waiting = [x["id"] for x in d().get("pc_requisitions", {}).values()
                   if x.get("cost_centre_id") == b["cost_centre_id"] and x.get("state") == "submitted"
                   and x["submitted_at"][:4] == str(b["year"])]
        return {**b, "added_by_the_company": {"budget_left": amt(left), "submitted_not_yet_committed": waiting,
                                              "cost_centre": named(d(), b["cost_centre_id"])}}


__all__ = ["register", "requisition_check", "comparison", "sole_source_check", "change_review"]
