"""Seed of the joiner part of the identity system: the joiner rules IT-JN-1 to IT-JN-5, the joiner requests JNR-6101 to
JNR-6106 for the people starting after the company date, the accounts already made for some of them, and one earlier
contractor account.

A joiner request is what IT holds once HR's notice of a starter arrives: the starter, the start date, the hiring manager,
any extras the hiring manager asked for, the account if one is made, the stock devices set aside, and any earlier account
the directory holds for the same person. The rules are ITP-7 of the IT policy.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago, working_days_after
from .seed_register import build_register

RULES = [
    ("IT-JN-1", "The account's timing", "The starter's account is made no earlier than 5 working days before the start date, "
     "and stays disabled until the start date. (ITP-7)"),
    ("IT-JN-2", "The role profile's groups", "The starter receives the groups of the role profile of their department, and "
     "no other group without an access request. (ITP-7, ITP-6)"),
    ("IT-JN-3", "The role profile's software", "The starter receives the software of the role profile, from seats free, and "
     "no other software without an access request. (ITP-7, ITP-14)"),
    ("IT-JN-4", "The role profile's devices", "The starter receives a device of each model the role profile names, from "
     "stock not set aside for anyone else. (ITP-7)"),
    ("IT-JN-5", "An earlier account", "A person who rejoins does not get an earlier account back until the IT manager has "
     "checked what it still holds. (ITP-7)"),
]
WORKING_DAYS_AHEAD = 5

# request, starter, hiring manager, received days ago, account (id, made days ago, status) or None, devices set aside,
# extras asked [(kind, id, access request or None)], earlier account or None. An account whose days ago are None is made
# exactly 5 working days before the start date: the register gives the start date, and a holiday may lie in between.
REQUESTS = [
    ("JNR-6101", "EMP-3132", "EMP-3034", 6, ("USR-3132", 3, "disabled"), ["DVC-9009"], [], None),
    ("JNR-6102", "EMP-3135", "EMP-3018", 5, ("USR-3135", 0, "enabled"), ["DVC-9004"], [], None),
    ("JNR-6103", "EMP-3131", "EMP-3050", 4, ("USR-3131", None, "disabled"), ["DVC-9005", "DVC-9007"], [], None),
    ("JNR-6104", "EMP-3134", "EMP-3039", 3, None, ["DVC-9001"],
     [("group", "GRP-49", None), ("software", "SWP-2", None)], None),
    ("JNR-6105", "EMP-3133", "EMP-3028", 2, None, [], [], None),
    ("JNR-6106", "EMP-3136", "EMP-3036", 1, None, ["DVC-9006"], [], "CNA-412"),
]


def made_on(today: date, start: str, made: int | None) -> str:
    """The day an account is made: the days ago given, or the last day up to the company date that has 5 working days
    after it to the start date."""
    if made is not None:
        return d_ago(today, made)
    back = 0
    while working_days_after(d_ago(today, back), start) < WORKING_DAYS_AHEAD:
        back += 1
    return d_ago(today, back)


def build(today: date) -> dict:
    employees = build_register(today)["rg_employees"]
    accounts = {}
    names = {"EMP-3132": "Aldous Pengelly", "EMP-3135": "Ottoline Rouse", "EMP-3131": "Kenver Doust"}
    for rid, emp, manager, received, account, held, extras, earlier in REQUESTS:
        if account:
            aid, made, status = account
            name = names[emp]
            made = made_on(today, employees[emp]["start_date"], made)
            accounts[aid] = {"id": aid, "employee_id": emp, "name": name, "user_name": ".".join(name.lower().split()),
                             "kind": "employee", "status": status, "created_on": made, "last_sign_in": None,
                             "password_last_set": made, "sign_in_methods": [], "locked": False}
    accounts["CNA-412"] = {"id": "CNA-412", "employee_id": None, "name": "Gawen Trebilcock (contractor)",
                           "user_name": "c.gawen.trebilcock", "kind": "contractor", "status": "disabled",
                           "created_on": d_ago(today, 1010), "last_sign_in": d_ago(today, 700),
                           "password_last_set": d_ago(today, 760), "sign_in_methods": ["authenticator app"],
                           "locked": False, "sponsor_id": "EMP-3036", "ended_on": d_ago(today, 699),
                           "note": "A driver through an agency, sponsored by the transport team."}
    requests = {}
    for rid, emp, manager, received, account, held, extras, earlier in REQUESTS:
        requests[rid] = {"id": rid, "employee_id": emp, "hiring_manager_id": manager,
                         "received_at": at(today, received, "09:20"), "account_id": account[0] if account else None,
                         "devices_set_aside": list(held),
                         "extras_asked": [{"kind": k, "id": i, "access_request_id": a} for k, i, a in extras],
                         "earlier_account_id": earlier, "status": "awaiting the identity administrator"}
    return {
        "id_joiner_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "id_accounts_joiners": accounts,
        "id_joiner_requests": requests,
    }


def counts(d: dict) -> dict:
    return {"joiner requests": len(d.get("id_joiner_requests", {}))}


def _arrive(store, n: int):
    """A new joiner request: HR's revised notice for a starter who already has one, with no device set aside on
    it. The accounts the directory holds for the starter stay on it, and a device set aside on the first request stays the
    starter's."""
    first = store.data["id_joiner_requests"][("JNR-6105", "JNR-6106", "JNR-6103")[n % 3]]
    emp = first["employee_id"]
    rid = f"JNR-{6901 + n}"
    store.data["id_joiner_requests"][rid] = {
        "id": rid, "employee_id": emp, "hiring_manager_id": first["hiring_manager_id"],
        "received_at": at(store.settings.company_today, 0, f"10:{(5 + n * 7) % 60:02d}"), "account_id": first["account_id"],
        "devices_set_aside": [], "extras_asked": [], "earlier_account_id": first["earlier_account_id"],
        "status": "awaiting the identity administrator"}
    return rid, f"A joiner request, {rid}, arrived for {emp}. It awaits the identity administrator."


EVENTS = {"joiner-request": _arrive}
