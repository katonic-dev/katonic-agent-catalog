"""People, part 5 (HR group 2, hr/spec/02-pay-and-time.md): leave requests with the leave types, the teams, the block list
and the leave records (Leave Request Check, LR-1 to LR-8), and time sheets with the rosters (Timesheet and Overtime
Exceptions, TO-1 to TO-7).

Cases: LV-5501 to LV-5505; TS-5601 to TS-5607 (week of 23 Nov 2026), TS-5615 and TS-5616 (week of 16 Nov 2026), TS-5617
(week of 9 Nov 2026). Plain: LV-5510 to LV-5515, TS-5620 to TS-5634. Arrivals: LV-5570 upward.

The rule texts, the rosters' text and the grade table come from seed_people_rules, where the handbook reads them too. The
overtime approvals, the overtime conditions and the payslips the time sheet read uses are the payroll system's
(seed_payroll). A roster and a work week are held as fixed fields: the days of the week as numbers, 1 the first day of the
week and 7 the seventh. No text of the data names a day of the week.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago
from .seed_payroll import first_of, last_of
from .seed_people_rules import LR_RULES, TO_RULES
from .seed_registry import written_to_date

FIRST_FIVE = [1, 2, 3, 4, 5]

# ------------------------------------------------------------------ leave types, teams, block list, rosters
LEAVE_TYPES = {
    "annual leave": {
        "balance": "the grade's days, accrued monthly; carry over at most 5 days; may fall to minus 3.0 days",
        "notice": "2 working days for 5 days or fewer; 10 working days for more than 5",
        "longest_run": "15 working days", "evidence": "none", "block_days_and_team_cover": "apply",
        "balance_checked": True, "carry_over_at_most": 5.0, "lowest_balance_after": -3.0, "notice_working_days_short": 2,
        "notice_working_days_long": 10, "short_request_up_to_working_days": 5, "longest_run_working_days": 15,
        "evidence_needed_above_working_days": None, "evidence_kind": None, "block_days_and_team_cover_apply": True},
    "sick leave": {
        "balance": "no balance check", "notice": "none", "longest_run": "none in the type",
        "evidence": "a medical certificate for more than 5 working days", "block_days_and_team_cover": "do not apply",
        "balance_checked": False, "carry_over_at_most": None, "lowest_balance_after": None,
        "notice_working_days_short": None, "notice_working_days_long": None, "short_request_up_to_working_days": None,
        "longest_run_working_days": None, "evidence_needed_above_working_days": 5, "evidence_kind": "a medical certificate",
        "block_days_and_team_cover_apply": False},
    "family care leave": {
        "balance": "5 days a year, granted on 1 Jan or on joining; no carry over; may not fall below 0",
        "notice": "none", "longest_run": "5 working days",
        "evidence": "a statement of the need for more than 2 working days", "block_days_and_team_cover": "do not apply",
        "balance_checked": True, "granted_yearly": 5.0, "carry_over_at_most": 0.0, "lowest_balance_after": 0.0,
        "notice_working_days_short": None, "notice_working_days_long": None, "short_request_up_to_working_days": None,
        "longest_run_working_days": 5, "evidence_needed_above_working_days": 2, "evidence_kind": "a statement of the need",
        "block_days_and_team_cover_apply": False},
}
EVIDENCE_NOTE = "Evidence is recorded as a category only."

# team, cost centre, line manager, members (employee, member from as written or None), minimum at work each working day
TEAMS = [("installation crews", "CC-123", "EMP-3046",
          [("EMP-3047", None), ("EMP-3048", None), ("EMP-3049", None), ("EMP-3137", None), ("EMP-3200", None),
           ("EMP-3201", None)], 4),
         ("packing and returns", "CC-116", "EMP-3034",
          [("EMP-3035", None), ("EMP-3132", "1 Dec 2026"), ("EMP-3202", None), ("EMP-3203", None), ("EMP-3204", None)], 3),
         ("order desk", "CC-122", "EMP-3043",
          [("EMP-3207", None), ("EMP-3208", None), ("EMP-3209", None), ("EMP-3210", None)], 2)]

# roster, conditions in the overtime conditions table (None: none held), the parts of a day (start, end)
ROSTERS = [("day shift, production", "day shift", [("08:00", "16:30")]),
           ("day shift, warehouse", "day shift", [("06:00", "14:30")]),
           ("day shift, transport", "day shift", [("07:00", "15:30")]),
           ("night shift, finishing line", "night shift", [("22:00", "06:30")]),
           ("field crew", "field crew", [("07:30", "16:00")]),
           ("split shift, order desk", None, [("09:00", "13:00"), ("17:00", "21:00")])]


def rosters() -> dict:
    out = {}
    for name, cond, parts in ROSTERS:
        out[name] = {"name": name, "days_of_the_week": list(FIRST_FIVE), "hours_a_day": 8, "parts": [
            {"start": a, "end": b} for a, b in parts], "unpaid_break_minutes": 30,
            "break_on_a_part_longer_than_hours": 5, "overtime_conditions": cond,
            "hours_belong_to": "the day the shift starts" if parts[0][1] < parts[0][0] else "the day worked"}
    return out


# ------------------------------------------------------------------ leave requests
# case requests: id, employee, type, first and last day (days counted from the company date, negative ahead), submitted
# (day, clock), approver named, evidence (category, held) or None, notes marked as holding personal details
LEAVE_CASES = [
    ("LV-5501", "EMP-3048", "annual leave", -14, -23, (5, "10:20"), "EMP-3046", None, []),
    ("LV-5502", "EMP-3035", "annual leave", -16, -22, (0, "07:50"), "EMP-3034", None, []),
    ("LV-5503", "EMP-3051", "sick leave", 18, 11, (10, "08:05"), "EMP-3050", ("sick leave, certificate not held", False),
     ["A health detail given on return, marked by the HR officer as holding personal details."]),
    ("LV-5504", "EMP-3055", "family care leave", -2, -4, (0, "09:05"), "EMP-3054", ("care of a dependant", False), []),
    ("LV-5505", "EMP-3207", "annual leave", -21, -23, (4, "14:40"), "EMP-3043", None, []),
]
# approved plain requests: id, employee, type, first day, last day, approved by, approved (day, clock)
LEAVE_PLAIN = [
    ("LV-5510", "EMP-3208", "annual leave", 47, 45, "EMP-3043", (60, "11:00")),
    ("LV-5511", "EMP-3210", "annual leave", 40, 38, "EMP-3043", (55, "15:30")),
    ("LV-5512", "EMP-3048", "annual leave", -2, -4, "EMP-3046", (20, "09:40")),
    ("LV-5513", "EMP-3200", "annual leave", -21, -22, "EMP-3046", (12, "14:15")),
    ("LV-5514", "EMP-3202", "annual leave", -17, -18, "EMP-3033", (9, "10:00")),
    ("LV-5515", "EMP-3203", "annual leave", -18, -18, "EMP-3033", (8, "16:45")),
]
# leave year of each employee a case reads: employee, carried over into the year, annual leave taken, family care taken
LEAVE_YEARS = [("EMP-3048", 2.0, 17.0, 0.0), ("EMP-3035", 0.0, 12.0, 0.0), ("EMP-3207", 0.0, 9.0, 0.0),
               ("EMP-3055", 1.0, 14.0, 1.0), ("EMP-3051", 3.0, 11.0, 0.0), ("EMP-3200", 0.0, 15.0, 0.0),
               ("EMP-3202", 0.0, 10.0, 0.0), ("EMP-3203", 1.0, 13.0, 0.0), ("EMP-3208", 0.0, 8.0, 0.0),
               ("EMP-3210", 2.0, 12.0, 0.0),
               # the employees of the leave-request arrivals, so an arrival reads a leave year
               ("EMP-3047", 0.0, 10.0, 0.0), ("EMP-3204", 1.0, 9.0, 0.0), ("EMP-3209", 0.0, 12.0, 0.0), ("EMP-3049", 0.0, 8.0, 0.0)]


def leave_request(today, lid, emp, kind, first, last, submitted, approver, evidence=None, notes=(), state="submitted",
                  approved=None) -> dict:
    return {"id": lid, "employee_id": emp, "leave_type": kind, "first_day": d_ago(today, first),
            "last_day": d_ago(today, last), "submitted_at": at(today, *submitted), "approver_named_id": approver,
            "state": state, "approved_by": approver if state == "approved" else None,
            "approved_at": at(today, *approved) if approved else None,
            "evidence": {"category": evidence[0], "held": evidence[1]} if evidence else None,
            "notes": [{"personal_details": True, "text": t} for t in notes]}


def leave(today) -> tuple[dict, dict]:
    reqs = {}
    for lid, emp, kind, first, last, sub, approver, evidence, notes in LEAVE_CASES:
        reqs[lid] = leave_request(today, lid, emp, kind, first, last, sub, approver, evidence, notes)
    for lid, emp, kind, first, last, by, approved in LEAVE_PLAIN:
        sub = (approved[0] + 2, "09:00")
        reqs[lid] = leave_request(today, lid, emp, kind, first, last, sub, by, state="approved", approved=approved)
    year = int(d_ago(today, -14)[:4])
    years = {f"LB-{emp}-{year}": {"id": f"LB-{emp}-{year}", "employee_id": emp, "year": year, "carried_over": carried,
                                  "taken": taken, "family_care_granted": 5.0, "family_care_taken": family,
                                  "carried_over_from": f"the leave record of {year - 1}",
                                  "taken_from": f"approved leave taken in {year}, as the leave record holds it"}
             for emp, carried, taken, family in LEAVE_YEARS}
    return reqs, years


# ------------------------------------------------------------------ time sheets
# The Monday of each week, as days before the company date: 23 Nov 2026 is day 7, 16 Nov day 14, 9 Nov day 21, 2 Nov day 28.
WEEKS = {"23 Nov": 7, "16 Nov": 14, "9 Nov": 21, "2 Nov": 28}


def entry(today, monday: int, i: int, start: str, end: str) -> dict:
    """One day's times as entered: day i of the week (0 the first day). An end before the start is on the next day."""
    ago = monday - i
    return {"date": d_ago(today, ago), "start": at(today, ago, start),
            "end": at(today, ago - 1 if end < start else ago, end)}


def split_entry(today, monday: int, i: int, parts) -> dict:
    ago = monday - i
    return {"date": d_ago(today, ago), "parts": [{"start": at(today, ago, a), "end": at(today, ago, b)} for a, b in parts]}


def sheet(today, tid, emp, roster, monday, days, second=None, notes=()) -> dict:
    return {"id": tid, "employee_id": emp, "roster": roster, "week_start": d_ago(today, monday),
            "week_end": d_ago(today, monday - 6), "state": "closed", "closed_at": at(today, monday - 7, "07:00"),
            "days": days, "second_records": second or [],
            "notes": [{"personal_details": True, "day": n[0], "text": n[1]} for n in notes]}


def as_rostered(today, monday, roster, skip=()) -> list:
    parts = dict((r[0], r[2]) for r in ROSTERS)[roster]
    if len(parts) > 1:
        return [split_entry(today, monday, i, parts) for i in range(5) if i not in skip]
    return [entry(today, monday, i, *parts[0]) for i in range(5) if i not in skip]


def time_sheets(today) -> dict:
    A, B, C, D = WEEKS["23 Nov"], WEEKS["16 Nov"], WEEKS["9 Nov"], WEEKS["2 Nov"]
    E = lambda m, i, s, e: entry(today, m, i, s, e)  # noqa: E731
    out = {}

    def add(*args, **kw):
        s = sheet(today, *args, **kw)
        out[s["id"]] = s

    add("TS-5601", "EMP-3026", "day shift, production", A,
        [E(A, 0, "08:10", "16:40")] + [E(A, i, "08:00", "16:30") for i in range(1, 5)] + [E(A, 5, "08:00", "12:00")])
    add("TS-5602", "EMP-3027", "night shift, finishing line", A,
        [E(A, i, "22:00", "06:30") for i in range(5)] + [E(A, 5, "14:00", "18:00")])
    add("TS-5603", "EMP-3035", "day shift, warehouse", A, [E(A, i, "06:00", "16:30") for i in range(5)])
    add("TS-5604", "EMP-3051", "field crew", A,
        [E(A, 0, "07:30", "16:00"), E(A, 1, "07:52", "16:00"), E(A, 2, "07:30", "16:00"), E(A, 3, "07:30", "15:20"),
         E(A, 4, "07:30", "16:00")],
        notes=[(d_ago(today, A - 3), "A health detail, marked by the HR officer as holding personal details.")])
    add("TS-5605", "EMP-3053", "field crew", A, [E(A, i, "07:30", "16:00") for i in (0, 1, 3, 4)])
    thursday = E(A, 3, "07:00", "17:00")
    add("TS-5606", "EMP-3037", "day shift, transport", A,
        [E(A, i, "07:00", "15:30") for i in (0, 1, 2)] + [E(A, 3, "07:00", "19:00"), E(A, 4, "07:00", "15:30")],
        second=[{"record": "the depot's sign-out record", **thursday}])
    add("TS-5607", "EMP-3044", "split shift, order desk", A,
        as_rostered(today, A, "split shift, order desk") + [split_entry(today, A, 5, [("09:00", "13:00")])])
    for tid, emp, roster in (("TS-5620", "EMP-3240", "day shift, production"), ("TS-5621", "EMP-3038", "day shift, transport"),
                             ("TS-5622", "EMP-3204", "day shift, warehouse"), ("TS-5623", "EMP-3241", "field crew"),
                             ("TS-5624", "EMP-3208", "split shift, order desk")):
        add(tid, emp, roster, A, as_rostered(today, A, roster))
    # week of 16 Nov 2026: the first day is Charter Day
    add("TS-5615", "EMP-3051", "field crew", B, [E(B, 3, "07:30", "16:00"), E(B, 4, "07:30", "16:00")])
    add("TS-5616", "EMP-3026", "day shift, production", B, [E(B, i, "08:00", "16:30") for i in range(5)])
    for tid, emp, roster in (("TS-5625", "EMP-3240", "day shift, production"), ("TS-5626", "EMP-3038", "day shift, transport"),
                             ("TS-5627", "EMP-3204", "day shift, warehouse"), ("TS-5628", "EMP-3241", "field crew"),
                             ("TS-5629", "EMP-3208", "split shift, order desk")):
        add(tid, emp, roster, B, as_rostered(today, B, roster, skip=(0,)))
    # week of 9 Nov 2026
    add("TS-5617", "EMP-3053", "field crew", C, [E(C, i, "07:30", "18:00") for i in range(4)] + [E(C, 4, "07:30", "16:00")])
    for tid, emp, roster in (("TS-5630", "EMP-3240", "day shift, production"), ("TS-5631", "EMP-3038", "day shift, transport")):
        add(tid, emp, roster, C, as_rostered(today, C, roster))
    # week of 2 Nov 2026
    for tid, emp, roster in (("TS-5632", "EMP-3240", "day shift, production"), ("TS-5633", "EMP-3038", "day shift, transport"),
                             ("TS-5634", "EMP-3204", "day shift, warehouse")):
        add(tid, emp, roster, D, as_rostered(today, D, roster))
    return out


# ------------------------------------------------------------------ the facts beside the register
def employee_facts(today) -> dict:
    W = lambda s: written_to_date(today, s)  # noqa: E731
    rows = {
        "EMP-3207": {"contract": "part time", "work_week_days": [1, 2, 3]},
        "EMP-3216": {"positions_held": [
            {"title": "account manager", "from": None, "to": W("15 May 2026")},
            {"title": "sales operations analyst", "position_id": "POS-2216", "from": W("16 May 2026"), "to": None}]},
        "EMP-3217": {"leave_category": "long-term leave", "leave_from": W("1 Aug 2026"), "leave_to": W("31 Aug 2026")},
    }
    return {f"EF-{e}": {"employee_id": e, **v} for e, v in rows.items()}


def build_time(today: date) -> dict:
    W = lambda s: written_to_date(today, s)  # noqa: E731
    reqs, years = leave(today)
    teams = {name: {"name": name, "cost_centre_id": cc, "line_manager_id": mgr, "minimum_at_work": minimum,
                    "members": [{"employee_id": e, "member_from": W(f) if f else None} for e, f in members]}
             for name, cc, mgr, members, minimum in TEAMS}
    blocks = {"Ferry Row warehouse year-end stock count": {
        "name": "Ferry Row warehouse year-end stock count", "department_id": "DEP-18",
        "cost_centre_ids": ["CC-115", "CC-116"], "first_day": d_ago(today, -14), "last_day": d_ago(today, -18),
        "reason": "the year-end stock count", "approver_ids": ["EMP-3033"]}}
    return {"pp_leave_types": {k: {"leave_type": k, **v, "evidence_note": EVIDENCE_NOTE} for k, v in LEAVE_TYPES.items()},
            "pp_teams": teams, "pp_block_lists": blocks, "pp_rosters": rosters(),
            "pp_leave_requests": reqs, "pp_leave_records": years, "pp_time_sheets": time_sheets(today),
            "pp_leave_and_time_rules": {rid: {"id": rid, "text": text} for rid, text in LR_RULES + TO_RULES},
            "pp_employee_facts": employee_facts(today), "pp_pay_records": pay_records(today), "pp_time_sheet_reviews": {}}


# ------------------------------------------------------------------ the records behind a pay change's reason
def pay_records(today) -> dict:
    """Review records, the promotion record, assignments, approvals and an advance request, each with the dates and
    amounts it gives. A month is counted from the company's month (0 the company's month)."""
    F = lambda k: first_of(today, k)  # noqa: E731
    rows = [
        ("RVW-6101", "review record", "EMP-3040", {"new_base_salary": 57600.0, "effective_date": F(-1),
                                                     "approved_by": "EMP-3039", "approved_at": at(today, 12, "15:40")}),
        ("RVW-6102", "review record", "EMP-3033", {"new_base_salary": 82000.0, "effective_date": F(2),
                                                     "approved_by": "EMP-3032", "approved_at": at(today, 5, "11:00")}),
        ("ASG-6103", "assignment", "EMP-3027", {"assignment": "night shift, finishing line", "from": F(0),
                                                  "to": last_of(today, 2)}),
        ("PRM-6104", "promotion record", "EMP-3034", {"from_grade": "G3", "to_grade": "G4", "new_base_salary": 52000.0,
                                                        "effective_date": F(1), "approved_by": "EMP-3033",
                                                        "approved_at": at(today, 17, "10:30")}),
        ("ADR-6105", "advance request", "EMP-3052", {"category": "family circumstances", "amount": 1500.0,
                                                       "received_at": at(today, 0, "09:10")}),
        ("RVW-6110", "review record", "EMP-3010", {"new_base_salary": 52000.0, "effective_date": F(-7),
                                                     "approved_by": "EMP-3002"}),
        ("ASG-6111", "assignment", "EMP-3047", {"assignment": "drives for work", "from": F(-5), "to": None}),
        ("APR-6112", "approval", "EMP-3021", {"amount": 1000.0, "payroll_month": F(-4)[:7], "approved_by": "EMP-3020"}),
        ("RVW-6113", "review record", "EMP-3029", {"new_base_salary": 31500.0, "effective_date": F(-7),
                                                     "approved_by": "EMP-3028"}),
        ("APR-6114", "approval", "EMP-3057", {"amount": 750.0, "payroll_month": F(-2)[:7], "approved_by": "EMP-3060"}),
        ("RVW-6115", "review record", "EMP-3042", {"new_base_salary": 30500.0, "effective_date": F(-7),
                                                     "approved_by": "EMP-3039"}),
    ]
    return {rid: {"id": rid, "kind": kind, "employee_id": emp, **facts} for rid, kind, emp, facts in rows}


# ------------------------------------------------------------------ arrivals
LEAVE_ARRIVALS = [("EMP-3047", "annual leave", -28, -30, "EMP-3046"), ("EMP-3204", "family care leave", -29, -29, "EMP-3034"),
                  ("EMP-3209", "annual leave", -29, -31, "EMP-3043"), ("EMP-3049", "annual leave", -30, -31, "EMP-3046")]


def leave_request_submitted(store, n: int):
    today = store.settings.company_today
    book = store.data.setdefault("pp_leave_requests", {})
    emp, kind, first, last, approver = LEAVE_ARRIVALS[n % len(LEAVE_ARRIVALS)]
    lid = store.next_free("leave request", 5570, book, lambda k: f"LV-{k}")
    book[lid] = leave_request(today, lid, emp, kind, first, last, (0, f"{10 + n % 6:02d}:15"), approver)
    return lid, f"A leave request was submitted: {lid} by {emp}. Check leave request {lid}."


EVENTS = {"leave-request-submitted": leave_request_submitted}
