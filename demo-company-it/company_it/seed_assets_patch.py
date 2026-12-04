"""Seed of the patch part of the assets system: the patch rules IT-PD-1 to IT-PD-5, the deployment rings RNG-1 to RNG-3,
the security updates on device management's list, UPD-8401 to UPD-8406, and the exceptions of the devices held back.

A ring holds devices that people hold: the pilot ring those of the IT department, the early ring those of the early
users the departments name, the broad ring every other one. A security update names the software it is for and the
kinds of device that take it, the day it was released, whether its maker calls it critical, the day each ring is set
for in the daily end-user devices window, the devices of a ring that have not taken it once the ring's day has passed,
and the devices held back from it, each with the reason. A device held back needs an exception, which is kept with the
other exceptions of the compliance part. The rules are ITP-13 and ITP-12.
"""

from __future__ import annotations

from datetime import date

from .seed_assets import build_assets
from .seed_assets_compliance import COMPLIANCE_LEAD
from .seed_common import d_ago
from .seed_register import build_register

RULES = [
    ("IT-PD-1", "The pilot ring", "The pilot ring has a security update within 3 days of its release. (ITP-13)"),
    ("IT-PD-2", "The early ring", "The early ring has a security update within 7 days of its release. (ITP-13)"),
    ("IT-PD-3", "The broad ring", "The broad ring has a security update within 14 days of its release. (ITP-13)"),
    ("IT-PD-4", "A critical update", "A critical update reaches every ring within 7 days of its release. (ITP-13)"),
    ("IT-PD-5", "A device held back", "A device that cannot take an update holds an exception approved by the IT "
     "compliance lead. (ITP-13, ITP-12)"),
]
CRITICAL_DAYS = 7
PILOT_DEPARTMENT = "DEP-13"
EARLY_USERS = ["EMP-3004", "EMP-3015", "EMP-3021", "EMP-3029", "EMP-3031", "EMP-3033", "EMP-3037", "EMP-3040", "EMP-3044",
               "EMP-3051", "EMP-3055", "EMP-3057", "EMP-3202"]
WINDOW = "MW-4"

# ring, name, what it holds, the rule that sets its days, the days after the release in which it has an update
RINGS = [
    ("RNG-1", "Pilot", "the devices of the IT department", "IT-PD-1", 3),
    ("RNG-2", "Early", "the devices of the early users the departments name", "IT-PD-2", 7),
    ("RNG-3", "Broad", "every other device a person holds", "IT-PD-3", 14),
]

# update, title, the kinds of device that take it, critical, released days ago, the day after the release each ring is
# set for (pilot, early, broad), the devices of a ring that have not taken it, the devices held back with the reason
UPDATES = [
    ("UPD-8401", "Desktop OS 24.2 security update 24.2.3", ["laptop"], False, 3, (3, 6, 13), {}, []),
    ("UPD-8402", "Phone OS 18.3 security update 18.3.2", ["phone"], True, 2, (3, 5, 12), {}, []),
    ("UPD-8403", "Web browser security update 131.2", ["laptop"], False, 6, (2, 7, 14),
     {"RNG-1": ["DVC-3604", "DVC-3612"]}, []),
    ("UPD-8404", "Tablet OS 17.1 security update 17.1.4", ["tablet"], False, 1, (3, 6, 12), {}, []),
    ("UPD-8405", "Office and email suite security update 26.11", ["laptop"], False, 2, (3, 7, 12), {},
     [("DVC-3030", "the design package's add-in for the suite is not yet certified for the update"),
      ("DVC-3028", "the statistics package's export to the suite fails with the update")]),
    ("UPD-8406", "Device management agent security update 9.6.1", ["laptop", "phone", "tablet"], True, 0, (1, 4, 7), {},
     [("DVC-3051", "the field service app's offline mode is not yet certified for the new agent")]),
]

# exception, device, why, approved by, approved days ago, ends days ahead
EXCEPTIONS = [
    ("DCX-9", "DVC-3030", "The design package's add-in for the office and email suite is not yet certified for the "
     "update.", COMPLIANCE_LEAD, 1, 45),
    ("DCX-10", "DVC-3051", "The field service app's offline mode is not yet certified for the new device management "
     "agent.", COMPLIANCE_LEAD, 0, 30),
]

# what arrives: title, kinds, critical; each is set for 2, 6 and 12 days after its release
ARRIVALS = [
    ("Desktop OS 24.2 security update 24.2.4", ["laptop"], False),
    ("Phone OS 18.3 security update 18.3.3", ["phone"], False),
    ("Web browser security update 131.3", ["laptop"], True),
]
ARRIVAL_DAYS = (2, 6, 12)


def ring_of(d: dict, device: dict) -> str | None:
    """The ring of a device: by who holds it. A device no person holds is in no ring."""
    holder = device.get("assigned_to")
    if not holder or device.get("status") != "in use":
        return None
    emp = d.get("rg_employees", {}).get(holder)
    if emp is None:
        return None
    if emp["department_id"] == PILOT_DEPARTMENT:
        return "RNG-1"
    return "RNG-2" if holder in d.get("as_rings", {}).get("RNG-2", {}).get("members", []) else "RNG-3"


def update(today: date, uid: str, title: str, kinds: list, critical: bool, back: int, days: tuple, not_taken: dict,
           held_back: list) -> dict:
    return {"id": uid, "title": title, "kinds": list(kinds), "critical": critical, "released_on": d_ago(today, back),
            "window_id": WINDOW,
            "schedule": [{"ring_id": ring[0], "set_for": d_ago(today, back - after),
                          "not_taken": list(not_taken.get(ring[0], []))} for ring, after in zip(RINGS, days)],
            "held_back": [{"device_id": device, "reason": why} for device, why in held_back],
            "status": "awaiting the end-user computing engineer"}


def build(today: date) -> dict:
    held = build_assets(today)["as_devices"]
    rings = {rid: {"id": rid, "name": name, "holds": holds, "rule_id": rule, "days": days,
                   "department_id": PILOT_DEPARTMENT if rid == "RNG-1" else None,
                   "members": list(EARLY_USERS) if rid == "RNG-2" else []}
             for rid, name, holds, rule, days in RINGS}
    known = {"rg_employees": build_register(today)["rg_employees"], "as_rings": rings}
    for emp in EARLY_USERS:
        if emp not in known["rg_employees"]:
            raise ValueError(f"the early ring names {emp}, whom the register does not hold")
    updates = {}
    for uid, title, kinds, critical, back, days, not_taken, held_back in UPDATES:
        u = update(today, uid, title, kinds, critical, back, days, not_taken, held_back)
        for step in u["schedule"]:
            for device in step["not_taken"]:
                x = held.get(device)
                if x is None or x["kind"] not in kinds or ring_of(known, x) != step["ring_id"]:
                    raise ValueError(f"{uid} lists {device} as not taken in {step['ring_id']}, which does not hold it")
                if step["set_for"] >= today.isoformat():
                    raise ValueError(f"{uid} lists {device} as not taken before the day of {step['ring_id']}")
        for h in u["held_back"]:
            x = held.get(h["device_id"])
            if x is None or x["kind"] not in kinds or ring_of(known, x) is None:
                raise ValueError(f"{uid} holds back {h['device_id']}, which is in no ring or does not take the update")
        updates[uid] = u
    exceptions = {}
    for xid, device, why, approver, approved, ends in EXCEPTIONS:
        if device not in held or not held[device].get("assigned_to"):
            raise ValueError(f"{xid} is for {device}, which no person holds")
        exceptions[xid] = {"id": xid, "device_id": device, "exception_from": "updates", "reason": why,
                           "asked_by": held[device]["assigned_to"], "approved_by": approver,
                           "approved_on": d_ago(today, approved), "ends_on": d_ago(today, -ends), "follows": None}
    return {
        "as_patch_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "as_rings": rings,
        "as_updates": updates,
        "as_compliance_exceptions_patch": exceptions,
    }


def counts(d: dict) -> dict:
    return {"security updates": len(d.get("as_updates", {}))}


def _arrive(store, n: int):
    """A new security update on device management's list, released on the company date."""
    title, kinds, critical = ARRIVALS[n % len(ARRIVALS)]
    uid = f"UPD-{8901 + n}"
    store.data["as_updates"][uid] = update(store.settings.company_today, uid, title, kinds, critical, 0, ARRIVAL_DAYS, {},
                                           [])
    return uid, (f"A security update, {uid} {title}, is on device management's list. It awaits the end-user computing "
                 "engineer.")


EVENTS = {"update-released": _arrive}
