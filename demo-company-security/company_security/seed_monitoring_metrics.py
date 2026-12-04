"""Seed of the metrics part of security monitoring: the metric rules SE-OM-1 to SE-OM-5, the case log SECA-1 and up
and the reporting periods SEMP-9951 and up.

The case log holds one line for each case the security operations room opened: the day it was opened, the minutes from
its alert to its triage, the day it was closed and the hours that took, and its disposition. A reporting period is a
week. Security Operations Metrics Report reads one period with each metric worked out from the log.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

TRIAGE_TARGET_MINUTES = 30
CLOSE_TARGET_HOURS = 24
AGED_DAYS = 7
RULES = [
    ("SE-OM-1", "Volume", "The cases opened in the period, how many of them are closed and how many are still open "
     "at its end."),
    ("SE-OM-2", "Dispositions", "The closed cases of the period by disposition, each with its share."),
    ("SE-OM-3", "Time to triage", "The median minutes from alert to triage of the period's cases. The target is 30 "
     "minutes, and a median of exactly 30 meets it."),
    ("SE-OM-4", "Time to close", "The median hours from opening to closing of the period's closed cases. The target "
     "is 24 hours, and a median of exactly 24 meets it."),
    ("SE-OM-5", "Backlog", "Every case open at the end of the period, whenever it was opened. The target is that none "
     "is older than 7 days; a case opened exactly 7 days before the end is not older."),
]

# period: id, from (days ago), to (days ago)
PERIODS = [("SEMP-9951", 14, 8), ("SEMP-9952", 7, 1), ("SEMP-9953", 21, 15)]

# case log: opened (days ago), minutes to triage, closed (days ago) or None, hours to close or None, disposition
LOG = [
    (21, 10, 21, 2, "benign"), (19, 15, 19, 4, "false positive"), (17, 20, 17, 6, "benign"),
    (15, 25, 15, 8, "true positive"),
    (14, 12, 14, 3, "benign"), (13, 18, None, None, None), (12, 25, 12, 10, "false positive"),
    (11, 30, 10, 20, "benign"), (10, 41, 9, 26, "true positive"), (9, 55, 8, 30, "benign"),
    (8, 30, None, None, None),
    (7, 10, 7, 4, "benign"), (6, 22, 6, 8, "benign"), (5, 35, 4, 30, "true positive"),
    (4, 40, 2, 40, "false positive"), (3, 48, 1, 50, "true positive"), (3, 60, 3, 12, "benign"),
    (2, 20, None, None, None), (1, 33, None, None, None),
]


def period_record(today: date, pid, start, end) -> dict:
    return {"id": pid, "from_on": d_ago(today, start), "to_on": d_ago(today, end), "status": "closed"}


def build(today: date) -> dict:
    return {
        "mo_metric_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_case_log": {f"SECA-{n}": {"id": f"SECA-{n}", "opened_on": d_ago(today, opened),
                                      "minutes_to_triage": triage,
                                      "closed_on": d_ago(today, closed) if closed is not None else None,
                                      "hours_to_close": hours, "disposition": disp}
                        for n, (opened, triage, closed, hours, disp) in enumerate(LOG, start=1)},
        "mo_metric_periods": {p[0]: period_record(today, *p) for p in PERIODS},
    }


def counts(d: dict) -> dict:
    return {"reporting periods": len(d.get("mo_metric_periods", {})), "case log lines": len(d.get("mo_case_log", {}))}


def _arrive(store, n: int):
    """A reporting period closes: a second record of the week SEMP-9953 covers."""
    pid = f"SEMP-{9991 + n}"
    store.data["mo_metric_periods"][pid] = period_record(store.settings.company_today, pid, 21, 15)
    return pid, f"A reporting period, {pid}, is closed. Its metrics report awaits the security operations lead."


EVENTS = {"period-closed": _arrive}
