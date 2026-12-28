"""Seed of the MES batch records (Batch Record Check): the master recipe MR-2301 of the seal compound SC-7 with its steps
and tests, the raw material lots, and the batch records BR-4101 to BR-4105 of the compound mixer (BR-4199 is not held),
with the batch rules BR-1 to BR-4. The arrival batch-record-closed adds a batch record from BR-4170.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, first_free, long_date

BR_RULES = [
    ("BR-1", "Signatures",
     "Each step of the master recipe is signed by the person who did it. A critical step is also signed by a second person "
     "who is not the one who did it. A step without its signatures is unsigned."),
    ("BR-2", "Material lots",
     "Each raw material lot used is released on or before the day of the batch; released on that day counts. A lot in "
     "quarantine, or released after the day of the batch, is not released."),
    ("BR-3", "Test results",
     "Each test of the master recipe has a result within its limits; a result exactly on a limit is within it. A result "
     "outside the limits is outside. A test with no result recorded cannot be told."),
    ("BR-4", "The proposal",
     "Any test outside its limits: a test outside its limits. Otherwise any step unsigned or lot not released: record "
     "incomplete. Otherwise any test that cannot be told: test results missing. Otherwise record complete, ready for "
     "review. The quality assurance reviewer decides whether the batch is released; the check releases nothing."),
]
RECIPE = {
    "id": "MR-2301", "item_id": "ITM-2301", "revision": "C",
    "steps": [
        {"no": 1, "name": "Weigh the base polymer", "critical": False},
        {"no": 2, "name": "Weigh the fillers and the process oil", "critical": False},
        {"no": 3, "name": "Add the curative", "critical": True},
        {"no": 4, "name": "Mix for 12 minutes at 60 rpm", "critical": False},
        {"no": 5, "name": "Discharge and sheet off", "critical": False},
    ],
    "tests": [
        {"name": "hardness", "unit": "Shore A", "low": 65, "high": 75},
        {"name": "viscosity", "unit": "Mooney units", "low": 45, "high": 55},
        {"name": "specific gravity", "unit": "", "low": 1.18, "high": 1.22},
    ],
}


def lots(today: date) -> list[dict]:
    def lot(lid, material, status, released_ago):
        return {"id": lid, "material": material, "status": status,
                "released_on": d_ago(today, released_ago) if released_ago is not None else None}
    return [
        lot("LOT-7701", "Base polymer, nitrile, NB-33", "released", 20),
        lot("LOT-7702", "Carbon black filler, N550", "released", 18),
        lot("LOT-7703", "Curative pack, CV-2", "released", 15),
        lot("LOT-7704", "Process oil, PO-4", "released", 3),
        lot("LOT-7705", "Curative pack, CV-2", "quarantined", None),
        lot("LOT-7706", "Carbon black filler, N550", "released", 1),
    ]


def _steps(today, days_ago, doers, checker_of_3):
    out = []
    for n, by in enumerate(doers, start=1):
        out.append({"no": n, "done_by": by, "checked_by": checker_of_3 if n == 3 else None,
                    "signed_at": at(today, days_ago, f"{7 + n:02d}:{10 * n:02d}") if by else None})
    return out


def batch_records(today: date) -> list[dict]:
    def br(bid, lot_no, days_ago, kg, doers, checker, used, results, by="EMP-428"):
        return {"id": bid, "item_id": "ITM-2301", "recipe_id": "MR-2301", "batch_lot": lot_no, "work_centre_id": "WC-211",
                "made_on": d_ago(today, days_ago), "quantity_kg": kg, "steps": _steps(today, days_ago, doers, checker),
                "lots_used": used, "results": results, "closed_by": by, "status": "closed"}
    full = ["EMP-427", "EMP-427", "EMP-428", "EMP-427", "EMP-428"]
    return [
        br("BR-4101", "SC7-26-301", 6, 240, full, "EMP-405", ["LOT-7701", "LOT-7702", "LOT-7703"],
           {"hardness": 70, "viscosity": 50, "specific gravity": 1.20}),
        br("BR-4102", "SC7-26-302", 5, 240, full, "EMP-405", ["LOT-7701", "LOT-7702", "LOT-7703"],
           {"hardness": 76, "viscosity": 52, "specific gravity": 1.21}),
        br("BR-4103", "SC7-26-303", 4, 240, full, "EMP-428", ["LOT-7701", "LOT-7702", "LOT-7703"],
           {"hardness": 68, "viscosity": 48, "specific gravity": 1.19}),
        br("BR-4104", "SC7-26-304", 3, 240, full, "EMP-405", ["LOT-7701", "LOT-7704", "LOT-7705"],
           {"hardness": 72, "viscosity": 55, "specific gravity": 1.22}),
        br("BR-4105", "SC7-26-305", 2, 240, full, "EMP-405", ["LOT-7701", "LOT-7702", "LOT-7703"],
           {"hardness": 69, "viscosity": None, "specific gravity": 1.20}),
    ]


def build_batch(today: date) -> dict:
    return {
        "mes_br_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in BR_RULES},
        "mes_recipes": {RECIPE["id"]: RECIPE},
        "mes_material_lots": {x["id"]: x for x in lots(today)},
        "mes_batch_records": {x["id"]: x for x in batch_records(today)},
    }


BR_TEMPLATES = [
    (["EMP-427", "EMP-427", "EMP-428", "EMP-427", "EMP-428"], "EMP-405", ["LOT-7701", "LOT-7706", "LOT-7703"],
     {"hardness": 71, "viscosity": 49, "specific gravity": 1.20}),
    (["EMP-427", "EMP-427", "EMP-428", "EMP-427", None], "EMP-405", ["LOT-7701", "LOT-7702", "LOT-7703"],
     {"hardness": 66, "viscosity": 47, "specific gravity": 1.19}),
]


def batch_record_closed(store, n: int):
    """A batch record is closed on the compound mixer: BR-4170 onward, from the two templates in turn."""
    today = store.settings.plant_today
    doers, checker, used, results = BR_TEMPLATES[n % len(BR_TEMPLATES)]
    bid = f"BR-{first_free(store.data['mes_batch_records'], 'BR-', 4170, passed_over=(4199,))}"
    store.data["mes_batch_records"][bid] = {
        "id": bid, "item_id": "ITM-2301", "recipe_id": "MR-2301", "batch_lot": f"SC7-26-{370 + n}", "work_centre_id": "WC-211",
        "made_on": d_ago(today, 0), "quantity_kg": 240, "steps": _steps(today, 0, doers, checker), "lots_used": list(used),
        "results": dict(results), "closed_by": "EMP-428", "status": "closed"}
    return bid, f"Batch record {bid} of seal compound SC-7 is closed on {long_date(d_ago(today, 0))}."
