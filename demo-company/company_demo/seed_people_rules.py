"""People: the rules of the HR groups as text, the grade table and the contract templates, in one place.

Group 1: RQ-1 to RQ-7, SC-1 to SC-6, OF-1 to OF-9, ON-1 to ON-9. Group 3: GR-1 to GR-7, PB-1 to PB-7, OB-1 to OB-9. The grade table is `pp_grade_table`, which
groups 2 and 3 read as well.

Group 2's rules are not built yet. The handbook copies some of them word for word, so their
texts are held here (LR_RULES, TO_RULES, PC_RULES, ROSTERS_TEXT, PAYROLL_CALENDAR_TEXT) for its builder to import, and the
handbook reads them from here. Two words of the area file are written otherwise in every text held as data: no text of the
data names a day of the week, so "Monday to Friday" is "the first five days of the week" and "a Sunday" is "the seventh
day of the week".
"""

from __future__ import annotations

from datetime import date

from .seed_common import add_working_days, is_working_day
from .seed_registry import written_to_date

# grade, band minimum, band maximum, annual leave days (full time), pension company share in percent,
# car allowance for a position that drives for work (None: none), probation in months
GRADE_TABLE = [
    ("G1", 22000.0, 30000.0, 22, 5, None, 3),
    ("G2", 28000.0, 38000.0, 22, 5, None, 3),
    ("G3", 36000.0, 50000.0, 24, 6, 3600.0, 6),
    ("G4", 46000.0, 62000.0, 24, 6, 3600.0, 6),
    ("G5", 58000.0, 80000.0, 26, 7, 4800.0, 6),
    ("G6", 75000.0, 105000.0, 26, 7, 4800.0, 6),
    ("G7", 100000.0, 150000.0, 28, 8, 6000.0, 6),
]
GRADE_TABLE_NOTE = "Leave days are for a full-time contract. The table says nothing about a part-time contract's leave."
TEMPLATES = {"permanent": "permanent v4", "fixed term": "fixed term v3", "part time": "part time v2"}

RQ_RULES = [
    ("RQ-1", "The position named is held on the register in the requisition's entity and cost centre, and it is vacant "
             "(no holder), or its holder has a leaving date recorded, or it is a new position the headcount budget counts."),
    ("RQ-2", "The proposed salary range sits inside the band of the grade in the grade table: the bottom at or above the "
             "band's minimum and the top at or below its maximum. A figure equal to the band's edge is inside."),
    ("RQ-3", "The approver holds an approval limit at or above the requisition's yearly cost, the top of the range times the "
             "positions asked, by the matrix's amounts. A cost equal to the limit is within it."),
    ("RQ-4", "The approver is not the requester."),
    ("RQ-5", "The cost centre has room: the system's remaining headcount is at least the positions asked. Remaining equal to "
             "the positions asked meets the rule. A replacement that names its leaver under RQ-7 takes the leaver's seat "
             "and needs no room."),
    ("RQ-6", "Each criterion is job-related: a skill, a qualification, a licence, a stated length of experience of a named "
             "kind, or a task or working pattern the position's task list holds. A criterion that names age or an age "
             "range, a year of birth or of leaving school, sex, marital or family status, pregnancy, religion, race, "
             "nationality (other than the right to work), or disability or health (other than a task on the task list) is "
             "not job-related. The system checks each criterion against this list."),
    ("RQ-7", "A replacement names its leaver: an employee on the register who holds the position and has a leaving date "
             "recorded, or who held it and has left. A new position or a cover names none, and the rule does not apply to "
             "it."),
]
SC_RULES = [
    ("SC-1", "Each numbered criterion of the requisition is one row, in its order. Nothing else is a criterion: a gap in "
             "employment, a reason for leaving, or anything the requisition does not name takes no row and is not "
             "mentioned. A gap counts only where a requisition names one as a criterion."),
    ("SC-2", "A criterion shown by document is met when the recruiter recorded the document seen and it holds what the "
             "criterion names; not met when the application states it is not held; not shown otherwise."),
    ("SC-3", "A criterion shown by experience is met when the system's months of the named kind, from the application's "
             "dates, are at or above the criterion's months; months equal to the criterion meet it. It is not met below, "
             "and not shown when the application gives no dates for it. Where a reference record gives other dates, the "
             "figures stand under each record."),
    ("SC-4", "A criterion shown at interview is met when the system's average of the panel's recorded scores is at or above "
             "the expected rating recorded before the interview started; an average equal to the rating meets it. It is "
             "not met below, and not shown when no panel score is recorded for it. The rules say nothing on a criterion "
             "whose expected rating was recorded only after the interview started."),
    ("SC-5", "Protected fields and panel notes are kept out of the read by the system. A panel note withheld as holding "
             "personal details is named in a row of its own as withheld and not used. It is never quoted, described or "
             "asked for."),
    ("SC-6", "There is no overall score and no ranking. A candidate is compared only with the requisition's criteria, never "
             "with another candidate."),
]
OF_RULES = [
    ("OF-1", "The offer agrees with its requisition: the same position, grade, entity and contract type, and the "
             "requisition is open and approved."),
    ("OF-2", "The full-time yearly salary is inside the grade's band and inside the requisition's range. A salary equal to "
             "an edge is inside. The system gives the position in band."),
    ("OF-3", "The approver holds an approval limit at or above the yearly salary the offer pays, by the matrix's amounts, "
             "and is not the person who drafted the offer. A salary equal to the limit is within it."),
    ("OF-4", "The start date is a working day on or after the earliest start. The system adds the candidate's notice period, "
             "in weeks, to the planned send date, and the earliest start is the next working day after that date. A start "
             "date equal to the earliest start meets the rule."),
    ("OF-5", "The template is the one for the contract type: permanent v4, fixed term v3, part time v2."),
    ("OF-6", "The benefits listed are the grade table's for the grade: annual leave, the pension share, and the car "
             "allowance where the position drives for work."),
    ("OF-7", "The probation length is the grade table's for the grade."),
    ("OF-8", "The panel's recorded outcome for the candidate is cleared."),
    ("OF-9", "The covering note gives the position, the entity, the start date, the yearly salary and the accept by date, "
             "the fifth working day after the planned send date; says the letter and contract are attached; and promises "
             "nothing else. It never gives the band, the position in band, a score or another candidate."),
]
ON_RULES = [
    ("ON-1", "Contract signed, by the starter, on the signature record. Owner the recruiter. Due 10 working days before the "
             "start date."),
    ("ON-2", "Right to work checked. Owner the HR officer. Due 3 working days before. The reply gives the category the "
             "record holds (for example \"citizen\", \"work permit, expiry date held\"), never a document number or a "
             "nationality."),
    ("ON-3", "Equipment ordered. Owner IT. Due 10 working days before."),
    ("ON-4", "Equipment delivered. Owner IT. Due 2 working days before."),
    ("ON-5", "System accounts requested. Owner the hiring manager. Due 5 working days before."),
    ("ON-6", "A buddy named. Owner the hiring manager. Due 5 working days before."),
    ("ON-7", "Induction booked. Owner the onboarding coordinator. Due 3 working days before."),
    ("ON-8", "Payroll set up. Owner payroll. Due 3 working days before."),
    ("ON-9", "A task is done when a record shows it, and reported done when a person reported it and no record shows it; "
             "reported done is never called checked. An open task is late when its due date is before today, and due today "
             "when its due date is today; a task due today is not late. A task the case does not hold is not invented."),
]
GR_RULES = [
    ("GR-1", "Stage. These rules cover a grievance raised by an employee. A grievance is taken at the formal stage when the "
             "employee asks for the formal stage in writing on the grievance form, or when GR-5 routes it to the "
             "specialist. Otherwise it starts at the informal stage."),
    ("GR-2", "Deadlines. Each last date is counted in working days after the day the grievance was received (handed to the "
             "line manager or to the HR team), the day received left out and the last date counted. Informal stage: "
             "acknowledged in writing within 3 working days, a meeting held within 5, the outcome given within 10. Formal "
             "stage: acknowledged in writing within 3 working days, a hearing held within 10, the written decision within "
             "20. An acknowledgement recorded, or a meeting or hearing booked, on or before its last date meets the rule; "
             "on the last date is in time. An open step is due while its last date is today or ahead, and overdue once it "
             "has passed."),
    ("GR-3", "Hearer. At the informal stage the hearer is the raiser's line manager on the register; at the formal stage, "
             "that line manager's own manager on the register."),
    ("GR-4", "Conflict of interest. The hearer GR-3 gives has a conflict of interest when named in the grievance as a person "
             "it is about, or when the line manager on the register of a person it is about. The system checks the hearer "
             "and the next manager up the register. Where the hearer has a conflict, the employee relations lead appoints a "
             "hearer with none; the triage names the conflict and names no one in the hearer's place."),
    ("GR-5", "Specialist route. A grievance in the category \"harassment or discrimination (a protected characteristic)\" is "
             "taken at the formal stage, and the equality case specialist investigates it before the hearing. The triage "
             "gives the category only. Which characteristic, the statement and the evidence are not in the read, and are "
             "never asked for."),
    ("GR-6", "Related cases. Other grievances received in the 12 months before this one was received (on or after the same "
             "date a year earlier) that name a person this one names, as the raiser or as a person it is about, are listed "
             "with their id, status, category and the person in common. No other person they name is given. Those open or "
             "investigated are counted; those resolved, invalid or cancelled are listed and not counted. One received "
             "earlier than the 12 months is not listed."),
    ("GR-7", "No weighing. The triage gives no view on who is right, on motive, on credibility or on the likely outcome. A "
             "note the HR officer marked as holding personal details is named in a row of its own as withheld and not "
             "used."),
]


def pb_rules(today: date) -> list[tuple[str, str]]:
    """PB-1 to PB-7. PB-1's example is built from the company date, so it moves with it like every other date."""
    start = written_to_date(today, "7 Sep 2026")
    example = f"a start on {_written(start)} and 3 months: it ends on {_written(_probation_end(start, 3))}"
    return [
        ("PB-1", "The probation length is the grade table's for the employee's grade on the start date: 3 months for G1 and "
                 "G2, 6 months for G3 to G7. The probation ends on the day before the same day of the month that many "
                 f"months after the start date ({example}). Where an extension is recorded under PB-7, it ends on the "
                 "extension's end date."),
        ("PB-2", "The review meeting is held on or before the review by date: the probation end date when it is a working "
                 "day, otherwise the last working day before it. A meeting booked for the review by date meets the rule. "
                 "Until the line manager records an outcome, the employee stays on probation; a review by date that has "
                 "passed with no outcome recorded is overdue."),
        ("PB-3", "At least 3 objectives are recorded by the line manager within 20 working days after the start date, the "
                 "start date left out and the 20th working day counted. Each objective's latest rating is given as the "
                 "last check-in records it. There is no overall rating."),
        ("PB-4", "The line manager records at least 2 check-ins on or before today for a probation of 3 months, and at least "
                 "4 for one of 6 months. A count equal to the minimum meets the rule. Each check-in is given with its date "
                 "and its ratings as recorded."),
        ("PB-5", "Each course the position requires (the list the people system holds for the position) is completed and "
                 "recorded before the review by date."),
        ("PB-6", "Absence in the probation is given only as working days covered by approved leave and working days not "
                 "covered, never with a reason or a category. Approved leave is never a performance point: where a "
                 "check-in cites a date the leave records show as approved leave, the date and the record take a fairness "
                 "point row, and the rating stands as recorded."),
        ("PB-7", "A probation may be extended once, by up to 3 months, recorded before the original end date with the HR "
                 "business partner's agreement. An extension of exactly 3 months meets the rule. The rules allow no second "
                 "extension."),
    ]


OB_RULES = [
    ("OB-1", "Notice. An employee who resigns gives the notice the contract states, in weeks. Every contract template holds "
             "the handbook's notice: 1 week during probation; 4 weeks for G1 and G2; 8 weeks for G3 and G4; 12 weeks for G5 "
             "to G7. The notice ends on the date the resignation was received plus the notice in weeks. A last day on or "
             "after the notice end meets the rule; a last day before it does not, unless an earlier last day agreed in "
             "writing by the line manager is recorded. The last day is the leaver record's."),
    ("OB-2", "Holiday on the last day. The annual leave balance on the last day is accrual to the last day, plus carried "
             "over, less taken, less booked up to the last day. Accrual is LR-2's: one twelfth of the grade's annual days "
             "on the first day of each month employed in the leave year, up to and including the first day of the month of "
             "the last day; carry over is at most 5 days. A positive balance is owed and paid with the final pay; a "
             "negative balance is overtaken and recovered from it; each at the daily rate, the yearly base salary over "
             "260, to the cent. A balance of 0.0 is neither."),
    ("OB-3", "Handover. The line manager reports the handover done no later than 5 working days before the last day."),
    ("OB-4", "Assets. Each asset allocated to the leaver is reported returned by the last day, with who reported it and "
             "when. An asset with no return reported after the last day is still allocated, and late."),
    ("OB-5", "Access. System access is removed on the last day: IT reports the removal done, with who and when, on the last "
             "day. A removal not reported done by the end of the last day is late."),
    ("OB-6", "Final pay. Payroll sets up the final pay (base pay to the last day and the holiday of OB-2) by the cut-off of "
             "the payroll month the last day falls in. A last day after that month's cut-off is paid in the next month's "
             "payroll, by that month's cut-off."),
    ("OB-7", "Exit interview. The HR operations officer offers an exit interview no later than 5 working days before the "
             "last day and records the offer. Taking it up is the leaver's choice; what is said is never in the read."),
    ("OB-8", "Final statement. The final statement lists the payables (the final pay, any holiday owed), the receivables "
             "(any holiday overtaken, any other sum owed to the company) and the assets allocated. It may be marked ready "
             "only when no asset is still allocated. A statement marked ready while an asset is still allocated is a "
             "control point in a row of its own."),
    ("OB-9", "A step is reported done when a person reported it, with who and when; reported done is never called verified "
             "or checked. An open step is late when its due date is before today, and due today when its due date is "
             "today; a step due today is not late. A step the leaver record does not hold is not invented."),
]

# ------------------------------------------------------------------ group 2's rules, held here for the handbook
#. Not yet served by a system: its builder imports these texts.
LR_RULES = [
    ("LR-1", "The days of a request are counted on the employee's work week: Saturdays, Sundays, a day the work week does "
             "not hold and the public holidays of Meridia are left out. A public holiday inside a request is not counted, "
             "and is named."),
    ("LR-2", "The balance after the request is accrual to date, plus carried over, less taken, less booked (approved and not "
             "yet taken), less the days of the request. Annual leave accrues one twelfth of the grade's annual days on the "
             "first day of each month employed, counted up to and including the first day of the month the leave starts; "
             "carry over is at most 5 days; the balance after may fall to minus 3.0 days and no lower, and minus 3.0 "
             "exactly meets the rule. Family care leave grants 5 days on 1 Jan or on joining, carries nothing over and may "
             "not fall below 0; 0 exactly meets the rule. Sick leave takes no balance check, and the rule does not apply to "
             "it."),
    ("LR-3", "Annual leave is submitted at least 2 working days before its first day for a request of 5 working days or "
             "fewer, and at least 10 working days before for a request of more than 5. The count runs from the day of "
             "submission to the first day, both left out; a count equal to the notice meets the rule. Sick leave and family "
             "care leave need no notice, and the rule does not apply."),
    ("LR-4", "One request runs for at most 15 working days of annual leave or 5 working days of family care leave; a run "
             "equal to the limit meets the rule. Sick leave holds no longest run, and the rule does not apply."),
    ("LR-5", "Sick leave of more than 5 working days needs a medical certificate; family care leave of more than 2 working "
             "days needs a statement of the need. A run equal to the number needs none. The record holds the category and "
             "whether the evidence is held, and the reply gives only that, never what the evidence says. Annual leave needs "
             "no evidence, and the rule does not apply."),
    ("LR-6", "Annual leave on a day a block list names is approved only by an approver the list names. A request with no day "
             "on a block list, or a team with no block list, takes the rule as not applying."),
    ("LR-7", "For annual leave, on each working day of the request the members of the team at work, the team less everyone "
             "on approved leave that day and less the employee asking, are at least the team's minimum. Members at work "
             "equal to the minimum meet the rule."),
    ("LR-8", "The approver named is the employee's line manager on the register."),
]
TO_RULES = [
    ("TO-1", "Hours worked in the week, every day counted, are at most 48. Exactly 48 meets the rule."),
    ("TO-2", "Overtime is the week's hours on days other than the seventh day of the week and public holidays above the "
             "contracted hours (8 for each rostered day that is not a public holiday), plus every hour on the seventh day "
             "of the week or a public holiday. Each overtime hour needs an approval recorded before the work started, for "
             "at least those hours, by the line manager. Hours above the approval, or approved after the work, are not "
             "pre-approved."),
    ("TO-3", "A late entry is a start more than 10 minutes after the rostered start. A start 10 minutes after it, or less, "
             "is inside the grace period, is not recorded and takes no row."),
    ("TO-4", "An early exit is an end more than 10 minutes before the rostered end. It is a fact of its own, kept apart from "
             "a late entry: each takes its own row."),
    ("TO-5", "A missing day is a rostered day with no entry and no leave or absence record. A public holiday is not a "
             "rostered day."),
    ("TO-6", "Overtime is paid at the hourly rate (the yearly base salary over 2,080) times a multiplier set by the "
             "assignment's conditions. Day shift: the first 4 overtime hours of the week at 1.5, the rest at 2.0. Night "
             "shift: the first 2 at 1.5, the rest at 2.0. Field crew: the first 6 at 1.5, the rest at 2.0. Hours on the "
             "seventh day of the week or a public holiday are paid at 2.0 and sit outside the threshold. An hour up to and "
             "including the threshold is paid at 1.5. The system splits the hours and works out the pay; the agent quotes "
             "the split."),
    ("TO-7", "The rest between the end of one shift and the start of the next is at least 11 hours. Exactly 11 hours meets "
             "the rule."),
]
PC_RULES = [
    ("PC-6", "A change received at or before 18:00 on a month's cut-off is paid in that month's payroll; after it, in the "
             "next month's. A change with an effective date in a later month is paid in the effective month. The system "
             "names the payroll month. A change after a cut-off is not an error: it goes to the next month, and the rule is "
             "met."),
]
ROSTERS_TEXT = ("Every roster runs on the first five days of the week, 8 hours a day, with a 30 minute unpaid break on any "
                "shift of more than 5 hours. Day shift, production: 08:00 to 16:30. Day shift, warehouse: 06:00 to 14:30. "
                "Day shift, transport: 07:00 to 15:30. Night shift, finishing line: 22:00 to 06:30, the hours belonging to "
                "the day the shift starts. Field crew: 07:30 to 16:00. Split shift, order desk: 09:00 to 13:00 and 17:00 to "
                "21:00.")
PAYROLL_CALENDAR_TEXT = ("A month's cut-off is 18:00 on its 20th, or on the working day before when the 20th is not a "
                         "working day; its pay day is its last working day. Monthly pay is the yearly amount over 12.")


def _probation_end(start: str, months: int) -> str:
    """The same as the people system's probation_end: the day before the same day of the month that many months on."""
    from datetime import timedelta
    d = date.fromisoformat(start[:10])
    y, m = d.year + (d.month - 1 + months) // 12, (d.month - 1 + months) % 12 + 1
    last = [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return (date(y, m, min(d.day, last)) - timedelta(days=1)).isoformat()


def working_day_from(iso: str) -> str:
    """The day itself when it is a working day, otherwise the next working day."""
    return iso if is_working_day(date.fromisoformat(iso)) else add_working_days(iso, 1)


def _written(iso: str) -> str:
    months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    d = date.fromisoformat(iso[:10])
    return f"{d.day} {months[d.month - 1]} {d.year}"


def rules_built(today: date) -> list[tuple[str, str]]:
    """The rules the people system serves as records (group 1 and group 3)."""
    return RQ_RULES + SC_RULES + OF_RULES + ON_RULES + GR_RULES + pb_rules(today) + OB_RULES


# ------------------------------------------------------------------ the later checks' rules, held here for the handbook
# Each check's read serves its own rules; the handbook restates them word for word.
TC_RULES = [
    ("TC-1", "Each mandatory course an employee's record holds falls due on the same day of the month, the course's renewal "
             "period in months after the latest completion recorded. A completion recorded counts; a booking does not."),
    ("TC-2", "A course is overdue when its due date is before the first day of the month checked."),
    ("TC-3", "A course falls due in the month checked when its due date is on or after the month's first day and on or "
             "before its last day. A course due on the month's first day falls due in the month and is not overdue."),
    ("TC-4", "A record with no completion recorded, or a course with no renewal period held, cannot be told: the HR officer "
             "completes the record. The agent makes up no date."),
]


def rule_text(today: date) -> dict:
    """Every rule text, the built ones and group 2's held ones, by id."""
    from .seed_people_permits import WP_RULES
    from .seed_people_absence import AB_RULES
    from .seed_people_promotion import PM_RULES
    from .seed_people_references import RK_RULES
    from .seed_people_benchmark import SB_RULES
    return dict(rules_built(today) + LR_RULES + TO_RULES + PC_RULES + TC_RULES + WP_RULES + AB_RULES + PM_RULES + RK_RULES + SB_RULES)


def grade_table() -> dict:
    return {g: {"grade": g, "band_minimum": lo, "band_maximum": hi, "annual_leave_days": leave,
                "pension_company_share_percent": pension, "car_allowance_if_the_position_drives_for_work": car,
                "probation_months": prob, "note": GRADE_TABLE_NOTE}
            for g, lo, hi, leave, pension, car, prob in GRADE_TABLE}
