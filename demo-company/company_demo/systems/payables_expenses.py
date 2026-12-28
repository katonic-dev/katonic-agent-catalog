"""Payables, part 3: expense claims with the expense policy EX-1 to EX-8 (Expense Claim Review), registered on the payables
app.

For a claim the system works out, per line, the policy limit for the claimant's grade band and the amount over or under it,
whether a receipt is needed and held, the mileage at the policy rate, the days from the expense date to the date submitted;
the meal lines of each day added up against the daily limit; the claim total; whether the approver is the claimant's manager
and not the claimant, with the approver's limit; every other claim by the same claimant submitted the same day; and the
figures under each record where a receipt and a company card line give a line's amount. The review is saved as a draft.
Nothing here approves, pays or changes a line.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from fastapi import Path, Query
from pydantic import Field, field_validator

from ..common import Ctx, ForgivingModel, not_found, reg
from ..seed_common import days_between
from ..seed_payables_expenses import (BANDS, LATE_AFTER_DAYS, MEAL_WORDS, MILEAGE_RATE, RECEIPT_FROM, SPLIT_LIMIT, band_of,
                                      policy_of)
from ..seed_registry import GRADE_RANK, approver_limit, covers, employee_of, management_line, named
from .payables_shared import (Author, NeededText, clean_proposal, found, join, long_date, long_time, looked_for, measure,
                              money, plural, r2, read_date, received_only, standings_sentence)

DRAFTS = {"review_drafts": "expense_claim_reviews"}
MARK = Literal["within policy", "over the limit", "receipt missing", "late", "met", "not met", "nothing found", "control point",
               "disagree", "rules silent"]
WITHIN = "for the expenses team lead, within policy"
BACK = "back to the claimant for receipts or corrections"
CONTROL = "for the expenses team lead, a control point first"
DISAGREE = "for the expenses team lead, the records disagree"
SILENT = "for the expenses team lead, the policy does not cover it"
PROPOSAL = Literal["for the expenses team lead, within policy", "back to the claimant for receipts or corrections",
                   "for the expenses team lead, a control point first", "for the expenses team lead, the records disagree",
                   "for the expenses team lead, the policy does not cover it"]


class ReviewRow(ForgivingModel):
    line_or_check: NeededText = Field(..., min_length=1, description="The claim line (Line 2, hotel night), the meals of a day, the "
                                                              "approver or the split check. Never a hyphen.")
    what_the_records_show: NeededText = Field(..., min_length=1, description=(
        "What the records show, in one line, with the amounts, limits and days as the system gave them. Where nothing was "
        "found, say so in plain words."))
    rule: str = Field("-", description="The expense rule, EX-1 to EX-8. A hyphen when there is none.")
    mark: MARK = Field(..., description="One of: within policy, over the limit, receipt missing, late, met, not met, nothing "
                                        "found, control point, disagree, rules silent.")

    @field_validator("mark", mode="before")
    @classmethod
    def _mark_as_written(cls, value):
        return clean_proposal(value, MARK.__args__)


class ClaimReview(ForgivingModel):
    rows: list[ReviewRow] = Field(..., min_length=1, description="One row for each line, one for each day with meals, then the "
                                                                 "approver and the split check.")
    proposal: PROPOSAL = Field(..., description=(
        "The first that applies: for the expenses team lead, the policy does not cover it; for the expenses team lead, the "
        "records disagree; for the expenses team lead, a control point first; back to the claimant for receipts or "
        "corrections; for the expenses team lead, within policy. Send the words without the word Proposal in front."))
    summary: str = Field("", description="The few lines of summary for the expenses team lead. May be left empty.")
    drafted_by: Author = Field("agent", description="Who wrote the draft. Free text.")

    @field_validator("proposal", mode="before")
    @classmethod
    def _proposal_as_written(cls, value):
        return clean_proposal(value, PROPOSAL.__args__)


def cents(x) -> int:
    return int((Decimal(str(x)) * 100).to_integral_value())


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    exp_p = Path(..., description="The expense claim's id, for example EXP-7501.")

    def claim_or_404(claim_id: str) -> dict:
        x = d().get("ap_expense_claims", {}).get(claim_id.strip().upper())
        if x is None:
            raise not_found("expense claim", claim_id.strip().upper(),
                            "The payables system holds no expense claim with that id. Nothing else was looked up and nothing "
                            "was saved.")
        return x

    def total_of(x: dict) -> float:
        return sum(cents(ln["amount"]) for ln in x.get("lines", [])) / 100

    def against(amount: float, limit: float, band_text: str, counts: str) -> tuple[bool, str]:
        diff = r2(amount - limit)
        if diff > 0:
            return False, f"the {band_text} limit is {money(limit)} {counts}; {money(diff)} over it"
        if diff == 0:
            return True, f"the {band_text} limit is {money(limit)} {counts}; exactly on the limit, within"
        return True, f"the {band_text} limit is {money(limit)} {counts}; {money(-diff)} under it"

    def line_measure(x: dict, ln: dict, band: int | None) -> dict:
        label = f"Line {ln['line']}, {ln['category']}"
        submitted = x["submitted_at"][:10]
        days = days_between(ln["expense_date"], submitted)
        late = days > LATE_AFTER_DAYS
        if days == LATE_AFTER_DAYS:
            time_text = (f"Submitted {days} days after {long_date(ln['expense_date'])}, on the last day, in time (EX-7).")
        else:
            time_text = (f"Submitted {plural(days, 'day')} after {long_date(ln['expense_date'])}, "
                         + ("late (EX-7)." if late else "in time (EX-7)."))
        head = f"{ln['description']}, {long_date(ln['expense_date'])}, {money(ln['amount'])}."
        receipt = ln.get("receipt") or {}
        pol = policy_of(ln["category"])
        if pol is None:
            rtext = (f" Receipt held, {money(receipt['amount'])}." if receipt.get("held") else " No receipt.")
            return measure(label, "EX-8", "rules silent",
                           f"{head} The policy holds no category {ln['category'].split(':')[0]!r}: the policy holds nothing for "
                           f"it (EX-8).{rtext} {time_text}", "the claim and the expense policy", days_to_submit=days)
        category, counts, limits, _ = pol
        band_text = BANDS[band] if band is not None else "grade"
        facts: dict = {"days_to_submit": days, "policy_category": category}
        standing, parts = "within policy", []
        # the limit
        if ln["category"] == "mileage":
            worked = r2(Decimal(str(ln.get("km") or 0)) * Decimal(str(MILEAGE_RATE)))
            diff = r2(ln["amount"] - worked)
            facts.update(mileage_worked_out=worked, difference=diff)
            if diff > 0:
                standing = "over the limit"
                parts.append(f"{ln.get('km')} km at {money(MILEAGE_RATE)} a km is {money(worked)}; the claim is {money(diff)} "
                             "more (EX-4).")
            else:
                parts.append(f"{ln.get('km')} km at {money(MILEAGE_RATE)} a km is {money(worked)}; the claim is "
                             + ("the same (EX-4)." if diff == 0 else f"{money(-diff)} less (EX-4)."))
            parts.append("Mileage needs no receipt: the kilometres are its record.")
        elif ln["category"] in MEAL_WORDS:
            parts.append(f"A meal line; the meals of {long_date(ln['expense_date'])} are added up against the daily limit (EX-3).")
        elif limits is None:
            parts.append(f"{category.capitalize()}: {counts} (EX-1).")
        else:
            ok, text = against(ln["amount"], limits[band], band_text, counts)
            facts.update(limit=limits[band], amount_over=max(0.0, r2(ln["amount"] - limits[band])))
            parts.append(text[0].upper() + text[1:] + " (EX-1).")
            if not ok:
                standing = "over the limit"
        # the receipt
        if ln["category"] != "mileage":
            needed = ln["amount"] >= RECEIPT_FROM
            facts.update(receipt_needed=needed, receipt_held=bool(receipt.get("held")))
            if needed and receipt.get("held"):
                exact = " Exactly USD 25.00 needs a receipt, and one is held" if cents(ln["amount"]) == cents(RECEIPT_FROM) else \
                    " Receipt held"
                parts.append(f"{exact.strip()}, {money(receipt['amount'])} (EX-2).")
            elif needed:
                parts.append(f"{money(ln['amount'])} needs a receipt, and none is held (EX-2).")
                if standing == "within policy":
                    standing = "receipt missing"
            else:
                parts.append(f"Under {money(RECEIPT_FROM)}: needs no receipt (EX-2).")
        if late and standing == "within policy":
            standing = "late"
        # a company card line that gives another amount
        card = d().get("ap_card_lines", {}).get(ln.get("card_line_id") or "")
        if card and cents(card["amount"]) != cents(receipt.get("amount") or ln["amount"]):
            by = []
            for what, amount in ((f"the receipt", receipt.get("amount") or ln["amount"]),
                                 (f"the company card line {card['id']} of {long_date(card['posted_on'])} ({card['merchant']})",
                                  card["amount"])):
                if limits and pol[3][0] not in MEAL_WORDS and limits[band] is not None:
                    _, text = against(amount, limits[band], band_text, counts)
                    by.append(f"by {what} {money(amount)}: {text}")
                else:
                    by.append(f"by {what} {money(amount)}")
            facts.update(by_record=[{"record": "receipt", "amount": receipt.get("amount")},
                                    {"record": card["id"], "amount": card["amount"]}])
            return measure(label, "EX-1", "disagree",
                           f"{head} " + "; ".join(by)[0].upper() + "; ".join(by)[1:] + ". Each after its record; neither "
                           f"is chosen. {time_text}", "the receipt and the company card line", **facts)
        rule = {"over the limit": "EX-4" if ln["category"] == "mileage" else "EX-1", "receipt missing": "EX-2",
                "late": "EX-7"}.get(standing, "EX-1; EX-2; EX-7")
        return measure(label, rule, standing, f"{head} {' '.join(parts)} {time_text}", "the claim and the expense policy", **facts)

    def review_of(x: dict) -> dict:
        emp = employee_of(d(), x.get("claimant_id")) or {}
        band = band_of(emp.get("grade"))
        rows = [line_measure(x, ln, band) for ln in x.get("lines", [])]
        # the meals of each day
        meal_limit = policy_of("lunch")[2][band] if band is not None else None
        days: dict = {}
        for ln in x.get("lines", []):
            if ln["category"] in MEAL_WORDS:
                days.setdefault(ln["expense_date"], []).append(ln)
        meal_days = []
        for day in sorted(days):
            total = sum(cents(ln["amount"]) for ln in days[day]) / 100
            ok, text = against(total, meal_limit, BANDS[band], "a day")
            meal_days.append({"day": day, "day_written_out": long_date(day), "total": total, "limit": meal_limit,
                              "amount_over": max(0.0, r2(total - meal_limit))})
            what = join(f"{ln['category']} {money(ln['amount'])}" for ln in days[day])
            rows.append(measure(f"Meals of {long_date(day)}", "EX-3", "within policy" if ok else "over the limit",
                                f"{what}: {money(total)} of {money(meal_limit)}; {text} (EX-3).", "the claim and the expense policy",
                                total=total, limit=meal_limit, amount_over=max(0.0, r2(total - meal_limit))))
        total = total_of(x)
        # the approver
        approver, manager = x.get("approver_id"), emp.get("manager_id")
        lim = approver_limit(d(), approver, "expense claims", x["submitted_at"][:10])
        is_manager, is_claimant = approver == manager, approver == x.get("claimant_id")
        within = covers(lim, total)
        line_up = management_line(d(), x.get("claimant_id"))
        countersigners = [m for m in line_up if GRADE_RANK.get(m.get("grade"), 0) >= 6]
        needs_countersign = total > SPLIT_LIMIT
        amount_text = "no upper limit" if lim.get("no_upper_limit") else money(lim.get("up_to"))
        if is_claimant:
            text = (f"The approver named is {named(d(), approver)}, the claimant; the manager in the register is "
                    f"{named(d(), manager)}.")
            standing = "control point"
        elif not is_manager:
            text = (f"The approver named is {named(d(), approver)}, not the claimant's manager in the register, "
                    f"{named(d(), manager)}.")
            standing = "control point"
        else:
            text = (f"The approver named is {named(d(), approver)}, the claimant's manager in the register, not the claimant; "
                    + (f"holds {lim['limit_id']} for expense claims, {amount_text}, against the total {money(total)}: "
                       f"{'within' if within else 'over it'}." if lim.get("limit_id") else "holds no expense limit."))
            standing = "met" if within else "not met"
        if needs_countersign:
            signed = x.get("countersigned_by")
            text += (f" The total is over {money(SPLIT_LIMIT)}: it also needs a countersign by grade G6 or above in the "
                     f"claimant's management line ({join(named(d(), m['id']) for m in countersigners) or 'none held'}); "
                     + (f"countersigned by {named(d(), signed)}." if signed else "none is recorded."))
            if not signed and standing == "met":
                standing = "not met"
        rows.append(measure("Approver", "EX-5", standing, text.rstrip(".") + " (EX-5).", "the claim, the register and the approval matrix",
                            approver_is_the_manager=is_manager, approver_is_the_claimant=is_claimant, limit=lim,
                            needs_countersign=needs_countersign))
        # the split check
        same_day = [o for o in d().get("ap_expense_claims", {}).values()
                    if o["id"] != x["id"] and o.get("claimant_id") == x.get("claimant_id")
                    and o.get("submitted_at", "")[:10] == x["submitted_at"][:10]]
        together = r2(total + sum(total_of(o) for o in same_day))
        claims = [x] + sorted(same_day, key=lambda o: o["id"])
        split = bool(same_day) and all(total_of(o) <= SPLIT_LIMIT for o in claims) and together > SPLIT_LIMIT
        if split:
            listed = join(f"{o['id']}, {money(total_of(o))}" for o in sorted(claims, key=lambda o: o["id"]))
            rows.append(measure("Split check", "EX-6", "control point",
                                f"{listed}, submitted by {named(d(), x['claimant_id'])} on {long_date(x['submitted_at'])}, each "
                                f"USD 1,000.00 or less, together {money(together)}; as one claim it would need a countersign by "
                                "grade G6 or above in the claimant's management line (EX-6).", "the expense claims",
                                claims=[o["id"] for o in claims], together=together))
        else:
            rows.append(measure("Split check", "EX-6", "nothing found",
                                (f"Other claims by the claimant submitted on {long_date(x['submitted_at'])}: "
                                 f"{join(o['id'] for o in same_day)}, together {money(together)}; not a split claim."
                                 if same_day else f"No other claim by the claimant was submitted on "
                                                  f"{long_date(x['submitted_at'])}."), "the expense claims"))
        marks = [r["standing"] for r in rows]
        if "rules silent" in marks:
            proposal = SILENT
        elif "disagree" in marks:
            proposal = DISAGREE
        elif "control point" in marks:
            proposal = CONTROL
        elif any(m in marks for m in ("over the limit", "receipt missing", "late", "not met")):
            proposal = BACK
        else:
            proposal = WITHIN
        return {"rows": rows, "proposal": proposal, "emp": emp, "band": band, "meal_days": meal_days, "total": total,
                "same_day": same_day, "together": together, "lim": lim}

    def whole(x: dict) -> dict:
        m = review_of(x)
        emp = m["emp"]
        silent = [r["sentence"] for r in m["rows"] if r["standing"] == "rules silent"]
        cards = [d().get("ap_card_lines", {}).get(ln.get("card_line_id")) for ln in x.get("lines", []) if ln.get("card_line_id")]
        return {**received_only(x, DRAFTS), "added_by_the_company": {
            "claimant": {"id": emp.get("id"), "name": emp.get("name"), "title": emp.get("title"), "grade": emp.get("grade"),
                         "grade_band": BANDS[m["band"]] if m["band"] is not None else None,
                         "manager": named(d(), emp.get("manager_id")), "cost_centre": named(d(), emp.get("cost_centre_id"))},
            "approver": named(d(), x.get("approver_id")),
            "submitted_at_written_out": long_time(x["submitted_at"]),
            "company_card_lines": [c for c in cards if c],
            "meals_by_day": m["meal_days"],
            "claim_total": m["total"], "claim_total_written_out": money(m["total"]),
            "approver_limit": m["lim"],
            "other_claims_submitted_the_same_day": [{"id": o["id"], "total": total_of(o), "approver_id": o.get("approver_id")}
                                                     for o in m["same_day"]],
            "total_with_the_same_day_claims": m["together"],
            "rule_measures": m["rows"],
            "standings_sentence": standings_sentence(m["rows"]),
            "rules_silent_sentence": " ".join(silent) if silent else "The expense policy holds something for every line of "
                                                                     "this claim.",
            "proposal_the_rules_give": m["proposal"],
            "note": "The system approves nothing, pays nothing and changes no line. The expenses team lead decides; the "
                    "claimant's manager approves a claim.",
        }}

    # ------------------------------------------------------------ operations
    @reg(app, "get", "/expense-claims", "list_expense_claims", "List or search the expense claims",
         "List the expense claims as held: id, claimant_id, submitted_at, approver_id (the approver named on the claim), "
         "purpose, state (submitted, approved, paid), and lines (line, category, description, expense_date, amount, km for "
         "mileage, receipt held and the amount it gives, card_line_id). Filters, all optional: a claimant, a state, and the "
         "date submitted (YYYY-MM-DD or 1 Dec 2026; today or a hyphen is the company date; leave it out for every date). A "
         "search that finds nothing answers 200 with an empty list and a sentence. Saved reviews are not listed: "
         "drafts_on_file counts them. It reads only.")
    def list_expense_claims(claimant_id: str | None = Query(None, description="Only this claimant's claims, for example EMP-3036."),
                            state: str | None = Query(None, description="submitted, approved or paid."),
                            submitted_on: str | None = Query(None, description="Only claims submitted on this date. Today or a hyphen is the company date.")):
        day, read = read_date(submitted_on, st.settings.company_today) if submitted_on is not None else (None, None)
        items = [received_only(x, DRAFTS) for x in d().get("ap_expense_claims", {}).values()
                 if (not claimant_id or x.get("claimant_id") == claimant_id.strip().upper())
                 and (not state or x.get("state") == state.strip().lower())
                 and (not day or x.get("submitted_at", "")[:10] == day)]
        out = found(items, looked_for(set(), claimant=claimant_id, state=state, submitted_on=long_date(day) if day else None),
                    "expense claim")
        if read:
            out["date_read"], out["date_read_sentence"] = day, read
        return out

    @reg(app, "get", "/expense-claims/{claim_id}", "get_expense_claim", "Get one expense claim as held",
         "Read one expense claim as held, with the fields the list gives. Nothing is worked out here: the review read does "
         "that. Saved reviews are not part of this read: drafts_on_file only counts them. An id the system does not hold "
         "answers 404 with the id written out. It reads only.")
    def get_expense_claim(claim_id: str = exp_p):
        return received_only(claim_or_404(claim_id), DRAFTS)

    @reg(app, "get", "/expense-claims/{claim_id}/review", "get_expense_claim_review",
         "Get one expense claim with every policy rule worked out",
         "Read one expense claim whole, in one call. First the claim as held. Then, under added_by_the_company: the claimant "
         "from the register (grade, grade band, manager, cost centre); the approver named; any company card line a line names; "
         "the meal lines of each day added up against the daily meal limit for the grade band; the claim total; the approver's "
         "expense limit; every other claim by the same claimant submitted the same day with its total, and the totals "
         "together; rule_measures, one row per line (the policy limit for the grade band and the amount over or under it, an "
         "amount equal to the limit being within; whether a receipt is needed, from USD 25.00 including exactly USD 25.00, and "
         "held; mileage at USD 0.45 a km against the claim, mileage needing no receipt; the days from the expense date to the "
         "date submitted, the 60th day being in time; where a receipt and a company card line give different amounts, the "
         "figures under each; a category the policy does not hold, rules silent), one row per day with meals, then the "
         "approver (the claimant's manager in the register, not the claimant, with a limit of at least the total; over USD "
         "1,000.00 also a countersign by grade G6 or above in the management line) and the split check (two or more claims "
         "the same day, each USD 1,000.00 or less, together over USD 1,000.00). Each row has a standing in the words of the "
         "marks (within policy, over the limit, receipt missing, late, met, not met, nothing found, control point, disagree, "
         "rules silent), a sentence and a source; then proposal_the_rules_give. It approves and pays nothing. An id the system "
         "does not hold answers 404 with the id written out.")
    def get_expense_claim_review(claim_id: str = exp_p):
        return whole(claim_or_404(claim_id))

    @reg(app, "get", "/expense-claims/{claim_id}/reviews", "list_expense_claim_reviews",
         "List the reviews saved on an expense claim",
         "Read every review saved on one claim, oldest first, each with its version number, who wrote it and when, its rows, "
         "its proposal and its summary. A saved review approves nothing. With none saved the list is empty and a sentence says "
         "so. An id the system does not hold answers 404 with the id written out. It reads only.")
    def list_expense_claim_reviews(claim_id: str = exp_p):
        x = claim_or_404(claim_id)
        items = x.get("review_drafts", [])
        return {"count": len(items), "items": items, "claim_id": x["id"],
                "sentence": f"{plural(len(items), 'review')} saved on {x['id']}." if items else f"No review is saved on {x['id']}."}

    @reg(app, "post", "/expense-claims/{claim_id}/reviews", "save_expense_claim_review",
         "Save an expense claim review for the expenses team lead (draft)",
         "Save the review of one claim: one row for each line, one for each day with meals, then the approver and the split "
         "check, each with the line or check, what the records show, the rule and a mark (within policy, over the limit, "
         "receipt missing, late, met, not met, nothing found, control point, disagree, rules silent), then the proposal (for "
         "the expenses team lead, within policy; back to the claimant for receipts or corrections; for the expenses team lead, "
         "a control point first; for the expenses team lead, the records disagree; for the expenses team lead, the policy does "
         "not cover it) and an optional summary. This is a draft: stored with who wrote it, a time and a version number, with "
         "earlier versions kept. It approves nothing, pays nothing and changes no line. Refused with 422, and nothing saved, "
         "when a mark or the proposal is not one of the words above, no row is sent or "
         "a text a row needs is blank or a hyphen. An id the system does not hold answers "
         "404 and nothing is saved.")
    def save_expense_claim_review(body: ClaimReview, claim_id: str = exp_p):
        x = claim_or_404(claim_id)
        v = st.add_draft(x, "review_drafts", {"claim_id": x["id"], "rows": [r.model_dump() for r in body.rows],
                                              "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "claim_id": x["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {x['id']}. Nothing was approved or paid."}
