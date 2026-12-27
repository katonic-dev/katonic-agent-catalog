"""Seed of the access review part of the identity system: the access review rules IT-RV-1 to IT-RV-6, the access reviews
UAR-6401 to UAR-6407 of this quarter, one for each sensitive or privileged group under review, and the accounts, group
memberships and approved access requests that the reviews find beyond the base.

An access review is what the identity system opens each quarter for one sensitive or privileged group of a business
system: the group, its business system and owner, the quarter, the day it opened and the day it is due. The accounts
that hold the group are the directory's own, read when the review is read. The additions here are three admin accounts,
one service account, the memberships below and the approved access requests behind some of them. The rules are ITP-11
and ITP-6 of the IT policy. UAR-6407 is the review the change of the decisions part is tried on.
"""

from __future__ import annotations

from datetime import date

from .seed_common import add_working_days, at, d_ago, working_day_back

RULES = [
    ("IT-RV-1", "Who is reviewed", "Every quarter the owner of each business system reviews every account that holds one of "
     "its sensitive or privileged groups. (ITP-11)"),
    ("IT-RV-2", "No sign-in for 90 days", "An account with no sign-in for 90 days is marked for the owner's decision. "
     "(ITP-11)"),
    ("IT-RV-3", "An account of a leaver", "An account of a leaver is marked for the owner's decision. (ITP-11, ITP-9)"),
    ("IT-RV-4", "No reason on file", "Access that neither the role profile nor an approved access request gives is marked "
     "for the owner's decision. (ITP-11, ITP-6)"),
    ("IT-RV-5", "Groups kept apart", "A person who holds both groups of a pair kept apart is marked for the owner's decision. "
     "The pairs are ERP purchasing and ERP finance posting, and the payroll and HR system's users and its administrators. "
     "(ITP-6, ITP-11)"),
    ("IT-RV-6", "The owner's own access", "The owner does not review their own access: the IT manager does. (ITP-11)"),
]
SIGN_IN_DAYS = 90
KEPT_APART = (("GRP-41", "GRP-42"), ("GRP-43", "GRP-64"))
IT_MANAGER = "EMP-3018"
WORKING_DAYS_TO_ANSWER = 15

# review, group, opened working days before the company date
REVIEWS = [("UAR-6401", "GRP-61", 3), ("UAR-6402", "GRP-60", 3), ("UAR-6403", "GRP-64", 3), ("UAR-6404", "GRP-43", 3),
           ("UAR-6405", "GRP-49", 3), ("UAR-6406", "GRP-42", 3), ("UAR-6407", "GRP-63", 3)]

# admin account, holder, made days ago, last sign-in (days ago, clock)
ADMIN_ACCOUNTS = [("ADM-3608", "EMP-3608", 400, (90, "14:20")), ("ADM-3616", "EMP-3616", 300, (89, "22:40")),
                  ("ADM-3017", "EMP-3017", 700, (1, "07:50"))]
NAMES = {"EMP-3608": ("Talan Mennear", "talan.mennear"), "EMP-3616": ("Dowr Penhallow", "dowr.penhallow"),
         "EMP-3017": ("Ansel Merriweather", "ansel.merriweather")}

# A service account owned by the payroll officer: it sends the payroll's bank file each month.
SERVICE_ACCOUNTS = [("SVA-403", "Payroll bank file export", "svc.payroll-bank-export", "EMP-3211", 840)]

# approved access request, for, account, group, asked days ago, reason, approvals [(as, by)]
REQUESTS = [
    ("ARQ-5101", "EMP-3608", "ADM-3608", "GRP-60", 401, "To read the server logs during problem investigations.",
     [("line manager", "EMP-3018"), ("IT manager", "EMP-3018")]),
    ("ARQ-5102", "EMP-3616", "ADM-3616", "GRP-60", 301, "To restart services during a major incident out of hours.",
     [("line manager", "EMP-3018"), ("IT manager", "EMP-3018")]),
    ("ARQ-5103", "EMP-3017", "ADM-3017", "GRP-64", 701, "To run the payroll system's year-end jobs.",
     [("line manager", "EMP-3014"), ("IT manager", "EMP-3018")]),
    ("ARQ-5104", "EMP-3605", "ADM-3605", "GRP-64", 520, "To run the payroll system's database backups and restores.",
     [("line manager", "EMP-3603"), ("IT manager", "EMP-3018")]),
    ("ARQ-5105", "EMP-3214", "USR-3214", "GRP-49", 260, "To see the credit notes of my accounts before the customer meetings.",
     [("line manager", "EMP-3039"), ("business system owner", "EMP-3018")]),
    ("ARQ-5106", "EMP-3260", "USR-3260", "GRP-49", 330, "To see the credit notes of my accounts before the customer meetings.",
     [("line manager", "EMP-3039"), ("business system owner", "EMP-3018")]),
]

# membership, account, group, added days ago, added by (an approved access request id, or None for one added by hand)
MEMBERSHIPS = [
    ("MBR-19001", "ADM-3608", "GRP-60", 400, "ARQ-5101"), ("MBR-19002", "ADM-3616", "GRP-60", 300, "ARQ-5102"),
    ("MBR-19003", "ADM-3017", "GRP-64", 700, "ARQ-5103"), ("MBR-19004", "ADM-3605", "GRP-64", 519, "ARQ-5104"),
    ("MBR-19005", "ADM-3606", "GRP-64", 45, None), ("MBR-19006", "SVA-403", "GRP-43", 840, None),
    ("MBR-19007", "USR-3214", "GRP-49", 259, "ARQ-5105"), ("MBR-19008", "USR-3260", "GRP-49", 329, "ARQ-5106"),
    ("MBR-19050", "ADM-3604", "GRP-63", 45, None),
]


def quarter_of(day: str) -> str:
    year, month = int(day[:4]), int(day[5:7])
    return f"Q{(month - 1) // 3 + 1} {year}"


def build(today: date) -> dict:
    accounts = {}
    for aid, holder, made, (seen, clock) in ADMIN_ACCOUNTS:
        name, user = NAMES[holder]
        accounts[aid] = {"id": aid, "employee_id": holder, "name": f"{name} (admin)", "user_name": f"adm.{user}",
                         "kind": "admin", "status": "enabled", "created_on": d_ago(today, made),
                         "last_sign_in": at(today, seen, clock), "password_last_set": d_ago(today, min(made, 60 + seen)),
                         "sign_in_methods": ["authenticator app"], "locked": False}
    for sid, name, user, owner, age in SERVICE_ACCOUNTS:
        accounts[sid] = {"id": sid, "employee_id": None, "owner_id": owner, "name": name, "user_name": user,
                         "kind": "service", "status": "enabled", "created_on": d_ago(today, age),
                         "last_sign_in": at(today, 0, "02:15"), "password_last_set": d_ago(today, 230),
                         "sign_in_methods": [], "locked": False}
    requests = {}
    for rid, for_whom, account, group, asked, reason, approvals in REQUESTS:
        requests[rid] = {"id": rid, "for": for_whom, "account_id": account, "group_id": group, "asked_by": for_whom,
                         "asked_on": at(today, asked, "10:00"), "reason": reason,
                         "approvals": [{"as": role, "by": by, "at": at(today, asked - 1, "15:30")} for role, by in approvals],
                         "status": "approved"}
    memberships = {}
    for mid, account, group, added, request in MEMBERSHIPS:
        memberships[mid] = {"id": mid, "account_id": account, "group_id": group, "added_on": d_ago(today, added),
                            "added_by": "an approved access request" if request else "an administrator, by hand"}
        if request:
            memberships[mid]["access_request_id"] = request
    reviews = {}
    for rid, group, back in REVIEWS:
        opened = working_day_back(today, back)
        reviews[rid] = {"id": rid, "group_id": group, "quarter": quarter_of(opened), "opened_on": opened,
                        "due_by": add_working_days(opened, WORKING_DAYS_TO_ANSWER),
                        "status": "awaiting the business system owner"}
    return {
        "id_review_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "id_accounts_reviews": accounts,
        "id_memberships_reviews": memberships,
        "id_access_requests_reviews": requests,
        "id_access_reviews": reviews,
    }


def counts(d: dict) -> dict:
    return {"access reviews": len(d.get("id_access_reviews", {}))}


def _arrive(store, n: int):
    """A new access review: the review of a group opened again, with nothing yet prepared."""
    groups = ["GRP-42", "GRP-61", "GRP-64"]
    rid = f"UAR-{6901 + n}"
    opened = store.settings.company_today.isoformat()
    store.data["id_access_reviews"][rid] = {"id": rid, "group_id": groups[n % len(groups)], "quarter": quarter_of(opened),
                                            "opened_on": opened,
                                            "due_by": add_working_days(opened, WORKING_DAYS_TO_ANSWER),
                                            "status": "awaiting the business system owner"}
    return rid, f"An access review, {rid}, opened for {groups[n % len(groups)]}. It awaits the business system owner."


EVENTS = {"access-review": _arrive}
