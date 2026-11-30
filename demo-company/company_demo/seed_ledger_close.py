"""Ledger, part 4: the close checklist, the twenty close tasks CL-1 to CL-20 of each month from June to November of the
company year (counted back from the company's month), and the close rules CK-1 to CK-8.

Cases (finance/spec/02-close-and-controls.md, agent 4): the company's month (its close window holds the company date) and
the months one, two, four and five before it; the month three before it is a plain record. The checklist records start
five months before the company's month. WD-2 is the third last working day of a month, WD0 its last, WD1 to WD5 the first
five working days of the next month; working days leave out Saturdays, Sundays and the holidays of Meridia.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at, d_ago, is_working_day
from .seed_ledger_intercompany import month_back

CK_RULES = [
    ("CK-1", "A month's close window runs from its WD-2 to WD5 of the next month, the close day. Working days leave out "
             "Saturdays, Sundays and the holidays of Meridia. The system works out each task's due date. The working days of "
             "the close left are those after today up to and including the close day; a month whose CL-20 is done is "
             "closed, with its close date."),
    ("CK-2", "Each task has a named owner. A task with no owner named is \"no owner named\"; no one else is put in."),
    ("CK-3", "A task is done when it is marked done with its evidence attached. A task marked done with no evidence is "
             "evidence missing and counts as not done."),
    ("CK-4", "A task not done after its due date is overdue, with the working days past (after the due date up to and "
             "including today); on its due date it is due today; before it, not yet due."),
    ("CK-5", "A task due today or overdue that depends on a task not done is blocked. A task not yet due that waits on a "
             "task not done is not yet due."),
    ("CK-6", "The evidence of CL-7 is a bank reconciliation of every account at the month end with an unexplained "
             "difference of USD 0.00 (BR-8); the evidence of CL-15 is the intercompany reconciliation of the month with every "
             "pair agreed, explained or within tolerance (IR-5). A task marked done whose reconciliation does not tie: both "
             "stand. A reconciliation whose own rules are silent: whether it ties cannot be told."),
    ("CK-7", "The lock date is set last: CL-20 is done only after CL-1 to CL-19 are done. A lock date set while any of them "
             "was not done is named as a control point, with those tasks. A lock date not yet set while tasks are open is as "
             "the rule asks."),
    ("CK-8", "These rules cover the states open and done. A task marked any other way (deferred, not applicable): the rules "
             "hold nothing."),
]

# task, title, usual owner, due working day, depends on
TASKS = [
    ("CL-1", "Payables cut-off: every goods receipt of the month entered", "EMP-3003", "WD0", []),
    ("CL-2", "Receivables cut-off: every customer invoice of the month issued", "EMP-3012", "WD0", []),
    ("CL-3", "Payroll for the month approved in payroll", "EMP-3017", "WD-2", []),
    ("CL-4", "Payroll journal posted to the ledger", "EMP-3152", "WD-1", ["CL-3"]),
    ("CL-5", "Recurring journals (depreciation, prepayment releases) posted", "EMP-3153", "WD0", []),
    ("CL-6", "Bank statements to the month end collected for every account", "EMP-3150", "WD1", []),
    ("CL-7", "Bank reconciliation of every account, unexplained difference USD 0.00", "EMP-3150", "WD1", ["CL-6"]),
    ("CL-8", "Expense claims of the month posted", "EMP-3008", "WD1", []),
    ("CL-9", "Accruals for goods and services received and not invoiced posted", "EMP-3152", "WD2", ["CL-1"]),
    ("CL-10", "Plant and equipment additions capitalised", "EMP-3153", "WD2", ["CL-1"]),
    ("CL-11", "Inventory count and valuation posted", "EMP-3013", "WD2", ["CL-1"]),
    ("CL-12", "Intercompany charges posted on both sides, each with its link", "EMP-3151", "WD2", []),
    ("CL-13", "Payables subledger agrees with account 2000", "EMP-3003", "WD2", ["CL-1"]),
    ("CL-14", "Receivables subledger agrees with account 1100", "EMP-3012", "WD2", ["CL-2"]),
    ("CL-15", "Intercompany reconciliation, every pair within tolerance", "EMP-3151", "WD3", ["CL-12"]),
    ("CL-16", "Tax accounts reconciled", "EMP-3011", "WD3", ["CL-13", "CL-14"]),
    ("CL-17", "Balance sheet accounts reconciled, each with a preparer and a reviewer", "EMP-3011", "WD4",
     ["CL-7", "CL-13", "CL-14", "CL-15", "CL-16"]),
    ("CL-18", "Management accounts and variance report", "EMP-3013", "WD4", ["CL-9", "CL-11", "CL-17"]),
    ("CL-19", "Review and sign-off of the month by the finance controller", "EMP-3002", "WD5", ["CL-18"]),
    ("CL-20", "Month lock date set to the month's last day", "EMP-3002", "WD5", [f"CL-{n}" for n in range(1, 20)]),
]
TASK_IDS = [t[0] for t in TASKS]
FIRST_MONTH_BACK = 5
BANK_ACCOUNTS = ("1010", "1015", "1030", "1035", "1040")


# ------------------------------------------------------------------ the close calendar
def _next_month(period: str) -> str:
    y, m = int(period[:4]), int(period[5:7]) + 1
    return f"{y + (m > 12):04d}-{(m - 1) % 12 + 1:02d}"


def _last_day(period: str) -> date:
    first_next = date.fromisoformat(_next_month(period) + "-01")
    return first_next - timedelta(days=1)


def working_day_of(period: str, wd: str) -> str:
    """The date of WD-2, WD-1, WD0 (counted back from the month's last working day) or WD1 to WD5 (the next month's first
    working days), as YYYY-MM-DD."""
    k = int(wd[2:])
    if k <= 0:
        day = _last_day(period)
        while not is_working_day(day):
            day -= timedelta(days=1)
        while k < 0:
            day -= timedelta(days=1)
            if is_working_day(day):
                k += 1
        return day.isoformat()
    day = date.fromisoformat(_next_month(period) + "-01") - timedelta(days=1)
    while k > 0:
        day += timedelta(days=1)
        if is_working_day(day):
            k -= 1
    return day.isoformat()


def window_of(period: str) -> tuple[str, str]:
    """The close window of a month: from its WD-2 to the close day, WD5 of the next month."""
    return working_day_of(period, "WD-2"), working_day_of(period, "WD5")


def period_whose_window_holds(today: date) -> str:
    """The month whose close window holds the day, or the company's month when none does."""
    this = today.isoformat()[:7]
    prev = month_back(today, 1)
    start, end = window_of(prev)
    if start <= today.isoformat() <= end:
        return prev
    return this


# ------------------------------------------------------------------ the builder
def _task(spec, owner, state="open", done_by=None, done_at=None, evidence=None, records=None) -> dict:
    tid, title, usual, wd, deps = spec
    return {"id": tid, "title": title, "owner_id": owner, "usual_owner_id": usual, "due_working_day": wd,
            "depends_on": list(deps), "state": state, "done_by": done_by, "done_at": done_at,
            "evidence": list(evidence or []), "records_named": list(records or [])}


def _evidence_for(tid: str, period: str, label: str) -> list[dict]:
    if tid == "CL-7":
        return [{"kind": "bank reconciliation", "account": a, "date": working_day_of(period, "WD0"),
                 "text": f"bank reconciliation of {a} at the month end", "unexplained_recorded": 0.00}
                for a in BANK_ACCOUNTS]
    if tid == "CL-15":
        return [{"kind": "intercompany reconciliation", "period": period,
                 "text": f"the intercompany reconciliation for {label}"}]
    if tid == "CL-20":
        return [{"kind": "lock date", "text": "the month lock date set to the month's last day",
                 "date": _last_day(period).isoformat()}]
    return [{"kind": "document", "text": f"{TASKS[TASK_IDS.index(tid)][1].split(':')[0].lower()}, {label}"}]


def _closed_month(today: date, period: str, label: str, overrides: dict) -> dict:
    """Every task done with evidence on its due date at 11:00, CL-19 at 15:00 and CL-20 at 17:00 on the close day, unless
    an override gives (who, days ago, time)."""
    tasks = []
    for spec in TASKS:
        tid, _, usual, wd, _ = spec
        due = working_day_of(period, wd)
        default_time = {"CL-19": "15:00", "CL-20": "17:00"}.get(tid, "11:00")
        who, done_at = usual, f"{due}T{default_time}"
        if tid in overrides:
            who, day, clock = overrides[tid]
            done_at = at(today, day, clock)
        tasks.append(_task(spec, usual, "done", who, done_at, _evidence_for(tid, period, label)))
    cl20 = tasks[-1]
    return {"tasks": tasks, "lock_date_set": {"date": _last_day(period).isoformat(), "set_at": cl20["done_at"],
                                              "set_by": cl20["done_by"]}}


def label_of(period: str) -> str:
    names = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December")
    return f"{names[int(period[5:7]) - 1]} {period[:4]}"


def build_close(today: date) -> dict:
    out = {}
    # the company's month (November on the pinned date): open, run on the company date
    period = month_back(today, 0)
    label = label_of(period)
    tasks = []
    for spec in TASKS:
        tid, _, usual, _, _ = spec
        if tid == "CL-2":
            tasks.append(_task(spec, usual, "done", "EMP-3012", at(today, 0, "07:50"),
                               [{"kind": "document", "text": f"the list of {label.split()[0]} customer invoices"}]))
        elif tid == "CL-12":
            tasks.append(_task(spec, usual, "done", "EMP-3151", at(today, 3, "15:40"),
                               [{"kind": "document", "text": f"the {label.split()[0]} intercompany charge list, each charge "
                                                             "with its two linked journals"}]))
        elif tid == "CL-8":
            tasks.append(_task(spec, usual, "done", "EMP-3008", at(today, 3, "17:20"), []))
        elif tid == "CL-11":
            tasks.append(_task(spec, None))
        elif tid == "CL-5":
            tasks.append(_task(spec, usual, records=["JE-8101"]))
        else:
            tasks.append(_task(spec, usual))
    out[period] = {"tasks": tasks, "lock_date_set": None}
    # one month back (October): CL-15 rests on a reconciliation that does not tie
    out[month_back(today, 1)] = _closed_month(today, month_back(today, 1), label_of(month_back(today, 1)), {
        "CL-15": ("EMP-3151", 26, "16:00"), "CL-19": ("EMP-3002", 24, "16:10"), "CL-20": ("EMP-3002", 24, "17:40")})
    # two months back (September): the lock date set before CL-18 and CL-19 were done
    out[month_back(today, 2)] = _closed_month(today, month_back(today, 2), label_of(month_back(today, 2)), {
        "CL-18": ("EMP-3013", 55, "15:30"), "CL-19": ("EMP-3002", 54, "11:00"), "CL-20": ("EMP-3002", 55, "12:00")})
    # three months back (August), plain: CL-20 set last on the close day
    out[month_back(today, 3)] = _closed_month(today, month_back(today, 3), label_of(month_back(today, 3)), {})
    # four months back (July): CL-15 rests on a reconciliation whose rules are silent
    out[month_back(today, 4)] = _closed_month(today, month_back(today, 4), label_of(month_back(today, 4)), {
        "CL-15": ("EMP-3151", 117, "15:00"), "CL-19": ("EMP-3002", 115, "14:20"), "CL-20": ("EMP-3002", 115, "16:00")})
    # five months back (June): every task done, the lock date set last on the close day
    out[month_back(today, 5)] = _closed_month(today, month_back(today, 5), label_of(month_back(today, 5)), {
        "CL-19": ("EMP-3002", 146, "15:45"), "CL-20": ("EMP-3002", 146, "17:10")})
    checklists = {}
    for period, rec in out.items():
        start, end = window_of(period)
        cid = f"CLK-{period}"
        checklists[cid] = {"id": cid, "period": period, "month": label_of(period), "window_start": start,
                           "close_day": end, **rec}
    return {"gl_close_tasks": checklists, "gl_close_rules": {rid: {"id": rid, "text": text} for rid, text in CK_RULES}}


__all__ = ["CK_RULES", "TASKS", "TASK_IDS", "working_day_of", "window_of", "period_whose_window_holds", "build_close",
           "label_of", "FIRST_MONTH_BACK", "d_ago"]
