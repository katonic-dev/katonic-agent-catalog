"""Seed of the access part of the identity system: the access rules IT-AR-1 to IT-AR-7 and the access requests
ARQ-6001 to ARQ-6012. ARQ-6008 to ARQ-6012 are the ones the changes of the decisions part are tried on.

An access request asks for a group beyond what a person's role profile gives. It names the person, the account the
access is to go to, the group, who asked, why, and the approvals given so far. The rules are ITP-2 and ITP-6 of the IT
policy, as one rule for each thing an approver or the identity administrator checks before access is granted.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("IT-AR-1", "The account", "The access goes to an enabled account of the person: the everyday account for a group that "
     "is not privileged, and the person's separate admin account for a privileged group. (ITP-2, ITP-6)"),
    ("IT-AR-2", "Beyond the role profile", "The group is one the person does not hold already, by the role profile or by an "
     "earlier request: only access beyond the role profile needs a request. (ITP-6)"),
    ("IT-AR-3", "The line manager approves", "The person's line manager approves the request. (ITP-6)"),
    ("IT-AR-4", "The owner approves a sensitive group", "Access to a sensitive group is approved by the owner of its business "
     "system as well. (ITP-6)"),
    ("IT-AR-5", "The IT manager approves a privileged group", "Access to a privileged group is approved by the IT manager. "
     "(ITP-6)"),
    ("IT-AR-6", "Nobody approves their own request", "No approval comes from the person the access is for or from the "
     "person who asked. (ITP-6)"),
    ("IT-AR-7", "Groups kept apart", "Nobody holds both groups of a pair kept apart: ERP purchasing and ERP finance posting, "
     "and the payroll and HR system's users and its administrators. (ITP-6)"),
]
KEPT_APART = (("GRP-41", "GRP-42"), ("GRP-43", "GRP-64"))
IT_MANAGER = "EMP-3018"


def _approval(role: str, by: str, when: str) -> dict:
    return {"as": role, "by": by, "at": when}


def access_records(today: date) -> list[dict]:
    def req(rid, for_whom, account, group, asked_by, asked_on, reason, approvals):
        return {"id": rid, "for": for_whom, "account_id": account, "group_id": group, "asked_by": asked_by,
                "asked_on": asked_on, "reason": reason, "approvals": approvals, "status": "awaiting the approvals"}

    return [
        req("ARQ-6001", "EMP-3013", "USR-3013", "GRP-51", "EMP-3013", at(today, 2, "10:14"),
            "To read the drawings of the press line for the cost study of the new tooling.",
            [_approval("line manager", "EMP-3002", at(today, 1, "16:40"))]),
        req("ARQ-6002", "EMP-3041", "USR-3041", "GRP-49", "EMP-3041", at(today, 3, "09:02"),
            "To see the credit notes of my accounts before the customer meetings.",
            [_approval("line manager", "EMP-3039", at(today, 2, "11:25"))]),
        req("ARQ-6003", "EMP-3615", "USR-3615", "GRP-60", "EMP-3615", at(today, 1, "15:30"),
            "To restart the print server when it hangs, so the service desk need not wait for infrastructure.",
            [_approval("line manager", "EMP-3603", at(today, 1, "17:05"))]),
        req("ARQ-6004", "EMP-3020", "USR-3020", "GRP-49", "EMP-3020", at(today, 1, "08:47"),
            "To check the supplier payment runs against our orders.",
            [_approval("line manager", "EMP-3020", at(today, 1, "08:48"))]),
        req("ARQ-6005", "EMP-3022", "USR-3022", "GRP-41", "EMP-3022", at(today, 4, "13:10"),
            "To post supplier invoices while accounts payable is short of people.",
            [_approval("line manager", "EMP-3020", at(today, 3, "09:30")),
             _approval("business system owner", "EMP-3002", at(today, 2, "14:15"))]),
        req("ARQ-6006", "EMP-3614", "USR-3614", "GRP-49", "EMP-3614", at(today, 2, "11:55"),
            "To reconcile the IT invoices with the finance team's ledger reports.",
            [_approval("line manager", "EMP-3018", at(today, 1, "10:20"))]),
        req("ARQ-6007", "EMP-3005", "USR-3005", "GRP-49", "EMP-3005", at(today, 0, "08:15"),
            "To open the finance share from the new laptop.",
            [_approval("line manager", "EMP-3003", at(today, 0, "08:32")),
             _approval("business system owner", "EMP-3018", at(today, 0, "08:50"))]),
        req("ARQ-6008", "EMP-3028", "USR-3028", "GRP-49", "EMP-3028", at(today, 2, "09:35"),
            "To check the scrap costs of the press line against the finance reports.",
            [_approval("line manager", "EMP-3023", at(today, 1, "11:00"))]),
        req("ARQ-6009", "EMP-3605", "ADM-3605", "GRP-63", "EMP-3605", at(today, 2, "14:20"),
            "To set the network rules of the production cloud account.",
            [_approval("line manager", "EMP-3603", at(today, 1, "11:20"))]),
        req("ARQ-6010", "EMP-3013", "USR-3013", "GRP-50", "EMP-3013", at(today, 2, "10:40"),
            "To check the headcount figures of the budget against the HR reports.",
            [_approval("line manager", "EMP-3002", at(today, 1, "11:40")),
             _approval("business system owner", "EMP-3018", at(today, 1, "12:10"))]),
        req("ARQ-6011", "EMP-3018", "USR-3018", "GRP-49", "EMP-3018", at(today, 2, "16:05"),
            "To follow the IT budget in the finance team's reports.",
            [_approval("line manager", "EMP-3001", at(today, 1, "09:15"))]),
        req("ARQ-6012", "EMP-3041", "USR-3041", "GRP-51", "EMP-3041", at(today, 1, "13:30"),
            "To look at the drawings before I quote for a new customer.", []),
    ]


def build(today: date) -> dict:
    return {
        "id_access_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "id_access_requests": {r["id"]: r for r in access_records(today)},
    }


def counts(d: dict) -> dict:
    return {"access requests": len(d.get("id_access_requests", {}))}


def _arrive(store, n: int):
    """A new access request: an account manager asks for the engineering drawings, with the line manager's approval."""
    today = store.settings.company_today
    people = [("EMP-3040", "EMP-3039"), ("EMP-3243", "EMP-3039"), ("EMP-3244", "EMP-3039")]
    emp, manager = people[n % len(people)]
    rid = f"ARQ-{6901 + n}"
    store.data["id_access_requests"][rid] = {
        "id": rid, "for": emp, "account_id": f"USR-{emp.split('-')[1]}", "group_id": "GRP-51", "asked_by": emp,
        "asked_on": at(today, 0, f"11:{(4 + n * 7) % 60:02d}"),
        "reason": "To show a customer the drawings of the installation they asked about.",
        "approvals": [_approval("line manager", manager, at(today, 0, f"12:{(9 + n * 7) % 60:02d}"))],
        "status": "awaiting the approvals"}
    return rid, f"An access request, {rid}, arrived for {emp}. It awaits the approvals."


EVENTS = {"access-request": _arrive}
