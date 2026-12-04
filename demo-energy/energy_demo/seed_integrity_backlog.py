"""The integrity system's maintenance work orders, backlog reports and deferral requests: each work order with its
installation, equipment, whether it is on a safety-critical element and the element group, its estimated hours, due
date, any approved deferral and the day it was completed; each backlog report naming an installation and the last day
of its week; each request to defer a work order with its risk assessment, measures and signatures; with the
safety-critical backlog rules BKL-1 to BKL-4 and the deferral procedure MDR-1 to MDR-5.

Every date is built from the company date. The right answers in scenarios/integrity.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead

MAX_DEFERRAL_DAYS = 90
SIGNATURES_DUE = ("discipline engineer", "area authority")

DEFERRAL_PROCEDURE = [
    ("MDR-1", "Risk assessment", "A request to defer safety-critical maintenance names the risk assessment it was made under."),
    ("MDR-2", "Measures", "A request records at least one measure in place while the work waits."),
    ("MDR-3", "Earlier deferrals", "A task is deferred once. A request for a task already deferred is a repeat deferral, which "
                                   "the technical authority weighs on its own."),
    ("MDR-4", "Length", "A deferral runs no more than 90 days past the date the task is due now (its deferred date, if it "
                        "has one). Exactly 90 days is within the limit."),
    ("MDR-5", "Signatures", "The discipline engineer and the area authority sign the request before the technical authority "
                            "decides. The procedure covers work orders on safety-critical elements only."),
]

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


def requests(today: date) -> dict:
    def sign(role, by, days_ago):
        return {"role": role, "by": by, "signed_on": d_ago(today, days_ago)}

    def req(rid, wo, days_ago, new_date, reason, ra, measures, signatures):
        return {"id": rid, "work_order": wo, "requested_on": d_ago(today, days_ago), "requested_by": "PER-3011",
                "new_date": new_date, "reason": reason, "risk_assessment": ra, "measures": measures,
                "signatures": signatures}

    both = [sign("discipline engineer", "PER-3011", 1), sign("area authority", "PER-3002", 1)]
    return {r["id"]: r for r in [
        req("SDR-1801", "SWO-1414", 2, d_ahead(today, 96), "the valve actuator spares arrive after the due date", "TRA-4301",
            ["the valve is stroked from the control room every week"], both),
        req("SDR-1802", "SWO-1413", 1, d_ahead(today, 30), "the overhaul crew is held on the export pump repair", "TRA-4302",
            ["the valve's set pressure is checked on the bench spare"], both),
        req("SDR-1803", "SWO-1411", 1, d_ahead(today, 20), "the trip proof test needs a production stop", None, [],
            [sign("discipline engineer", "PER-3011", 1)]),
        req("SDR-1804", "SWO-1417", 3, d_ahead(today, 60), "the painting crew is on leave", "TRA-4304",
            ["the skid is washed down weekly"], both),
        req("SDR-1805", "SWO-1422", 2, d_ahead(today, 120), "the tank is taken out of service in the spring", "TRA-4305",
            ["the tank is filled to no more than 80%"], both),
    ]}


def build(today: date) -> dict:
    return {
        "in_deferral_requests": requests(today),
        "in_deferral_procedure": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in DEFERRAL_PROCEDURE},
        "in_work_orders": work_orders(today),
        "in_backlog_reports": reports(today),
        "in_backlog_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in BACKLOG_RULES},
    }
