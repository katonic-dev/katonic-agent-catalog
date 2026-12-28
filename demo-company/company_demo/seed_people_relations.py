"""People, part 3: grievances, probation reviews with their objectives and check-ins, the training records, leavers with
their assets, access removals and final statements, and the leave records these read (agents 1 to 3).

Cases: GRV-5801 to GRV-5806, PRB-5701 to PRB-5705, LVR-5901 to LVR-5905. Plain: GRV-5810 to GRV-5812, PRB-5710, LVR-5910.
Arrivals: GRV-5870 and LVR-5970 upward.

The leave records are group 2's set (`pp_leave_requests`, `pp_leave_records`); this part holds only the ones its cases
read: LV-5540 to LV-5543 and the leave year of each leaver. A later builder adds to the same sets. The facts the people
system holds beside the register for group 3's employees are in `pp_employee_facts`; EMP-3214 (group 2's employee) is held
here as well, because LVR-5904 reads its leaving date. A part of a record that no read returns (a grievance's statement and
evidence, a note marked as holding personal details, what a leaver said at an exit interview) is held apart.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago
from .seed_registry import written_to_date

HARASSMENT = "harassment or discrimination (a protected characteristic)"
CATEGORIES = ("pay and conditions", "working hours and rota", "workload", "treatment by a colleague",
              "treatment by a manager", HARASSMENT, "health and safety", "other")
FORM, LOG = "the form handed to the line manager", "the HR team's log"
HR_OPS, IT, PAYROLL_OFFICER = "EMP-3266", "EMP-3019", "EMP-3211"


# ------------------------------------------------------------------ grievances
def grievance(today, gid, raiser, category, about, formal, receipts, summary, ack=None, meeting=None, outcome=None,
              status="open", notes=()):
    return {"id": gid, "raiser_id": raiser, "category": category, "about_ids": list(about),
            "formal_stage_asked_in_writing": formal,
            "receipts": [{"record": r, "received_at": at(today, dd, cl)} for r, dd, cl in receipts],
            "summary": summary, "acknowledged_at": at(today, *ack) if ack else None,
            "meeting": ({"kind": meeting[0], "booked_for": at(today, meeting[1], meeting[2]),
                         "booked_at": at(today, meeting[3], meeting[4])} if meeting else None),
            "outcome": {"kind": outcome[0], "recorded_on": d_ago(today, outcome[1])} if outcome else None,
            "status": status,
            "held_apart": {"statement": "The raiser's statement, held apart.", "evidence": [], "witness_accounts": []},
            "notes": [{"personal_details": True, "text": t} for t in notes]}


def grievances(today) -> dict:
    g = {}
    g["GRV-5801"] = grievance(today, "GRV-5801", "EMP-3240", "working hours and rota", [], False,
                              [(FORM, 4, "15:20"), (LOG, 4, "16:05")], "the rota pattern of the press shop",
                              ack=(0, "09:40"), meeting=("meeting", -3, "11:00", 0, "10:10"))
    g["GRV-5802"] = grievance(today, "GRV-5802", "EMP-3241", "treatment by a manager", ["EMP-3050"], False,
                              [(LOG, 3, "10:05")], "how work is allocated in the maintenance crew")
    g["GRV-5803"] = grievance(today, "GRV-5803", "EMP-3242", HARASSMENT, ["EMP-3243"], False, [(LOG, 6, "13:30")],
                              "conduct of a colleague in the sales office", ack=(3, "16:10"),
                              notes=["The characteristic the raiser named."])
    g["GRV-5804"] = grievance(today, "GRV-5804", "EMP-3245", "pay and conditions", [], True,
                              [(FORM, 11, "16:45"), (LOG, 7, "09:10")], "allowances for early starts",
                              ack=(5, "12:00"), meeting=("hearing", -4, "10:00", 5, "12:05"))
    g["GRV-5805"] = grievance(today, "GRV-5805", "EMP-3103", "pay and conditions", [], False, [(LOG, 5, "14:00")],
                              "variable pay for the third quarter")
    g["GRV-5806"] = grievance(today, "GRV-5806", "EMP-3246", "workload", [], True, [(FORM, 18, "11:00")],
                              "the maintenance rota after a vacancy", ack=(17, "09:30"))
    g["GRV-5810"] = grievance(today, "GRV-5810", "EMP-3240", "pay and conditions", [], False, [(FORM, 200, "10:00")],
                              "a shift allowance", ack=(199, "10:00"), meeting=("meeting", 196, "10:00", 199, "11:00"),
                              outcome=("outcome given", 190), status="resolved")
    g["GRV-5811"] = grievance(today, "GRV-5811", "EMP-3244", "treatment by a colleague", ["EMP-3243"], False,
                              [(FORM, 31, "11:00")], "how leads are shared in the sales office", ack=(30, "09:00"),
                              meeting=("meeting", 26, "14:00", 30, "09:30"))
    g["GRV-5812"] = grievance(today, "GRV-5812", "EMP-3242", "treatment by a colleague", ["EMP-3243"], False,
                              [(LOG, 399, "10:00")], "remarks in a team meeting", ack=(398, "10:00"),
                              meeting=("meeting", 394, "10:00", 398, "11:00"), outcome=("outcome given", 380),
                              status="resolved")
    return g


# ------------------------------------------------------------------ probation reviews and training
def review(today, pid, emp, manager, objectives, obj_day, check_ins, meeting=None, extension=None, notes=()):
    return {"id": pid, "employee_id": emp,
            "objectives": [{"number": i + 1, "text": t, "recorded_by": manager, "recorded_on": d_ago(today, obj_day)}
                           for i, t in enumerate(objectives)],
            "check_ins": [{"on": d_ago(today, dd), "recorded_by": manager, "ratings": list(r),
                           "cited_dates": [{"objective": o, "dates": [written_to_date(today, x) for x in ds]}
                                           for o, ds in cites]}
                          for dd, r, cites in check_ins],
            "extension": ({"new_end_date": written_to_date(today, extension[0]), "recorded_by": manager,
                           "recorded_on": d_ago(today, extension[1]), "hr_business_partner_agreed": True,
                           "agreed_by": "EMP-3015"} if extension else None),
            "meeting": {"booked_for": at(today, meeting[0], meeting[1]), "booked_at": at(today, meeting[2], "16:00")}
            if meeting else None,
            "outcome": None, "notes": [{"personal_details": True, "text": t} for t in notes]}


MET3 = ("met", "met", "met")


def probation_reviews(today) -> dict:
    p = {}
    p["PRB-5701"] = review(today, "PRB-5701", "EMP-3250", "EMP-3025",
                           ["Runs the press to the shift's output plan.", "Follows the tool change procedure.",
                            "Keeps the work area safe."], 82,
                           [(54, ("met", "partly met", "met"), []), (24, MET3, [])], meeting=(-3, "10:00", 6))
    p["PRB-5702"] = review(today, "PRB-5702", "EMP-3251", "EMP-3039",
                           ["Enters each order within the service target.", "Keeps the account files up to date.",
                            "Attendance and timekeeping."], 70,
                           [(47, ("met", "partly met", "not met"), [(3, ["1 Oct 2026", "2 Oct 2026"])])])
    p["PRB-5703"] = review(today, "PRB-5703", "EMP-3252", "EMP-3028",
                           ["Runs the incoming inspection plan.", "Writes a test report for each failed batch.",
                            "Keeps the test equipment calibrated."], 152,
                           [(140, MET3, []), (110, MET3, []), (80, MET3, []), (47, MET3, []), (20, MET3, [])],
                           meeting=(-4, "14:00", 5))
    p["PRB-5704"] = review(today, "PRB-5704", "EMP-3253", "EMP-3036",
                           ["Completes each delivery round to the plan.", "Completes the vehicle check each day.",
                            "Keeps the delivery notes complete."], 207,
                           [(189, ("met", "partly met", "met"), []), (160, ("met", "partly met", "met"), []),
                            (101, MET3, []), (40, MET3, [])], extension=("3 Nov 2026", 125))
    p["PRB-5705"] = review(today, "PRB-5705", "EMP-3254", "EMP-3030",
                           ["Carries out planned maintenance to the schedule.", "Records each job in the maintenance log.",
                            "Follows the permit to work procedure."], 168,
                           [(145, MET3, []), (125, MET3, []), (80, MET3, []), (40, MET3, []), (20, MET3, [])],
                           meeting=(-7, "09:30", 4), notes=["A health detail the employee gave."])
    p["PRB-5710"] = review(today, "PRB-5710", "EMP-3255", "EMP-3025",
                           ["Runs the finishing line to the shift's plan.", "Follows the coating procedure.",
                            "Keeps the work area safe."], 72, [(45, MET3, []), (15, MET3, [])], meeting=(-15, "10:00", 3))
    return p


TRAINING = [("EMP-3250", "induction", 82), ("EMP-3250", "manual handling", 75), ("EMP-3251", "induction", 70),
            ("EMP-3252", "induction", 170), ("EMP-3252", "data protection", 150), ("EMP-3253", "induction", 205),
            ("EMP-3253", "manual handling", 200), ("EMP-3254", "induction", 168), ("EMP-3254", "working at height", 150),
            ("EMP-3255", "induction", 74), ("EMP-3255", "manual handling", 70)]
COURSES = {"POS-2250": ["induction", "manual handling"], "POS-2251": ["induction", "data protection"],
           "POS-2252": ["induction", "data protection"], "POS-2253": ["induction", "manual handling"],
           "POS-2254": ["induction", "working at height"], "POS-2255": ["induction", "manual handling"]}

# leave requests the cases read: id, employee, type, first day, last day (as written), approved by
LEAVE = [("LV-5540", "EMP-3250", "annual leave", "19 Oct 2026", "21 Oct 2026", "EMP-3025"),
         ("LV-5541", "EMP-3251", "annual leave", "1 Oct 2026", "2 Oct 2026", "EMP-3039"),
         ("LV-5542", "EMP-3254", "sick leave", "3 Aug 2026", "4 Sep 2026", "EMP-3030"),
         ("LV-5543", "EMP-3101", "annual leave", "14 Dec 2026", "15 Dec 2026", "EMP-3054")]


# ------------------------------------------------------------------ leavers
def leaver(today, lid, emp, reason, receipts, notice, last, grade, salary, assets, access, final_pay, exit_offer,
           handover, statement, earlier=None, fixed_term_end=None, notes=()):
    W = lambda s: written_to_date(today, s)  # noqa: E731
    return {"id": lid, "employee_id": emp, "reason": reason,
            "resignation_receipts": [{"record": r, "received_on": d_ago(today, dd)} for r, dd in receipts],
            "contract_notice_weeks": notice, "last_day": W(last), "earlier_last_day_agreed": earlier,
            "fixed_term_end_date": W(fixed_term_end) if fixed_term_end else None,
            "contract_grade": grade, "base_salary_on_record": float(salary),
            "asset_ids": [f"AST-{lid[4:]}-{i + 1}" for i in range(len(assets))], "access_removal_id": f"ACR-{lid[4:]}",
            "final_statement_id": f"FST-{lid[4:]}",
            "final_pay_setup": {"reported_by": final_pay[0], "reported_at": at(today, final_pay[1], final_pay[2])}
            if final_pay else None,
            "exit_interview_offer": {"offered_by": exit_offer[0], "offered_on": d_ago(today, exit_offer[1])}
            if exit_offer else None,
            "handover": {"reported_by": handover[0], "reported_at": at(today, handover[1], handover[2])} if handover else None,
            "held_apart": {"exit_interview": "What the leaver said, held apart."},
            "notes": [{"personal_details": True, "text": t} for t in notes]}


def assets_of(today, lid, rows):
    out = {}
    for i, (kind, alloc_day, returned) in enumerate(rows):
        aid = f"AST-{lid[4:]}-{i + 1}"
        out[aid] = {"id": aid, "leaver_id": lid, "kind": kind, "allocated_on": d_ago(today, alloc_day),
                    "return_reported": {"by": returned[0], "at": at(today, returned[1], returned[2])} if returned else None}
    return out


def build_leavers(today) -> dict:
    lv, assets, access, statements = {}, {}, {}, {}

    def add(lid, emp, reason, receipts, notice, last, grade, salary, asset_rows, acc, final_pay, exit_offer, handover,
            stmt, **kw):
        lv[lid] = leaver(today, lid, emp, reason, receipts, notice, last, grade, salary, [a[0] for a in asset_rows], acc,
                         final_pay, exit_offer, handover, stmt, **kw)
        assets.update(assets_of(today, lid, asset_rows))
        sched, done = acc
        access[f"ACR-{lid[4:]}"] = {"id": f"ACR-{lid[4:]}", "leaver_id": lid,
                                    "scheduled_for": at(today, sched[0], sched[1]) if sched else None,
                                    "reported_done": {"by": done[0], "at": at(today, done[1], done[2])} if done else None}
        payables, receivables, status, ready = stmt
        statements[f"FST-{lid[4:]}"] = {
            "id": f"FST-{lid[4:]}", "leaver_id": lid, "payables": payables, "receivables": receivables,
            "assets_allocated": [a[0] for a in asset_rows if not a[2]], "status": status,
            "marked_ready": {"by": ready[0], "at": at(today, ready[1], ready[2])} if ready else None,
            "paid_on": d_ago(today, 0) if status == "paid" else None}

    add("LVR-5901", "EMP-3101", "resigned", [("the HR leaver record", 52)], 8, "18 Dec 2026", "G3", 46800,
        [("laptop", 1900, None), ("phone", 900, None), ("badge", 1900, None)], ((-18, "17:30"), None), None,
        (HR_OPS, 3), None, (["the final pay"], [], "unpaid", None))
    add("LVR-5902", "EMP-3260", "resigned", [("the HR leaver record", 66)], 8, "20 Nov 2026", "G4", 54600,
        [("laptop", 1700, (IT, 10, "15:10")), ("phone", 1000, (IT, 10, "15:10")), ("tablet", 400, None)],
        ((10, "17:30"), (IT, 10, "17:40")), (PAYROLL_OFFICER, 10, "16:00"), (HR_OPS, 19), ("EMP-3039", 18, "15:00"),
        (["the final pay"], [], "unpaid", (PAYROLL_OFFICER, 3, "11:20")))
    add("LVR-5903", "EMP-3261", "resigned", [("the HR leaver record", 12)], 4, "27 Nov 2026", "G1", 26000,
        [("badge", 182, ("EMP-3036", 3, "14:30")), ("handheld scanner", 182, None)], ((3, "17:00"), None), None, None,
        ("EMP-3036", 10, "11:00"), (["the final pay"], ["the holiday overtaken"], "unpaid", None),
        notes=["The reason for leaving, with a family detail."])
    add("LVR-5904", "EMP-3214", "resigned", [("the line manager's mail record", 17), ("the HR leaver record", 10)], 8,
        "8 Jan 2027", "G4", 52000, [("laptop", 2510, None), ("phone", 1200, None)], ((-39, "17:30"), None), None, None,
        None, (["the final pay"], [], "unpaid", None))
    add("LVR-5905", "EMP-3262", "end of fixed term", [], 4, "11 Dec 2026", "G1", 24960,
        [("headset", 260, None), ("badge", 264, None)], ((-11, "17:00"), None), None, (HR_OPS, 5), None,
        (["the final pay"], [], "unpaid", None), fixed_term_end="11 Dec 2026")
    add("LVR-5910", "EMP-3103", "resigned", [("the HR leaver record", 96)], 12, "18 Nov 2026", "G5", 70200,
        [("laptop", 2000, ("EMP-3019", 12, "15:00"))], ((12, "17:30"), (IT, 12, "17:35")), (PAYROLL_OFFICER, 15, "10:00"),
        (HR_OPS, 20), ("EMP-3100", 20, "16:00"), (["the final pay", "the holiday owed"], [], "paid", (PAYROLL_OFFICER, 5, "10:00")))
    return {"pp_leavers": lv, "pp_assets": assets, "pp_access_removals": access, "pp_final_statements": statements}


# leave year of each leaver: employee, last day as written (for the year), carried over (or the projection the system
# caps at 5), taken
LEAVE_YEARS = [("EMP-3101", "18 Dec 2026", 3.0, None, 20.0), ("EMP-3260", "20 Nov 2026", 0.0, None, 22.0),
               ("EMP-3261", "27 Nov 2026", 0.0, None, 13.0), ("EMP-3214", "8 Jan 2027", None, 6.0, 0.0),
               ("EMP-3262", "11 Dec 2026", 0.0, None, 12.0), ("EMP-3103", "18 Nov 2026", 0.0, None, 21.0)]


def employee_facts(today) -> dict:
    W = lambda s: written_to_date(today, s)  # noqa: E731
    rows = {
        "EMP-3252": {"first_day_by_contract": W("9 Jun 2026")},
        "EMP-3260": {"leaving_date": W("20 Nov 2026"), "leaving_reason": "resigned"},
        "EMP-3261": {"leaving_date": W("27 Nov 2026"), "leaving_reason": "resigned", "probation_ended_on": W("31 Aug 2026")},
        "EMP-3262": {"leaving_date": W("11 Dec 2026"), "leaving_reason": "end of fixed term",
                     "fixed_term_end_date": W("11 Dec 2026")},
        "EMP-3214": {"leaving_date": W("8 Jan 2027"), "leaving_reason": "resigned"},
    }
    return {f"EF-{e}": {"employee_id": e, **v} for e, v in rows.items()}


def build_relations(today: date) -> dict:
    W = lambda s: written_to_date(today, s)  # noqa: E731
    leave = {lid: {"id": lid, "employee_id": emp, "leave_type": kind, "first_day": W(first), "last_day": W(last),
                   "state": "approved", "approved_by": by} for lid, emp, kind, first, last, by in LEAVE}
    years = {}
    for emp, last, carried, projection, taken in LEAVE_YEARS:
        year = W(last)[:4]
        years[f"LB-{emp}-{year}"] = {"id": f"LB-{emp}-{year}", "employee_id": emp, "year": int(year),
                                     "carried_over": carried, "carried_over_projection": projection, "taken": taken}
    training = {f"TRN-{emp}-{i + 1}": {"id": f"TRN-{emp}-{i + 1}", "employee_id": emp, "course": course,
                                       "completed_on": d_ago(today, day)}
                for i, (emp, course, day) in enumerate(TRAINING)}
    facts = {f"PF-{p}": {"position_id": p, "drives_for_work": False, "tasks": [], "courses_required": list(c)}
             for p, c in COURSES.items()}
    return {"pp_grievances": grievances(today), "pp_probation_reviews": probation_reviews(today), "pp_training": training,
            "pp_leave_requests": leave, "pp_leave_records": years, **build_leavers(today),
            "pp_employee_facts": employee_facts(today), "pp_position_facts": facts}


# ------------------------------------------------------------------ arrivals
GRIEVANCE_ARRIVALS = [("EMP-3047", "working hours and rota", "the rota for weekend call-outs"),
                      ("EMP-3052", "workload", "the number of visits a day"),
                      ("EMP-3053", "health and safety", "the lighting in the van store"),
                      ("EMP-3208", "pay and conditions", "the split shift allowance")]


def grievance_raised(store, n: int):
    today = store.settings.company_today
    book = store.data.setdefault("pp_grievances", {})
    raiser, category, summary = GRIEVANCE_ARRIVALS[n % len(GRIEVANCE_ARRIVALS)]
    gid = store.next_free("grievance", 5870, book, lambda k: f"GRV-{k}")
    book[gid] = grievance(today, gid, raiser, category, [], n % 2 == 1, [(LOG, 0, f"{9 + n % 7:02d}:20")], summary)
    return gid, f"A grievance was raised: {gid} by {raiser}. Triage grievance case {gid}."


LEAVER_ARRIVALS = [("EMP-3049", "G2", 4, "29 Jan 2027", 31200), ("EMP-3209", "G1", 4, "15 Jan 2027", 24440),
                   ("EMP-3220", "G3", 8, "29 Jan 2027", 41600)]


def leaver_recorded(store, n: int):
    today = store.settings.company_today
    d = store.data
    book = d.setdefault("pp_leavers", {})
    leaving = {x["employee_id"] for x in book.values()}
    size = len(LEAVER_ARRIVALS)
    n = next((k for k in range(n, n + size) if LEAVER_ARRIVALS[k % size][0] not in leaving), None)
    if n is None:
        from .common import conflict  # the seed is built before the systems' shared pieces are

        raise conflict("EMP-3049, EMP-3209 and EMP-3220 each hold a leaver record. No resignation was recorded.")
    emp, grade, notice, last, salary = LEAVER_ARRIVALS[n % size]
    lid = store.next_free("leaver", 5970, book, lambda k: f"LVR-{k}")
    book[lid] = leaver(today, lid, emp, "resigned", [("the HR leaver record", 0)], notice, last, grade, salary,
                       ["laptop", "badge"], None, None, None, None, None)
    d.setdefault("pp_assets", {}).update(assets_of(today, lid, [("laptop", 300, None), ("badge", 300, None)]))
    d.setdefault("pp_access_removals", {})[f"ACR-{lid[4:]}"] = {"id": f"ACR-{lid[4:]}", "leaver_id": lid,
                                                                "scheduled_for": None, "reported_done": None}
    d.setdefault("pp_final_statements", {})[f"FST-{lid[4:]}"] = {
        "id": f"FST-{lid[4:]}", "leaver_id": lid, "payables": ["the final pay"], "receivables": [],
        "assets_allocated": ["laptop", "badge"], "status": "unpaid", "marked_ready": None, "paid_on": None}
    year = written_to_date(today, last)[:4]
    # a leave record already held for that year stands as it is
    d.setdefault("pp_leave_records", {}).setdefault(f"LB-{emp}-{year}", {
        "id": f"LB-{emp}-{year}", "employee_id": emp, "year": int(year), "carried_over": None,
        "carried_over_projection": float(2 + n % 3), "taken": 0.0})
    return lid, f"A resignation was recorded: {lid} for {emp}. Check offboarding for leaver {lid}."


EVENTS = {"grievance-raised": grievance_raised, "leaver-recorded": leaver_recorded}
