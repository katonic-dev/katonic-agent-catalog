"""Seed of the assets system, the base: the device models with their support dates, one device of each model a person's
role profile names for every employee who has started, the stock of devices not yet issued, the software products of
the approved catalogue, and the seats of those products that the role profiles give.

A part of the assets system adds its own records beside these, each in a module seed_assets_<part>.py, found by file
name. A part never changes a record of this file. Devices and seats may be added by a part in record sets of its own
named as_devices_<part> and as_seats_<part>, and software products in as_software_<part>: the helpers device_of, devices,
seats and software read every set whose name starts with as_devices, as_seats or as_software.

The devices and seats of the employees whose account is written by a part (seed_identity.HELD_ELSEWHERE) are written
by that part too, and an employee who has not started holds none.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago
from .seed_identity import HELD_ELSEWHERE, number, profile_of
from .seed_register import build_register

# model, name, kind, years of support from purchase (warranty), end of support in days from the company date
MODELS = [
    ("MDL-1", "Standard laptop, 14-inch", "laptop", 4, 1460),
    ("MDL-2", "Engineering laptop, 16-inch", "laptop", 4, 1600),
    ("MDL-3", "Rugged tablet", "tablet", 3, 1100),
    ("MDL-4", "Plant floor desktop", "desktop", 5, 1800),
    ("MDL-5", "Company phone", "phone", 2, 700),
    ("MDL-6", "Standard laptop, 14-inch, earlier model", "laptop", 4, 75),
    ("MDL-7", "Handheld scanner", "scanner", 3, 900),
]

# product, name, metric, approved catalogue, seats bought, price per seat per year in USD, owner of the contract
SOFTWARE = [
    ("SWP-1", "Office and email suite", "per user", True, 210, 96.0, "EMP-3018"),
    ("SWP-2", "PDF editor", "per user", True, 60, 72.0, "EMP-3018"),
    ("SWP-3", "Design (CAD) package", "per user", True, 8, 1840.0, "EMP-3030"),
    ("SWP-4", "Project planning tool", "per user", True, 12, 312.0, "EMP-3054"),
    ("SWP-5", "Diagramming tool", "per user", True, 25, 108.0, "EMP-3018"),
    ("SWP-6", "Statistics package", "per user", True, 6, 960.0, "EMP-3028"),
]

STOCK = [
    # device, model, serial, purchased days ago
    ("DVC-9001", "MDL-1", "TW-L1-90001", 40),
    ("DVC-9002", "MDL-1", "TW-L1-90002", 40),
    ("DVC-9003", "MDL-1", "TW-L1-90003", 40),
    ("DVC-9004", "MDL-2", "TW-L2-90004", 55),
    ("DVC-9005", "MDL-3", "TW-T3-90005", 70),
    ("DVC-9006", "MDL-3", "TW-T3-90006", 70),
    ("DVC-9007", "MDL-5", "TW-P5-90007", 25),
    ("DVC-9008", "MDL-5", "TW-P5-90008", 25),
    ("DVC-9009", "MDL-7", "TW-S7-90009", 90),
    ("DVC-9010", "MDL-6", "TW-L6-90010", 1300),
]

SERIAL_MARK = {"MDL-1": "L1", "MDL-2": "L2", "MDL-3": "T3", "MDL-4": "D4", "MDL-5": "P5", "MDL-6": "L6", "MDL-7": "S7"}
OS_OF = {"laptop": "desktop OS 24.2", "tablet": "tablet OS 17.1", "desktop": "desktop OS 24.2", "phone": "phone OS 18.3",
         "scanner": "scanner OS 9.4"}


def models_for(emp: dict) -> list[str]:
    """The device models an employee holds: the role profile's, and a phone for a manager and above."""
    profile = profile_of(emp["department_id"])
    held = list(profile[5]) if profile else ["MDL-1"]
    if emp["grade"] in ("G5", "G6", "G7") and "MDL-5" not in held:
        held.append("MDL-5")
    if emp["department_id"] in ("DEP-18",) and emp["grade"] != "G1":
        held = ["MDL-1"]
    return held


def build_assets(today: date) -> dict:
    reg = build_register(today)
    models = {m: {"id": m, "name": n, "kind": k, "warranty_years": w, "end_of_support": d_ago(today, -eos)}
              for m, n, k, w, eos in MODELS}
    devices, seats = {}, {}
    today_iso = today.isoformat()
    for emp in sorted(reg["rg_employees"].values(), key=lambda e: e["id"]):
        if emp["start_date"] > today_iso or emp["id"] in HELD_ELSEWHERE:
            continue
        n = number(emp["id"])
        for i, model in enumerate(models_for(emp)):
            did = f"DVC-{n}" if i == 0 else f"DVC-{n}-{i + 1}"
            bought = 60 + (n * 37 + i * 11) % 900
            kind = models[model]["kind"]
            devices[did] = {"id": did, "model_id": model, "kind": kind, "serial": f"TW-{SERIAL_MARK[model]}-{n}{i + 1}",
                            "assigned_to": emp["id"], "status": "in use", "purchased_on": d_ago(today, bought),
                            "warranty_until": d_ago(today, bought - 365 * models[model]["warranty_years"]),
                            "os_version": OS_OF[kind], "encrypted": True, "managed": True,
                            "last_check_in": at(today, n % 2, f"07:{20 + n % 35:02d}")}
        profile = profile_of(emp["department_id"])
        for product in (profile[4] if profile else ["SWP-1"]):
            sid = f"SEAT-{product.split('-')[1]}-{n}"
            seats[sid] = {"id": sid, "product_id": product, "employee_id": emp["id"], "assigned_on": emp["start_date"],
                          "last_used": d_ago(today, n % 4)}
    for did, model, serial, bought in STOCK:
        kind = models[model]["kind"]
        devices[did] = {"id": did, "model_id": model, "kind": kind, "serial": serial, "assigned_to": None,
                        "status": "in stock", "purchased_on": d_ago(today, bought),
                        "warranty_until": d_ago(today, bought - 365 * models[model]["warranty_years"]),
                        "os_version": OS_OF[kind], "encrypted": True, "managed": True, "last_check_in": None}
    return {
        "as_models": models,
        "as_devices": devices,
        "as_software": {p: {"id": p, "name": n, "metric": m, "approved": a, "seats_bought": s, "price_per_seat_per_year": price,
                            "contract_owner_id": o} for p, n, m, a, s, price, o in SOFTWARE},
        "as_seats": seats,
    }


def build(today: date) -> dict:
    return build_assets(today)


# ------------------------------------------------------------------ helpers the systems import
def _sets(d: dict, prefix: str) -> list[dict]:
    return [v for k, v in sorted(d.items()) if (k == prefix or k.startswith(prefix + "_")) and isinstance(v, dict)]


def device_of(d: dict, device_id) -> dict | None:
    key = str(device_id or "").strip().upper()
    for records in _sets(d, "as_devices"):
        if key in records:
            return records[key]
    return None


def devices(d: dict) -> list[dict]:
    return [x for records in _sets(d, "as_devices") for x in records.values()]


def devices_of_employee(d: dict, employee_id) -> list[dict]:
    key = str(employee_id or "").strip().upper()
    return sorted((x for x in devices(d) if x.get("assigned_to") == key), key=lambda x: x["id"])


def software(d: dict) -> dict:
    """Every software product, from every product set (as_software and as_software_<part>)."""
    out = {}
    for records in _sets(d, "as_software"):
        out.update(records)
    return out


def seats(d: dict) -> list[dict]:
    return [x for records in _sets(d, "as_seats") for x in records.values()]


def seats_of_employee(d: dict, employee_id) -> list[dict]:
    key = str(employee_id or "").strip().upper()
    return sorted((x for x in seats(d) if x.get("employee_id") == key), key=lambda x: x["id"])


def counts(d: dict) -> dict:
    return {"devices": len(devices(d)), "software seats": len(seats(d))}


EVENTS: dict = {}
