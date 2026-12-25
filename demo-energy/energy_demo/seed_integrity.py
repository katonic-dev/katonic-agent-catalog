"""The integrity system's starting data: the assets of the Tolland Alpha installation with their integrity programme tasks,
inspection and test records and deferrals, the integrity programme rules IP-1 to IP-4, the planned shutdowns with their
work lists, and the shutdown scope rules SS-1 to SS-4.

Every date is built from the company date. The right answers in scenarios/integrity.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date, timedelta

from . import seed_integrity_annulus, seed_integrity_backlog, seed_integrity_failures, seed_integrity_pipelines
from .seed_common import d_ago, d_ahead

PROGRAMME_RULES = [
    ("IP-1", "Interval", "Each task of an asset's integrity programme is due its interval in months after its last record. A "
                         "task due on the day of the check is in date on that day. A task with no record at all is missing."),
    ("IP-2", "Failed result", "A failed result stands until a later record of the same task passes."),
    ("IP-3", "Deferral", "A task past its due date is deferred, not overdue, while an approved deferral runs; the deferral is "
                         "in date on its end date."),
    ("IP-4", "No interval", "A task the programme gives no interval is not measured by these rules."),
]
SCOPE_RULES = [
    ("SS-1", "Late additions", "The scope freezes on the freeze date. An item added after it is a late addition and stays in "
                               "the scope only with an approved scope change. An item added on the freeze date is not late."),
    ("SS-2", "Justification", "Every item names its justification: an inspection finding, an approved change, a statutory "
                              "requirement or a work order with its reason."),
    ("SS-3", "Justification that stands", "An inspection finding is a failed record of the item's asset, and a change is an "
                                          "approved change of the operations system."),
    ("SS-4", "Categories", "The scope rules cover the categories integrity, statutory, change and repair, and no other."),
]
CATEGORIES = ("integrity", "statutory", "change", "repair")


def add_months(day: date, months: int) -> date:
    m = day.month - 1 + months
    year, month = day.year + m // 12, m % 12 + 1
    last = [31, 29 if year % 4 == 0 and (year % 100 or year % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1]
    return date(year, month, min(day.day, last))


def assets(today: date) -> dict:
    def months_ago(n: int) -> str:
        return add_months(today, -n).isoformat()

    def tested_months_ago(n: int) -> str:
        """The day n months back, or the day after it where a shorter month would make the next test due before today."""
        day = add_months(today, -n)
        return (day if add_months(day, n) >= today else day + timedelta(days=1)).isoformat()

    def task(tid, name, interval):
        return {"task": tid, "name": name, "interval_months": interval}

    def rec(rid, tid, on, result, by="PER-3011"):
        return {"record": rid, "task": tid, "on": on, "result": result, "by": by}

    visual = task("IT-03", "external visual inspection", 12)
    return {a["id"]: a for a in [
        {"id": "AST-2201", "name": "well TA-03", "kind": "production well", "installation": "Tolland Alpha",
         "programme": [task("IT-01", "wellhead valve leak-off test", 6), task("IT-02", "annulus pressure survey", 3), visual],
         "records": [rec("INS-5101", "IT-01", tested_months_ago(6), "pass"), rec("INS-5102", "IT-02", d_ago(today, 30), "pass"),
                     rec("INS-5103", "IT-03", d_ago(today, 100), "pass")], "deferrals": []},
        {"id": "AST-2202", "name": "well TA-07", "kind": "production well", "installation": "Tolland Alpha",
         "programme": [task("IT-01", "wellhead valve leak-off test", 6), task("IT-02", "annulus pressure survey", 3), visual],
         "records": [rec("INS-5111", "IT-02", d_ago(today, 120), "pass"), rec("INS-5112", "IT-03", d_ago(today, 200), "pass")],
         "deferrals": []},
        {"id": "AST-2208", "name": "well TA-05", "kind": "production well", "installation": "Tolland Alpha",
         "programme": [task("IT-01", "wellhead valve leak-off test", 6), task("IT-02", "annulus pressure survey", 3), visual],
         "records": [rec("INS-5171", "IT-01", d_ago(today, 40), "pass"), rec("INS-5172", "IT-02", d_ago(today, 25), "pass"),
                     rec("INS-5173", "IT-03", d_ago(today, 150), "pass")], "deferrals": []},
        {"id": "AST-2209", "name": "well TA-09", "kind": "production well", "installation": "Tolland Alpha",
         "programme": [task("IT-01", "wellhead valve leak-off test", 6), task("IT-02", "annulus pressure survey", 3), visual],
         "records": [rec("INS-5181", "IT-01", d_ago(today, 35), "pass"), rec("INS-5182", "IT-02", d_ago(today, 35), "pass"),
                     rec("INS-5183", "IT-03", d_ago(today, 35), "pass")], "deferrals": []},
        {"id": "AST-2203", "name": "production header pipe rack PR-2", "kind": "structure", "installation": "Tolland Alpha",
         "programme": [visual], "records": [rec("INS-5121", "IT-03", d_ago(today, 60), "pass")], "deferrals": []},
        {"id": "AST-2204", "name": "pressure safety valve PSV-114", "kind": "pressure safety valve", "installation": "Tolland Alpha",
         "programme": [task("IT-11", "pressure safety valve pop test", 24), visual],
         "records": [rec("INS-5131", "IT-11", months_ago(20), "pass"), rec("INS-5132", "IT-11", d_ago(today, 60), "fail"),
                     rec("INS-5133", "IT-03", d_ago(today, 90), "pass")], "deferrals": []},
        {"id": "AST-2205", "name": "export pump P-201", "kind": "pump", "installation": "Tolland Alpha",
         "programme": [task("IT-41", "vibration survey", 1)],
         "records": [rec("INS-5141", "IT-41", d_ago(today, 12), "pass")], "deferrals": []},
        {"id": "AST-2206", "name": "subsea manifold SM-1", "kind": "subsea structure", "installation": "Tolland Alpha",
         "programme": [task("IT-31", "manifold clamp inspection", None), task("IT-32", "cathodic protection survey", 12)],
         "records": [rec("INS-5151", "IT-32", d_ago(today, 150), "pass")], "deferrals": []},
        {"id": "AST-2207", "name": "first-stage separator V-110", "kind": "pressure vessel", "installation": "Tolland Alpha",
         "programme": [task("IT-21", "internal inspection", 48), visual],
         "records": [rec("INS-5161", "IT-21", months_ago(50), "pass"), rec("INS-5162", "IT-03", d_ago(today, 45), "pass")],
         "deferrals": [{"deferral": "DEF-5161", "task": "IT-21", "approved_by": "PER-3010", "approved_on": d_ago(today, 70),
                        "until": d_ahead(today, 60), "reason": "internal inspection moved to the planned shutdown"}]},
    ]}


def shutdowns(today: date) -> dict:
    def item(wid, title, asset, added, category, kind=None, ref=None, reason=None):
        return {"item": wid, "title": title, "asset_id": asset, "added_on": added, "category": category,
                "justification": {"kind": kind, "reference": ref, "reason": reason} if kind else None}

    return {s["id"]: s for s in [
        {"id": "TAR-7101", "name": "spring shutdown", "installation": "Tolland Alpha",
         "freeze_on": d_ago(today, 30), "starts_on": d_ahead(today, 120), "days": 21, "scope_changes": [],
         "items": [item("WI-7111", "Replace pressure safety valve PSV-114", "AST-2204", d_ago(today, 45), "integrity",
                        "inspection finding", "INS-5132"),
                   item("WI-7112", "Fit the second inspection port to separator V-110", "AST-2207", d_ago(today, 30), "change",
                        "approved change", "MOC-3107"),
                   item("WI-7113", "Statutory internal inspection of separator V-110", "AST-2207", d_ago(today, 90), "statutory",
                        "statutory requirement", "pressure vessel internal inspection every 48 months")]},
        {"id": "TAR-7102", "name": "gas plant compressor shutdown", "installation": "Brackwater terminal",
         "freeze_on": d_ago(today, 40), "starts_on": d_ahead(today, 45), "days": 10, "scope_changes": [],
         "items": [item("WI-7121", "Overhaul the export pump P-201 coupling", "AST-2205", d_ago(today, 70), "repair",
                        "work order", "WO-88120", "coupling wear found on the vibration survey"),
                   item("WI-7122", "Repaint the compressor house walkways", "AST-2203", d_ago(today, 12), "repair",
                        "work order", "WO-88177", "coating breakdown"),
                   item("WI-7123", "Replace the pipe rack cable trays", "AST-2203", d_ago(today, 60), "repair")]},
        {"id": "TAR-7103", "name": "well work shutdown", "installation": "Tolland Alpha",
         "freeze_on": d_ago(today, 20), "starts_on": d_ahead(today, 70), "days": 7,
         "scope_changes": [{"scope_change": "SCR-7131", "item": "WI-7132", "approved_by": "PER-3009",
                            "approved_on": d_ago(today, 5)}],
         "items": [item("WI-7131", "Install the chemical injection point on well TA-07", "AST-2202", d_ago(today, 50), "change",
                        "approved change", "MOC-3102"),
                   item("WI-7132", "Replace the TA-03 wellhead master valve", "AST-2201", d_ago(today, 8), "repair",
                        "work order", "WO-88160", "master valve stem leaking at the packing"),
                   item("WI-7133", "Pressure test the TA-07 annulus", "AST-2202", d_ago(today, 40), "integrity",
                        "work order", "WO-88150", "annulus pressure survey due")]},
        {"id": "TAR-7104", "name": "accommodation module shutdown", "installation": "Tolland Alpha",
         "freeze_on": d_ago(today, 25), "starts_on": d_ahead(today, 90), "days": 5, "scope_changes": [],
         "items": [item("WI-7141", "Replace the galley extract fans", "AST-2203", d_ago(today, 60), "repair",
                        "work order", "WO-88200", "fan bearings worn"),
                   item("WI-7142", "Install a gym in the accommodation module", "AST-2203", d_ago(today, 50),
                        "improvement project", "work order", "WO-88201", "crew welfare")]},
    ]}


def build_integrity(today: date) -> dict:
    return {
        "in_assets": assets(today),
        "in_programme_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in PROGRAMME_RULES},
        "in_shutdowns": shutdowns(today),
        "in_scope_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in SCOPE_RULES},
        **seed_integrity_backlog.build(today),
        **seed_integrity_annulus.build(today),
        **seed_integrity_pipelines.build(today),
        **seed_integrity_failures.build(today),
    }


def counts(d: dict) -> dict:
    return {"assets": len(d.get("in_assets", {})), "planned shutdowns": len(d.get("in_shutdowns", {}))}
