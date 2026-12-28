"""Seed of the payroll system (HR group 2): the pay elements, the payroll calendar, payroll
changes with the payroll rules PC-1 to PC-7 (Payroll Change Review), payslips, the overtime conditions and the overtime
approvals (read by the time sheet read of the people system), and the variable pay plans with their results and the plan
rules VP-1 to VP-8 (Variable Pay Check).

Cases: PCH-6101 to PCH-6105; VPR-6201 to VPR-6207 (the last quarter closed, the third quarter of 2026), VPR-6220 (second
quarter), VPR-6230 (first quarter), VPR-6240 to VPR-6243 (fourth quarter of 2025). Plain: PCH-6110 to PCH-6115,
VPR-6210 to VPR-6213, VPR-6221 to VPR-6224, VPR-6231 to VPR-6234. Arrivals: PCH-6170 upward, passing over PCH-6199, which is
never held.

The months of a payroll change are counted from the last month whose cut-off has passed (0 that month, -1 the month before):
the changes awaiting the payroll came in at that cut-off or after it, and after the pay day where its payroll is paid. The payslips and the payroll calendar are counted from
the company's month, and a quarter from the last quarter closed (0 that quarter, -1 the one before). So every date moves
with the company date and each case keeps its answer. The records behind a
change's reason (review records, the promotion record, assignments, approvals) are the people system's, in
seed_people_time.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import add_working_days, at, is_working_day
from .seed_people_rules import PC_RULES

PC_TEXTS = [
    ("PC-1", "A new base salary sits inside the band of the employee's grade on the effective date (the new grade where the "
             "change goes with a promotion): at or above the band's minimum and at or below its maximum. A figure equal to "
             "the band's edge is inside. The rule applies to base salary only."),
    ("PC-2", "The change names one component from the pay elements, its new amount and an effective date. A temporary "
             "allowance names an end date, the end of the assignment it rests on. A one-off award names its payroll month. "
             "A base salary or a car allowance needs no end date."),
    ("PC-3", "When the effective date is before the first day of the payroll month the change falls in, back pay is due, and "
             "the back pay the submitter entered equals the system's figure to the cent. A change that is not backdated "
             "takes the rule as not applying."),
    ("PC-4", "The approver holds AL-3, AL-4 or AL-5, and the limit is at or above the yearly amount of the change: the "
             "increase in yearly pay for a recurring component, the amount for a single payment. An amount equal to the "
             "limit is within it."),
    ("PC-5", "The approver is not the employee changed and not the submitter."),
    *PC_RULES,
    ("PC-7", "The reason is recorded, and the record behind it is held: a review record for an annual review, a promotion "
             "record for a promotion, the assignment for an allowance, an approval for a one-off award."),
]
VP_TEXTS = [
    ("VP-1", "A result is for a participant on the plan's list for the quarter, with a target payout and a sales target "
             "recorded."),
    ("VP-2", "Achievement is the actual sales over the sales target, in percent to one decimal."),
    ("VP-3", "The curve: below 80.0% the factor is 0; from 80.0% to 100.0% it is 50% plus 2.5% for each point above 80; "
             "above 100.0% it is 100% plus 2% for each point above 100. Exactly 80.0% gives 50%. The payout is the target "
             "payout times the factor."),
    ("VP-4", "The payout is capped at 150% of the target payout, which achievement of 125.0% reaches. A payout equal to the "
             "cap is within it."),
    ("VP-5", "A participant who joined during the quarter, or who left during it by retirement or redundancy, is paid the "
             "payout times the calendar days employed in the quarter over the quarter's days."),
    ("VP-6", "A participant is eligible when employed on the payment date, the last pay day of the quarter after. A leaver "
             "with a leaving date before the payment date is not eligible and is paid 0.00, except a leaver by retirement "
             "or redundancy (VP-5). A leaving date after the payment date is eligible."),
    ("VP-7", "The participant's manager may change the calculated payout by up to 20% either way, with a reason; the reward "
             "manager approves the change before payment. A change of exactly 20% is within it."),
    ("VP-8", "The stated payout equals the system's figure to the cent: the curve, the cap, the proration, eligibility and "
             "any approved discretionary change applied. Any difference is given."),
]

PAY_ELEMENTS = [
    ("base salary", "yearly", True, False, "The yearly base salary. Monthly pay is the yearly amount over 12."),
    ("car allowance", "yearly", True, False, "The grade table's amount, for a position that drives for work."),
    ("shift allowance", "monthly", True, True, "USD 150 a month for a night shift assignment. Temporary: it ends with the "
                                              "assignment."),
    ("overtime", "from the time sheets", False, False, "Paid from the closed time sheets at the rates of the overtime "
                                                       "conditions."),
    ("variable pay", "from the results", False, False, "Paid from the variable pay results on the plan's payment date."),
    ("one-off award", "single", False, False, "A single payment in a named payroll month."),
]


# ------------------------------------------------------------------ months and quarters
def month_of(today: date, k: int) -> tuple[int, int]:
    n = today.year * 12 + today.month - 1 + k
    return n // 12, n % 12 + 1


def cut_off_passed(today: date) -> str:
    """The last cut-off, as YYYY-MM-DDTHH:MM, with a working day after it up to the company date."""
    worked = last_working_day_on_or_before(today)
    k = 0
    while calendar_month(*month_of(today, k))["cut_off"][:10] >= worked.isoformat():
        k -= 1
    return calendar_month(*month_of(today, k))["cut_off"]


def first_of(today: date, k: int) -> str:
    """The first day of the month k months after the last month whose cut-off has passed. The records behind the changes
    (seed_people_time) take their dates from here as well, so a change and its record move together."""
    y, m = month_of(date.fromisoformat(cut_off_passed(today)[:10]), k)
    return date(y, m, 1).isoformat()


def annual_review(today: date) -> dict:
    """The day PCH-6101 was received and the day its new salary holds from. It came in exactly at the last cut-off passed.
    Once the payroll of that cut-off is paid, no change awaits it: then PCH-6101 came in on the day of that payment, for the
    payroll after it, and holds from a month later, so that one month of back pay is due either way."""
    cut_off = cut_off_passed(today)
    paid = calendar_month(int(cut_off[:4]), int(cut_off[5:7]))["pay_day"]
    if paid < today.isoformat():
        return {"received": iso_at(paid, "10:00"), "effective": first_of(today, 0)}
    return {"received": cut_off, "effective": first_of(today, -1)}


def last_of(today: date, k: int) -> str:
    return plus_days(first_of(today, k + 1), -1)


def period(today: date, k: int) -> str:
    y, m = month_of(today, k)
    return f"{y}-{m:02d}"


def last_working_day_on_or_before(day: date) -> date:
    while not is_working_day(day):
        day -= timedelta(days=1)
    return day


def calendar_month(y: int, m: int) -> dict:
    cut = last_working_day_on_or_before(date(y, m, 20))
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    pay = last_working_day_on_or_before(nxt - timedelta(days=1))
    return {"period": f"{y}-{m:02d}", "cut_off": f"{cut.isoformat()}T18:00", "pay_day": pay.isoformat()}


def payroll_calendar(today: date) -> dict:
    out = {}
    for k in range(-14, 4):
        y, m = month_of(today, k)
        out[f"{y}-{m:02d}"] = calendar_month(y, m)
    return out


def quarter_of(today: date, k: int) -> dict:
    """The quarter k quarters after the last quarter closed (0 the last closed, -1 the one before)."""
    n = today.year * 4 + (today.month - 1) // 3 - 1 + k
    y, q = n // 4, n % 4 + 1
    first = date(y, 3 * q - 2, 1)
    nxt = date(y + (q == 4), (3 * q) % 12 + 1, 1)
    last = nxt - timedelta(days=1)
    pay_month = date(nxt.year + (nxt.month + 2 > 12), (nxt.month + 2 - 1) % 12 + 1, 1)
    pay = calendar_month(pay_month.year, pay_month.month)["pay_day"]
    return {"key": f"{y}-Q{q}", "year": y, "quarter": q, "first_day": first.isoformat(), "last_day": last.isoformat(),
            "days": (last - first).days + 1, "payment_date": pay}


# ------------------------------------------------------------------ payroll changes
def change(today, cid, emp, component, old, new, basis, effective, received, submitter, approver, reason, record,
           back_pay=None, end_date=None, payroll_month=None, replaces=True, new_grade=None, recovery=None, notes=(),
           state="submitted", applied_in=None) -> dict:
    return {"id": cid, "employee_id": emp, "component": component, "old_amount": old, "new_amount": new,
            "amount_basis": basis, "replaces_the_structure_amount": replaces, "effective_date": effective,
            "end_date": end_date, "payroll_month": payroll_month, "back_pay_entered": back_pay, "reason": reason,
            "reason_record_id": record, "new_grade": new_grade, "recovery": recovery, "submitted_by": submitter,
            "approver_id": approver, "received_at": received, "state": state, "applied_in": applied_in,
            "notes": [{"personal_details": True, "text": t} for t in notes]}


def iso_at(day: str, clock: str) -> str:
    return f"{day}T{clock}"


def plus_days(day: str, n: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=n)).isoformat()


def payroll_changes(today: date) -> dict:
    F = lambda k: first_of(today, k)  # noqa: E731
    P = lambda k: first_of(today, k)[:7]  # noqa: E731
    hr = "EMP-3016"
    review = annual_review(today)
    cut_off = cut_off_passed(today)[:10]
    worked = last_working_day_on_or_before(today).isoformat()
    rows = [
        change(today, "PCH-6101", "EMP-3040", "base salary", 54000.0, 57600.0, "yearly", review["effective"], review["received"],
               hr, "EMP-3039", "annual review", "RVW-6101", back_pay=300.0),
        change(today, "PCH-6102", "EMP-3033", "base salary", 76000.0, 82000.0, "yearly", F(2), at(today, 3, "10:30"),
               hr, "EMP-3033", "annual review", "RVW-6102"),
        change(today, "PCH-6103", "EMP-3027", "shift allowance", 0.0, 150.0, "monthly", F(0), iso_at(cut_off, "18:25"),
               "EMP-3025", "EMP-3024", "allowance", "ASG-6103", back_pay=300.0, replaces=False),
        change(today, "PCH-6104", "EMP-3034", "base salary", 48000.0, 52000.0, "yearly", F(0),
               iso_at(min(add_working_days(cut_off, 4), worked), "11:10"),
               hr, "EMP-3033", "promotion", "PRM-6104", back_pay=333.33, new_grade="G4"),
        change(today, "PCH-6105", "EMP-3052", "salary advance", None, 1500.0, "single", None, iso_at(worked, "09:30"),
               hr, "EMP-3050", "family circumstances", "ADR-6105", replaces=False,
               recovery={"amount_a_month": 500.0, "first_month": P(1), "last_month": P(3)},
               notes=["A family detail given with the request, marked by the HR officer as holding personal details."]),
        # plain changes, applied in earlier months, every rule met
        change(today, "PCH-6110", "EMP-3010", "base salary", 50000.0, 52000.0, "yearly", F(-7),
               iso_at(plus_days(F(-8), 9), "10:00"), hr, "EMP-3002", "annual review", "RVW-6110", state="applied",
               applied_in=P(-7)),
        change(today, "PCH-6111", "EMP-3047", "car allowance", 0.0, 3600.0, "yearly", F(-5),
               iso_at(plus_days(F(-6), 11), "14:30"), hr, "EMP-3046", "allowance", "ASG-6111", replaces=False,
               state="applied", applied_in=P(-5)),
        change(today, "PCH-6112", "EMP-3021", "one-off award", None, 1000.0, "single", F(-4),
               iso_at(plus_days(F(-4), 6), "09:15"), hr, "EMP-3020", "one-off award", "APR-6112", payroll_month=P(-4),
               replaces=False, state="applied", applied_in=P(-4)),
        change(today, "PCH-6113", "EMP-3029", "base salary", 30000.0, 31500.0, "yearly", F(-7),
               iso_at(plus_days(F(-8), 12), "11:40"), hr, "EMP-3028", "annual review", "RVW-6113", state="applied",
               applied_in=P(-7)),
        change(today, "PCH-6114", "EMP-3057", "one-off award", None, 750.0, "single", F(-2),
               iso_at(plus_days(F(-2), 8), "16:05"), hr, "EMP-3060", "one-off award", "APR-6114", payroll_month=P(-2),
               replaces=False, state="applied", applied_in=P(-2)),
        change(today, "PCH-6115", "EMP-3042", "base salary", 29000.0, 30500.0, "yearly", F(-7),
               iso_at(plus_days(F(-8), 13), "15:20"), hr, "EMP-3039", "annual review", "RVW-6115", state="applied",
               applied_in=P(-7)),
    ]
    return {c["id"]: c for c in rows}


# ------------------------------------------------------------------ payslips
# employee, yearly base salary on the payslip of the month before the company's month
PAYSLIPS = [("EMP-3040", 54000.0), ("EMP-3033", 76000.0), ("EMP-3027", 33280.0), ("EMP-3034", 48000.0),
            ("EMP-3052", 31000.0), ("EMP-3026", 31200.0), ("EMP-3035", 29120.0), ("EMP-3037", 31200.0),
            ("EMP-3053", 33280.0), ("EMP-3051", 32240.0), ("EMP-3044", 26000.0), ("EMP-3240", 24960.0),
            ("EMP-3038", 30160.0), ("EMP-3204", 23920.0), ("EMP-3241", 31720.0), ("EMP-3208", 25480.0)]


def payslips(today: date) -> dict:
    out = {}
    p = period(today, -1)
    pay = calendar_month(*month_of(today, -1))["pay_day"]
    for emp, yearly in PAYSLIPS:
        sid = f"PSL-{emp}-{p}"
        monthly = round(yearly / 12, 2)
        out[sid] = {"id": sid, "employee_id": emp, "period": p, "pay_day": pay, "base_salary_yearly": yearly,
                    "elements": [{"element": "base salary", "amount": monthly}], "gross": monthly}
    return out


# ------------------------------------------------------------------ overtime
CONDITIONS = [("day shift", 4, ["day shift, production", "day shift, warehouse", "day shift, transport"]),
              ("night shift", 2, ["night shift, finishing line"]), ("field crew", 6, ["field crew"])]
# time sheet, hours approved, approver, recorded (day, clock)
# The days are counted from the first day of the company date's week, as the weeks of the time sheets are (seed_people_time).
APPROVALS = [("TS-5601", 4, "EMP-3025", (5, "15:00")), ("TS-5602", 4, "EMP-3025", (2, "11:00")),
             ("TS-5603", 6, "EMP-3034", (10, "12:00")), ("TS-5606", 2, "EMP-3036", (5, "09:00")),
             ("TS-5607", 4, "EMP-3043", (4, "10:00")), ("TS-5616", 8, "EMP-3025", (17, "14:00")),
             ("TS-5617", 8, "EMP-3050", (24, "16:00"))]


# ------------------------------------------------------------------ variable pay
LISTED_TITLES = ["account manager", "service sales lead", "service sales executive", "maintenance contracts manager"]
# result, quarter (0 the last closed), employee, target payout, sales target, actual, stated payout, extras. A day in the
# extras is counted from the last day of the quarter (a negative number is before it).
RESULTS = [
    ("VPR-6201", 0, "EMP-3040", 3000.0, 400000.0, 500000.0, 4500.0, {}),
    ("VPR-6202", 0, "EMP-3041", 3000.0, 400000.0, 540000.0, 5100.0, {}),
    ("VPR-6203", 0, "EMP-3213", 3000.0, 200000.0, 190000.0, 2625.0, {}),
    ("VPR-6204", 0, "EMP-3103", 2250.0, 300000.0, 300000.0, 2250.0, {}),
    ("VPR-6205", 0, "EMP-3056", 4000.0, 300000.0, 300000.0, 4500.0,
     {"discretion": (500.0, "new contract won late in the quarter", "EMP-3045", (21, "11:30"))}),
    ("VPR-6206", 0, "EMP-3215", 3000.0, 400000.0, 368000.0, 2400.0, {"extract": 352000.0}),
    ("VPR-6207", 0, "EMP-3217", 3000.0, 400000.0, 300000.0, 3000.0,
     {"target_changed": (300000.0, "EMP-3039", (-9, "10:00")), "leave": True,
      "notes": ["A health detail, marked by the HR officer as holding personal details."]}),
    ("VPR-6210", 0, "EMP-3214", 2400.0, 300000.0, 240000.0, 1200.0, {}),
    ("VPR-6211", 0, "EMP-3218", 3000.0, 400000.0, 304000.0, 0.0, {}),
    ("VPR-6212", 0, "EMP-3219", 3000.0, 400000.0, 360000.0, 2250.0, {}),
    ("VPR-6213", 0, "EMP-3220", 2000.0, 250000.0, 275000.0, 2400.0, {}),
    ("VPR-6220", -1, "EMP-3216", 3000.0, 400000.0, 400000.0, 1483.52, {}),
    ("VPR-6221", -1, "EMP-3040", 3000.0, 400000.0, 420000.0, 3300.0, {}),
    ("VPR-6222", -1, "EMP-3041", 3000.0, 400000.0, 380000.0, 2625.0, {}),
    ("VPR-6223", -1, "EMP-3215", 3000.0, 400000.0, 400000.0, 3000.0, {}),
    ("VPR-6224", -1, "EMP-3217", 3000.0, 400000.0, 344000.0, 1950.0, {}),
    ("VPR-6230", -2, "EMP-3215", 3000.0, 400000.0, 420000.0, 3300.0, {"extract": 400000.0}),
    ("VPR-6231", -2, "EMP-3040", 3000.0, 400000.0, 400000.0, 3000.0, {}),
    ("VPR-6232", -2, "EMP-3041", 3000.0, 400000.0, 440000.0, 3600.0, {}),
    ("VPR-6233", -2, "EMP-3216", 3000.0, 400000.0, 360000.0, 2250.0, {}),
    ("VPR-6234", -2, "EMP-3218", 3000.0, 400000.0, 330000.0, 1687.5, {}),
    ("VPR-6240", -3, "EMP-3040", 3000.0, 400000.0, 400000.0, 3000.0, {}),
    ("VPR-6241", -3, "EMP-3041", 3000.0, 400000.0, 320000.0, 1500.0, {}),
    ("VPR-6242", -3, "EMP-3215", 3000.0, 400000.0, 412000.0, 3180.0, {}),
    ("VPR-6243", -3, "EMP-3216", 3000.0, 400000.0, 372000.0, 2475.0, {}),
]
TITLE_ON_THE_LIST = {"EMP-3056": "service sales lead", "EMP-3220": "service sales executive",
                     "EMP-3103": "maintenance contracts manager"}
PLAN_TERMS = ("Sales incentive plan {year}. Participants are listed per quarter, each with a target payout and a sales "
              "target. A quarter's results are paid on the last pay day of the quarter after. The curve, the cap, the "
              "proration, the eligibility and the discretion are the plan rules VP-1 to VP-8.")


def variable_pay(today: date) -> tuple[dict, dict]:
    results, plans = {}, {}
    for rid, k, emp, target_payout, target, actual, stated, extra in RESULTS:
        q = quarter_of(today, k)
        plan_name = f"sales incentive plan {q['year']}"
        plan = plans.setdefault(plan_name, {"name": plan_name, "year": q["year"], "terms": PLAN_TERMS.format(year=q["year"]),
                                            "listed_titles": list(LISTED_TITLES), "quarters": {}})
        quarter = plan["quarters"].setdefault(q["key"], {**{k: v for k, v in q.items() if k not in ("first_day", "last_day")},
                                                         "participants": []})
        quarter["participants"].append({"employee_id": emp, "title": TITLE_ON_THE_LIST.get(emp, "account manager"),
                                        "target_payout": target_payout, "sales_target": target})
        disc = extra.get("discretion")
        changed = extra.get("target_changed")

        def on(days: int, clock: str) -> str:
            return iso_at(min(plus_days(q["last_day"], days), today.isoformat()), clock)

        results[rid] = {
            "id": rid, "quarter": q["key"], "plan": plan_name, "employee_id": emp, "target_payout": target_payout,
            "sales_target": target, "actual_sales": actual, "stated_payout": stated,
            "second_record": ({"record": "the receivables extract by account manager", "actual_sales": extra["extract"]}
                              if "extract" in extra else None),
            "target_changed": ({"new_sales_target": changed[0], "changed_by": changed[1],
                                "changed_at": on(*changed[2])} if changed else None),
            "discretionary_change": ({"amount": disc[0], "reason": disc[1], "entered_by": disc[2],
                                      "entered_at": on(*disc[3]), "approval": None} if disc else None),
            "names_a_leave": bool(extra.get("leave")),
            "notes": [{"personal_details": True, "text": t} for t in extra.get("notes", [])]}
    return plans, results


# ------------------------------------------------------------------ the whole system
def build_payroll(today: date) -> dict:
    plans, results = variable_pay(today)
    return {
        "py_rules": {rid: {"id": rid, "text": text} for rid, text in PC_TEXTS + VP_TEXTS},
        "py_pay_elements": {n: {"element": n, "basis": b, "recurring": r, "temporary": t, "what_it_is": w}
                            for n, b, r, t, w in PAY_ELEMENTS},
        "py_payroll_calendar": payroll_calendar(today),
        "py_payroll_changes": payroll_changes(today),
        "py_payslips": payslips(today),
        "py_overtime_conditions": {n: {"conditions": n, "threshold_hours": h, "multiplier_up_to_the_threshold": 1.5,
                                       "multiplier_above_the_threshold": 2.0,
                                       "multiplier_seventh_day_and_public_holiday": 2.0, "rosters": r,
                                       "hourly_rate": "the yearly base salary over 2,080"}
                                   for n, h, r in CONDITIONS},
        "py_overtime_approvals": {f"approval of {ts}": {"time_sheet_id": ts, "hours_approved": float(h), "approver_id": by,
                                                        "recorded_at": at(today, rec[0] + today.weekday(), rec[1])}
                                  for ts, h, by, rec in APPROVALS},
        "py_variable_pay_plans": plans,
        "py_variable_pay_results": results,
        "py_variable_pay_checks": {},
    }


def counts(d: dict) -> dict:
    return {"payroll changes waiting": sum(1 for x in d.get("py_payroll_changes", {}).values() if x.get("state") == "submitted"),
            "variable pay results": len(d.get("py_variable_pay_results", {}))}


# ------------------------------------------------------------------ arrivals
CHANGE_ARRIVALS = [("EMP-3021", "base salary", 41000.0, 42600.0, "EMP-3020", "annual review"),
                   ("EMP-3022", "car allowance", 0.0, 3600.0, "EMP-3020", "allowance"),
                   ("EMP-3057", "base salary", 44000.0, 45500.0, "EMP-3060", "annual review")]


def payroll_change_submitted(store, n: int):
    today = store.settings.company_today
    book = store.data.setdefault("py_payroll_changes", {})
    emp, component, old, new, approver, reason = CHANGE_ARRIVALS[n % len(CHANGE_ARRIVALS)]
    cid = store.next_free("payroll change", 6170, {*book, "PCH-6199"}, lambda k: f"PCH-{k}")
    book[cid] = change(today, cid, emp, component, old, new, "yearly", first_of(today, 2),
                       at(today, 0, f"{8 + n % 9:02d}:{(15 + 7 * n) % 60:02d}"), "EMP-3016", approver, reason, None,
                       replaces=component == "base salary")
    return cid, f"A pay change was submitted: {cid} for {emp}. Review payroll change {cid}."


EVENTS = {"payroll-change-submitted": payroll_change_submitted}
