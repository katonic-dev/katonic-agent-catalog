"""Procurement, part 8: Maverick Buyer Report (MV-1 to MV-6).

A closed month's spend lines outside a purchase order across every cost centre, grouped by cost centre, supplier and
category where they are outside the agreed routes, with repeat buying worked out, and the report saved as a draft for the
procurement lead. The coverage of each line is the contracts desk's own (OC-1 to OC-9). Nothing here blocks a card or
writes to anyone.

register(app, ctx) adds the operations to the procurement app.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Literal

from fastapi import HTTPException, Path, Query
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_procurement_maverick import REPEAT_LINES
from ..seed_registry import cost_centre_of, named, vendor_of
from .procurement_checks_shared import (AUTHOR, NOTE, SUMMARY, cents, helpers, mark_validator, proposal_validator, qty,
                                        result, sentences_of, vendor_name)
from .procurement_contracts import read_review_month, review_line
from .procurement_shared import (Author, NeededText,
                                 amt, c, days_between, dec, flat, found, join, long_date, long_time, looked_for, measure,
                                 money, money_c, plural, received_only, standings_sentence, two, upper)
from .procurement_suppliers import month_words

# ------------------------------------------------------------------ words of the area file
MVR_MARK = Literal["repeat off contract", "repeat no contract", "once or twice", "cannot tell", "within", "follow up"]
MVR_CANNOT = "for the procurement lead, the records cannot tell"
MVR_OFF = "for the procurement lead, repeat buying off contract to follow up"
MVR_NONE = "for the procurement lead, repeat buying with no contract to source"
MVR_ALL = "for the procurement lead, no repeat buying outside the agreed routes"
MVR_PROPOSAL = Literal["for the procurement lead, the records cannot tell",
                       "for the procurement lead, repeat buying off contract to follow up",
                       "for the procurement lead, repeat buying with no contract to source",
                       "for the procurement lead, no repeat buying outside the agreed routes"]
MVR_ORDER = [(("cannot tell",), MVR_CANNOT), (("repeat off contract",), MVR_OFF), (("repeat no contract",), MVR_NONE)]
MONTH_ROW = "Company's month"


# ------------------------------------------------------------------ request body
class MaverickRow(ForgivingModel):
    group: NeededText = Field(..., min_length=1, description=(
        "The cost centre, supplier and category of the group; the last row is Company's month. Never a hyphen."))
    lines_and_route: NeededText = Field(..., min_length=1, description="The group's lines and the route, as the system gave them.")
    rule: str = Field("-", description="The rule, MV-1 to MV-6.")
    mark: MVR_MARK = Field(..., description=(
        "One of: repeat off contract, repeat no contract, once or twice, cannot tell; the month: within, follow up, cannot tell."))
    check_mark = mark_validator(MVR_MARK.__args__)


class MaverickReport(ForgivingModel):
    month: str = Field("", description="The month reported, for example July 2026 or 2026-07.")
    rows: list[MaverickRow] = Field(..., min_length=1, description="One row per group, then the company's month last.")
    proposal: MVR_PROPOSAL = Field(..., description=(
        "The first that applies: for the procurement lead, the records cannot tell; repeat buying off contract to follow "
        "up; repeat buying with no contract to source; no repeat buying outside the agreed routes."))
    summary: str = SUMMARY
    drafted_by: Author = AUTHOR
    check_proposal = proposal_validator(MVR_PROPOSAL.__args__)



# ------------------------------------------------------------------ the rules worked out
def maverick_report(d: dict, ym: str) -> dict:
    lines = sorted((x for x in d.get("pc_spend_lines", {}).values() if x["date"][:7] == ym),
                   key=lambda x: (x["cost_centre_id"], x["date"], x["id"]))
    groups: dict = {}
    for ln in lines:
        cc = cost_centre_of(d, ln["cost_centre_id"]) or {}
        r = review_line(d, ln, cc.get("entity_id"))
        if r["mark"] == "on contract":
            continue
        cats = ln.get("categories") or [ln.get("category")]
        key = (ln["cost_centre_id"], ln["vendor_id"], ", ".join(cats))
        groups.setdefault(key, []).append((ln, r))
    rows = []
    for (cc_id, vendor, cats), members in sorted(groups.items()):
        cc = cost_centre_of(d, cc_id) or {}
        item = f"{cc_id} {cc.get('name')}, {vendor_name(d, vendor)} ({vendor}), {cats}"
        each = "; ".join(f"{x['id']} {long_date(x['date'])} {money(x['amount'])} "
                         + (f"on the card of {(x.get('bought') or {}).get('card_holder_id')}"
                            if (x.get("bought") or {}).get("how") == "purchasing card" else "by direct invoice")
                         for x, _ in members)
        total = sum(c(x["amount"]) for x, _ in members)
        marks = {r["mark"] for _, r in members}
        n = len(members)
        head = f"{plural(n, 'line')}, " + (f"together {money_c(total)}" if n > 1 else money_c(total)) + f": {each}"
        if marks & {"disagree", "rules silent"}:
            why = " ".join(r["sentence"] for _, r in members if r["mark"] in ("disagree", "rules silent"))
            rows.append(measure(item, "MV-4", "cannot tell", f"{head}. {why} Whether the group is outside the agreed routes "
                                                             "cannot be told (MV-4).", "the spend lines and the contracts",
                                cost_centre_id=cc_id, vendor_id=vendor, lines=[x["id"] for x, _ in members]))
            continue
        off = [r for _, r in members if r["mark"] == "off contract"]
        if off:
            route = (f"off contract: {off[0]['contract_id']}'s {off[0]['contract_supplier']} "
                     f"({off[0]['contract_supplier_id']}) was available")
        else:
            route = f"no contract covers {cats}; the agreed route is a purchase order"
        if n >= REPEAT_LINES:
            mark = "repeat off contract" if off else "repeat no contract"
            text = f"{head}. {route[0].upper() + route[1:]}. {n} lines in the month, repeat buying (MV-2, MV-3)."
        else:
            mark = "once or twice"
            exactly = ", two lines and not three, not repeat buying" if n == 2 else ", not repeat buying"
            text = f"{head}. {route[0].upper() + route[1:]}{exactly} (MV-2)."
        rows.append(measure(item, "MV-1, MV-2, MV-3" if mark.startswith("repeat") else "MV-1, MV-2", mark, text,
                            "the spend lines and the contracts", cost_centre_id=cc_id, vendor_id=vendor,
                            lines=[x["id"] for x, _ in members]))
    rows.sort(key=lambda r: r["item"])   # by cost centre, then supplier's name, then category, as the rows read
    group_marks = [r["standing"] for r in rows]
    outside = sum(c(x["amount"]) for ms in groups.values() for x, _ in ms)
    spend = sum(c(x["amount"]) for x in lines)
    repeat = [r["item"] for r in rows if r["standing"].startswith("repeat")]
    if "cannot tell" in group_marks:
        month_mark = "cannot tell"
    elif repeat:
        month_mark = "follow up"
    else:
        month_mark = "within"
    month_text = (f"{plural(len(lines), 'spend line')} outside a purchase order in {month_words(ym)}, {money_c(spend)}; "
                  f"{plural(sum(len(ms) for ms in groups.values()), 'line')} outside the agreed routes, {money_c(outside)}, in "
                  f"{plural(len(groups), 'group')}; repeat buying in {len(repeat)}"
                  + (f", cannot be told in {group_marks.count('cannot tell')}" if "cannot tell" in group_marks else "")
                  + f" (MV-5).")
    if lines:
        rows.append(measure(MONTH_ROW, "MV-5", month_mark, month_text, "the spend lines of the month"))
    return {**result(rows, MVR_ORDER, MVR_ALL), "lines": lines, "month_sentence": month_text}



# ================================================================== the operations
def register(app, ctx: Ctx) -> None:
    st = ctx.store
    d, today, held, closed, versions = helpers(st)
    month_q = Query("", description="The month, for example July 2026 or 2026-07. Empty, today or a hyphen is the month "
                                    "before the company's date.")

    # ---------------------------------------------------------------- agent 5
    @reg(app, "get", "/maverick-report", "get_maverick_report",
         "Get a closed month's spend outside a purchase order by cost centre, with repeat buying outside the agreed routes worked out",
         "Read one month's spend lines outside a purchase order across every cost centre, in one call: each spend line "
         "(SPL-) dated in the month with its cost centre, supplier, category, amount and how it was bought (a purchasing "
         "card with its holder, or a direct invoice). Then under added_by_the_company: rule_measures, one row per group of "
         "lines outside the agreed routes (cost centre, supplier and category; a line on contract is on the route and in no "
         "group), in the order of cost centre, supplier and category, each with a standing (repeat off contract, repeat no "
         "contract, once or twice, cannot tell) and a sentence with each line, the total and the route (MV-2: three lines "
         "or more are repeat buying, two are not; MV-4: a line the contract's record and its signed text give two ways, or "
         "that bills two categories, cannot be told), then the company's month last (within, follow up, cannot tell), "
         "month_sentence and proposal_the_rules_give. A month not ended answers 409 with the day of its run; a month with "
         "no spend line answers 200 with a sentence. It blocks no card and writes to no cost centre, employee or supplier.")
    def get_maverick_report(month: str = month_q):
        ym, read = closed(month, "Spend outside a purchase order")
        rid = f"MVR-{ym}"
        rec = d().get("pc_maverick_reports", {}).get(rid) or {}
        r = maverick_report(d(), ym)
        head = {"id": rid, "month": month_words(ym), "month_read_sentence": read,
                "drafts_on_file": {"maverick_reports": len(rec.get("drafts", []))}}
        if not r["lines"]:
            return {**head, "spend_lines": [], "added_by_the_company": {
                "rule_measures": [], "sentence": f"No spend line outside a purchase order is held for {month_words(ym)}.",
                "proposal_the_rules_give": None, "note": "Nothing was found to report, and nothing was saved."}}
        return {**head,
                "spend_lines": [{k: x.get(k) for k in ("id", "date", "cost_centre_id", "vendor_id", "category", "categories",
                                                        "amount", "bought", "contract_named")} for x in r["lines"]],
                "added_by_the_company": {"rule_measures": r["rows"], "standings_sentence": r["standings_sentence"],
                                         "month_sentence": r["month_sentence"],
                                         "proposal_the_rules_give": r["proposal_the_rules_give"],
                                         "note": NOTE + " It blocks no card and writes to no one. The procurement lead "
                                                        "decides any follow-up."}}

    @reg(app, "get", "/maverick-reports", "list_maverick_reports", "List the maverick buyer reports saved",
         "List the maverick buyer reports saved as drafts (MVR-<month>): one item for each version saved, oldest first, "
         "each with its id, its month, its version number, who wrote it and when, its rows, its proposal and its summary, "
         "so the last item of a month is its newest. Filter, optional: a month (July 2026 or 2026-07). With none saved the "
         "list is empty and a sentence says so. It reads only.")
    def list_maverick_reports(month: str | None = Query(None, description="Only this month, for example July 2026.")):
        ym = read_review_month(month, st.settings.company_today)[0] if month else None
        items = versions("pc_maverick_reports", f"MVR-{ym}" if ym else None)
        return found(items, looked_for(None, month=month_words(ym) if ym else None), "maverick buyer report")

    @reg(app, "post", "/maverick-report", "save_maverick_report", "Save a maverick buyer report for the procurement lead (draft)",
         "Save the maverick buyer report of one closed month as MVR-<month>: the month, one row per group outside the "
         "agreed routes in the system's order and the company's month last, each with the group, the lines and route, the "
         "rule and a mark (repeat off contract, repeat no contract, once or twice, cannot tell; the month within, follow up "
         "or cannot tell), then the proposal (for the procurement lead, the records cannot tell; repeat buying off "
         "contract to follow up; repeat buying with no contract to source; no repeat buying outside the agreed routes) and "
         "an optional summary. This is a draft, kept with who wrote it, a time and a version number, earlier versions kept. "
         "It blocks no card and writes to no one. Refused with 422, and nothing saved, when a mark, the proposal or the "
         "month cannot be read, no row is sent, or a "
         "text a row needs is blank; 409 for a month not ended.")
    def save_maverick_report(body: MaverickReport):
        ym, _ = closed(body.month, "Spend outside a purchase order")
        rid = f"MVR-{ym}"
        rec = d().setdefault("pc_maverick_reports", {}).setdefault(rid, {"id": rid, "month": ym, "drafts": []})
        ver = st.add_draft(rec, "drafts", {"report_id": rid, "rows": [x.model_dump() for x in body.rows],
                                           "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "report_id": rid, "draft": ver,
                "message": f"Maverick buyer report version {ver['version']} is saved as {rid}. No card was blocked and no "
                           "one was written to."}
