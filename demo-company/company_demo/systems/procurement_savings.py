"""Procurement, part 7: Savings Tracker Check (SK-1 to SK-6).

A closed month's savings claims (SAV-) against the purchase orders behind them, and the check saved as a draft for the
procurement lead. Nothing here corrects a claim or writes to a buyer.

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
SVC_MARK = Literal["supported", "overstated", "no order", "cannot tell"]
SVC_CANNOT = "for the procurement lead, the records cannot tell"
SVC_NO_ORDER = "for the procurement lead, savings with no order behind them"
SVC_OVER = "for the procurement lead, savings to correct"
SVC_ALL = "for the procurement lead, every saving has its order"
SVC_PROPOSAL = Literal["for the procurement lead, the records cannot tell",
                       "for the procurement lead, savings with no order behind them",
                       "for the procurement lead, savings to correct", "for the procurement lead, every saving has its order"]
SVC_ORDER = [(("cannot tell",), SVC_CANNOT), (("no order",), SVC_NO_ORDER), (("overstated",), SVC_OVER)]


# ------------------------------------------------------------------ request body
class SavingsRow(ForgivingModel):
    claim: NeededText = Field(..., min_length=1, description="The claim the row is about, with its supplier and amount. Never a hyphen.")
    order_and_saving: NeededText = Field(..., min_length=1, description="The order behind it and the saving it supports, as the system gave them.")
    rule: str = Field("-", description="The rule, SK-1 to SK-6.")
    mark: SVC_MARK = Field(..., description="One of: supported, overstated, no order, cannot tell.")
    check_mark = mark_validator(SVC_MARK.__args__)


class SavingsCheck(ForgivingModel):
    month: str = Field("", description="The month checked, for example July 2026 or 2026-07.")
    rows: list[SavingsRow] = Field(..., min_length=1, description="One row per claim, in the order of their ids.")
    proposal: SVC_PROPOSAL = Field(..., description=(
        "The first that applies: for the procurement lead, the records cannot tell; savings with no order behind them; "
        "savings to correct; every saving has its order."))
    summary: str = SUMMARY
    drafted_by: Author = AUTHOR
    check_proposal = proposal_validator(SVC_PROPOSAL.__args__)



# ------------------------------------------------------------------ the rules worked out
def savings_check(d: dict, ym: str) -> dict:
    claims = sorted((x for x in d.get("pc_savings_claims", {}).values() if x["month"] == ym), key=lambda x: x["id"])
    pos = d.get("ap_purchase_orders", {})
    rows, claimed, supported_total = [], 0, 0
    for x in claims:
        who = f"{vendor_name(d, x['vendor_id'])} ({x['vendor_id']})"
        item = f"{x['id']}, {who}, {money(x['claimed_amount'])} claimed by {named(d, x['claimed_by'])}"
        claimed += c(x["claimed_amount"])
        po = pos.get(x.get("po_id") or "")
        if not x.get("po_id"):
            rows.append(measure(item, "SK-4", "no order", f"{x['id']} names no purchase order; the baseline is {x['baseline_source']} "
                                                         "(SK-4).", "the claim", claim_id=x["id"]))
            continue
        if po is None:
            rows.append(measure(item, "SK-4", "no order", f"{x['id']} names {x['po_id']}, which the system does not hold "
                                                         "(SK-4).", "the claim", claim_id=x["id"]))
            continue
        if po["vendor_id"] != x["vendor_id"]:
            rows.append(measure(item, "SK-4", "no order",
                                f"{x['id']} names {po['id']}, an order to {vendor_name(d, po['vendor_id'])} "
                                f"({po['vendor_id']}), not to {who} (SK-4).", "the claim and the order", claim_id=x["id"],
                                po_id=po["id"]))
            continue
        line = next((ln for ln in po.get("lines") or [] if ln["line"] == x.get("po_line")), None)
        if line is None:
            rows.append(measure(item, "SK-4", "no order", f"{x['id']} names line {x.get('po_line')} of {po['id']}, which the "
                                                         "order does not hold (SK-4).", "the claim and the order",
                                claim_id=x["id"]))
            continue
        head = (f"{po['id']} line {line['line']}, {line['item']}, raised {long_date(po['raised_on'])}: "
                f"{qty(line['quantity'])} at {money(line['unit_price'])}")
        if x.get("baseline_unit_price") is None:
            rows.append(measure(item, "SK-5", "cannot tell", f"{head}; no baseline price is recorded on {x['id']} (the "
                                                              f"baseline is {x['baseline_source']}), so the saving cannot be "
                                                              "told (SK-5).", "the claim", claim_id=x["id"], po_id=po["id"]))
            continue
        supported = cents(line["quantity"], dec(x["baseline_unit_price"]) - dec(line["unit_price"]))
        claim = c(x["claimed_amount"])
        base = f"{head}; baseline {money(x['baseline_unit_price'])} ({x['baseline_source']}); the order supports {money_c(supported)}"
        if claim > supported:
            rows.append(measure(item, "SK-2, SK-3", "overstated",
                                f"{base}; {money_c(claim)} claimed, {money_c(claim - supported)} more than the order supports "
                                "(SK-3).", "the claim and the order", claim_id=x["id"], po_id=po["id"],
                                supported=amt(supported), above=amt(claim - supported)))
            supported_total += supported
        else:
            exact = ", exactly the saving the order supports" if claim == supported else ""
            rows.append(measure(item, "SK-2, SK-3", "supported", f"{base}; {money_c(claim)} claimed{exact}, supported (SK-3).",
                                "the claim and the order", claim_id=x["id"], po_id=po["id"], supported=amt(supported)))
            supported_total += claim
    out = result(rows, SVC_ORDER, SVC_ALL)
    unsupported = [r for r in rows if r["standing"] != "supported"]
    out["claims"] = claims
    out["month_sentence"] = (f"{plural(len(claims), 'claim')} in {month_words(ym)}, {money_c(claimed)} claimed; "
                             f"{money_c(supported_total)} supported by an order; "
                             f"{plural(len(unsupported), 'claim')} not supported in full.") if claims else ""
    return out



# ================================================================== the operations
def register(app, ctx: Ctx) -> None:
    st = ctx.store
    d, today, held, closed, versions = helpers(st)

    # ---------------------------------------------------------------- agent 4
    month_q = Query("", description="The month, for example July 2026 or 2026-07. Empty, today or a hyphen is the month "
                                    "before the company's date.")

    @reg(app, "get", "/savings-check", "get_savings_check",
         "Get a closed month's savings claims against the purchase orders behind them, with every savings rule worked out",
         "Read one month's savings claims in one call: each claim (SAV-) recorded in the month with its supplier, the "
         "buyer who claimed it, the purchase order and line it names, the baseline unit price and where it comes from, and "
         "the amount claimed; each purchase order named with its lines. Then under added_by_the_company: rule_measures, one "
         "row per claim in the order of their ids, each with a standing (supported, overstated, no order, cannot tell) and "
         "a sentence (SK-2: the baseline less the order's unit price, times its quantity; SK-3: a claim exactly equal to "
         "it is supported; SK-4: no order named, an order not held, or one to another supplier; SK-5: no baseline "
         "recorded cannot be told), month_sentence, then proposal_the_rules_give. A month not ended answers 409 with the "
         "day of its run; a month with no claim answers 200 with a sentence. It corrects no claim and writes to no buyer.")
    def get_savings_check(month: str = month_q):
        ym, read = closed(month, "Savings")
        rid = f"SVC-{ym}"
        rec = d().get("pc_savings_checks", {}).get(rid) or {}
        r = savings_check(d(), ym)
        pos = {x.get("po_id") for x in r["claims"]}
        head = {"id": rid, "month": month_words(ym), "month_read_sentence": read,
                "drafts_on_file": {"savings_checks": len(rec.get("drafts", []))}}
        if not r["claims"]:
            return {**head, "claims": [], "purchase_orders": [], "added_by_the_company": {
                "rule_measures": [], "sentence": f"No savings claim is held for {month_words(ym)}.",
                "proposal_the_rules_give": None, "note": "Nothing was found to check, and nothing was saved."}}
        return {**head, "claims": [{**x, "supplier_name": vendor_name(d(), x["vendor_id"])} for x in r["claims"]],
                "purchase_orders": [d()["ap_purchase_orders"][p] for p in sorted(p for p in pos if p in d().get("ap_purchase_orders", {}))],
                "added_by_the_company": {"rule_measures": r["rows"], "standings_sentence": r["standings_sentence"],
                                         "month_sentence": r["month_sentence"],
                                         "proposal_the_rules_give": r["proposal_the_rules_give"],
                                         "note": NOTE + " It corrects no claim. The procurement lead decides."}}

    @reg(app, "get", "/savings-checks", "list_savings_checks", "List the savings checks saved",
         "List the savings checks saved as drafts (SVC-<month>): one item for each version saved, oldest first, each with "
         "its id, its month, its version number, who wrote it and when, its rows, its proposal and its summary, so the "
         "last item of a month is its newest. Filter, optional: a month (July 2026 or 2026-07). With none saved the list "
         "is empty and a sentence says so. It reads only.")
    def list_savings_checks(month: str | None = Query(None, description="Only this month, for example July 2026.")):
        ym = read_review_month(month, st.settings.company_today)[0] if month else None
        items = versions("pc_savings_checks", f"SVC-{ym}" if ym else None)
        return found(items, looked_for(None, month=month_words(ym) if ym else None), "savings check")

    @reg(app, "post", "/savings-check", "save_savings_check", "Save a savings tracker check for the procurement lead (draft)",
         "Save the savings check of one closed month as SVC-<month>: the month, one row per claim in the order of their "
         "ids, each with the claim, the order and the saving it supports, the rule and a mark (supported, overstated, no "
         "order, cannot tell), then the proposal (for the procurement lead, the records cannot tell; savings with no order "
         "behind them; savings to correct; every saving has its order) and an optional summary. This is a draft, kept with "
         "who wrote it, a time and a version number, earlier versions kept. It corrects no claim. Refused with 422, and "
         "nothing saved, when a mark, the proposal or the month cannot be read, no row is sent, or a "
         "text a row needs is blank; 409 for a month not "
         "ended.")
    def save_savings_check(body: SavingsCheck):
        ym, _ = closed(body.month, "Savings")
        rid = f"SVC-{ym}"
        rec = d().setdefault("pc_savings_checks", {}).setdefault(rid, {"id": rid, "month": ym, "drafts": []})
        ver = st.add_draft(rec, "drafts", {"check_id": rid, "rows": [x.model_dump() for x in body.rows],
                                           "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "check_id": rid, "draft": ver,
                "message": f"Savings check version {ver['version']} is saved as {rid}. No claim was corrected."}
