"""Seed of the leaver part of the identity system: the leaver rules IT-LV-1 to IT-LV-5, IT's leaver records OFB-6201 to
OFB-6206, and the accounts, memberships, devices and seats of the six leavers (seed_identity.HELD_ELSEWHERE), which the
base leaves to this part.

A leaver record is what IT holds once HR's notice of a leaver arrives: the leaver, the last working day, when the notice
came, where the mailbox is kept, and the seats already taken back. The accounts, devices and seats are the directory's and
the assets system's own; badges and headsets are not IT's devices, and HR's records hold them. The dates agree with HR's
leaver records in demo-company: the same last days, the same access removals reported done and the same devices
returned. The rules are ITP-9 and ITP-2 of the IT policy.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago
from .seed_identity import ENTITY_GROUP, number, profile_of, user_name
from .seed_register import build_register

RULES = [
    ("IT-LV-1", "Accounts disabled", "Every account of a leaver is disabled by the end of the last working day. (ITP-9)"),
    ("IT-LV-2", "Devices returned", "Company devices are returned within 5 working days of the last working day. (ITP-9)"),
    ("IT-LV-3", "Seats taken back", "A leaver's software seats are taken back for others. (ITP-9, ITP-14)"),
    ("IT-LV-4", "The mailbox", "The mailbox is kept for 90 days under the line manager and then removed. (ITP-9)"),
    ("IT-LV-5", "What the leaver owns", "A shared mailbox or a service account has a named owner. (ITP-2)"),
]
RETURN_WORKING_DAYS = 5
MAILBOX_DAYS = 90
IT_ANALYST = "EMP-3019"

# record, leaver, last working day (days ahead of the company date), notice received days ago, account disabled
# (days ago, clock) or None, mailbox kept under the line manager since (days ago, clock) or None, seats taken back
LEAVERS = [
    ("OFB-6201", "EMP-3101", 18, 52, None, None, []),
    ("OFB-6202", "EMP-3260", -10, 66, (10, "17:40"), (10, "17:45"), []),
    ("OFB-6203", "EMP-3261", -3, 12, None, None, []),
    ("OFB-6204", "EMP-3214", 39, 10, None, None, []),
    ("OFB-6205", "EMP-3262", 11, 30, None, None, []),
    ("OFB-6206", "EMP-3103", -12, 96, (12, "17:35"), (12, "17:40"), [("SEAT-1-3103", "SWP-1", 11)]),
]

# device, holder, model, bought days ago, returned (days ago, clock) or None
DEVICES = [
    ("DVC-3101", "EMP-3101", "MDL-6", 1900, None), ("DVC-3101-2", "EMP-3101", "MDL-5", 900, None),
    ("DVC-3260", "EMP-3260", "MDL-6", 1700, (10, "15:10")), ("DVC-3260-2", "EMP-3260", "MDL-5", 1000, (10, "15:10")),
    ("DVC-3260-3", "EMP-3260", "MDL-3", 400, None),
    ("DVC-3261", "EMP-3261", "MDL-7", 182, None),
    ("DVC-3214", "EMP-3214", "MDL-6", 2510, None), ("DVC-3214-2", "EMP-3214", "MDL-5", 1200, None),
    ("DVC-3103", "EMP-3103", "MDL-6", 2000, (12, "15:00")),
]
KIND = {"MDL-3": "tablet", "MDL-5": "phone", "MDL-6": "laptop", "MDL-7": "scanner"}
MARK = {"MDL-3": "T3", "MDL-5": "P5", "MDL-6": "L6", "MDL-7": "S7"}
OS = {"tablet": "tablet OS 17.1", "phone": "phone OS 18.3", "laptop": "desktop OS 24.2", "scanner": "scanner OS 9.4"}
YEARS = {"MDL-3": 3, "MDL-5": 2, "MDL-6": 4, "MDL-7": 3}

# A service account the leaver owns: it has an owner and no holder (ITP-2).
SERVICE_ACCOUNTS = [("SVA-402", "Service planning export", "svc.planning-export", "EMP-3101", 600)]


def build(today: date) -> dict:
    reg = build_register(today)
    last_day = {emp: d_ago(today, -ahead) for _, emp, ahead, *_ in LEAVERS}
    accounts, memberships, devices, seats, records = {}, {}, {}, {}, {}
    for rid, emp_id, ahead, notice, disabled, mailbox, taken in LEAVERS:
        emp = reg["rg_employees"][emp_id]
        n = number(emp_id)
        aid = f"USR-{n}"
        gone = ahead < 0
        accounts[aid] = {"id": aid, "employee_id": emp_id, "name": emp["name"], "user_name": user_name(emp["name"]),
                         "kind": "employee", "status": "disabled" if disabled else "enabled",
                         "created_on": emp["start_date"],
                         "last_sign_in": at(today, max(-ahead, 0) if gone else n % 3, "08:30"),
                         "password_last_set": d_ago(today, 40 + n % 90), "sign_in_methods": ["authenticator app"],
                         "locked": False}
        if disabled:
            accounts[aid]["disabled_at"] = at(today, disabled[0], disabled[1])
            accounts[aid]["disabled_by"] = IT_ANALYST
        profile = profile_of(emp["department_id"])
        groups = ["GRP-1", ENTITY_GROUP[emp["entity_id"]], f"GRP-{int(emp['department_id'].split('-')[1])}"]
        groups += [g for g in (profile[3] if profile else []) if g not in groups]
        for gid in groups:
            mid = f"MBR-{18001 + len(memberships)}"
            memberships[mid] = {"id": mid, "account_id": aid, "group_id": gid, "added_on": emp["start_date"],
                                "added_by": "the role profile"}
        taken_ids = {s for s, _, _ in taken}
        for product in (profile[4] if profile else ["SWP-1"]):
            sid = f"SEAT-{product.split('-')[1]}-{n}"
            if sid in taken_ids:
                continue
            seats[sid] = {"id": sid, "product_id": product, "employee_id": emp_id, "assigned_on": emp["start_date"],
                          "last_used": last_day[emp_id] if gone else d_ago(today, n % 4)}
        records[rid] = {"id": rid, "employee_id": emp_id, "last_working_day": last_day[emp_id],
                        "notice_received_at": at(today, notice, "11:00"), "line_manager_id": emp["manager_id"],
                        "mailbox": ({"kept_under": emp["manager_id"], "since": at(today, mailbox[0], mailbox[1])}
                                    if mailbox else None),
                        "seats_taken_back": [{"seat_id": s, "product_id": p, "on": d_ago(today, k)} for s, p, k in taken],
                        "status": "awaiting the identity administrator"}
    for sid, name, user, owner, age in SERVICE_ACCOUNTS:
        accounts[sid] = {"id": sid, "employee_id": None, "owner_id": owner, "name": name, "user_name": user,
                         "kind": "service", "status": "enabled", "created_on": d_ago(today, age),
                         "last_sign_in": at(today, 0, "04:10"), "password_last_set": d_ago(today, 200),
                         "sign_in_methods": [], "locked": False}
    for did, holder, model, bought, returned in DEVICES:
        kind = KIND[model]
        n = number(holder)
        devices[did] = {"id": did, "model_id": model, "kind": kind, "serial": f"TW-{MARK[model]}-{did[4:].replace('-', '')}",
                        "assigned_to": holder, "status": "returned" if returned else "in use",
                        "purchased_on": d_ago(today, bought), "warranty_until": d_ago(today, bought - 365 * YEARS[model]),
                        "os_version": OS[kind], "encrypted": True, "managed": True,
                        "last_check_in": (at(today, returned[0], returned[1]) if returned
                                          else at(today, 0 if last_day[holder] >= today.isoformat() else 3, f"07:{n % 50 + 5:02d}"))}
        if returned:
            devices[did]["returned_at"] = at(today, returned[0], returned[1])
            devices[did]["returned_to"] = IT_ANALYST
    return {
        "id_leaver_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "id_accounts_leavers": accounts,
        "id_memberships_leavers": memberships,
        "as_devices_leavers": devices,
        "as_seats_leavers": seats,
        "id_leaver_records": records,
    }


def counts(d: dict) -> dict:
    return {"leaver records": len(d.get("id_leaver_records", {}))}


def _arrive(store, n: int):
    """A new leaver record: HR's revised notice for a leaver who already has one."""
    leavers = ["OFB-6204", "OFB-6205", "OFB-6201"]
    first = store.data["id_leaver_records"][leavers[n % len(leavers)]]
    rid = f"OFB-{6901 + n}"
    store.data["id_leaver_records"][rid] = {**first, "id": rid, "mailbox": None, "seats_taken_back": [],
                                            "notice_received_at": at(store.settings.company_today, 0, f"09:{(10 + n * 7) % 60:02d}")}
    store.data["id_leaver_records"][rid].pop("checklist_drafts", None)
    return rid, f"A leaver record, {rid}, arrived for {first['employee_id']}. It awaits the identity administrator."


EVENTS = {"leaver-notice": _arrive}
