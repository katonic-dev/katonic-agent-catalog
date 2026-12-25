"""Seed of the CMMS maintenance requests (Maintenance Request Review): the assets AST-5008 to AST-5011 beside those of the
job pack, and the maintenance requests MNR-5401 to MNR-5406 (MNR-5499 is not held) with the earlier request MNR-5411 a
review finds as a possible duplicate. The arrival maintenance-request-raised adds a request from MNR-5470.

The request rules MX-1 to MX-6 are kept here as text; the CMMS works them out in systems/cmms_requests.py.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, first_free, long_date

MX_RULES = [
    ("MX-1", "The asset",
     "The request names the asset it is about, and the asset is held with its criticality (A, B or C). A request that names "
     "no asset, or one the CMMS does not hold, cannot be told."),
    ("MX-2", "The details",
     "A request records three details: the symptom in the requester's words, the production impact (line stopped, running "
     "reduced or none) and whether there is a safety concern. A detail not recorded is missing."),
    ("MX-3", "Possible duplicates",
     "An open work order, or another request not yet accepted or declined, on the same asset is a possible duplicate. "
     "Without an asset, duplicates cannot be told."),
    ("MX-4", "History",
     "The maintenance work orders (MWO) raised on the asset in the 365 days before the request are counted and named. The "
     "history of corrective work orders (MWH) is read by the repeat failure review, not here."),
    ("MX-5", "The proposed priority",
     "A safety concern: priority 1. Otherwise, where the production impact or the asset's criticality is not known, the "
     "priority cannot be told. Otherwise a line stopped on an asset of criticality A: priority 1; a line stopped on another "
     "asset, or running reduced on an asset of criticality A: priority 2; anything else: priority 3."),
    ("MX-6", "The proposal",
     "Any possible duplicate: check the possible duplicate first. Otherwise any detail missing or anything that cannot be "
     "told: details missing, ask the requester. Otherwise ready to accept at the proposed priority. The maintenance planner "
     "accepts or declines the request; the review raises no work order."),
]
IMPACTS = ("line stopped", "running reduced", "none")
HISTORY_DAYS = 365

ASSETS = [
    # id, name, work centre, criticality, safety-critical, isolation points
    ("AST-5008", "Coolant pump, machining centre", "WC-112", "B", False, ["pump isolator IS-13"]),
    ("AST-5009", "Compound mixer drive", "WC-211", "A", False, ["mixer isolator IS-51"]),
    ("AST-5010", "Test rig water pump", "WC-122", "B", False, ["pump isolator IS-23", "test water valve WV-23"]),
    ("AST-5011", "Overhead crane", "WC-121", "A", True, ["crane isolator IS-14"]),
]


def _rq(rid, asset, raised_ago, by, symptom, impact, safety, today, status="new"):
    return {"id": rid, "asset_id": asset, "raised_on": d_ago(today, raised_ago), "raised_by": by, "symptom": symptom,
            "production_impact": impact, "safety_concern": safety, "status": status}


def requests(today: date) -> list[dict]:
    return [
        _rq("MNR-5401", "AST-5002", 0, "EMP-422", "Spindle warm-up alarm comes back after each tool change.",
            "running reduced", False, today),
        _rq("MNR-5402", "AST-5006", 0, "EMP-429", "Lower platen slow to reach temperature again.", "running reduced", False,
            today),
        _rq("MNR-5403", "AST-5010", 0, "EMP-425", "Water pump on the test rig cavitating at full flow.", "none", False, today),
        _rq("MNR-5404", "AST-5008", 1, "EMP-421", "Coolant pressure low at the spindle nozzles.", None, False, today),
        _rq("MNR-5405", None, 0, "EMP-424", "Oil on the floor near the press bay.", "none", True, today),
        _rq("MNR-5406", "AST-5011", 0, "EMP-423", "Hoist brake slips under load.", "line stopped", True, today),
        # the earlier request a review finds as a possible duplicate
        _rq("MNR-5411", "AST-5010", 2, "EMP-424", "Test rig pump noisy at full flow.", "none", False, today),
    ]


def build_requests(today: date) -> dict:
    return {
        "cmms_mx_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in MX_RULES},
        "cmms_assets": {a: {"id": a, "name": n, "work_centre_id": wc, "criticality": c, "safety_critical": sc,
                            "isolation_points": iso} for a, n, wc, c, sc, iso in ASSETS},
        "cmms_requests": {r["id"]: r for r in requests(today)},
    }


REQUEST_TEMPLATES = [
    ("AST-5009", "Mixer drive running hot after an hour.", "running reduced", False),
    ("AST-5004", "Extraction fan vibrating at start-up.", "none", False),
]


def request_raised(store, n: int):
    """A maintenance request is raised: MNR-5470 onward, from the two templates in turn."""
    today = store.settings.plant_today
    asset, symptom, impact, safety = REQUEST_TEMPLATES[n % len(REQUEST_TEMPLATES)]
    rid = f"MNR-{first_free(store.data['cmms_requests'], 'MNR-', 5470, passed_over=(5499,))}"
    store.data["cmms_requests"][rid] = _rq(rid, asset, 0, "EMP-421", symptom, impact, safety, today)
    return rid, f"Maintenance request {rid} is raised on {asset} on {long_date(d_ago(today, 0))}: {symptom}"
