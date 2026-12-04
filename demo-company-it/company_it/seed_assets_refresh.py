"""Seed of the refresh part of the assets system: the refresh rules IT-RF-1 to IT-RF-4, the approved replacement of
each device model with its price, one extended warranty, and the refresh runs RFS-8801 to RFS-8804.

A refresh run is the assets system's quarterly scan of the devices of one department, or of the stock. It lists, by
id, each device whose warranty has ended or has 180 days or fewer left, and each device whose model's support ends
within 180 days. The rules are ITP-21.
"""

from __future__ import annotations

from datetime import date, timedelta

from . import seed_assets_reconcile
from .seed_assets import build_assets, devices
from .seed_common import d_ago, days_between
from .seed_register import build_register

RULES = [
    ("IT-RF-1", "The warranty has ended", "A device whose warranty has ended is replaced. (ITP-21)"),
    ("IT-RF-2", "The warranty is ending", "A replacement is ordered when 90 days or fewer of a device's warranty are "
     "left. (ITP-21)"),
    ("IT-RF-3", "Support of the model", "A device whose model's support ends within 180 days is replaced before that day. "
     "One in stock is not issued again and is retired. (ITP-21)"),
    ("IT-RF-4", "The replacement", "A device is replaced by the approved replacement of its model. (ITP-21)"),
]
WINDOW = 180
ORDER = 90

# model -> the approved replacement and its price in USD
REPLACEMENTS = {
    "MDL-1": ("MDL-1", 1150.0), "MDL-2": ("MDL-2", 1980.0), "MDL-3": ("MDL-3", 870.0), "MDL-4": ("MDL-4", 940.0),
    "MDL-5": ("MDL-5", 420.0), "MDL-6": ("MDL-1", 1150.0), "MDL-7": ("MDL-7", 610.0),
}
# extended warranty, device, days it runs past the warranty the device was bought with
EXTENDED = [("XWR-1", "DVC-3011-2", 365)]

# run, department (None: the stock), the devices the scan finds
RUNS = [
    ("RFS-8801", "DEP-17", ["DVC-3030-2"]),
    ("RFS-8802", "DEP-25", ["DVC-3057-2", "DVC-3058-2", "DVC-3059-2", "DVC-3060-2", "DVC-3443-2", "DVC-3444-2",
                            "DVC-3445-2", "DVC-3446-2"]),
    ("RFS-8803", None, ["DVC-9010", "DVC-9011"]),
    ("RFS-8804", "DEP-11", ["DVC-3011-2", "DVC-3151-2"]),
]
ARRIVAL_DEPARTMENTS = ["DEP-12", "DEP-14", "DEP-22"]


def found(held: dict, employees: dict, models: dict, today: str, department) -> list:
    """What the scan lists: the devices of the department, or of the stock, that are inside the window."""
    out = []
    for i, x in sorted(held.items()):
        holder = x.get("assigned_to")
        if department is None:
            if x.get("status") != "in stock":
                continue
        elif not holder or employees.get(holder, {}).get("department_id") != department:
            continue
        support = models.get(x["model_id"], {}).get("end_of_support")
        if days_between(today, x["warranty_until"]) <= WINDOW or (support and days_between(today, support) <= WINDOW):
            out.append(i)
    return out


def run(today: date, rid: str, department, ids: list) -> dict:
    return {"id": rid, "department_id": department, "scanned_on": d_ago(today, 0), "window_days": WINDOW,
            "devices_found": list(ids), "status": "awaiting the IT asset manager"}


def build(today: date) -> dict:
    employees = build_register(today)["rg_employees"]
    base = build_assets(today)
    models = base["as_models"]
    held = {**base["as_devices"], **seed_assets_reconcile.build(today)[seed_assets_reconcile.SET]}
    runs = {}
    for rid, department, ids in RUNS:
        scanned = found(held, employees, models, today.isoformat(), department)
        if scanned != ids:
            raise ValueError(f"{rid} lists {ids}, and the scan finds {scanned}")
        runs[rid] = run(today, rid, department, ids)
    extended = {}
    for wid, device, more in EXTENDED:
        ended = date.fromisoformat(held[device]["warranty_until"])
        extended[wid] = {"id": wid, "device_id": device, "bought_on": ended.isoformat(),
                         "covers_until": (ended + timedelta(days=more)).isoformat()}
    return {
        "as_refresh_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "as_refresh_models": {f"RPL-{m.split('-')[1]}": {"id": f"RPL-{m.split('-')[1]}", "model_id": m, "replaced_by": new,
                                                          "price": price}
                              for m, (new, price) in REPLACEMENTS.items()},
        "as_extended_warranties": extended,
        "as_refresh_runs": runs,
    }


def counts(d: dict) -> dict:
    return {"refresh runs": len(d.get("as_refresh_runs", {}))}


def _arrive(store, n: int):
    """A new refresh run: the quarterly scan of a department's devices run again."""
    department = ARRIVAL_DEPARTMENTS[n % len(ARRIVAL_DEPARTMENTS)]
    today = store.settings.company_today
    held = {x["id"]: x for x in devices(store.data)}
    ids = found(held, store.data["rg_employees"], store.data["as_models"], today.isoformat(), department)
    rid = f"RFS-{8901 + n}"
    store.data["as_refresh_runs"][rid] = run(today, rid, department, ids)
    return rid, f"A refresh run, {rid}, arrived for {department}. It awaits the IT asset manager."


EVENTS = {"refresh-run": _arrive}
