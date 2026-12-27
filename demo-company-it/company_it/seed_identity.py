"""Seed of the identity system, the base: the register (a copy of Tarnwell Group's), the directory's groups, the business
systems with their owners, the role profiles, and one everyday account for each employee who has started, with the
account's group memberships and its sign-in methods.

A part of the identity system adds its own records beside these, each in a module seed_identity_<part>.py, found by
file name. A part never changes a record of this file. Accounts and memberships may be added by a part in record sets of
its own named id_accounts_<part> and id_memberships_<part>: the helpers account_of, accounts and memberships_of read
every set whose name starts with id_accounts or id_memberships.

Who is left out of the generated accounts, and why:
- an employee whose start date is after the company date has no account yet (the joiner part prepares theirs);
- the employees in HELD_ELSEWHERE have their account in a part, where the facts of their case are written.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago
from .seed_register import IT_STAFF, build_register

# Accounts of these employees are written by a part, with the facts of the case they are in.
HELD_ELSEWHERE = {"EMP-3101", "EMP-3103", "EMP-3214", "EMP-3260", "EMP-3261", "EMP-3262"}

# group, name, kind, business system (None for a group of the directory alone), sensitivity
GROUPS = [
    ("GRP-1", "All staff", "birthright", None, "standard"),
    ("GRP-2", "Tarnwell Manufacturing staff", "birthright", None, "standard"),
    ("GRP-3", "Tarnwell Distribution staff", "birthright", None, "standard"),
    ("GRP-4", "Tarnwell Services staff", "birthright", None, "standard"),
    ("GRP-40", "ERP users", "application", "BSY-1", "standard"),
    ("GRP-41", "ERP finance posting", "application", "BSY-1", "sensitive"),
    ("GRP-42", "ERP purchasing", "application", "BSY-1", "sensitive"),
    ("GRP-43", "Payroll and HR system users", "application", "BSY-2", "sensitive"),
    ("GRP-44", "ERP sales orders", "application", "BSY-1", "standard"),
    ("GRP-45", "Warehouse system users", "application", "BSY-3", "standard"),
    ("GRP-46", "Field service app users", "application", "BSY-4", "standard"),
    ("GRP-47", "Remote access users", "application", "BSY-7", "standard"),
    ("GRP-48", "Plant floor workstations", "application", "BSY-10", "standard"),
    ("GRP-49", "File share: Finance", "file share", "BSY-6", "sensitive"),
    ("GRP-50", "File share: HR", "file share", "BSY-6", "sensitive"),
    ("GRP-51", "File share: Engineering drawings", "file share", "BSY-6", "standard"),
    ("GRP-52", "Service desk tool agents", "application", "BSY-11", "standard"),
    ("GRP-60", "Server administrators", "privileged", "BSY-9", "privileged"),
    ("GRP-61", "Directory administrators", "privileged", "BSY-8", "privileged"),
    ("GRP-62", "ERP administrators", "privileged", "BSY-1", "privileged"),
    ("GRP-63", "Cloud administrators", "privileged", "BSY-12", "privileged"),
    ("GRP-64", "Payroll administrators", "privileged", "BSY-2", "privileged"),
]
DEPARTMENT_GROUP_NAMES = {
    "DEP-11": "Finance department", "DEP-12": "Human resources department", "DEP-13": "IT department",
    "DEP-14": "Procurement department", "DEP-15": "Production department", "DEP-16": "Quality department",
    "DEP-17": "Plant engineering department", "DEP-18": "Warehouse department", "DEP-19": "Transport department",
    "DEP-20": "Sales department", "DEP-21": "Customer service department", "DEP-22": "Installation department",
    "DEP-23": "Field maintenance department", "DEP-24": "Service planning department", "DEP-25": "Executive office",
}
ENTITY_GROUP = {"ENT-1": "GRP-2", "ENT-2": "GRP-3", "ENT-3": "GRP-4"}

# business system, name, owner (the person who answers for who may use it)
BUSINESS_SYSTEMS = [
    ("BSY-1", "ERP (finance, purchasing and orders)", "EMP-3002"),
    ("BSY-2", "Payroll and HR system", "EMP-3014"),
    ("BSY-3", "Warehouse management system", "EMP-3033"),
    ("BSY-4", "Field service app", "EMP-3100"),
    ("BSY-5", "Email and calendar", "EMP-3018"),
    ("BSY-6", "File shares", "EMP-3018"),
    ("BSY-7", "Remote access", "EMP-3603"),
    ("BSY-8", "Directory", "EMP-3018"),
    ("BSY-9", "Servers", "EMP-3603"),
    ("BSY-10", "Plant floor systems", "EMP-3024"),
    ("BSY-11", "Service desk tool", "EMP-3600"),
    ("BSY-12", "Cloud console", "EMP-3603"),
]

# role profile, name, department, groups beyond the birthright ones, software products, device models
ROLE_PROFILES = [
    ("RLP-11", "Finance office", "DEP-11", ["GRP-40", "GRP-41", "GRP-49", "GRP-47"], ["SWP-1", "SWP-2"], ["MDL-1"]),
    ("RLP-12", "HR office", "DEP-12", ["GRP-43", "GRP-50", "GRP-47"], ["SWP-1", "SWP-2"], ["MDL-1"]),
    ("RLP-13", "IT team", "DEP-13", ["GRP-47", "GRP-52"], ["SWP-1", "SWP-5"], ["MDL-2"]),
    ("RLP-14", "Procurement office", "DEP-14", ["GRP-40", "GRP-42", "GRP-47"], ["SWP-1", "SWP-2"], ["MDL-1"]),
    ("RLP-15", "Production floor", "DEP-15", ["GRP-48"], ["SWP-1"], []),
    ("RLP-16", "Quality", "DEP-16", ["GRP-40", "GRP-51"], ["SWP-1", "SWP-6"], ["MDL-2"]),
    ("RLP-17", "Plant engineering", "DEP-17", ["GRP-48", "GRP-51"], ["SWP-1", "SWP-3"], ["MDL-2"]),
    ("RLP-18", "Warehouse", "DEP-18", ["GRP-45"], ["SWP-1"], ["MDL-7"]),
    ("RLP-19", "Transport", "DEP-19", ["GRP-45"], ["SWP-1"], ["MDL-3"]),
    ("RLP-20", "Sales office", "DEP-20", ["GRP-40", "GRP-44", "GRP-47"], ["SWP-1"], ["MDL-1"]),
    ("RLP-21", "Customer service", "DEP-21", ["GRP-40", "GRP-44"], ["SWP-1"], ["MDL-1"]),
    ("RLP-22", "Installation crews", "DEP-22", ["GRP-46"], ["SWP-1"], ["MDL-3", "MDL-5"]),
    ("RLP-23", "Field maintenance crews", "DEP-23", ["GRP-46"], ["SWP-1"], ["MDL-3", "MDL-5"]),
    ("RLP-24", "Service planning", "DEP-24", ["GRP-40", "GRP-46"], ["SWP-1", "SWP-4"], ["MDL-1"]),
    ("RLP-25", "Executive office", "DEP-25", ["GRP-40", "GRP-47"], ["SWP-1", "SWP-2"], ["MDL-1", "MDL-5"]),
]

# Privileged access is held by a separate admin account of the person, never by the everyday account.
# admin account, its holder, privileged groups
ADMIN_ACCOUNTS = [
    ("ADM-3018", "EMP-3018", ["GRP-61"]),
    ("ADM-3603", "EMP-3603", ["GRP-60", "GRP-63"]),
    ("ADM-3604", "EMP-3604", ["GRP-60"]),
    ("ADM-3605", "EMP-3605", ["GRP-60"]),
    ("ADM-3606", "EMP-3606", ["GRP-63"]),
    ("ADM-3610", "EMP-3610", ["GRP-61"]),
]

# Sign-in methods that are not the usual authenticator app: employee -> methods registered.
SIGN_IN_METHODS = {
    "EMP-3026": ["text message"],     # a machine operator on a shared plant floor desktop
    "EMP-3047": ["authenticator app"],
    "EMP-3035": [],                   # a warehouse operative who signs in on a handheld scanner only
}


def user_name(name: str) -> str:
    return ".".join(name.lower().replace("'", "").split())


def number(emp_id: str) -> int:
    return int(emp_id.split("-")[1])


def profile_of(department_id: str) -> tuple | None:
    return next((p for p in ROLE_PROFILES if p[2] == department_id), None)


def build_identity(today: date) -> dict:
    reg = build_register(today)
    groups = {g: {"id": g, "name": n, "kind": k, "business_system_id": b, "sensitivity": s} for g, n, k, b, s in GROUPS}
    for dep, name in DEPARTMENT_GROUP_NAMES.items():
        gid = f"GRP-{int(dep.split('-')[1])}"
        groups[gid] = {"id": gid, "name": name, "kind": "birthright", "business_system_id": None, "sensitivity": "standard"}
    groups = {k: groups[k] for k in sorted(groups, key=lambda x: int(x.split("-")[1]))}
    accounts, memberships = {}, {}

    def member(account_id: str, group_id: str, since: str) -> None:
        mid = f"MBR-{len(memberships) + 10001}"
        memberships[mid] = {"id": mid, "account_id": account_id, "group_id": group_id, "added_on": since,
                            "added_by": "the role profile" if group_id not in ("GRP-60", "GRP-61", "GRP-62", "GRP-63", "GRP-64")
                            else "an approved access request"}

    today_iso = today.isoformat()
    for emp in sorted(reg["rg_employees"].values(), key=lambda e: e["id"]):
        if emp["start_date"] > today_iso or emp["id"] in HELD_ELSEWHERE:
            continue
        n = number(emp["id"])
        aid = f"USR-{n}"
        accounts[aid] = {
            "id": aid, "employee_id": emp["id"], "name": emp["name"], "user_name": user_name(emp["name"]),
            "kind": "employee", "status": "enabled", "created_on": emp["start_date"],
            "last_sign_in": at(today, n % 3, f"08:{10 + n % 40:02d}"),
            "password_last_set": max(emp["start_date"], d_ago(today, 20 + n % 150)),
            "sign_in_methods": SIGN_IN_METHODS.get(emp["id"], ["authenticator app"]),
            "locked": False}
        for gid in ["GRP-1", ENTITY_GROUP[emp["entity_id"]], f"GRP-{int(emp['department_id'].split('-')[1])}"]:
            member(aid, gid, emp["start_date"])
        profile = profile_of(emp["department_id"])
        for gid in (profile[3] if profile else []):
            member(aid, gid, emp["start_date"])
    for aid, holder, privileged in ADMIN_ACCOUNTS:
        emp = reg["rg_employees"][holder]
        n = number(holder)
        accounts[aid] = {"id": aid, "employee_id": holder, "name": f"{emp['name']} (admin)",
                         "user_name": "adm." + user_name(emp["name"]), "kind": "admin", "status": "enabled",
                         "created_on": emp["start_date"], "last_sign_in": at(today, n % 4, f"09:{5 + n % 50:02d}"),
                         "password_last_set": d_ago(today, 10 + n % 60), "sign_in_methods": ["authenticator app"],
                         "locked": False}
        for gid in privileged:
            member(aid, gid, emp["start_date"])
    return {
        **reg,
        "id_groups": groups,
        "id_business_systems": {b: {"id": b, "name": n, "owner_id": o} for b, n, o in BUSINESS_SYSTEMS},
        "id_role_profiles": {r: {"id": r, "name": n, "department_id": dep, "groups": list(g), "software": list(s),
                                 "device_models": list(m)} for r, n, dep, g, s, m in ROLE_PROFILES},
        "id_accounts": accounts,
        "id_memberships": memberships,
    }


def build(today: date) -> dict:
    return build_identity(today)


# ------------------------------------------------------------------ helpers the systems import
def _sets(d: dict, prefix: str) -> list[dict]:
    return [v for k, v in sorted(d.items()) if (k == prefix or k.startswith(prefix + "_")) and isinstance(v, dict)]


def account_of(d: dict, account_id) -> dict | None:
    key = str(account_id or "").strip().upper()
    for records in _sets(d, "id_accounts"):
        if key in records:
            return records[key]
    return None


def accounts(d: dict) -> list[dict]:
    return [a for records in _sets(d, "id_accounts") for a in records.values()]


def accounts_of_employee(d: dict, employee_id) -> list[dict]:
    key = str(employee_id or "").strip().upper()
    return sorted((a for a in accounts(d) if a.get("employee_id") == key), key=lambda a: a["id"])


def memberships_of(d: dict, account_id) -> list[dict]:
    key = str(account_id or "").strip().upper()
    return [m for records in _sets(d, "id_memberships") for m in records.values() if m["account_id"] == key]


def group_of(d: dict, group_id) -> dict | None:
    return d.get("id_groups", {}).get(str(group_id or "").strip().upper())


def counts(d: dict) -> dict:
    return {"employees in the register": len(d.get("rg_employees", {})), "accounts": len(accounts(d))}


EVENTS: dict = {}
IT_TEAM = IT_STAFF
