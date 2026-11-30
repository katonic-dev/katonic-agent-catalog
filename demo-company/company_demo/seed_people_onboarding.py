"""People, part 2: onboarding cases with their tasks ON-1 to ON-8 and the record behind each (hr/spec/01-hiring-and-
onboarding.md, agent 4).

Cases: ONB-5401 to ONB-5405. Plain: ONB-5410 (starts on the eleventh working day, a near miss for the clock) and ONB-5411
(started, every task done). Each task holds the record that shows it done (done_on set) or none, and any report that a
person made. The onboarding coordinator, EMP-3109, owns every case. No arrival: Onboarding Readiness starts on the clock.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago
from .seed_people_hiring import START_WRITTEN
from .seed_registry import written_to_date

TASK_NAMES = {"ON-1": "contract signed", "ON-2": "right to work checked", "ON-3": "equipment ordered",
              "ON-4": "equipment delivered", "ON-5": "system accounts requested", "ON-6": "a buddy named",
              "ON-7": "induction booked", "ON-8": "payroll set up"}
RECORD_KINDS = {"ON-1": "the signature record", "ON-2": "the right to work check", "ON-3": "the equipment order",
                "ON-4": "the equipment delivery", "ON-5": "the account request", "ON-6": "the buddy record",
                "ON-7": "the induction booking", "ON-8": "the payroll set-up"}
IT, HR_OFFICER, PAYROLL = "EMP-3019", "EMP-3016", "EMP-3017"


def task(today, rule, done_day=None, by=None, reported=None, **extra):
    """done_day: the day the record shows the task done (None: no record shows it). reported: (who, day, time)."""
    rec = {"kind": RECORD_KINDS[rule], "done_on": d_ago(today, done_day) if done_day is not None else None, "by": by, **extra}
    return {"rule": rule, "name": TASK_NAMES[rule], "record": rec,
            "reported": {"by": reported[0], "at": at(today, reported[1], reported[2])} if reported else None}


def case(today, oid, emp, offer, manager, tasks, rejoining=False, notes=(), accounts_kept=None):
    return {"id": oid, "employee_id": emp, "start_date": written_to_date(today, START_WRITTEN[emp]), "offer_id": offer,
            "coordinator_id": "EMP-3109", "hiring_manager_id": manager, "rejoining": rejoining,
            "accounts_from_earlier_employment": accounts_kept, "tasks": tasks,
            "notes": [{"personal_details": True, "text": t} for t in notes]}


def build_onboarding(today: date) -> dict:
    T = lambda *a, **k: task(today, *a, **k)  # noqa: E731
    c = {}
    c["ONB-5401"] = case(today, "ONB-5401", "EMP-3131", "OFR-5310", "EMP-3050", [
        T("ON-1", 12, "EMP-3131", sent_on=d_ago(today, 15)),
        T("ON-2", 7, HR_OFFICER, category="citizen"),
        T("ON-3", 10, IT),
        T("ON-4"),
        T("ON-5"),
        T("ON-6", 3, "EMP-3050", buddy_id="EMP-3051"),
        T("ON-7", reported=("EMP-3050", 3, "16:20")),
        T("ON-8", 3, PAYROLL)])
    c["ONB-5402"] = case(today, "ONB-5402", "EMP-3132", "OFR-5311", "EMP-3034", [
        T("ON-1", 17, "EMP-3132", sent_on=d_ago(today, 20)),
        T("ON-2", 5, HR_OFFICER, category="work permit, expiry date held"),
        T("ON-3", 18, IT),
        T("ON-4"),
        T("ON-5", 6, "EMP-3034"),
        T("ON-6", 7, "EMP-3034", buddy_id="EMP-3035"),
        T("ON-7", 4, "EMP-3109", booked_for=at(today, -1, "09:00")),
        T("ON-8")], notes=["A health detail the starter gave."])
    c["ONB-5403"] = case(today, "ONB-5403", "EMP-3133", "OFR-5312", "EMP-3028", [
        T("ON-1", 4, "EMP-3133", sent_on=d_ago(today, 8)),
        T("ON-2"),
        T("ON-3", 3, IT),
        T("ON-4"),
        T("ON-5"),
        T("ON-6", 3, "EMP-3028", buddy_id="EMP-3029"),
        T("ON-7"),
        T("ON-8")])
    c["ONB-5404"] = case(today, "ONB-5404", "EMP-3134", "OFR-5313", "EMP-3039", [
        T("ON-1", sent_on=d_ago(today, 11), reported=("EMP-3108", 5, "11:00")),
        T("ON-2", 4, HR_OFFICER, category="citizen"),
        T("ON-3", 6, IT),
        T("ON-4"),
        T("ON-5", 3, "EMP-3039"),
        T("ON-6", 3, "EMP-3039", buddy_id="EMP-3041"),
        T("ON-7"),
        T("ON-8")])
    c["ONB-5405"] = case(today, "ONB-5405", "EMP-3135", "OFR-5314", "EMP-3018", [
        T("ON-1", 12, "EMP-3135", sent_on=d_ago(today, 14)),
        T("ON-2", 3, HR_OFFICER, category="citizen"),
        T("ON-3", 13, IT),
        T("ON-4", 3, IT),
        T("ON-5"),
        T("ON-6", 5, "EMP-3018", buddy_id="EMP-3019"),
        T("ON-7", 4, "EMP-3109", booked_for=at(today, -3, "09:00")),
        T("ON-8", 3, PAYROLL)], rejoining=True, accounts_kept="suspended, not closed")
    c["ONB-5410"] = case(today, "ONB-5410", "EMP-3136", "OFR-5315", "EMP-3036", [
        T("ON-1", 8, "EMP-3136", sent_on=d_ago(today, 12)), T("ON-2"), T("ON-3", 6, IT), T("ON-4"), T("ON-5"),
        T("ON-6"), T("ON-7"), T("ON-8")])
    c["ONB-5411"] = case(today, "ONB-5411", "EMP-3137", "OFR-5316", "EMP-3046", [
        T("ON-1", 30, "EMP-3137", sent_on=d_ago(today, 33)), T("ON-2", 15, HR_OFFICER, category="citizen"),
        T("ON-3", 28, IT), T("ON-4", 10, IT), T("ON-5", 14, "EMP-3046"), T("ON-6", 14, "EMP-3046", buddy_id="EMP-3047"),
        T("ON-7", 12, "EMP-3109", booked_for=at(today, 7, "09:00")), T("ON-8", 12, PAYROLL)])
    return {"pp_onboarding": c}
