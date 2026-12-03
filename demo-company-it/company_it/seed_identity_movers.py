"""Seed of the mover part of the identity system: the mover rules IT-MV-1 to IT-MV-4, IT's mover records MOV-6601 to
MOV-6605, the groups of the old department that some movers still hold, and the access requests behind two of them.

A mover record is what IT holds once HR's notice of a move to another department arrives: the mover, the department
moved from and to, the move date, the old and the new line manager, and when the notice came. The register holds each
person in the department of the day: the new one once the move date has passed, the old one before it, so a mover's
account already holds the groups the register's department gives. What a past move left behind is written here. The
rules are ITP-8 of the IT policy.
"""

from __future__ import annotations

from datetime import date

from .seed_common import add_working_days, at, working_day_back
from .seed_register import build_register

RULES = [
    ("IT-MV-1", "The old groups removed", "The groups of the old role profile and of the old department that the new ones do "
     "not give are removed within 5 working days of the move date. (ITP-8)"),
    ("IT-MV-2", "Keeping an old group", "A group of the old role profile stays only where the new line manager approves "
     "keeping it through an access request. (ITP-8, ITP-6)"),
    ("IT-MV-3", "The new groups given", "The groups of the new role profile and of the new department are given from the "
     "move date. (ITP-8, ITP-7)"),
    ("IT-MV-4", "What the rules cover", "These rules cover the groups of the old and the new role profile and department. "
     "(ITP-8)"),
]
REMOVE_WORKING_DAYS = 5

# record, mover, from, to, move date (working days before the company date; a negative number is days ahead),
# old line manager, new line manager, notice received days before the move
MOVES = [
    ("MOV-6601", "EMP-3240", "DEP-16", "DEP-15", 9, "EMP-3028", "EMP-3025", 12),
    ("MOV-6602", "EMP-3042", "DEP-21", "DEP-20", 5, "EMP-3043", "EMP-3039", 10),
    ("MOV-6603", "EMP-3252", "DEP-17", "DEP-16", 12, "EMP-3030", "EMP-3028", 15),
    ("MOV-6604", "EMP-3206", "DEP-23", "DEP-24", 3, "EMP-3050", "EMP-3054", 9),
    ("MOV-6605", "EMP-3105", "DEP-21", "DEP-20", -5, "EMP-3043", "EMP-3039", 8),
]

# groups of the old department or role profile still held after a past move: (account, group, access request or None)
STILL_HELD = [
    ("USR-3240", "GRP-16", None), ("USR-3240", "GRP-40", None), ("USR-3240", "GRP-51", None),
    ("USR-3042", "GRP-21", None),
    ("USR-3252", "GRP-48", "ARQ-5111"),
    ("USR-3206", "GRP-23", None), ("USR-3206", "GRP-51", "ARQ-5112"),
]

# access request, for, account, group, asked (working days before the company date), reason, approvals [(as, by)]
REQUESTS = [
    ("ARQ-5111", "EMP-3252", "USR-3252", "GRP-48", 13, "To keep using the plant floor workstations for the press line "
     "inspections.", [("line manager", "EMP-3028")]),
    ("ARQ-5112", "EMP-3206", "USR-3206", "GRP-51", 160, "To read the drawings of the units I maintain in the field.",
     [("line manager", "EMP-3050")]),
]


def move_day(today: date, back: int) -> str:
    return working_day_back(today, back) if back >= 0 else add_working_days(today.isoformat(), -back)


def build(today: date) -> dict:
    reg = build_register(today)
    records = {}
    for rid, emp_id, old, new, back, old_manager, new_manager, notice in MOVES:
        emp = reg["rg_employees"][emp_id]
        moved = move_day(today, back)
        here = new if moved <= today.isoformat() else old
        manager = new_manager if moved <= today.isoformat() else old_manager
        if emp["department_id"] != here or emp["manager_id"] != manager:
            raise ValueError(f"{rid}: the register holds {emp_id} in {emp['department_id']} under {emp['manager_id']}")
        records[rid] = {"id": rid, "employee_id": emp_id, "from_department_id": old, "to_department_id": new,
                        "move_date": moved, "old_line_manager_id": old_manager, "new_line_manager_id": new_manager,
                        "notice_received_at": at(today, (date.fromisoformat(moved) - today).days * -1 + notice, "10:30"),
                        "status": "awaiting the identity administrator"}
    starts = {emp_id: reg["rg_employees"][emp_id]["start_date"] for _, emp_id, *_ in MOVES}
    asked_on = {rid: working_day_back(today, asked) for rid, _, _, _, asked, _, _ in REQUESTS}
    memberships = {}
    for account, group, request in STILL_HELD:
        mid = f"MBR-{20001 + len(memberships)}"
        memberships[mid] = {"id": mid, "account_id": account, "group_id": group,
                            "added_on": add_working_days(asked_on[request], 1) if request
                            else starts[f"EMP-{account.split('-')[1]}"],
                            "added_by": "an approved access request" if request else "the role profile"}
        if request:
            memberships[mid]["access_request_id"] = request
    requests = {}
    for rid, for_whom, account, group, asked, reason, approvals in REQUESTS:
        when = asked_on[rid]
        requests[rid] = {"id": rid, "for": for_whom, "account_id": account, "group_id": group, "asked_by": for_whom,
                         "asked_on": f"{when}T09:40", "reason": reason,
                         "approvals": [{"as": role, "by": by, "at": f"{when}T14:10"} for role, by in approvals],
                         "status": "approved"}
    return {
        "id_mover_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "id_mover_records": records,
        "id_memberships_movers": memberships,
        "id_access_requests_movers": requests,
    }


def counts(d: dict) -> dict:
    return {"mover records": len(d.get("id_mover_records", {}))}


def _arrive(store, n: int):
    """A new mover record: HR's revised notice of a move that is still ahead."""
    first = store.data["id_mover_records"]["MOV-6605"]
    rid = f"MOV-{6901 + n}"
    store.data["id_mover_records"][rid] = {**first, "id": rid,
                                           "notice_received_at": at(store.settings.company_today, 0,
                                                                    f"11:{(12 + n * 7) % 60:02d}")}
    store.data["id_mover_records"][rid].pop("pack_drafts", None)
    return rid, f"A mover record, {rid}, arrived for {first['employee_id']}. It awaits the identity administrator."


EVENTS = {"mover-notice": _arrive}
