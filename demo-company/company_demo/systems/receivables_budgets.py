"""Receivables, part 3: the budget lines and the budget rules BV-1 to BV-7 (Budget Variance Commentary), registered on
the receivables app.

For a cost centre and a closed month the system works out per account line the variance (actual less budget) and the
percent to one decimal, rounded half up; whether the threshold names the line (more than 10.0% and more than USD 2,000.00,
either way); the explanation parts added up and the unexplained remainder (each way where a revision memo is held and not
entered); whether a stop line went over budget, with the override held or none; the cost centre's totals. The commentary is
saved as a draft. Nothing here changes a budget or posts anything.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from fastapi import HTTPException, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, reg
from ..seed_ledger_close import label_of, window_of
from ..seed_registry import cost_centre_of, employee_of, named
from .ledger_shared import amt, c, clean_proposal, found, long_date, long_time, looked_for, measure, money_c, percent, \
    plural, read_month, signed_money
from .payables_shared import Author, NeededText

MARK = Literal["within threshold", "explained", "unexplained part", "not checked", "control point", "disagree",
               "rules silent", "worked out"]
EXPLAINED = "for the finance business partner, fully explained"
TO_FOLLOW = "for the finance business partner, unexplained variance to follow up"
CONTROL = "for the finance business partner, a control point first"
DISAGREE = "for the finance business partner, the records disagree"
SILENT = "for the finance business partner, the rules do not cover it"
PROPOSAL = Literal["for the finance business partner, fully explained",
                   "for the finance business partner, unexplained variance to follow up",
                   "for the finance business partner, a control point first",
                   "for the finance business partner, the records disagree",
                   "for the finance business partner, the rules do not cover it"]
THRESHOLD_PERCENT = Decimal("10.0")
THRESHOLD_AMOUNT = 200000  # cents


class VarianceRow(ForgivingModel):
    account_line: NeededText = Field(..., min_length=1, description="The account line (6150 temporary staff), or for the last row "
                                                             "'Cost centre total'. Never a hyphen.")
    budget_actual_and_variance: NeededText = Field(..., min_length=1, description=(
        "The budget, the actual, the variance and the percent as the system gave them."))
    explained_and_unexplained: str = Field("-", description="Each part with its kind and amount, and the unexplained "
                                                            "remainder, or a hyphen.")
    mark: MARK = Field(..., description="One of: within threshold, explained, unexplained part, not checked, control point, "
                                        "disagree, rules silent, worked out.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class VarianceCommentary(ForgivingModel):
    rows: list[VarianceRow] = Field(..., min_length=1, description="One row per account line in account order; the last row "
                                                                   "is the cost centre total.")
    commentary: str = Field("", description="One or two sentences for each commented line, in the system's figures, adding "
                                            "no reason. Empty when no line is commented.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the finance business partner, the rules do not cover it; the records disagree; a "
        "control point first; unexplained variance to follow up; fully explained (each after 'for the finance business "
        "partner, '). Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the finance business partner. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def _commented(var: int, budget: int) -> bool:
    if budget == 0:
        return False
    over_pct = Decimal(abs(var)) * 100 > THRESHOLD_PERCENT * Decimal(budget)
    return over_pct and abs(var) > THRESHOLD_AMOUNT


def variance_of(d: dict, b: dict) -> dict:
    accounts = d.get("gl_accounts", {})
    rows, commentary = [], []
    memos = {m["account"]: m for m in b.get("revision_memos", []) if not m.get("entered_on_the_budget_line")}
    tot_b = tot_a = 0
    tot_b_memo = 0
    lines = sorted(b["lines"], key=lambda x: x["account"])
    entries = [(x["account"], x) for x in lines] + [(u["account"], {"unbudgeted": True, **u}) for u in b.get("unbudgeted_actuals", [])]
    for acct, x in sorted(entries, key=lambda e: e[0]):
        name = accounts.get(acct, {}).get("name", "").lower()
        label = f"{acct} {name}".strip()
        if x.get("unbudgeted"):
            actual = c(x["actual"])
            tot_a += actual
            rows.append(measure(label, "BV-7", "rules silent",
                                f"An actual of {money_c(actual)} on an account with no budget line; the percent cannot be "
                                "told. The rules hold nothing on it (BV-7).", "the budget line and the ledger",
                                account=acct, budget=None, actual=amt(actual), variance=None, percent=None))
            continue
        budget, actual = c(x["budget"]), c(x["actual"])
        var = actual - budget
        pct = percent(var, budget)
        parts = x.get("parts", [])
        psum = sum(c(p["amount"]) for p in parts)
        left = var - psum
        tot_b += budget
        tot_a += actual
        memo = memos.get(acct)
        tot_b_memo += c(memo["new_budget"]) if memo else budget
        head = f"budget {money_c(budget)}, actual {money_c(actual)}, {signed_money(var)}, {pct:.1f}%"
        parts_text = "; ".join(f"{p['kind']} {signed_money(c(p['amount']))} ({p['record']})" for p in parts)
        facts = {"account": acct, "budget": amt(budget), "actual": amt(actual), "variance": amt(var), "percent": pct,
                 "commented": _commented(var, budget), "parts_added_up": amt(psum), "unexplained": amt(left),
                 "action": x["action"]}
        if memo:
            mb = c(memo["new_budget"])
            mvar = actual - mb
            mpct = percent(mvar, mb)
            mleft = mvar - psum
            text = (f"By the budget line {head}, parts {signed_money(psum)}, {money_c(abs(left))} unexplained; by {memo['id']} "
                    f"(approved by {named(d, memo['approved_by'])} on {long_date(memo['approved_at'])}, not entered on the "
                    f"budget line) budget {money_c(mb)}, {signed_money(mvar)}, {mpct:.1f}%, unexplained "
                    f"{money_c(abs(mleft))}; each after its record, neither chosen (BV-5).")
            rows.append(measure(label, "BV-5", "disagree", text, "the budget line and the revision memo",
                                **facts, by_the_memo={"budget": amt(mb), "variance": amt(mvar), "percent": mpct,
                                                      "unexplained": amt(mleft)}))
            continue
        if x["action"] == "stop" and var > 0:
            ov = x.get("stop_override")
            fc = ov and (employee_of(d, ov["recorded_by"]) or {}).get("position_id") == "POS-2002"
            ov_text = (f"the override {ov['reference']} was recorded by {named(d, ov['recorded_by'])} on "
                       f"{long_date(ov['recorded_at'])}" if ov else "no override is held")
            if ov and not fc:
                ov_text += ", and no override by the finance controller is held"
            text = (f"{head} over a stop line; {ov_text} (BV-4); parts {signed_money(psum)}"
                    + (f"; {parts_text}" if parts else "") + f"; unexplained {money_c(abs(left))}. The row names the record "
                                                              "and no motive.")
            rows.append(measure(label, "BV-4", "control point", text, "the budget line", **facts,
                                override=ov, override_by_the_finance_controller=bool(fc)))
            if _commented(var, budget):
                commentary.append({"account": acct, "name": name, "variance": amt(var), "percent": pct,
                                   "parts": parts, "unexplained": amt(left)})
            continue
        if x["action"] == "ignore":
            rows.append(measure(label, "BV-4", "not checked", f"{head}; action ignore: given and not commented (BV-4).",
                                "the budget line", **facts))
            continue
        if not _commented(var, budget):
            why = ""
            if var and Decimal(abs(var)) * 100 == THRESHOLD_PERCENT * Decimal(budget):
                why = ", exactly 10.0%, not commented (BV-2)"
            elif abs(var) == THRESHOLD_AMOUNT:
                why = ", exactly USD 2,000.00, not commented (BV-2)"
            elif Decimal(abs(var)) * 100 > THRESHOLD_PERCENT * Decimal(budget) and var:
                why = ", not more than USD 2,000.00"
            rows.append(measure(label, "BV-2", "within threshold", f"{head}{why}.", "the budget line", **facts))
            continue
        mark = "explained" if left == 0 else "unexplained part"
        rows.append(measure(label, "BV-3", mark, f"{head}; parts {signed_money(psum)}" + (f" ({parts_text})" if parts else "")
                            + f"; unexplained {money_c(abs(left))}.", "the budget line", **facts))
        commentary.append({"account": acct, "name": name, "variance": amt(var), "percent": pct, "parts": parts,
                           "unexplained": amt(left)})
    tvar = tot_a - tot_b
    tpct = percent(tvar, tot_b)
    text = f"Budget {money_c(tot_b)}, actual {money_c(tot_a)}, {signed_money(tvar)}, {tpct:.1f}%"
    facts = {"budget": amt(tot_b), "actual": amt(tot_a), "variance": amt(tvar), "percent": tpct}
    if memos:
        mvar = tot_a - tot_b_memo
        mpct = percent(mvar, tot_b_memo)
        text = (f"By the line: {text[0].lower()}{text[1:]}; by the memo: budget {money_c(tot_b_memo)}, {signed_money(mvar)}, "
                f"{mpct:.1f}%")
        facts["by_the_memo"] = {"budget": amt(tot_b_memo), "variance": amt(mvar), "percent": mpct}
    rows.append(measure("Cost centre total", "BV-1", "worked out", text + ".", "worked out", **facts))
    marks = [r["standing"] for r in rows]
    if "rules silent" in marks:
        proposal = SILENT
    elif "disagree" in marks:
        proposal = DISAGREE
    elif "control point" in marks:
        proposal = CONTROL
    elif "unexplained part" in marks:
        proposal = TO_FOLLOW
    else:
        proposal = EXPLAINED
    return {"rows": rows, "proposal": proposal, "commented_lines": commentary}


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.company_today.isoformat()

    def closed(period: str) -> bool:
        rec = d().get("gl_close_tasks", {}).get(f"CLK-{period}")
        if rec is None:
            return period < today()[:7]
        return rec["tasks"][-1]["state"] == "done"

    def month_asked(month) -> tuple[str, str]:
        if str(month or "").strip().lower() in ("", "today", "-"):
            # A clock run sends no month: it reads the last month ended.
            t0 = st.settings.company_today
            y, m = (t0.year, t0.month - 1) if t0.month > 1 else (t0.year - 1, 12)
            period = f"{y:04d}-{m:02d}"
            return period, f"Read the last month ended, {label_of(period)}, from {str(month or '').strip() or 'an empty value'!r}."
        return read_month(month, st.settings.company_today)

    def line_or_answer(cost_centre_id, month) -> tuple[dict | None, dict | None]:
        cc = str(cost_centre_id or "").strip().upper()
        period, read = month_asked(month)
        bid = f"BUD-{cc}-{period}"
        if not closed(period):
            _, close_day = window_of(period)
            return None, {"id": bid, "month": period, "date_read_sentence": read, "month_closed": False,
                          "sentence": f"The variance commentary for {label_of(period)} is written once the month closes on "
                                      f"{long_date(close_day)}.", "rule_measures": [], "proposal_the_rules_give": None}
        b = d().get("ar_budgets", {}).get(bid)
        if b is None:
            raise HTTPException(404, f"No budget line {bid} is held. {read} Nothing else was looked up and nothing was saved.")
        return b, {"read": read}

    @reg(app, "get", "/budget-lines", "list_budget_lines", "List the budget lines by cost centre or month",
         "List the budget lines as held, BUD-<cost centre>-<period>: the cost centre, the month, the budget holder, and each "
         "account line with its budget, budget action (stop, warn, ignore) and actual. Filters, all optional: a cost centre "
         "(CC-115) and a month (October 2026 or 2026-10; today or a hyphen is the company's month). A search that finds "
         "nothing answers 200 with an empty list and a sentence. Saved commentaries are not listed: drafts_on_file counts "
         "them. It reads only.")
    def list_budget_lines(cost_centre_id: str | None = Query(None, description="Only this cost centre's lines, for example CC-115."),
                          month: str | None = Query(None, description="Only this month, October 2026 or 2026-10.")):
        period = read_month(month, st.settings.company_today)[0] if month is not None else None
        items = [{**{k: v for k, v in x.items() if k != "commentary_drafts"},
                  "drafts_on_file": {"variance_commentaries": len(x.get("commentary_drafts", []))}}
                 for x in d().get("ar_budgets", {}).values()
                 if (not cost_centre_id or x["cost_centre_id"] == cost_centre_id.strip().upper())
                 and (not period or x["period"] == period)]
        return found(items, looked_for(cost_centre=cost_centre_id, month=label_of(period) if period else None),
                     "budget line", "receivables")

    @reg(app, "get", "/budget-lines/variance", "get_variance_commentary",
         "Get a cost centre's month with every budget rule worked out",
         "Read one cost centre's closed month whole, in one call: the budget line BUD-<cost centre>-<period> with the cost "
         "centre from the register and the budget holder recorded on the line; each account line with its account and "
         "name, its budget, its budget action (stop, warn, ignore), its actual from the ledger at the month's close, each "
         "explanation part with its kind (accrual, timing, price, volume), amount, the record it rests on and who recorded "
         "it, any stop override with who recorded it and when, and any revision memo with who approved it and whether it is "
         "entered on the line; any account with an actual and no budget line. Then under added_by_the_company: "
         "rule_measures, one row per account line in account order with the variance (actual less budget; positive over, "
         "negative under) and the percent to one decimal, rounded half up; whether the threshold names it (more than 10.0% "
         "and more than USD 2,000.00, either way; exactly 10.0% or exactly USD 2,000.00 is not commented); the parts added "
         "up and the unexplained remainder; a stop line over budget is a control point naming the override held or none; "
         "an ignore line is not checked; a revision memo not entered gives the line each way (disagree); an account with no "
         "budget line is rules silent with its percent cannot be told; the last row is the cost centre total (each way "
         "where a memo is not entered). Each row has a standing in the words of the marks. Then commented_lines (the "
         "figures the commentary gives) and proposal_the_rules_give. The month is October 2026 or 2026-10; empty, today or "
         "a hyphen is the last month ended. A month not closed (its CL-20 not done) answers 200 with the sentence giving its "
         "close day. A budget line not held answers 404 with its id written out. It changes nothing.")
    def get_variance_commentary(cost_centre_id: str = Query(..., description="The cost centre, for example CC-115."),
                                month: str | None = Query(None, description="The month, October 2026 or 2026-10. Empty, today or a hyphen is the last month ended.")):
        b, extra = line_or_answer(cost_centre_id, month)
        if b is None:
            return extra
        r = variance_of(d(), b)
        cc = cost_centre_of(d(), b["cost_centre_id"]) or {}
        silent = [x["sentence"] for x in r["rows"] if x["standing"] == "rules silent"]
        return {**{k: v for k, v in b.items() if k != "commentary_drafts"}, "date_read_sentence": extra["read"],
                "month_closed": True, "month_written_out": label_of(b["period"]),
                "cost_centre": cc, "budget_holder": named(d(), b.get("budget_holder_id")),
                "drafts_on_file": {"variance_commentaries": len(b.get("commentary_drafts", []))},
                "added_by_the_company": {
                    "rule_measures": r["rows"], "commented_lines": r["commented_lines"],
                    "rules_silent_sentence": " ".join(silent) if silent else "The budget rules cover every line.",
                    "proposal_the_rules_give": r["proposal"],
                    "note": "The system gives the explanations on record only and adds no reason. It changes no budget and "
                            "posts nothing. The finance business partner decides what goes to the budget holder."}}

    @reg(app, "get", "/budget-lines/commentaries", "list_variance_commentaries",
         "List the variance commentaries saved on a budget line",
         "Read every variance commentary saved on one cost centre's budget line for a month, oldest first, each with its "
         "version number, who wrote it and when, its rows, its commentary, its proposal and its summary. A saved commentary "
         "changes nothing. With none saved the list is empty and a sentence says so. A budget line not held answers 404.")
    def list_variance_commentaries(cost_centre_id: str = Query(..., description="The cost centre, for example CC-115."),
                                   month: str | None = Query(None, description="The month, October 2026 or 2026-10. Empty, today or a hyphen is the last month ended.")):
        period, read = month_asked(month)
        bid = f"BUD-{str(cost_centre_id).strip().upper()}-{period}"
        b = d().get("ar_budgets", {}).get(bid)
        if b is None:
            raise HTTPException(404, f"No budget line {bid} is held. {read} Nothing else was looked up.")
        items = b.get("commentary_drafts", [])
        return {"count": len(items), "items": items, "budget_line_id": bid,
                "sentence": f"{plural(len(items), 'commentary', 'commentaries')} saved on {bid}." if items else
                f"No commentary is saved on {bid}."}

    @reg(app, "post", "/budget-lines/commentaries", "save_variance_commentary",
         "Save a variance commentary for the finance business partner (draft)",
         "Save the commentary of one cost centre's closed month: the rows (account line, budget actual and variance, "
         "explained and unexplained, and a mark: within threshold, explained, unexplained part, not checked, control point, "
         "disagree, rules silent, worked out), the commentary, the proposal (for the finance business partner, fully "
         "explained; unexplained variance to follow up; a control point first; the records disagree; the rules do not cover "
         "it) and an optional summary. This is a draft, kept on the budget line with who wrote it, a time and a version "
         "number, earlier versions kept. It changes no budget and posts nothing. Refused with 422, and nothing saved, when a "
         "mark or the proposal is not one of the words above, no row is sent or a text a row needs is blank or a hyphen; 409 for a month not closed; 404 for a "
         "budget line not held.")
    def save_variance_commentary(body: VarianceCommentary,
                                 cost_centre_id: str = Query(..., description="The cost centre, for example CC-115."),
                                 month: str | None = Query(None, description="The month, October 2026 or 2026-10. Empty, today or a hyphen is the last month ended.")):
        b, extra = line_or_answer(cost_centre_id, month)
        if b is None:
            raise HTTPException(409, extra["sentence"] + " Nothing was saved.")
        v = st.add_draft(b, "commentary_drafts", {"budget_line_id": b["id"], "rows": [r.model_dump() for r in body.rows],
                                                  "commentary": body.commentary, "proposal": body.proposal,
                                                  "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "budget_line_id": b["id"], "draft": v,
                "message": f"Commentary version {v['version']} is saved on {b['id']}. No budget was changed."}
