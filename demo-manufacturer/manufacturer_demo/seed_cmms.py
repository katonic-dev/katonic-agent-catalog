"""Seed of the CMMS, the company's maintenance management system: the assets with their criticality and isolation
points, the spare parts with their stock, the permits to work, and the maintenance work orders MWO-5101 to MWO-5105
(MWO-5199 is not held) with the earlier work orders MWO-5111 to MWO-5113 the job pack reads as history.

The job pack rules MW-1 to MW-6 are kept here as text; the CMMS works them out in systems/cmms.py. The arrival
maintenance-work-order-raised adds a work order from MWO-5170, and permit-requested a permit from PTW-5370 for an open
work order that lacks one. PTW-5307 was requested for the closed work order MWO-5111 and never issued.
"""

from __future__ import annotations

from datetime import date

from .seed_cmms_debriefs import build_debriefs, job_finished
from .seed_cmms_decisions import EVENTS as DECISION_EVENTS, build_decisions
from .seed_cmms_failures import build_failures
from .seed_cmms_pm import build_pm
from .seed_cmms_requests import build_requests, request_raised
from .seed_common import d_ago, d_ahead, first_free, long_date

MW_RULES = [
    ("MW-1", "The asset",
     "The asset is given with its work centre, its criticality (A, B or C) and whether it is safety-critical."),
    ("MW-2", "History",
     "Earlier maintenance work orders (MWO) on the same asset with the same failure code, raised in the 90 days before this "
     "one, are a repeat failure; the day 90 days before counts. Earlier ones are listed as outside the window. The history "
     "of corrective work orders (MWH) is read by the repeat failure review, not here."),
    ("MW-3", "Spare parts",
     "Each spare part the work order needs is in stock when the quantity on hand is at least the quantity needed; exactly "
     "the quantity needed is in stock. Otherwise it is short, with the shortfall."),
    ("MW-4", "Permits to work",
     "Each hazard the work order records needs a permit of its kind for this work order, issued and valid on the planned "
     "day. A permit not issued, or one that runs out before the planned day, is not issued."),
    ("MW-5", "Isolation points",
     "The asset's isolation points are given as the CMMS records them. Where none are recorded, the isolation cannot be "
     "told."),
    ("MW-6", "The proposal",
     "Any part short or permit not issued: not ready to schedule. Otherwise isolation that cannot be told: isolation points "
     "missing. Otherwise a repeat failure: ready, with a repeat failure to look at. Otherwise ready to schedule. The "
     "maintenance planner decides; the job pack schedules nothing and issues no permit."),
]
PERMIT_KINDS = {"electrical isolation": "isolation permit", "hot work": "hot work permit", "work at height": "work at height permit",
                "confined space": "confined space permit"}

ASSETS = [
    # id, name, work centre, criticality, safety-critical, isolation points
    ("AST-5001", "CNC lathe, cell 1", "WC-111", "A", False, ["main isolator IS-11 at the cell panel", "air valve AV-11"]),
    ("AST-5002", "Horizontal machining centre", "WC-112", "A", False, ["main isolator IS-12"]),
    ("AST-5003", "Pump test rig", "WC-122", "A", True, ["main isolator IS-22", "test water valve WV-22", "pressure dump valve PD-22"]),
    ("AST-5004", "Paint booth extraction fan", "WC-131", "B", False, ["fan isolator IS-31"]),
    ("AST-5006", "Moulding press, 250 t", "WC-212", "A", True, ["main isolator IS-52", "hydraulic accumulator dump AD-52"]),
    ("AST-5007", "Valve assembly press", "WC-221", "B", False, []),
]
SPARES = [
    # id, name, on hand
    ("SPR-5201", "Spindle drive belt", 4),
    ("SPR-5203", "Pressure relief valve, 16 bar", 0),
    ("SPR-5204", "Fan bearing, 6308", 6),
    ("SPR-5205", "Heater band, 250 mm", 2),
    ("SPR-5206", "Hydraulic seal kit, press cylinder", 3),
    ("SPR-5207", "Coolant nozzle block", 2),
]


def _wo(wid, asset, title, code, raised_ago, planned_in, today, hazards=(), parts=(), status="open", by="EMP-409",
        words=""):
    return {"id": wid, "asset_id": asset, "title": title, "failure_code": code, "raised_on": d_ago(today, raised_ago),
            "planned_day": d_ahead(today, planned_in) if planned_in is not None else None, "hazards": list(hazards),
            "parts": [{"spare_id": s, "quantity": q} for s, q in parts], "status": status, "raised_by": by,
            "fault_words": words}


def work_orders(today: date) -> list[dict]:
    return [
        _wo("MWO-5101", "AST-5001", "Replace the spindle drive belt", "BELT-WORN", 2, 1, today, ["electrical isolation"],
            [("SPR-5201", 1)], words="Belt squeal at high speed, glazing seen on the belt."),
        _wo("MWO-5102", "AST-5003", "Replace the pressure relief valve", "PRV-LEAK", 1, 2, today, ["electrical isolation"],
            [("SPR-5203", 1)], words="Relief valve weeping at 12 bar during the test cycle."),
        _wo("MWO-5103", "AST-5004", "Replace the extraction fan bearing", "BRG-NOISE", 3, 3, today,
            ["work at height", "hot work"], [("SPR-5204", 2)], words="Fan bearing noisy; the housing bolts need cutting off."),
        _wo("MWO-5104", "AST-5006", "Replace the heater band on the lower platen", "HB-FAIL", 1, 1, today,
            ["electrical isolation"], [("SPR-5205", 1)], words="Lower platen slow to reach temperature."),
        _wo("MWO-5105", "AST-5007", "Replace the press cylinder seals", "HYD-LEAK", 2, 4, today, ["electrical isolation"],
            [("SPR-5206", 1)], words="Oil on the bench under the press cylinder."),
        # earlier work orders the history reads
        _wo("MWO-5111", "AST-5006", "Replace the heater band on the lower platen", "HB-FAIL", 30, None, today,
            status="closed", words="Lower platen heater band open circuit."),
        _wo("MWO-5112", "AST-5006", "Replace the heater band on the upper platen", "HB-FAIL", 70, None, today,
            status="closed", words="Upper platen heater band open circuit."),
        _wo("MWO-5113", "AST-5001", "Replace the spindle drive belt", "BELT-WORN", 120, None, today, status="closed",
            words="Belt worn at the scheduled check."),
    ]


def requested_permit(pid: str, work_order_id: str, kind: str) -> dict:
    """A permit asked for and not issued, with no validity yet."""
    return {"id": pid, "work_order_id": work_order_id, "kind": kind, "status": "requested", "issued_by": None,
            "valid_from": None, "valid_to": None}


def permits(today: date) -> list[dict]:
    def p(pid, wo, kind, valid_to_in, status="issued", by="EMP-411"):
        return {"id": pid, "work_order_id": wo, "kind": kind, "status": status, "issued_by": by,
                "valid_from": d_ago(today, 0), "valid_to": d_ahead(today, valid_to_in)}
    return [
        p("PTW-5301", "MWO-5101", "isolation permit", 3),
        p("PTW-5302", "MWO-5102", "isolation permit", 3),
        p("PTW-5303", "MWO-5103", "work at height permit", 5),
        p("PTW-5304", "MWO-5103", "hot work permit", 5, status="requested", by=None),
        p("PTW-5305", "MWO-5104", "isolation permit", 1),
        p("PTW-5306", "MWO-5105", "isolation permit", 6),
        requested_permit("PTW-5307", "MWO-5111", "isolation permit"),  # its work order is closed
    ]


# Each other agent's seed adds its own record sets to the CMMS here: a function of the company date that gives a dict of sets.
PARTS: list = [build_requests, build_pm, build_failures, build_debriefs, build_decisions]


def build_cmms(today: date) -> dict:
    data = _job_pack_records(today)
    for part in PARTS:
        for name, records in part(today).items():  # a later part may add records to a set an earlier part made
            data.setdefault(name, {}).update(records)
    return data


def _job_pack_records(today: date) -> dict:
    return {
        "cmms_mw_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in MW_RULES},
        "cmms_assets": {a: {"id": a, "name": n, "work_centre_id": wc, "criticality": c, "safety_critical": sc,
                            "isolation_points": iso} for a, n, wc, c, sc, iso in ASSETS},
        "cmms_spares": {s: {"id": s, "name": n, "on_hand": q} for s, n, q in SPARES},
        "cmms_permits": {p["id"]: p for p in permits(today)},
        "cmms_work_orders": {w["id"]: w for w in work_orders(today)},
    }


def counts(d: dict) -> dict:
    return {"maintenance work orders open": sum(1 for w in d.get("cmms_work_orders", {}).values() if w["status"] == "open")}


WO_TEMPLATES = [
    ("AST-5002", "Replace the coolant nozzle block", "COOL-BLOCK", 2, ["electrical isolation"], [("SPR-5207", 1)]),
    ("AST-5004", "Replace the extraction fan bearing", "BRG-NOISE", 3, ["work at height"], [("SPR-5204", 1)]),
]


def work_order_raised(store, n: int):
    """A maintenance work order is raised: MWO-5170 onward, from the two templates in turn, with no permit yet."""
    today = store.settings.plant_today
    number = first_free(store.data["cmms_work_orders"], "MWO-", 5170, passed_over=(5199,))
    asset, title, code, ahead, hazards, parts = WO_TEMPLATES[number % len(WO_TEMPLATES)]
    wid = f"MWO-{number}"
    store.data["cmms_work_orders"][wid] = _wo(wid, asset, title, code, 0, ahead, today, hazards, parts)
    return wid, f"Maintenance work order {wid} is raised on {asset}: {title}, planned for {long_date(d_ahead(today, ahead))}."



def permit_requested(store, n: int):
    """A permit is requested: PTW-5370 onward, for the first open work order with a hazard no permit is held for. When
    every open work order has its permits, a work order arrives with the permit."""
    d = store.data

    def lacking():
        held = {(p["work_order_id"], p["kind"]) for p in d["cmms_permits"].values()}
        return next(((w, PERMIT_KINDS[h]) for _, w in sorted(d["cmms_work_orders"].items()) if w["status"] == "open"
                     for h in w["hazards"] if (w["id"], PERMIT_KINDS[h]) not in held), None)

    found, raised = lacking(), ""
    if found is None:
        raised = work_order_raised(store, n)[1] + " "
        found = lacking()
    w, kind = found
    pid = f"PTW-{first_free(d['cmms_permits'], 'PTW-', 5370)}"
    d["cmms_permits"][pid] = requested_permit(pid, w["id"], kind)
    day = f"planned for {long_date(w['planned_day'])}" if w["planned_day"] else "with no planned day"
    return pid, f"{raised}Permit {pid}, {kind}, is requested for maintenance work order {w['id']}, {day}, and not issued."


EVENTS = {"maintenance-work-order-raised": work_order_raised, "maintenance-request-raised": request_raised,
          "permit-requested": permit_requested,
          "maintenance-job-finished": job_finished, **DECISION_EVENTS}
