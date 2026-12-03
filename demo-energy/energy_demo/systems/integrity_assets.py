"""Integrity, part 2: the integrity check of an asset against its integrity programme and the rules IP-1 to IP-4 (Well and
Equipment Integrity Check).

For each task of the asset's programme the system finds the last record, works out the due date from the interval, and
gives a standing: in date, overdue, failed, deferred, missing, or not measured where the programme gives no interval.
It declares no asset fit for service and defers nothing.
"""

from __future__ import annotations

from datetime import date

from ..seed_common import days_between, long_date
from ..seed_integrity import add_months
from .operations_permits import who
from .shared import Check, measure, plural, register_check

SILENT = "for the integrity engineer, the programme is silent"
FAILED = "for the integrity engineer, failed items to assess"
OVERDUE = "for the integrity engineer, overdue or missing items to schedule"
CLEAR = "for the integrity engineer, nothing overdue or failed"
MARKS = ("met", "overdue", "missing", "failed", "deferred", "rules silent")


def build(d: dict, a: dict, today: str) -> dict:
    ms = []
    for t in a["programme"]:
        item = f"{t['task']} {t['name']}"
        recs = sorted([r for r in a["records"] if r["task"] == t["task"]], key=lambda r: r["on"])
        if t["interval_months"] is None:
            ms.append(measure(item, "IP-4", "rules silent", f"The integrity programme gives {t['task']} no interval, so when it "
                              "is due cannot be told from the rules." + (f" Last record {recs[-1]['record']} on "
                                                                          f"{long_date(recs[-1]['on'])}." if recs else
                                                                          " No record is held."), a["id"]))
            continue
        if not recs:
            ms.append(measure(item, "IP-1", "missing", f"Every {plural(t['interval_months'], 'month')}; no record of "
                              f"{t['task']} is held on {a['id']}.", a["id"]))
            continue
        last = recs[-1]
        due = add_months(date.fromisoformat(last["on"]), t["interval_months"]).isoformat()
        base = (f"Every {plural(t['interval_months'], 'month')}; last record {last['record']} on {long_date(last['on'])} by "
                f"{who(d, last['by'])}, {last['result']}")
        if last["result"] == "fail":
            passes = [r for r in recs if r["result"] == "pass"]
            before = f" The last pass before it was {passes[-1]['record']} on {long_date(passes[-1]['on'])}." if passes else ""
            ms.append(measure(item, "IP-2", "failed", f"{base}. No later record passes, so the failed result stands.{before}",
                              last["record"]))
            continue
        defer = [x for x in a.get("deferrals", []) if x["task"] == t["task"] and x["until"] >= today]
        if due < today and defer:
            x = defer[0]
            ms.append(measure(item, "IP-3", "deferred", f"{base}; due {long_date(due)}. Deferral {x['deferral']}, approved by "
                              f"{who(d, x['approved_by'])} on {long_date(x['approved_on'])}, runs to {long_date(x['until'])}: "
                              f"\"{x['reason']}\".", x["deferral"]))
        elif due < today:
            ms.append(measure(item, "IP-1", "overdue", f"{base}; due {long_date(due)}, {plural(days_between(due, today), 'day')} "
                              "before the day of the check.", last["record"]))
        else:
            on = " Due on the day of the check, so in date on it." if due == today else ""
            ms.append(measure(item, "IP-1", "met", f"{base}; next due {long_date(due)}.{on}", last["record"]))
    headline = f"{a['id']}: {a['name']}, {a['kind']}, {a['installation']}; {plural(len(a['programme']), 'programme task')}."
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="integrity check", op="integrity_check", records="in_assets", path="/assets/{asset_id}/integrity",
    id_param="asset_id", id_example="AST-2201", kind="asset", system_words="integrity system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (FAILED, ("failed",)), (OVERDUE, ("overdue", "missing"))), default=CLEAR,
    unchanged="The asset is unchanged: no task was deferred, closed or scheduled.", build=build,
    case_description=("for each task of the asset's integrity programme the last record with its result, the due date worked "
                      "out from the interval, any approved deferral, and the days a task is overdue"),
    who="the integrity engineer", rules_words="the integrity programme rules IP-1 to IP-4")


def register(app, ctx) -> None:
    register_check(app, ctx.store, CHECK, lambda: ctx.store.settings.energy_today.isoformat())
