"""Payroll (HR group 2): pay elements, the payroll calendar, payroll changes with the payroll
rules PC-1 to PC-7 (Payroll Change Review), payslips, the overtime conditions and approvals, and the variable pay plans with
their results and the plan rules VP-1 to VP-8 (Variable Pay Check).

For a payroll change the system works out the new salary's position in the grade's band, the payroll month the change falls
in and why, the back pay against the submitter's figure, the yearly amount against the approver's limit, whether the
approver is the person changed or the submitter, and the figures under each record where the change and the record behind
its reason disagree. For a quarter of variable pay it works out each result's achievement, the curve's factor, the cap, the
proration, the eligibility on the payment date, a discretionary change as a percent of the calculated payout, the system's
payout against the stated payout, and the figures under each record where two disagree. Nothing here approves, applies or
changes pay, approves a discretionary change or corrects a result.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from typing import Annotated

from fastapi import HTTPException, Path, Query
from pydantic import Field, create_model, field_validator

from ..common import Ctx, conflict, make_subapp, reg
from ..seed_common import long_date, long_time, minutes_between
from ..seed_registry import approver_limit, employee_of, named
from .ledger_shared import YEARS, month_in, once
from .payables_shared import Author, needed
from .people_shared import (draft_model, facts_of, grade_row, join, measure, month_label, plural, read_date, row_model,
                            strip, who)

KEY = "payroll"
TITLE = "Payroll"
LINE = ("Pay elements, the payroll calendar, payroll changes, payslips, overtime conditions and approvals, variable pay "
        "plans and results, and the payroll and plan rules.")

PC_MARKS = ("met", "not met", "does not apply", "disagree", "rules silent", "control point", "personal data point")
PC_PROPOSALS = ("for the payroll officer, ready for the payroll", "back to the submitter to correct the change",
                "for the payroll officer, a rule not met", "for the payroll officer, the records disagree",
                "for the payroll officer, the rules do not cover it")
VP_MARKS = ("agrees", "difference", "not eligible", "approval missing", "disagree", "rules silent", "personal data point")
VP_PROPOSALS = ("for the reward manager, every result agrees with the plan",
                "for the reward manager, results to correct before payment", "for the reward manager, the records disagree",
                "for the reward manager, the rules do not cover it")
REASON_RECORD = {"annual review": "review record", "promotion": "promotion record", "allowance": "assignment",
                 "one-off award": "approval"}
ORDINAL = {1: "first", 2: "second", 3: "third", 4: "fourth"}
PAY_LIMITS = ("AL-3", "AL-4", "AL-5")


# ------------------------------------------------------------------ amounts
def c2(x) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def frac_c2(f: Fraction) -> Decimal:
    return (Decimal(f.numerator) / Decimal(f.denominator)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def amt(x) -> str:
    """5100 -> '5,100.00'."""
    return f"{float(x):,.2f}"


def whole(x) -> str:
    return f"{float(x):,.0f}"


def one_dec(f: Fraction) -> Decimal:
    return (Decimal(f.numerator) / Decimal(f.denominator)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def pct(x: Decimal) -> str:
    """Decimal('87.50') -> '87.5%', Decimal('150') -> '150%'."""
    text = format(x.normalize(), "f")
    return f"{text}%"


# ------------------------------------------------------------------ the payroll calendar
def calendar_of(d: dict, period: str) -> dict:
    held = d.get("py_payroll_calendar", {}).get(period)
    if held:
        return held
    from ..seed_payroll import calendar_month
    return calendar_month(int(period[:4]), int(period[5:7]))


def next_period(period: str) -> str:
    y, m = int(period[:4]), int(period[5:7])
    return f"{y + (m == 12)}-{m % 12 + 1:02d}"


def month_paid(d: dict, received: str, effective: str | None, named_month: str | None = None) -> dict:
    """The payroll month a change is paid in (PC-6): the month of receipt when received at or before its cut-off, else the
    next month; a later effective month (or a later named payroll month) wins."""
    p = received[:7]
    cal = calendar_of(d, p)
    after = received > cal["cut_off"]
    by_receipt = next_period(p) if after else p
    minutes = minutes_between(cal["cut_off"], received)
    month, why = by_receipt, ""
    later = max([x for x in ((effective or "")[:7], named_month or "") if x] or [""])
    if later and later > by_receipt:
        month = later
    if month != by_receipt:
        why = (f"Effective {long_date(effective)}, a later month: {month_label(month)} payroll, the effective month."
               if effective and effective[:7] == month else f"The payroll month named, {month_label(month)}.")
    elif after:
        gap = f"{plural(minutes, 'minute')} after" if minutes < 120 else "after"
        why = (f"Received {long_time(received)}, {gap} the {month_label(p)} cut-off ({long_time(cal['cut_off'])}): "
               f"{month_label(month)} payroll. A change after the cut-off goes to the next month; this is not an error.")
    elif received == cal["cut_off"]:
        why = (f"Received {long_time(received)}, exactly the {month_label(p)} cut-off: {month_label(month)} payroll. A "
               "change received at or before 18:00 on the cut-off is paid that month.")
    else:
        why = (f"Received {long_time(received)}, before the {month_label(p)} cut-off ({long_time(cal['cut_off'])}): "
               f"{month_label(month)} payroll.")
    return {"payroll_month": month, "payroll_month_written": month_label(month), "cut_off_read": cal["cut_off"],
            "received_after_the_cut_off": after, "minutes_from_the_cut_off": minutes, "sentence": why,
            "first_day": f"{month}-01", "pay_day": calendar_of(d, month)["pay_day"]}


def monthly_difference(ch: dict) -> Fraction:
    old, new = Fraction(str(ch.get("old_amount") or 0)), Fraction(str(ch.get("new_amount") or 0))
    return (new - old) / 12 if ch.get("amount_basis") == "yearly" else new - old


def back_pay(ch: dict, effective: str | None, first_day: str) -> tuple[Decimal | None, str]:
    """The monthly difference times the whole months from the effective date to the first day of the payroll month; a part
    month by calendar days. None when the change is not backdated."""
    if not effective or effective >= first_day:
        return None, ""
    diff = monthly_difference(ch)
    e = date.fromisoformat(effective)
    months, cursor = 0, e
    end = date.fromisoformat(first_day)
    while True:
        y, m = cursor.year + (cursor.month == 12), cursor.month % 12 + 1
        try:
            nxt = cursor.replace(year=y, month=m)
        except ValueError:
            break
        if nxt > end:
            break
        months, cursor = months + 1, nxt
    total = diff * months
    part_days = (end - cursor).days
    if part_days:
        month_days = ((cursor.replace(day=1) + timedelta(days=32)).replace(day=1) - cursor.replace(day=1)).days
        total += diff * Fraction(part_days, month_days)
    covered = [month_label(f"{(e.year * 12 + e.month - 1 + i) // 12}-{(e.month - 1 + i) % 12 + 1:02d}") for i in range(months)]
    text = join(covered) + (f" and {part_days} days" if part_days else "")
    return frac_c2(total), text


def yearly_amount(ch: dict) -> Decimal:
    basis = ch.get("amount_basis")
    if basis == "single":
        return c2(ch.get("new_amount") or 0)
    diff = Fraction(str(ch.get("new_amount") or 0)) - Fraction(str(ch.get("old_amount") or 0))
    return frac_c2(diff * 12 if basis == "monthly" else diff)


def pay_limit(d: dict, approver: str, on: str | None) -> dict:
    lim = approver_limit(d, approver, "offers", on)
    if lim.get("limit_id") not in PAY_LIMITS:
        return {"limit_id": None, "up_to": 0.0}
    return lim


# ------------------------------------------------------------------ Payroll Change Review
def review(d: dict, ch: dict) -> dict:
    emp = employee_of(d, ch["employee_id"]) or {}
    elements = d.get("py_pay_elements", {})
    element = elements.get(ch["component"])
    rec = d.get("pp_pay_records", {}).get(ch.get("reason_record_id") or "")
    rows, stand = [], {}

    def add(rule, standing, sentence, source, **facts):
        rows.append(measure(rule, rule, standing, sentence, source, **facts))
        stand[rule] = standing

    rec_eff = (rec or {}).get("effective_date")
    disagree = bool(rec_eff and ch.get("effective_date") and rec_eff != ch["effective_date"])
    pm = month_paid(d, ch["received_at"], ch.get("effective_date"), ch.get("payroll_month"))
    pm_rec = month_paid(d, ch["received_at"], rec_eff, ch.get("payroll_month")) if disagree else None
    grade = ch.get("new_grade") or emp.get("grade")
    band = grade_row(d, grade)
    added: dict = {"payroll_month": pm}

    # PC-1
    if ch["component"] != "base salary":
        add("PC-1", "does not apply", f"The rule applies to base salary only; the component is {ch['component']}.",
            "the payroll rules")
    elif not band:
        add("PC-1", "rules silent", f"The grade table holds no band for {grade}.", "the grade table")
    else:
        lo, hi, new = Fraction(str(band["band_minimum"])), Fraction(str(band["band_maximum"])), Fraction(str(ch["new_amount"]))
        position = one_dec((new - lo) / (hi - lo) * 100)
        inside = lo <= new <= hi
        edge = (f", {whole(new - hi)} over the band's {whole(hi)}" if new > hi else
                f", {whole(lo - new)} under the band's {whole(lo)}" if new < lo else "")
        add("PC-1", "met" if inside else "not met",
            f"{whole(new)} against the {grade} band {whole(lo)} to {whole(hi)}{edge}, position in band {position}%"
            + (f" (the new grade, with the promotion)" if ch.get("new_grade") else "") + ".",
            "the grade table", new_salary=float(new), grade=grade, band_minimum=float(lo), band_maximum=float(hi),
            position_in_band_percent=float(position))
        added.update(position_in_band_percent=float(position), band={"grade": grade, "minimum": float(lo),
                                                                      "maximum": float(hi)})

    # PC-2 and PC-3
    bp, bp_months = back_pay(ch, ch.get("effective_date"), pm["first_day"])
    entered = c2(ch["back_pay_entered"]) if ch.get("back_pay_entered") is not None else None
    if element is None:
        add("PC-2", "rules silent",
            f"A {ch['component']}" + (" and its recovery are" if ch.get("recovery") else " is")
            + " not among the pay elements, and the rules hold nothing on a deduction.", "the pay elements",
            component=ch["component"], amount=ch.get("new_amount"), recovery=ch.get("recovery"))
    elif disagree:
        add("PC-2", "disagree",
            f"By {ch['id']}, effective {long_date(ch['effective_date'])}; by the {rec['kind']} {rec['id']}, effective "
            f"{long_date(rec_eff)}. Neither is chosen.", f"the change and {rec['id']}",
            effective_by_the_change=ch["effective_date"], effective_by_the_record=rec_eff)
    else:
        problems = []
        if element.get("temporary") and not ch.get("end_date"):
            asg = rec if rec and rec.get("kind") == "assignment" else None
            problems.append("a temporary allowance with no end date"
                            + (f"; the assignment ends {long_date(asg['to'])}" if asg and asg.get("to") else ""))
        if ch["component"] == "one-off award" and not ch.get("payroll_month"):
            problems.append("a one-off award with no payroll month")
        if ch.get("new_amount") is None or (ch["component"] != "one-off award" and not ch.get("effective_date")):
            problems.append("no new amount or no effective date")
        add("PC-2", "not met" if problems else "met",
            ("Not met: " + "; ".join(problems) + "." if problems else
             f"One component, {ch['component']}, new amount {amt(ch['new_amount'])}"
             + (f", effective {long_date(ch['effective_date'])}" if ch.get("effective_date") else "")
             + (f", payroll month {month_label(ch['payroll_month'])}" if ch.get("payroll_month") else "")
             + (f", ends {long_date(ch['end_date'])}" if ch.get("end_date") else "") + "."),
            "the change and the pay elements", component=ch["component"])
    if disagree:
        bp_r, months_r = back_pay(ch, rec_eff, pm_rec["first_day"])
        a = (f"by {ch['id']}, effective {long_date(ch['effective_date'])}, back pay {amt(bp)} for {bp_months}, entered "
             f"{amt(entered or 0)}" if bp is not None else f"by {ch['id']}, not backdated")
        b = (f"by the {rec['kind']} {rec['id']}, effective {long_date(rec_eff)}, "
             + (f"back pay {amt(bp_r)} for {months_r}" if bp_r is not None else "no back pay"))
        add("PC-3", "disagree", f"{a[0].upper() + a[1:]}; {b}. Neither is chosen.", f"the change and {rec['id']}",
            back_pay_by_the_change=float(bp) if bp is not None else None,
            back_pay_by_the_record=float(bp_r) if bp_r is not None else 0.0,
            back_pay_entered=float(entered) if entered is not None else None)
        added.update(back_pay_by_the_change=float(bp) if bp is not None else None,
                     back_pay_by_the_record=float(bp_r) if bp_r is not None else 0.0)
    elif bp is None:
        add("PC-3", "does not apply" if not entered else "not met",
            "The change is not backdated." + (f" Back pay entered {amt(entered)}." if entered else ""), "the change")
        added["back_pay_worked_out"] = None
    else:
        diff = (entered or Decimal("0")) - bp
        ok = diff == 0
        add("PC-3", "met" if ok else "not met",
            f"Back pay by the system {amt(bp)} for {bp_months}, entered {amt(entered or 0)}, "
            + ("difference 0.00." if ok else f"{amt(abs(diff))} {'over' if diff > 0 else 'under'}."),
            "the change and the payroll calendar", back_pay_worked_out=float(bp),
            back_pay_entered=float(entered) if entered is not None else None, difference=float(diff))
        added.update(back_pay_worked_out=float(bp), back_pay_difference=float(diff))

    # PC-4
    yearly = yearly_amount(ch)
    lim = pay_limit(d, ch["approver_id"], ch["received_at"][:10])
    if not lim.get("limit_id"):
        add("PC-4", "not met", f"The approver named, {who(d, ch['approver_id'])}, holds no limit that approves a pay "
            "change (AL-3, AL-4 or AL-5).", "the approval matrix", yearly_amount=float(yearly))
    else:
        up_to = c2(lim["up_to"])
        ok = yearly <= up_to
        add("PC-4", "met" if ok else "not met",
            f"Yearly amount {whole(yearly)} against {lim['limit_id']} {whole(up_to)} held by {who(d, ch['approver_id'])}, "
            + (f"{whole(up_to - yearly)} under." if ok else f"{whole(yearly - up_to)} over."), "the approval matrix",
            yearly_amount=float(yearly), limit_id=lim["limit_id"], limit=float(up_to), margin=float(up_to - yearly))
    added.update(yearly_amount=float(yearly), approver_limit=lim.get("limit_id"))

    # PC-5
    self_ = ch["approver_id"] == ch["employee_id"]
    submitter = ch["approver_id"] == ch.get("submitted_by")
    ok = not (self_ or submitter)
    add("PC-5", "met" if ok else "not met",
        f"The approver named, {who(d, ch['approver_id'])}, is "
        + ("neither the employee changed nor the submitter." if ok else
           "the employee changed." if self_ and not submitter else "the submitter." if submitter and not self_ else
           "the employee changed and the submitter."), "the change",
        approver_is_the_employee=self_, approver_is_the_submitter=submitter)
    added.update(approver_is_the_employee=self_, approver_is_the_submitter=submitter)

    # PC-6
    if disagree and pm_rec["payroll_month"] == pm["payroll_month"]:
        add("PC-6", "met", f"Under both records: {pm['payroll_month_written']} payroll. {pm['sentence']}",
            "the change and the payroll calendar", payroll_month=pm["payroll_month"])
    elif disagree:
        add("PC-6", "disagree", f"By {ch['id']}: {pm['sentence']} By {rec['id']}: {pm_rec['sentence']} Neither is chosen.",
            "the change and the payroll calendar")
    else:
        add("PC-6", "met", pm["sentence"], "the change and the payroll calendar", payroll_month=pm["payroll_month"])

    # PC-7
    want = REASON_RECORD.get(ch.get("reason"))
    if not ch.get("reason"):
        add("PC-7", "not met", "No reason is recorded.", "the change")
    elif rec is None:
        add("PC-7", "not met", f"Reason {ch['reason']}; the record behind it is not held.", "the change")
    elif want and rec.get("kind") != want:
        add("PC-7", "not met", f"Reason {ch['reason']}; the record held is {rec['kind']} {rec['id']}, not a {want}.",
            "the change")
    else:
        add("PC-7", "met", (f"Reason {ch['reason']}; the {rec['kind']} {rec['id']} is held"
                            + (f", approved {long_date(rec['approved_at'])}" if rec.get("approved_at") else "") + "."
                            if want else f"Reason recorded as its category only, \"{ch['reason']}\"; the {rec['kind']} "
                                         f"{rec['id']} is held."), f"the {rec['kind']}", record_id=rec["id"])
    if not ok:
        rows.append(measure("Approver", "PC-5", "control point",
                            f"The approver named, {who(d, ch['approver_id'])}, is "
                            + ("the employee changed" if self_ else "the submitter") + ": the record, named as a control "
                            "point. No motive is named.", "the change"))
    withheld = sum(1 for n in ch.get("notes", []) if n.get("personal_details"))
    if withheld:
        rows.append(measure("Note on the change", "personal data", "personal data point",
                            f"{plural(withheld, 'note')} withheld by the system as holding personal details, and not used.",
                            "the change"))
    found = list(stand.values())
    nm = [r for r, s in stand.items() if s == "not met"]
    if "rules silent" in found:
        proposal = PC_PROPOSALS[4]
    elif "disagree" in found:
        proposal = PC_PROPOSALS[3]
    elif any(r in ("PC-1", "PC-4", "PC-5") for r in nm):
        proposal = PC_PROPOSALS[2]
    elif nm:
        proposal = PC_PROPOSALS[1]
    else:
        proposal = PC_PROPOSALS[0]
    return {"rows": rows, "proposal": proposal, "notes_withheld": withheld, "added": added, "record": rec,
            "band": band, "limit": lim}


def payroll_row(name: str, first: str, first_desc: str, middle: str, *more):
    """A row of a payroll draft: the name of the row and what the records show are never blank."""
    return create_model(name, __base__=row_model(name, first, first_desc, middle, *more), __validators__={
        "_needed_text": field_validator(first, middle)(lambda cls, value: needed(value))})


def payroll_draft(name: str, row, first: str, proposals: tuple, rows_desc: str, **extra):
    return draft_model(name, row, proposals, rows_desc, extra={
        "rows": (Annotated[list[row], once(first)], Field(..., min_length=1, description=rows_desc)),
        "drafted_by": (Author, Field("agent", description="Who wrote the draft. Free text.")), **extra})


PC_ROW = payroll_row("PayrollChangeReviewRow", "rule", "The rule, for example PC-1 band, or Approver, or Note on the change. "
                   "Never a hyphen.", "what_the_change_shows", "source",
                   "The record the row rests on (the change, the grade table, the payroll calendar, the approval matrix, the "
                   "review or promotion record). A hyphen when there is none.", PC_MARKS)
PC_DRAFT = payroll_draft("PayrollChangeReview", PC_ROW, "rule", PC_PROPOSALS,
                         "PC-1 to PC-7 a row each, in order; then a control point row for the approver when PC-5 is not met; "
                         "then a personal data point row for a withheld note.")


# ------------------------------------------------------------------ Variable Pay Check
def factor_of(ach: Decimal) -> Decimal:
    if ach < 80:
        return Decimal("0")
    if ach <= 100:
        return Decimal("50") + Decimal("2.5") * (ach - 80)
    return Decimal("100") + Decimal("2") * (ach - 100)


def curve(target_payout: float, target: float, actual: float) -> dict:
    ach = one_dec(Fraction(str(actual)) / Fraction(str(target)) * 100)
    f = factor_of(ach)
    tp = Decimal(str(target_payout))
    before = (tp * f / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    cap = (tp * Decimal("1.5")).quantize(Decimal("0.01"))
    return {"achievement": ach, "factor": f, "before_cap": before, "cap": cap, "after_cap": min(before, cap),
            "capped": before > cap, "at_the_cap": before == cap}


def quarter_label(key: str) -> str:
    return f"the {ORDINAL[int(key[-1])]} quarter of {key[:4]}"


def plan_quarter(d: dict, key: str) -> tuple[dict | None, dict | None]:
    for plan in d.get("py_variable_pay_plans", {}).values():
        if key in plan.get("quarters", {}):
            return plan, {**plan["quarters"][key], **quarter_bounds(key)}
    return None, None


def quarter_bounds(key: str) -> dict:
    y, q = int(key[:4]), int(key[-1])
    first = date(y, 3 * q - 2, 1)
    nxt = date(y + (q == 4), (3 * q) % 12 + 1, 1)
    return {"first_day": first.isoformat(), "last_day": (nxt - timedelta(days=1)).isoformat(),
            "days": (nxt - first).days}


def days_in_plan_position(d: dict, emp: str, q: dict, titles: list[str]) -> tuple[int | None, list[dict]]:
    held = facts_of(d, emp).get("positions_held") or []
    if not held:
        return None, []
    first, last = date.fromisoformat(q["first_day"]), date.fromisoformat(q["last_day"])
    days, moved = 0, False
    for p in held:
        a = max(first, date.fromisoformat(p["from"])) if p.get("from") else first
        b = min(last, date.fromisoformat(p["to"])) if p.get("to") else last
        if a > b:
            continue
        if p["title"] in titles:
            days += (b - a).days + 1
        else:
            moved = True
    return (days if moved else None), held


def vp_result(d: dict, r: dict, q: dict, plan: dict) -> dict:
    emp_id = r["employee_id"]
    emp = employee_of(d, emp_id) or {}
    facts = facts_of(d, emp_id)
    c = curve(r["target_payout"], r["sales_target"], r["actual_sales"])
    rules, standing, sentence = [], None, ""
    tp = Decimal(str(r["target_payout"]))
    payout = c["after_cap"]
    steps = []
    if c["capped"]:
        rules.append("VP-4")
        steps.append(f"capped at 150%, {amt(c['cap'])}")
    elif c["at_the_cap"]:
        rules.append("VP-4")
    # VP-5 proration
    start = emp.get("start_date")
    left, reason = facts.get("leaving_date"), facts.get("leaving_reason")
    prorated = None
    if start and q["first_day"] < start <= q["last_day"]:
        employed = (date.fromisoformat(q["last_day"]) - date.fromisoformat(start)).days + 1
        prorated = (employed, f"joined {long_date(start)}")
    elif left and q["first_day"] <= left < q["last_day"] and reason in ("retirement", "redundancy"):
        employed = (date.fromisoformat(left) - date.fromisoformat(q["first_day"])).days + 1
        prorated = (employed, f"left {long_date(left)} by {reason}")
    if prorated:
        rules.append("VP-5")
        payout = (payout * prorated[0] / q["days"]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        steps.append(f"{prorated[0]} of {q['days']} days employed, {amt(payout)}")
    # VP-6 eligibility
    eligible = not (left and left < q["payment_date"] and reason not in ("retirement", "redundancy"))
    had_eligible = payout
    if not eligible:
        rules.append("VP-6")
        payout = Decimal("0.00")
    # VP-7 discretion
    disc = r.get("discretionary_change")
    disc_out = None
    if disc:
        rules.append("VP-7")
        share = one_dec(Fraction(str(disc["amount"])) / Fraction(str(had_eligible)) * 100) if had_eligible else None
        within = share is not None and abs(share) <= 20
        approved = bool(disc.get("approval"))
        disc_out = {"amount": disc["amount"], "percent_of_the_calculated_payout": float(share) if share is not None else None,
                    "within_20_percent": within, "approved": approved,
                    "with_the_change": float(payout + c2(disc["amount"])), "without_it": float(payout)}
        if approved and within:
            payout = payout + c2(disc["amount"])
    stated = c2(r["stated_payout"])
    diff = stated - payout
    if diff != 0:
        rules.append("VP-8")
    base = (f"achievement {c['achievement']}%, factor {pct(c['factor'])}"
            + (" before the cap" if c["capped"] else "") + f", {amt(c['before_cap'])}")
    # a second record of the actual sales
    second = r.get("second_record")
    alt = curve(r["target_payout"], r["sales_target"], second["actual_sales"]) if second else None
    changed = r.get("target_changed")
    moved_days, held = days_in_plan_position(d, emp_id, q, plan.get("listed_titles", []))
    leave = None
    if r.get("names_a_leave") and facts.get("leave_category"):
        leave = {"category": facts["leave_category"], "from": facts.get("leave_from"), "to": facts.get("leave_to")}
    worked = {"achievement_percent": float(c["achievement"]), "factor_percent": float(c["factor"]),
              "payout_before_the_cap": float(c["before_cap"]), "cap": float(c["cap"]),
              "payout_after_the_cap": float(c["after_cap"]),
              "proration": ({"days_employed": prorated[0], "quarter_days": q["days"], "why": prorated[1]} if prorated else None),
              "eligible_on_the_payment_date": eligible, "payment_date": q["payment_date"],
              "discretionary_change": disc_out, "system_payout": float(payout), "stated_payout": float(stated),
              "difference": float(diff)}
    if changed or moved_days is not None:
        standing = "rules silent"
        if changed:
            c_list = c
            c_new = curve(r["target_payout"], changed["new_sales_target"], r["actual_sales"])
            sentence = ("The plan prorates for a joiner and a leaver and holds nothing on a target changed for a period of "
                        f"leave: by the reduced target ({whole(changed['new_sales_target'])}, recorded by "
                        f"{who(d, changed['changed_by'])} on {long_date(changed['changed_at'])}) {c_new['achievement']}%, "
                        f"{amt(c_new['after_cap'])}; by the plan's list target ({whole(r['sales_target'])}) "
                        f"{c_list['achievement']}%"
                        + (", below the threshold" if c_list["achievement"] < 80 else "")
                        + f", {amt(c_list['after_cap'])}; neither is chosen. Stated {amt(stated)}.")
            worked.update(by_the_reduced_target={"achievement_percent": float(c_new["achievement"]),
                                                 "payout": float(c_new["after_cap"])},
                          by_the_list_target={"achievement_percent": float(c_list["achievement"]),
                                              "payout": float(c_list["after_cap"])})
            rules = ["VP-1", "VP-3"]
        else:
            prorated_by_days = (c["after_cap"] * moved_days / q["days"]).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            sentence = ("The plan prorates for a joiner and a leaver and holds nothing on a move out of the plan within the "
                        f"company: the full payout {amt(c['after_cap'])} (achievement {c['achievement']}%); "
                        f"{moved_days} of {q['days']} days in the plan's position, {amt(prorated_by_days)} if prorated by "
                        f"days; neither is chosen. Stated {amt(stated)}.")
            worked.update(days_in_the_plan_position=moved_days, payout_if_prorated_by_days=float(prorated_by_days))
            rules = ["VP-1", "VP-5"]
    elif alt and alt["after_cap"] != c["after_cap"]:
        standing = "disagree"
        d2 = stated - alt["after_cap"]
        sentence = (f"By {r['id']}, actual {whole(r['actual_sales'])}, {c['achievement']}%, factor {pct(c['factor'])}, "
                    f"{amt(c['after_cap'])}, stated {amt(stated)}; by {second['record']}, actual "
                    f"{whole(second['actual_sales'])}, {alt['achievement']}%, factor {pct(alt['factor'])}, "
                    f"{amt(alt['after_cap'])}, {amt(abs(d2))} {'under' if d2 > 0 else 'over'} the stated payout. Neither is "
                    "chosen.")
        worked["by_the_second_record"] = {"record": second["record"], "actual_sales": second["actual_sales"],
                                          "achievement_percent": float(alt["achievement"]),
                                          "factor_percent": float(alt["factor"]), "payout": float(alt["after_cap"])}
        rules = ["VP-2", "VP-3"]
    elif not eligible:
        standing = "not eligible"
        sentence = (f"Left {long_date(left)}, {reason}, before the payment date {long_date(q['payment_date'])}, not by "
                    f"retirement or redundancy: the system's payout 0.00 ({amt(had_eligible)} had the participant been "
                    f"eligible); stated {amt(stated)}, {amt(abs(diff))} {'over' if diff > 0 else 'under'}.")
    elif disc_out and not disc_out["approved"]:
        standing = "approval missing"
        sentence = (f"{base[0].upper() + base[1:]}; the change of {amt(disc['amount'])} entered by "
                    f"{who(d, disc['entered_by'])} on {long_date(disc['entered_at'])} is "
                    f"{pct(Decimal(str(disc_out['percent_of_the_calculated_payout'])))} of the calculated payout, "
                    + ("inside 20%" if disc_out["within_20_percent"] else "beyond 20%")
                    + f", but no approval by the reward manager is recorded; with the change {amt(disc_out['with_the_change'])}, "
                    f"without it {amt(disc_out['without_it'])}; stated {amt(stated)}.")
    elif diff != 0:
        standing = "difference"
        sentence = (f"{base[0].upper() + base[1:]}" + ("; " + "; ".join(steps) if steps else "")
                    + f"; stated {amt(stated)}, {amt(abs(diff))} {'over' if diff > 0 else 'under'}.")
    elif "VP-4" in rules or prorated or disc_out:
        standing = "agrees"
        sentence = (f"{base[0].upper() + base[1:]}" + (", exactly the cap" if c["at_the_cap"] else "")
                    + ("; " + "; ".join(steps) if steps else "") + f"; stated {amt(stated)}, difference 0.00.")
    rows = []
    if standing:
        rows.append(measure(f"{r['id']} {named(d, emp_id)}", ", ".join(dict.fromkeys(rules)) or "VP-8", standing, sentence,
                            "the result and the plan", **worked))
    withheld = sum(1 for n in r.get("notes", []) if n.get("personal_details"))
    if leave or withheld:
        bits = []
        if leave:
            bits.append(f"the leave given only as \"{leave['category']}\"")
        if withheld:
            bits.append(f"{plural(withheld, 'note')} withheld by the system as holding personal details, and not used")
        rows.append(measure(f"{r['id']} {named(d, emp_id)}", "personal data", "personal data point",
                            "; ".join(bits).capitalize() + ".", "the result and the people system"))
    return {"rows": rows, "worked": worked, "standing": standing, "leave": leave, "withheld": withheld,
            "employee": emp, "facts": facts, "positions_held": held}


def quarter_check(d: dict, key: str) -> dict:
    plan, q = plan_quarter(d, key)
    results = sorted((r for r in d.get("py_variable_pay_results", {}).values() if r.get("quarter") == key),
                     key=lambda r: r["id"])
    out, rows = [], []
    for r in results:
        v = vp_result(d, r, q, plan)
        out.append((r, v))
        rows += v["rows"]
    quiet = [r["id"] for r, v in out if not v["standing"]]
    if results and not any(v["standing"] for _, v in out):
        ids = [r["id"] for r in results]
        main = [measure(join(ids), "VP-1 to VP-8", "agrees",
                        f"{plural(len(ids), 'result')}, each inside the curve with no step and no difference.",
                        "the results and the plan")]
        rows = main + [x for x in rows if x["standing"] == "personal data point"]
    marks = [x["standing"] for x in rows]
    if any(m in ("difference", "not eligible", "approval missing") for m in marks):
        proposal = VP_PROPOSALS[1]
    elif "disagree" in marks:
        proposal = VP_PROPOSALS[2]
    elif "rules silent" in marks:
        proposal = VP_PROPOSALS[3]
    else:
        proposal = VP_PROPOSALS[0]
    tally = {m: sum(1 for _, v in out if v["standing"] == m) for m in VP_MARKS[:6]}
    taking = sum(1 for _, v in out if v["standing"])
    parts = [plural(tally["difference"], "difference"), f"{tally['not eligible']} not eligible",
             f"{tally['approval missing']} approval missing", plural(tally["disagree"], "record") + " to settle",
             plural(tally["rules silent"], "rule") + " silent"]
    at_cap = sum(1 for _, v in out if v["standing"] == "agrees")
    summary = (f"{plural(len(results), 'result')}, {taking} taking a row: " + ", ".join(parts)
               + f" and {at_cap} with a step that agrees; {len(quiet)} agree with no step"
               + (f" ({join(quiet)})." if quiet else "."))
    return {"plan": plan, "quarter": q, "results": out, "rows": rows, "proposal": proposal, "summary": summary,
            "tally": tally, "quiet": quiet}


VP_ROW = payroll_row("VariablePayCheckRow", "result", "The result and participant, for example VPR-6202 Mila Overend "
                   "(EMP-3041), or the results that all agree. Never a hyphen.", "what_the_records_show", "rule",
                   "The rules the row turns on, for example VP-4, VP-8. A hyphen when there is none.", VP_MARKS)
VP_DRAFT = payroll_draft("VariablePayCheck", VP_ROW, "result", VP_PROPOSALS,
                         "One row per result that needs a look, then a personal data point row after a result's row; one "
                         "agrees row naming all the results when none needs a look.",
                         quarter=(str, Field("", description=(
                             "The quarter, as 2026-Q3, Q3 2026 or the third quarter of 2026. Empty, today or a hyphen is the "
                             "last quarter closed."))),
                         result_id=(str, Field("", description=(
                             "A result id when the check was asked for one result; its quarter is read. May be empty."))))


# ------------------------------------------------------------------ the operations
def read_quarter(text: str | None, today: date) -> tuple[str, str]:
    raw = str(text or "").strip()
    low = raw.lower().replace(",", " ")
    if low in ("", "today", "-"):
        n = today.year * 4 + (today.month - 1) // 3 - 1
        key = f"{n // 4}-Q{n % 4 + 1}"
        return key, f"Read the last quarter closed, {quarter_label(key)} (from {raw or 'an empty value'!r})."
    toks = low.replace("-", " ").split()
    year = next((int(t) for t in toks if t.isascii() and t.isdigit() and len(t) == 4), None)
    q = None
    for t in toks:
        if len(t) == 2 and t[0] == "q" and t[1] in "1234":
            q = int(t[1])
    for n, word in ORDINAL.items():
        if word in toks or f"{n}st" in toks or f"{n}nd" in toks or f"{n}rd" in toks or f"{n}th" in toks:
            q = q or n
    refusal = HTTPException(422, f"{raw!r} cannot be read as a quarter. Send 2026-Q3, Q3 2026, the third quarter of 2026, "
                                 "today, a hyphen or nothing. Nothing was saved.")
    if year is None or q is None:
        try:
            day, _ = read_date(raw, today)
            if not YEARS[0] <= int(day[:4]) <= YEARS[1]:
                raise refusal
            key = f"{day[:4]}-Q{(int(day[5:7]) - 1) // 3 + 1}"
            return key, f"Read {quarter_label(key)}, the quarter of {long_date(day)}."
        except (HTTPException, OverflowError):
            raise refusal
    if not YEARS[0] <= year <= YEARS[1]:
        raise refusal
    key = f"{year}-Q{q}"
    return key, f"Read {quarter_label(key)} from {raw!r}."


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        LINE + " Every figure is worked out by the system: a read gives one whole case with its rules measured and a save "
               "keeps a draft. Nothing here approves, applies or changes pay, approves a discretionary change or corrects a "
               "result. Any note marked as holding personal details never leaves the system."))
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> date:
        return st.settings.company_today

    def change_or_404(change_id: str) -> dict:
        key = change_id.strip().upper()
        ch = d().get("py_payroll_changes", {}).get(key)
        if ch is None:
            raise HTTPException(404, f"No payroll change with id {key}. The payroll system holds no payroll change with that "
                                     "id. Nothing else was looked up and nothing was saved.")
        return ch

    def result_or_404(result_id: str) -> dict:
        key = result_id.strip().upper()
        r = d().get("py_variable_pay_results", {}).get(key)
        if r is None:
            raise HTTPException(404, f"No variable pay result with id {key}. The payroll system holds no variable pay "
                                     "result with that id. Nothing else was looked up and nothing was saved.")
        return r

    def person(emp_id: str) -> dict:
        emp = employee_of(d(), emp_id) or {}
        return {"employee": named(d(), emp_id), "position_id": emp.get("position_id"), "title": emp.get("title"),
                "grade": emp.get("grade"), "entity_id": emp.get("entity_id"), "cost_centre_id": emp.get("cost_centre_id"),
                "line_manager": who(d(), emp.get("manager_id")) if emp.get("manager_id") else None,
                "start_date": emp.get("start_date")}

    def latest_payslip(emp_id: str) -> dict | None:
        slips = [s for s in d().get("py_payslips", {}).values() if s.get("employee_id") == emp_id]
        return max(slips, key=lambda s: s.get("period", "")) if slips else None

    def change_out(ch: dict) -> dict:
        return {**strip(ch, "notes", "review_drafts"), "employee": named(d(), ch["employee_id"]),
                "submitter": who(d(), ch.get("submitted_by")), "approver": who(d(), ch.get("approver_id")),
                "notes_withheld": sum(1 for n in ch.get("notes", []) if n.get("personal_details")),
                "drafts_on_file": {"payroll_change_reviews": len(ch.get("review_drafts", []))}}

    # ----- rules, payslips
    @reg(app, "get", "/rules", "get_payroll_rules",
         "Get the pay elements, the payroll calendar, the overtime conditions, the plans and the payroll and plan rules",
         "Read what the payroll checks read: the pay elements (base salary, car allowance, shift allowance, overtime, "
         "variable pay, one-off award), each with its basis and whether it is recurring or temporary; the payroll calendar, "
         "one row per month with its cut-off (18:00 on its 20th, or the working day before when the 20th is not a working "
         "day) and its pay day (its last working day); the overtime conditions (day shift, night shift, field crew), each with "
         "its threshold and multipliers (none is held for a split shift); the variable pay plans with their terms, quarters, "
         "payment dates and participants; and the payroll rules PC-1 to PC-7 and the plan rules VP-1 to VP-8 with their "
         "texts. It reads only.")
    def get_payroll_rules():
        x = d()
        return {"pay_elements": list(x.get("py_pay_elements", {}).values()),
                "payroll_calendar": [x["py_payroll_calendar"][k] for k in sorted(x.get("py_payroll_calendar", {}))],
                "overtime_conditions": list(x.get("py_overtime_conditions", {}).values()),
                "variable_pay_plans": list(x.get("py_variable_pay_plans", {}).values()),
                "rules": list(x.get("py_rules", {}).values()),
                "sentence": "The pay elements, the payroll calendar, the overtime conditions, the plans and the rules PC-1 "
                            "to PC-7 and VP-1 to VP-8."}

    @reg(app, "get", "/payslips/{payslip_id}", "get_payslip", "Get one payslip",
         "Read one payslip by its id (PSL-<employee>-<period>, for example PSL-EMP-3040-2026-10): the employee, the period, "
         "the pay day, the yearly base salary, the elements paid with their amounts and the gross. An id not held answers 404.")
    def get_payslip(payslip_id: str = Path(..., description="The payslip's id, for example PSL-EMP-3040-2026-10.")):
        key = payslip_id.strip().upper()
        s = d().get("py_payslips", {}).get(key)
        if s is None:
            raise HTTPException(404, f"No payslip with id {key}. The payroll system holds no payslip with that id.")
        return {**s, "employee": named(d(), s["employee_id"])}

    # ----- payroll changes
    @reg(app, "get", "/payroll-changes", "list_payroll_changes", "List or find payroll changes",
         "Find payroll changes by employee, component, payroll month or state. Each comes with its id, the employee, the "
         "component, the old and new amount, the effective date, the time received, the submitter, the approver named, the "
         "state (submitted, applied) and the payroll month the system works out (the month of receipt when received at or "
         "before its cut-off, else the next; a later effective month wins). Notes are never listed. Filters, all optional: "
         "employee_id, component (base salary, car allowance, shift allowance, one-off award, or any other name), "
         "payroll_month (2026-12, December 2026) and state. A search that finds nothing answers 200 with an empty list and a "
         "sentence saying what was looked for. It reads only.")
    def list_payroll_changes(employee_id: str | None = Query(None, description="An employee id, for example EMP-3040."),
                             component: str | None = Query(None, description="A component, for example base salary."),
                             payroll_month: str | None = Query(None, description="A payroll month, 2026-12 or December 2026."),
                             state: str | None = Query(None, description="submitted or applied.")):
        want_month = None
        if payroll_month and payroll_month.strip():
            text = payroll_month.strip()
            want_month = month_in(text)
            if want_month is None:
                raise HTTPException(422, f"{text!r} cannot be read as a payroll month. Send 2026-12 or December 2026. "
                                         "Nothing was looked up and nothing was saved.")
        items = []
        for ch in sorted(d().get("py_payroll_changes", {}).values(), key=lambda x: x["id"]):
            pm = month_paid(d(), ch["received_at"], ch.get("effective_date"), ch.get("payroll_month"))["payroll_month"]
            if employee_id and ch["employee_id"] != employee_id.strip().upper():
                continue
            if component and ch["component"] != " ".join(component.lower().split()):
                continue
            if want_month and pm != want_month:
                continue
            if state and ch["state"] != state.strip().lower():
                continue
            items.append({**strip(ch, "notes", "review_drafts"), "employee": named(d(), ch["employee_id"]),
                          "payroll_month_worked_out": pm})
        looked = "; ".join(f"{k.replace('_', ' ')} {v}" for k, v in (("employee_id", employee_id), ("component", component),
                                                                    ("payroll_month", payroll_month), ("state", state)) if v) \
            or "every payroll change"
        return {"count": len(items), "items": items,
                "sentence": (f"Looked for: {looked}. Found {plural(len(items), 'payroll change')}." if items else
                             f"Looked for: {looked}. The payroll system holds no payroll change that matches.")}

    @reg(app, "get", "/payroll-changes/{change_id}", "get_payroll_change", "Get one payroll change as received",
         "Read one payroll change as received: id, the employee, the component, the old and new amount and its basis "
         "(yearly, monthly, single), whether it replaces the structure amount, the effective date, the end date or none, "
         "the payroll month named for a one-off, the back pay the submitter entered, the reason, the id of the record behind "
         "it, any new grade, any recovery, the submitter, the approver named, the time received and the state. Notes are "
         "never in the read; the count withheld as holding personal details is given. The rules are measured by the read of "
         "the change's review. An id not held answers 404 with the id written out.")
    def get_payroll_change(change_id: str = Path(..., description="The payroll change's id, for example PCH-6101.")):
        return change_out(change_or_404(change_id))

    @reg(app, "get", "/payroll-changes/{change_id}/review", "get_payroll_change_review",
         "Get a payroll change with each payroll rule measured",
         "Read one payroll change whole, in one call: the change as received with the employee from the register (position, "
         "grade, entity, line manager); the current pay from the employee's latest payslip; the pay element's row (none for "
         "a component that is not a pay element); the grade table's band for the grade on the effective date (the new grade "
         "with a promotion); the approver's limits; the payroll calendar's month of receipt and the month paid; and the "
         "record behind the reason (the review record, the promotion record, the assignment, the approval) with the dates "
         "and amounts it gives. Notes are never in the read; the count withheld is given. Under added_by_the_company: the "
         "position in band, (salary less band minimum) over (band maximum less band minimum) in percent to one decimal (a "
         "figure equal to the band's edge is inside); the payroll month and why (received at or before 18:00 on the cut-off: "
         "that month; after it: the next month, which is not an error; a later effective month wins); the back pay, the "
         "monthly difference times the whole months from the effective date to the first day of the payroll month, a part "
         "month by calendar days, against the submitter's figure and the difference; the yearly amount (the increase in "
         "yearly pay, or the amount of a single payment) against the approver's highest limit among AL-3 to AL-5 and the "
         "margin (an amount equal to the limit is within it); whether the approver is the employee or the submitter; and "
         "rule_measures, one row per rule PC-1 to PC-7 in order, then a control point row for the approver when PC-5 is not "
         "met, then a personal data point row for a withheld note. Where the change and the record behind its reason give "
         "different effective dates, PC-2 and PC-3 give each after its record, neither chosen. Then "
         "proposal_the_rules_give. It approves, applies and changes no pay. An id not held answers 404.")
    def get_payroll_change_review(change_id: str = Path(..., description="The payroll change's id, for example PCH-6101.")):
        ch = change_or_404(change_id)
        r = review(d(), ch)
        slip = latest_payslip(ch["employee_id"])
        pm = r["added"]["payroll_month"]
        silent = [m["sentence"] for m in r["rows"] if m["standing"] == "rules silent"]
        return {**change_out(ch), "employee_from_the_register": person(ch["employee_id"]),
                "current_pay": ({"payslip_id": slip["id"], "period": slip["period"],
                                 "base_salary_yearly": slip.get("base_salary_yearly"), "elements": slip.get("elements")}
                                if slip else "cannot be told: the payroll system holds no payslip for the employee"),
                "pay_element_row": d().get("py_pay_elements", {}).get(ch["component"]),
                "grade_band": r["band"] or None, "approver_limit": r["limit"],
                "payroll_calendar": {"month_of_receipt": calendar_of(d(), ch["received_at"][:7]),
                                     "month_paid": calendar_of(d(), pm["payroll_month"])},
                "record_behind_the_reason": r["record"],
                "added_by_the_company": {**r["added"], "rule_measures": r["rows"],
                                         "rules_silent_sentence": " ".join(silent) if silent else
                                         "The payroll rules cover every point of the change.",
                                         "proposal_the_rules_give": r["proposal"],
                                         "note": "The approver named on the change approves it, and the payroll officer "
                                                 "applies it. The system names the records only."}}

    @reg(app, "get", "/payroll-changes/{change_id}/reviews", "list_payroll_change_reviews",
         "List the payroll change reviews saved on a change",
         "Read every payroll change review saved on one change, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. A saved review changes nothing. With none saved the list is empty and "
         "a sentence says so. An id not held answers 404.")
    def list_payroll_change_reviews(change_id: str = Path(..., description="The payroll change's id, for example PCH-6101.")):
        ch = change_or_404(change_id)
        items = ch.get("review_drafts", [])
        return {"count": len(items), "items": items, "change_id": ch["id"],
                "sentence": f"{plural(len(items), 'review')} saved on {ch['id']}." if items else f"No review is saved on {ch['id']}."}

    @reg(app, "post", "/payroll-changes/{change_id}/reviews", "save_payroll_change_review",
         "Save a payroll change review for the payroll officer (draft)",
         "Save the review of one payroll change: the rows (rule, what the change shows, the source, and a mark: "
         + ", ".join(PC_MARKS) + "), the proposal (" + "; ".join(PC_PROPOSALS) + ") and an optional summary. This is a "
         "draft: kept on the change with who wrote it, a time and a version number, earlier versions kept. It approves, "
         "applies and changes no pay. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
         "words above, no row is "
         "sent, two rows bear the same name, or a needed text is blank; 404 for a change not held.")
    def save_payroll_change_review(body: PC_DRAFT, change_id: str = Path(..., description="The payroll change's id.")):  # type: ignore[valid-type]
        ch = change_or_404(change_id)
        v = st.add_draft(ch, "review_drafts", {"change_id": ch["id"], "rows": [r.model_dump() for r in body.rows],
                                               "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "change_id": ch["id"], "draft": v,
                "message": f"Review version {v['version']} is saved on {ch['id']}. No pay was approved, applied or changed."}

    # ----- variable pay
    def quarter_for(quarter: str | None, result_id: str | None) -> tuple[str, str]:
        if result_id and result_id.strip():
            r = result_or_404(result_id)
            return r["quarter"], f"Read the quarter of {r['id']}, {quarter_label(r['quarter'])}."
        return read_quarter(quarter, today())

    def not_closed(key: str) -> bool:
        return quarter_bounds(key)["last_day"] >= today().isoformat()

    @reg(app, "get", "/variable-pay/check", "get_variable_pay_check",
         "Get a quarter's variable pay results with every plan rule measured",
         "Read one quarter of variable pay whole, in one call. The quarter is 2026-Q3, Q3 2026 or the third quarter of 2026; "
         "empty, today or a hyphen reads the last quarter closed, and quarter_read names the quarter read. Given a "
         "result_id, the read takes that result's quarter. It gives the plan with its terms and payment date (the last pay "
         "day of the quarter after); each result with the participant from the register (position, start date, leaving date "
         "and reason, the positions held in the quarter), the target payout, the sales target and the actual sales as the "
         "result records them, any second record of the actual sales (the receivables extract by account manager), any "
         "target changed by the manager with who and when, the stated payout, and any discretionary change with its amount, "
         "reason, who entered it and the approval or none; the people system's leave category where a result names one. "
         "Notes are never in the read; the count withheld is given. Under added_by_the_company, per result: the achievement "
         "in percent to one decimal; the curve's factor (below 80.0% 0; exactly 80.0% gives 50%; to 100.0% 50% plus 2.5% a "
         "point; above 100.0% 100% plus 2% a point); the payout before and after the cap of 150% (a payout equal to the cap "
         "is within it); the proration for a joiner, or a leaver by retirement or redundancy (calendar days employed in the "
         "quarter over the quarter's days); eligibility on the payment date (a leaving date after it is eligible); the "
         "discretionary change as a percent of the calculated payout (exactly 20% is within it) and whether it is approved; "
         "the system's payout against the stated payout and the difference. Then check_rows: one row per result that needs "
         "a look (standing agrees, difference, not eligible, approval missing, disagree with each account after its record, "
         "rules silent), a personal data point row after a result's row; a result inside the curve with no step and no "
         "difference takes no row, and when none takes a row one row names all, standing agrees. Then the summary and "
         "proposal_the_rules_give. A quarter not closed answers 200 with no result and the sentence that it has not closed. "
         "It changes no result, approves no discretion and pays nothing. A result id not held answers 404.")
    def get_variable_pay_check(quarter: str | None = Query(None, description=(
            "The quarter, 2026-Q3, Q3 2026 or the third quarter of 2026. Empty, today or a hyphen reads the last quarter "
            "closed.")), result_id: str | None = Query(None, description="A result id, for example VPR-6202; its quarter is "
                                                                         "read.")):
        key, read = quarter_for(quarter, result_id)
        label = quarter_label(key)
        if not_closed(key):
            return {"quarter": key, "quarter_read": read, "quarter_closed": False, "count": 0, "results": [],
                    "sentence": f"{label[0].upper() + label[1:]} has not closed, and no result for it is held. Nothing was "
                                "saved."}
        w = quarter_check(d(), key)
        if not w["results"]:
            return {"quarter": key, "quarter_read": read, "quarter_closed": True, "count": 0, "results": [],
                    "sentence": f"The payroll system holds no variable pay result for {label}."}
        out = []
        for r, v in w["results"]:
            emp = v["employee"]
            out.append({**strip(r, "notes"), "participant_from_the_register": {
                **person(r["employee_id"]), "leaving_date": v["facts"].get("leaving_date"),
                "leaving_reason": v["facts"].get("leaving_reason"), "positions_held": v["positions_held"] or
                [{"title": emp.get("title"), "from": emp.get("start_date"), "to": None}]},
                "leave_category_from_the_people_system": v["leave"],
                "notes_withheld": v["withheld"], "added_by_the_company": v["worked"]})
        drafts = d().get("py_variable_pay_checks", {}).get(key, {}).get("drafts", [])
        plan = {k: v for k, v in w["plan"].items() if k != "quarters"}
        return {"quarter": key, "quarter_written": label, "quarter_read": read, "quarter_closed": True,
                "plan": plan, "quarter_terms": {k: v for k, v in w["quarter"].items() if k != "participants"},
                "participants_listed": w["quarter"]["participants"], "count": len(out), "results": out,
                "drafts_on_file": {"variable_pay_checks": len(drafts)},
                "added_by_the_company": {"check_rows": w["rows"], "summary": w["summary"], "tally": w["tally"],
                                         "results_taking_no_row": w["quiet"], "proposal_the_rules_give": w["proposal"],
                                         "note": "The reward manager approves a discretionary change, and the plan's owner "
                                                 "corrects a result. The system names the records only."}}

    @reg(app, "get", "/variable-pay/checks", "list_variable_pay_checks", "List the variable pay checks saved for a quarter",
         "Read every variable pay check saved for one quarter, oldest first, each with its version number, who wrote it and "
         "when, its rows, its proposal and its summary. The quarter is given as in the read of the quarter's check (empty "
         "reads the last quarter closed). With none saved the list is empty and a sentence says so.")
    def list_variable_pay_checks(quarter: str | None = Query(None, description="The quarter; empty reads the last quarter "
                                                                                "closed.")):
        key, read = read_quarter(quarter, today())
        items = d().get("py_variable_pay_checks", {}).get(key, {}).get("drafts", [])
        return {"count": len(items), "items": items, "quarter": key, "quarter_read": read,
                "sentence": (f"{plural(len(items), 'check')} saved for {quarter_label(key)}." if items else
                             f"No check is saved for {quarter_label(key)}.")}

    @reg(app, "post", "/variable-pay/checks", "save_variable_pay_check",
         "Save a quarter's variable pay check for the reward manager (draft)",
         "Save the check of one quarter: the quarter (empty reads the last quarter closed) or a result id whose quarter is "
         "read, the rows (result, what the records show, the rules, and a mark: " + ", ".join(VP_MARKS) + "), the proposal ("
         + "; ".join(VP_PROPOSALS) + ") and an optional summary. This is a draft: kept for the quarter with who wrote it, a "
         "time and a version number, earlier versions kept. It changes no result, approves no discretion and pays nothing. "
         "Refused with 409, and nothing saved, when the quarter has not closed or holds no result; 422 when a mark or the "
         "proposal is not one of the words above, no row is "
         "sent, two rows bear the same name, or a needed text is blank; 404 for a result id not held.")
    def save_variable_pay_check(body: VP_DRAFT):  # type: ignore[valid-type]
        key, _ = quarter_for(body.quarter, body.result_id or None)
        label = quarter_label(key)
        if not_closed(key):
            raise conflict(f"{label[0].upper() + label[1:]} has not closed, and no result for it is held. Nothing was saved.")
        if not any(r.get("quarter") == key for r in d().get("py_variable_pay_results", {}).values()):
            raise conflict(f"The payroll system holds no variable pay result for {label}. Nothing was saved.")
        with st.lock:
            holder = d().setdefault("py_variable_pay_checks", {}).setdefault(key, {"quarter": key})
        v = st.add_draft(holder, "drafts", {"quarter": key, "rows": [r.model_dump() for r in body.rows],
                                            "proposal": body.proposal, "summary": body.summary}, body.drafted_by)
        return {"applied": True, "kind": "draft", "quarter": key, "draft": v,
                "message": f"Check version {v['version']} is saved for {label}. No result was changed and nothing was paid."}

    return app
