"""The integrity system's maintenance work orders and backlog reports: each work order with its installation, equipment,
whether it is on a safety-critical element and the element group, its estimated hours, due date, any approved deferral
and the day it was completed; each backlog report naming an installation and the last day of its week; with the
safety-critical backlog rules BKL-1 to BKL-4.

Every date is built from the company date. The right answers in scenarios/integrity.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead

ELEMENT_GROUPS = ("safety instrumented systems", "fire and gas detection", "emergency shutdown valves", "pressure relief")

BACKLOG_RULES = [
    ("BKL-1", "The backlog", "The safety-critical backlog of an installation at the end of a week is its maintenance work "
                             "orders on safety-critical elements created by then and not completed by then, in estimated "
                             "hours by element group. Work orders on other equipment are not counted."),
    ("BKL-2", "Overdue", "A work order past its due date with no deferral in date is overdue. On its due date it is not "
                         "overdue. A deferral past its new date no longer counts, and the work order is overdue."),
    ("BKL-3", "Deferred", "A work order past its due date with an approved deferral whose new date has not passed is deferred, "
                          "not overdue."),
    ("BKL-4", "Element groups", "Work orders are counted in the element groups safety instrumented systems, fire and gas "
                                "detection, emergency shutdown valves and pressure relief. A work order on a safety-critical "
                                "element with no element group recorded is not counted in any group."),
]


def work_orders(today: date) -> dict:
    def wo(wid, installation, equipment, asset, group, what, hours, created, due, *, deferral=None, completed=None,
           safety_critical=True):
        return {"id": wid, "installation": installation, "equipment": equipment, "asset_id": asset,
                "safety_critical": safety_critical, "element_group": group, "description": what, "estimated_hours": hours,
                "created_on": created, "due_on": due, "deferral": deferral, "completed_on": completed}

    def deferral(did, days_ago, to):
        return {"deferral": did, "approved_by": "PER-3010", "approved_on": d_ago(today, days_ago), "deferred_to": to}

    ta, bt = "Tolland Alpha", "Brackwater terminal"
    return {w["id"]: w for w in [
        wo("SWO-1411", ta, "separator V-110", "AST-2207", "safety instrumented systems",
           "Proof test the separator V-110 high-high pressure trip PSHH-1102", 12, d_ago(today, 40), d_ago(today, 3)),
        wo("SWO-1412", ta, "export pump P-201", "AST-2205", "fire and gas detection",
           "Function test the gas detectors at the export pumps", 8, d_ago(today, 50), d_ago(today, 5),
           deferral=deferral("SDF-1412", 6, d_ahead(today, 10))),
        wo("SWO-1413", ta, "pressure safety valve PSV-114", "AST-2204", "pressure relief",
           "Overhaul pressure safety valve PSV-114", 24, d_ago(today, 60), d_ago(today, 20),
           deferral=deferral("SDF-1413", 21, d_ago(today, 2))),
        wo("SWO-1414", ta, "well TA-03", "AST-2201", "emergency shutdown valves",
           "Partial stroke test the well TA-03 wing valve ESDV-301", 6, d_ago(today, 30), d_ahead(today, 6)),
        wo("SWO-1415", ta, "separator V-110", "AST-2207", "emergency shutdown valves",
           "Full stroke test the separator inlet valve ESDV-110", 10, d_ago(today, 30), d_ago(today, 7),
           completed=d_ago(today, 6)),
        wo("SWO-1416", ta, "production header pipe rack PR-2", "AST-2203", None,
           "Repair the blocked deluge nozzle on the pipe rack", 16, d_ago(today, 25), d_ago(today, 12),
           completed=d_ago(today, 10)),
        wo("SWO-1417", ta, "export pump P-201", "AST-2205", None, "Repaint the export pump skid", 20, d_ago(today, 45),
           d_ago(today, 15), safety_critical=False),
        wo("SWO-1421", bt, "loading gantry", None, "fire and gas detection",
           "Function test the flame detectors at the loading gantry", 6, d_ago(today, 20), d_ago(today, 0)),
        wo("SWO-1422", bt, "storage tank T-4", None, "pressure relief", "Bench test the storage tank T-4 vent relief valves",
           14, d_ago(today, 20), d_ahead(today, 12)),
    ]}


def reports(today: date) -> dict:
    def rep(rid, installation, days_ago):
        return {"id": rid, "installation": installation, "week_ending": d_ago(today, days_ago)}

    return {r["id"]: r for r in [
        rep("SBL-1401", "Tolland Alpha", 0),
        rep("SBL-1402", "Tolland Alpha", 7),
        rep("SBL-1403", "Brackwater terminal", 0),
        rep("SBL-1404", "Tolland Alpha", 14),
    ]}


def build(today: date) -> dict:
    return {
        "in_work_orders": work_orders(today),
        "in_backlog_reports": reports(today),
        "in_backlog_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in BACKLOG_RULES},
    }
