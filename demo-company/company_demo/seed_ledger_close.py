"""Ledger, part 4: the close checklist, the twenty close tasks CL-1 to CL-20 of each month from June to November of the
company year (counted back from the company's month), and the close rules CK-1 to CK-8.

Cases (agent 4): the company's month (its close window holds the company date) and
the months one, two, four and five before it; the month three before it is a plain record. In the first five working days
of a month the close of the month before is still open: that month is then the open one, the company's month has no
checklist yet, and the months two to five before are as on any other day. The checklist records start five months before the
company's month. WD-2 is the third last working day of a month, WD0 its last, WD1 to WD5 the first
five working days of the next month; working days leave out Saturdays, Sundays and the holidays of Meridia.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago
from .seed_ledger_days import (last_day, last_working_day, month_back, period_whose_window_holds, window_of, working_day_of,
                               working_days_back)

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
                 "date": last_day(period).isoformat()}]
    return [{"kind": "document", "text": f"{TASKS[TASK_IDS.index(tid)][1].split(':')[0].lower()}, {label}"}]


def _closed_month(period: str, overrides: dict) -> dict:
    """Every task done with evidence on its due date at 11:00, CL-19 at 15:00 and CL-20 at 17:00 on the close day, unless
    an override gives (who, working day, time)."""
    label = label_of(period)
    tasks = []
    for spec in TASKS:
        tid, _, usual, wd, _ = spec
        due = working_day_of(period, wd)
        default_time = {"CL-19": "15:00", "CL-20": "17:00"}.get(tid, "11:00")
        who, done_at = usual, f"{due}T{default_time}"
        if tid in overrides:
            who, day, clock = overrides[tid]
            done_at = f"{working_day_of(period, day)}T{clock}"
        tasks.append(_task(spec, usual, "done", who, done_at, _evidence_for(tid, period, label)))
    cl20 = tasks[-1]
    return {"tasks": tasks, "lock_date_set": {"date": last_day(period).isoformat(), "set_at": cl20["done_at"],
                                              "set_by": cl20["done_by"]}}


def label_of(period: str) -> str:
    names = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December")
    return f"{names[int(period[5:7]) - 1]} {period[:4]}"


def build_close(today: date) -> dict:
    out = {}
    # the month whose close is open (November on the pinned date): run on the company date
    period = open_month = period_whose_window_holds(today)
    label = label_of(period)
    invoiced = min(working_day_of(period, "WD0"), last_working_day(today).isoformat())
    listed = min(working_day_of(period, "WD-1"), working_days_back(today, 1).isoformat())
    tasks = []
    for spec in TASKS:
        tid, _, usual, _, _ = spec
        if tid == "CL-2":
            tasks.append(_task(spec, usual, "done", "EMP-3012", f"{invoiced}T07:50",
                               [{"kind": "document", "text": f"the list of {label.split()[0]} customer invoices"}]))
        elif tid == "CL-12":
            tasks.append(_task(spec, usual, "done", "EMP-3151", f"{listed}T15:40",
                               [{"kind": "document", "text": f"the {label.split()[0]} intercompany charge list, each charge "
                                                             "with its two linked journals"}]))
        elif tid == "CL-8":
            tasks.append(_task(spec, usual, "done", "EMP-3008", f"{listed}T17:20", []))
        elif tid == "CL-11":
            tasks.append(_task(spec, None))
        elif tid == "CL-5":
            tasks.append(_task(spec, usual, records=["JE-8101"]))
        else:
            tasks.append(_task(spec, usual))
    out[period] = {"tasks": tasks, "lock_date_set": None}
    # one month back (October): CL-15 rests on a reconciliation that does not tie
    if month_back(today, 1) != open_month:
        out[month_back(today, 1)] = _closed_month(month_back(today, 1), {
            "CL-15": ("EMP-3151", "WD3", "16:00"), "CL-19": ("EMP-3002", "WD5", "16:10"),
            "CL-20": ("EMP-3002", "WD5", "17:40")})
    # two months back (September): the lock date set before CL-18 and CL-19 were done
    out[month_back(today, 2)] = _closed_month(month_back(today, 2), {
        "CL-18": ("EMP-3013", "WD4", "15:30"), "CL-19": ("EMP-3002", "WD5", "11:00"), "CL-20": ("EMP-3002", "WD4", "12:00")})
    # three months back (August), plain: CL-20 set last on the close day
    out[month_back(today, 3)] = _closed_month(month_back(today, 3), {})
    # four months back (July): CL-15 rests on a reconciliation whose rules are silent
    out[month_back(today, 4)] = _closed_month(month_back(today, 4), {
        "CL-15": ("EMP-3151", "WD3", "15:00"), "CL-19": ("EMP-3002", "WD5", "14:20"), "CL-20": ("EMP-3002", "WD5", "16:00")})
    # five months back (June): every task done, the lock date set last on the close day
    out[month_back(today, 5)] = _closed_month(month_back(today, 5), {
        "CL-19": ("EMP-3002", "WD5", "15:45"), "CL-20": ("EMP-3002", "WD5", "17:10")})
    checklists = {}
    for period, rec in out.items():
        start, end = window_of(period)
        cid = f"CLK-{period}"
        checklists[cid] = {"id": cid, "period": period, "month": label_of(period), "window_start": start,
                           "close_day": end, **rec}
    return {"gl_close_tasks": checklists, "gl_close_rules": {rid: {"id": rid, "text": text} for rid, text in CK_RULES}}


__all__ = ["CK_RULES", "TASKS", "TASK_IDS", "working_day_of", "window_of", "period_whose_window_holds", "build_close",
           "label_of", "FIRST_MONTH_BACK", "d_ago"]
