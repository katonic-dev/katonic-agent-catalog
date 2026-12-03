"""People, part 4: the employee handbook, forty numbered sections HB-1 to HB-40, for Handbook Q&A
(agent 4).

A section that copies a rule of the systems is built from that rule's own text: after the section's words for the
employee, it restates the rules word for word, so the handbook says what the systems apply. HB-5 restates PB-1 to PB-4 and
PB-7 and the probation column of the grade table; HB-6 the rosters and TO-3; HB-7 TO-1, TO-2, TO-6 and TO-7; HB-9 the annual
leave column and LR-1 to LR-4; HB-10 LR-6 to LR-8; HB-12 and HB-13 LR-5; HB-14 EX-2, EX-4, EX-7 and the first words of
EX-5; HB-15 the payroll calendar and PC-6; HB-24 GR-1 to GR-3; HB-25 GR-2 to GR-4; HB-27 GR-5; HB-32 OB-1; HB-33 OB-2 to
OB-5 and OB-7; HB-4 WP-1 to WP-5; HB-12 AB-1 to AB-5; HB-16 PM-1 to PM-6 and SB-1 to SB-5; HB-34 RK-1 to RK-5; HB-35 TC-1 to TC-4; HB-36 the car allowance column; HB-37 the pension column. Group 2's rules (LR-, TO-, PC-6, the rosters and
the payroll calendar) are read from seed_people_rules, where they wait for their builder. HB-18 and HB-19 disagree on
purpose (20 working days against 4 weeks). No section says a day of the week: the working week is "the first five days of
the week", and the rest day "the seventh day of the week".
"""

from __future__ import annotations

from datetime import date

from .seed_payables_expenses import EX_RULES
from .seed_people_rules import GRADE_TABLE, PAYROLL_CALENDAR_TEXT, ROSTERS_TEXT, rule_text

# section -> the rules it restates word for word, in order
COPIES = {
    "HB-5": ["PB-1", "PB-2", "PB-3", "PB-4", "PB-7"], "HB-6": ["TO-3"], "HB-7": ["TO-1", "TO-2", "TO-6", "TO-7"],
    "HB-9": ["LR-1", "LR-2", "LR-3", "LR-4"], "HB-10": ["LR-6", "LR-7", "LR-8"], "HB-12": ["LR-5", "AB-1", "AB-2", "AB-3", "AB-4", "AB-5"], "HB-13": ["LR-5"],
    "HB-14": ["EX-2", "EX-4", "EX-7"], "HB-15": ["PC-6"], "HB-24": ["GR-1", "GR-2", "GR-3"],
    "HB-25": ["GR-2", "GR-3", "GR-4"], "HB-27": ["GR-5"], "HB-32": ["OB-1"],
    "HB-33": ["OB-2", "OB-3", "OB-4", "OB-5", "OB-7"],
    "HB-16": ["PM-1", "PM-2", "PM-3", "PM-4", "PM-5", "PM-6", "SB-1", "SB-2", "SB-3", "SB-4", "SB-5"],
    "HB-34": ["RK-1", "RK-2", "RK-3", "RK-4", "RK-5"],
    "HB-4": ["WP-1", "WP-2", "WP-3", "WP-4", "WP-5"], "HB-35": ["TC-1", "TC-2", "TC-3", "TC-4"],
}
EX5_FIRST_WORDS = "The approver is the claimant's manager in the register"
TITLE_ONLY = None  # every section is written out; none is held by its title only


def grade_column(which: str) -> str:
    if which == "probation":
        return "The grade table, probation: " + "; ".join(f"{g} {p} months" for g, *_, p in GRADE_TABLE) + "."
    if which == "leave":
        return "The grade table, annual leave for a full-time contract: " + "; ".join(
            f"{g} {leave} days" for g, _, _, leave, *_ in GRADE_TABLE) + "."
    if which == "car":
        return "The grade table, car allowance for a position that drives for work: " + "; ".join(
            f"{g} {'none' if car is None else f'USD {car:,.0f} a year'}" for g, _, _, _, _, car, _ in GRADE_TABLE) + "."
    return "The grade table, pension, the company's share: " + "; ".join(
        f"{g} {pension}%" for g, _, _, _, pension, _, _ in GRADE_TABLE) + "."


def restated(rules: dict, section_id: str) -> str:
    ids = COPIES.get(section_id, [])
    return " ".join(f"{rid}: {rules[rid]}" for rid in ids)


def sections(today: date) -> list[tuple[str, str, str]]:
    rules = {**rule_text(today), **dict(EX_RULES)}
    R = lambda sid: restated(rules, sid)  # noqa: E731
    body = [
        ("HB-1", "About this handbook",
         "This handbook explains how working at Tarnwell Group works for every employee of Tarnwell Manufacturing, Tarnwell "
         "Distribution and Tarnwell Services. It explains the rules in general. A question about your own case goes to your "
         "line manager or the HR team (HB-3). Where your contract says something different, your contract applies."),
        ("HB-2", "Who this handbook covers",
         "This handbook covers every employee of the three companies of Tarnwell Group, on a permanent, fixed-term or "
         "part-time contract. It does not cover contractors or agency staff, whose terms are in their own agreements."),
        ("HB-3", "Contacting the HR team",
         "For a question about your own pay, leave, contract or case, speak to your line manager first, or contact the HR "
         "team by email or through the people system. The HR team is open 08:30 to 17:00 on working days and aims to reply "
         "within 2 working days."),
        ("HB-4", "Your contract and your grade",
         "Your contract names your position, your grade and your start date. Grades run from G1 to G7. Each contract is "
         "written from one of three templates: permanent, fixed term or part time. Your line manager and the HR team can "
         "tell you which template your contract uses. Where your right to work rests on a work permit or a visa, the HR "
         "team watches its expiry and starts the renewal with you in good time. The rules this section restates, word for "
         "word: " + R("HB-4")),
        ("HB-5", "Probation",
         "Every new employee starts on probation. Probation lasts 3 months for grades G1 and G2 and 6 months for grades G3 "
         "to G7. It ends on the day before the same day of the month that many months after your start date. Your line "
         "manager sets at least 3 objectives within 20 working days of your start date, and records check-ins with you: at "
         "least 2 during a 3-month probation and at least 4 during a 6-month one. Your review meeting is held on or before "
         "the last working day of your probation. Your line manager may extend your probation once, by up to 3 months, "
         "before it ends and with the HR business partner's agreement. Approved leave never counts against you in a "
         "probation review. Until your line manager records the outcome, you stay on probation. "
         + grade_column("probation") + " The rules this section restates, word for word: " + R("HB-5")),
        ("HB-6", "Working hours",
         "Every roster runs on the first five days of the week, 8 hours a day. A shift of more than 5 hours has a 30 minute "
         "unpaid break. Your roster gives your start and end times. A start up to 10 minutes after your rostered start is "
         "inside the grace period. The rosters: " + ROSTERS_TEXT + " The rules this section restates, word for word: "
         + R("HB-6")),
        ("HB-7", "Overtime",
         "Overtime is the hours you work in a week above your contracted hours (8 for each rostered day that is not a "
         "public holiday), plus every hour on the seventh day of the week or a public holiday. Each overtime hour needs "
         "your line manager's approval, recorded before the work starts. Overtime is paid at your hourly rate, your yearly "
         "base salary divided by 2,080, times a multiplier set by your assignment. Day shift: the first 4 overtime hours of "
         "the week at 1.5, the rest at 2.0. Night shift: the first 2 at 1.5, the rest at 2.0. Field crew: the first 6 at "
         "1.5, the rest at 2.0. Hours on the seventh day of the week or a public holiday are paid at 2.0. You may work at "
         "most 48 hours in a week, and you have at least 11 hours' rest between the end of one shift and the start of the "
         "next. The rules this section restates, word for word: " + R("HB-7")),
        ("HB-8", "Time sheets",
         "Record your start and end times for each day you work in the people system. Your time sheet for a week is closed "
         "at 07:00 at the start of the following week, and your line manager reviews it. Ask your line manager to correct "
         "an entry before it is closed."),
        ("HB-9", "Annual leave",
         "Your annual leave is set by your grade, for a full-time contract: 22 days for G1 and G2, 24 days for G3 and G4, "
         "26 days for G5 and G6, 28 days for G7. It builds up by one twelfth of your yearly days on the first day of each "
         "month you are employed. You may carry over at most 5 days into the next year. Your balance may fall to minus 3.0 "
         "days and no lower; minus 3.0 exactly is allowed. Ask at least 2 working days before the first day for 5 days or "
         "fewer, and at least 10 working days before for more than 5. One request runs for at most 15 working days. "
         "Public holidays inside your leave are not counted. " + grade_column("leave")
         + " The rules this section restates, word for word: " + R("HB-9")),
        ("HB-10", "Block days and team cover",
         "Some teams name block days, such as a year-end stock count, when leave is approved only by the approver the block "
         "list names. On each day of your annual leave, your team keeps at least its minimum number of people at work. "
         "Your line manager decides your leave. The rules this section restates, word for word: " + R("HB-10")),
        ("HB-11", "Public holidays",
         "The public holidays of Meridia are Founding Day (9 Mar), Harbour Day (22 Jun), Lantern Day (12 Oct) and Charter "
         "Day (16 Nov). They are not working days."),
        ("HB-12", "Sick leave and sick pay",
         "Tell your line manager before the start of your shift on the first day you are sick. Sick leave of more than 5 "
         "working days needs a medical certificate; 5 working days or fewer needs none. The people system records only "
         "that you were on sick leave and whether a certificate is held, never what it says. You are paid in full for up to "
         "20 working days of sick leave in any 12 months, and at half pay for up to 40 working days more. The rules this "
         "section restates, word for word: " + R("HB-12")),
        ("HB-13", "Family care leave",
         "You have 5 days of family care leave a year, granted on 1 Jan or when you join, to care for someone who depends "
         "on you. Days you do not use are not carried over. One request runs for at most 5 working days, and needs no "
         "notice. Family care leave of more than 2 working days needs a statement of the need. The people system records "
         "only the category, never who or why. The rules this section restates, word for word: " + R("HB-13")),
        ("HB-14", "Expenses",
         "Expenses are claimed under the company's expense policy, which the finance policy holds; the limits by category "
         "and grade are there, and this handbook does not repeat them. A receipt is needed for every line of USD 25.00 or "
         "more. Each line is submitted within 60 calendar days of its expense date. Mileage in a private car is paid at USD "
         "0.45 a km. Your line manager approves your claim. The rules this section restates, word for word: " + R("HB-14")
         + f" EX-5, its first words: {EX5_FIRST_WORDS}."),
        ("HB-15", "Pay day and payslips",
         "You are paid monthly, one twelfth of your yearly pay, on the last working day of the month. A change to your pay "
         "received by 18:00 on the month's cut-off, the 20th (or the working day before when the 20th is not a working "
         "day), is paid that month; after it, the next month. Your payslip is in the people system. The payroll calendar: "
         + PAYROLL_CALENDAR_TEXT + " The rules this section restates, word for word: " + R("HB-15")),
        ("HB-16", "Pay reviews",
         "Pay is reviewed once a year. Your line manager proposes any change, the approver the approval matrix names "
         "approves it, and payroll applies it. A new base salary stays inside the band of your grade. A promotion to the "
         "next grade is nominated by your line manager and decided by the promotion panel. The rules this section restates, "
         "word for word: " + R("HB-16")),
        ("HB-17", "Variable pay",
         "Some positions take part in a variable pay plan, which the plan's own terms set out for each year. Your line "
         "manager tells you whether your position is in a plan. A result is checked against the plan before it is paid."),
        ("HB-18", "Flexible working requests",
         "You can ask to change when or where you work, once in any 12 months. Send the request in writing to your line "
         "manager, saying what you would like to change and from when. Your line manager meets you to talk it over and "
         "gives you a written decision within 20 working days of receiving the request."),
        ("HB-19", "Part-time working",
         "You can ask to work part time, under the flexible working request (HB-18). Your line manager replies in writing "
         "within 4 weeks of receiving the request. A part-time contract states your working days."),
        ("HB-20", "Working from home",
         "Some positions can be worked from home on some days, where the work allows it. Your line manager agrees the days "
         "with you. Keep company information safe at home as you would at work (HB-30)."),
        ("HB-21", "Code of conduct",
         "Treat colleagues, customers and suppliers with respect. Do not accept a gift or hospitality worth more than USD 50 "
         "without your line manager's agreement. Declare any interest that could conflict with your work. Keep company "
         "information confidential, during your employment and after it. Breaking the code may lead to the disciplinary "
         "procedure (HB-26)."),
        ("HB-22", "Gifts and hospitality",
         "Record every gift or hospitality you are offered by a customer or supplier in the people system, whether you "
         "accept it or not. The limit for accepting one without your line manager's agreement is in HB-21."),
        ("HB-23", "Conflicts of interest",
         "Declare to your line manager any interest that could conflict with your work, such as a link with a supplier or "
         "a customer. The declaration is recorded in the people system, and your line manager decides what follows."),
        ("HB-24", "Raising a grievance",
         "If you have a problem at work that talking it over has not settled, you can raise a grievance on the grievance "
         "form, with your line manager or the HR team. It starts at the informal stage: your line manager hears it, "
         "acknowledges it in writing within 3 working days, meets you within 5 working days and gives you the outcome "
         "within 10 working days. You can ask for the formal stage in writing on the form. The rules this section "
         "restates, word for word: " + R("HB-24")),
        ("HB-25", "The formal stage",
         "At the formal stage your line manager's own manager hears your grievance. You get a written acknowledgement within "
         "3 working days, a hearing within 10 working days and a written decision within 20 working days. A person your "
         "grievance is about, or the line manager of that person, does not hear it; the employee relations lead then "
         "appoints another hearer. You may bring a colleague to the hearing. The rules this section restates, word for "
         "word: " + R("HB-25")),
        ("HB-26", "Disciplinary procedure",
         "Where conduct or performance falls short, your line manager first talks it over with you. A formal disciplinary "
         "matter is investigated before any hearing, you are told in writing what it is about, and you may bring a "
         "colleague to the hearing. The outcome is given to you in writing."),
        ("HB-27", "Bullying and harassment",
         "Bullying, harassment and discrimination are never accepted. A grievance about harassment or discrimination "
         "related to a protected characteristic is taken at the formal stage (HB-25), and the equality case specialist "
         "investigates it before the hearing. What you tell us is kept to the people who need it to deal with your "
         "grievance. The rules this section restates, word for word: " + R("HB-27")),
        ("HB-28", "Equal treatment",
         "The company treats every employee and every candidate fairly. Decisions on hiring, training and promotion are "
         "made on the criteria the records name, and the people who make them are trained in this."),
        ("HB-29", "Health and safety",
         "Follow the safety rules of your workplace and the training your position requires. Report an accident, a near "
         "miss or a hazard to your line manager on the day it happens, and record it in the people system."),
        ("HB-30", "Data protection: your personal data",
         "The company keeps the personal data it needs to employ you: your contract, pay, leave, time records and the "
         "records of any case. A medical or family detail is held only as a category. Only the people who need your data "
         "for their work can see it. You can ask the HR team for a copy of the personal data the company holds about you, "
         "and receive it within 30 calendar days."),
        ("HB-31", "Using company equipment and systems",
         "Company equipment and systems are for your work. Look after the equipment you are given, report a loss or a fault "
         "to IT, and return every item when you leave (HB-33). Your system accounts are yours alone: never share a "
         "password."),
        ("HB-32", "Resigning and notice",
         "To resign, tell your line manager in writing. Your notice is the one your contract states: 1 week during "
         "probation; 4 weeks for G1 and G2; 8 weeks for G3 and G4; 12 weeks for G5 to G7. It runs from the date your "
         "resignation is received. Your line manager may agree an earlier last day in writing. The rules this section "
         "restates, word for word: " + R("HB-32")),
        ("HB-33", "Your last day",
         "Before your last day, hand over your work as your line manager asks, at the latest 5 working days before it, and "
         "return every item of company equipment by your last day. Your system access ends on your last day. You are "
         "offered an exit interview, which you may decline. Your final pay includes your base pay to your last day and any "
         "annual leave owed, paid at one 260th of your yearly base salary a day; leave taken beyond what you had built up "
         "is recovered from your final pay at the same rate. The rules this section restates, word for word: " + R("HB-33")),
        ("HB-34", "References",
         "The HR team answers a request for a reference about a current or former employee. A reference gives the dates of "
         "employment and the positions held, and nothing more. When the company makes an offer subject to references, the "
         "HR team reads the references it receives only for the facts they confirm. The rules this section restates, word "
         "for word: " + R("HB-34")),
        ("HB-35", "Training and development",
         "Each position has a list of courses it requires, held in the people system, and your line manager makes sure you "
         "complete them. Ask your line manager about any other course that would help in your work. The rules this section "
         "restates, word for word: " + R("HB-35")),
        ("HB-36", "Driving for work",
         "Some positions drive for work, and the position's record says so. If yours does, you hold a full driving licence "
         "and tell your line manager at once if that changes. A position that drives for work carries the car allowance of "
         "its grade. " + grade_column("car")),
        ("HB-37", "Pension",
         "You join the company pension plan when you start. The company pays a share of your base salary into it, set by "
         "your grade. " + grade_column("pension")),
        ("HB-38", "Employee assistance",
         "A confidential support line is open to every employee for advice on matters at work or at home. The company does "
         "not learn who called or why."),
        ("HB-39", "Whistleblowing",
         "If you see something at work that you believe is wrong, such as fraud or a danger to others, report it to the "
         "company secretary or the internal audit manager. You will not be treated less well for a report made in good "
         "faith."),
        ("HB-40", "Changes to this handbook",
         "The HR director approves every change to this handbook. A changed section is published in the people system "
         "before it applies, and the HR team tells every employee what has changed."),
    ]
    return body


def build_handbook(today: date) -> dict:
    return {"pp_handbook": {sid: {"id": sid, "title": title, "text": text, "written_in_full": True,
                                  "restates": COPIES.get(sid, []) + (["EX-5"] if sid == "HB-14" else [])}
                            for sid, title, text in sections(today)}}
