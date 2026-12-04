"""Seed of the reconcile part of the assets system: the register rules IT-RG-1 to IT-RG-3, one spare laptop in stock
that the device management service has seen, and the reconciliation runs ARR-8701 to ARR-8705.

A reconciliation run sets the asset register beside what the device management service saw in the 30 days before, for
the devices of one department or for the stock. It holds the ids of the register's devices it compared and, for each
device the comparison found a difference on, the service's row as it was on the day: the serial number, the model,
whose the device is (the company's, or a person's own) and who signed in to it on how many of the 30 days. The
comparison finds a difference where the service saw a device the register holds no record of, where a person other
than the holder signed in, where the holder did not sign in, and where a person signed in to a device in stock. A
device the two agree on has no row. The rules are ITP-20.
"""

from __future__ import annotations

from datetime import date

from .seed_assets import build_assets, devices
from .seed_common import at, d_ago
from .seed_register import build_register

RULES = [
    ("IT-RG-1", "A device seen has a record", "A company device the device management service saw in the 30 days before "
     "the reconciliation has a record in the asset register, by serial number. (ITP-20)"),
    ("IT-RG-2", "The holder uses the device", "Where the holder did not sign in to a device in the 30 days, or another "
     "person signed in to it on 14 or more of them, the holder is confirmed with the holder's line manager before the "
     "record is changed. (ITP-20)"),
    ("IT-RG-3", "A device in stock", "A device in stock is signed in to by no one. Where a person signed in to one, the IT "
     "asset manager finds who holds it. (ITP-20)"),
]
DAYS = 30
OTHER = 14
SET = "as_devices_reconcile"
# a laptop of the earlier model, in stock by the register, that the service saw 3 days back
SPARE = {"id": "DVC-9011", "model_id": "MDL-6", "kind": "laptop", "serial": "TW-L6-90011", "bought": 1250,
         "os_version": "desktop OS 24.2", "seen": (3, "16:40")}

# run, department (None: the stock)
RUNS = [("ARR-8701", "DEP-17"), ("ARR-8702", "DEP-15"), ("ARR-8703", "DEP-18"), ("ARR-8704", None), ("ARR-8705", "DEP-16")]

# run -> the service's rows for the devices that differ: a device of the register by its id, or a device with no record
# by its serial number; then who signed in on how many of the 30 days
ROWS = {
    "ARR-8701": [
        {"device": "DVC-3031", "signed_in": [("EMP-3031", 17), ("EMP-3246", 13)]},
        {"device": "DVC-3246", "signed_in": [("EMP-3246", 19), ("EMP-3031", 2)]},
    ],
    "ARR-8702": [
        {"serial": "TW-D4-90131", "model_id": "MDL-4", "kind": "desktop", "ownership": "company",
         "signed_in": [("EMP-3025", 21)]},
    ],
    "ARR-8703": [
        {"device": "DVC-3035", "signed_in": [("EMP-3035", 15), ("EMP-3202", 4)]},
        {"device": "DVC-3203", "signed_in": [("EMP-3204", 14), ("EMP-3203", 6)]},
        {"device": "DVC-3204", "signed_in": []},
    ],
    "ARR-8704": [
        {"device": "DVC-9011", "signed_in": [("EMP-3302", 11)]},
    ],
    "ARR-8705": [
        {"serial": "PX-41-77302", "model_id": None, "kind": "phone", "ownership": "personal", "enrolled_by": "EMP-3029",
         "signed_in": [("EMP-3029", 24)]},
    ],
}
ARRIVAL_DEPARTMENTS = ["DEP-14", "DEP-12", "DEP-21"]


def service_row(held: dict, row: dict) -> dict:
    """The service's row for one device, with the serial number, model and kind of the register's record where it has one."""
    signed = [{"employee_id": e, "days": n} for e, n in row["signed_in"]]
    if "device" in row:
        dev = held[row["device"]]
        return {"serial": dev["serial"], "model_id": dev["model_id"], "kind": dev["kind"], "ownership": "company",
                "signed_in": signed}
    out = {"serial": row["serial"], "model_id": row.get("model_id"), "kind": row.get("kind"),
           "ownership": row.get("ownership", "company"), "signed_in": signed}
    if row.get("enrolled_by"):
        out["enrolled_by"] = row["enrolled_by"]
    return out


def compared(held: dict, employees: dict, department) -> list:
    """The register's devices a run compares: those whose holder is in the department, or those in stock."""
    if department is None:
        return sorted(i for i, x in held.items() if x.get("status") == "in stock")
    return sorted(i for i, x in held.items()
                  if x.get("assigned_to") and employees.get(x["assigned_to"], {}).get("department_id") == department)


def run(today: date, rid: str, department, ids: list, rows: list) -> dict:
    return {"id": rid, "department_id": department, "compared_on": d_ago(today, 0), "days_compared": DAYS,
            "devices_compared": list(ids), "rows_that_differ": rows, "status": "awaiting the IT asset manager"}


def build(today: date) -> dict:
    employees = build_register(today)["rg_employees"]
    base = build_assets(today)
    model = base["as_models"][SPARE["model_id"]]
    spare = {"id": SPARE["id"], "model_id": SPARE["model_id"], "kind": SPARE["kind"], "serial": SPARE["serial"],
             "assigned_to": None, "status": "in stock", "purchased_on": d_ago(today, SPARE["bought"]),
             "warranty_until": d_ago(today, SPARE["bought"] - 365 * model["warranty_years"]),
             "os_version": SPARE["os_version"], "encrypted": True, "managed": True,
             "last_check_in": at(today, *SPARE["seen"])}
    held = {**base["as_devices"], spare["id"]: spare}
    serials = {x["serial"] for x in held.values()}
    runs = {}
    for rid, department in RUNS:
        ids = compared(held, employees, department)
        rows = []
        for row in ROWS[rid]:
            if "device" in row and row["device"] not in ids:
                raise ValueError(f"{rid} has a row for {row['device']}, which it does not compare")
            if "serial" in row and row["serial"] in serials:
                raise ValueError(f"{rid} has a row for {row['serial']} as a device with no record, and the register holds it")
            for person, _ in row["signed_in"]:
                if person not in employees or employees[person]["start_date"] > today.isoformat():
                    raise ValueError(f"{rid} has a sign-in by {person}, who has not started")
            rows.append(service_row(held, row))
        runs[rid] = run(today, rid, department, ids, rows)
    return {
        "as_reconciliation_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        SET: {spare["id"]: spare},
        "as_reconciliation_runs": runs,
    }


def counts(d: dict) -> dict:
    return {"reconciliation runs": len(d.get("as_reconciliation_runs", {}))}


def _arrive(store, n: int):
    """A new reconciliation run for a department: one device that a colleague signed in to on most of the days."""
    department = ARRIVAL_DEPARTMENTS[n % len(ARRIVAL_DEPARTMENTS)]
    held = {x["id"]: x for x in devices(store.data)}
    ids = compared(held, store.data["rg_employees"], department)
    rid = f"ARR-{8901 + n}"
    rows = []
    if ids:
        first = held[ids[0]]
        other = next((held[i]["assigned_to"] for i in ids if held[i]["assigned_to"] != first["assigned_to"]), None)
        signed = [(other, 16), (first["assigned_to"], 3)] if other else [(first["assigned_to"], 0)]
        rows.append(service_row(held, {"device": first["id"], "signed_in": [(e, k) for e, k in signed if k]}))
    store.data["as_reconciliation_runs"][rid] = run(store.settings.company_today, rid, department, ids, rows)
    return rid, f"A reconciliation run, {rid}, arrived for {department}. It awaits the IT asset manager."


EVENTS = {"reconciliation-run": _arrive}
