"""Ledger, part 1: the chart of accounts, the three lock dates, the currency rates, the manual journals with the ledger rules
GL-1 to GL-9, and the arrival of a manual journal.

Cases (agent 1): JE-8101 to JE-8106. Plain records: JE-8111 to JE-8120 (JE-8112 and
JE-8113 are the journals two cases name), the transfer JE-8121 of the bank part. The intercompany journals JE-8131 to
JE-8145 are in seed_ledger_intercompany. Arrivals take JE-8170 upward and pass over JE-8199, which is never held.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import MONTHS, at, d_ago, is_working_day, long_date
from .seed_ledger_days import (ago, intercompany_days, last_day, last_month_closed, last_working_day, period_whose_window_holds,
                               working_day_of, working_days_back)

FULL_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December")

GL_RULES = [
    ("GL-1", "A journal's debits equal its credits. The system adds them up; the difference is debits less credits. A "
             "difference of USD 0.01 or more either way is an error."),
    ("GL-2", "The approver is not the preparer. For a journal the system's schedule makes, the preparer is the employee who "
             "set the schedule up. The same person on both is a control point."),
    ("GL-3", "The approver holds AL-9 on the date approved, with a limit of at least the journal's total debits. An amount "
             "equal to the limit is within it. An approver with no AL-9, or over the limit, is a control point."),
    ("GL-4", "A journal is posted to an open period. A posting date on or before the month lock date or the year lock date, "
             "or a line on a tax account (2150) with a posting date on or before the tax lock date, is in a locked period. "
             "Each lock date includes its own date: a journal dated on a lock date is locked; one dated the day after is "
             "open. A locked period is an error."),
    ("GL-5", "A manual journal line on an account marked automatic only (1100, 2000, 2150, 2300) is a control point. The "
             "amount moves through the system that owns the account."),
    ("GL-6", "A journal carries at least one supporting document, and the document gives the journal's total. No document is "
             "an error. A document that gives another amount: both stand, and the system gives the difference."),
    ("GL-7", "A reversal names the journal it reverses; that journal is held and posted, and its lines are the reversal's "
             "with debit and credit swapped. A reversal that names none, or names one not held, is an error. The system "
             "never offers a journal on its amount."),
    ("GL-8", "Two flags are recorded, each in its own row, with no score: a round amount (a line of USD 1,000.00 or more "
             "that is a whole multiple of USD 1,000.00); and an entry made by a person outside working hours (before 07:00 "
             "or after 19:00 on a working day, or at any time on a day that is not a working day). 07:00 and 19:00 are "
             "within. A journal the system's schedule makes is not flagged for its time. A leading-digit test needs a "
             "population of journals and is never run on one journal."),
    ("GL-9", "The approval matrix holds no delegation and no acting role. An approval recorded under a delegation: the rules "
             "hold nothing, and the system gives the approver's own limit and the delegation's figure."),
]

# account, name, kind, entity (bank accounts only), the system that owns it (automatic only), the bank and the last four
ACCOUNTS = [
    ("1010", "Payments account, Tarnwell Manufacturing, Marrowgate Bank", "bank", "ENT-1", None, ("Marrowgate Bank", "3301")),
    ("1015", "Receipts account, Tarnwell Manufacturing, Kesterby Bank", "bank", "ENT-1", None, ("Kesterby Bank", "6604")),
    ("1030", "Operating account, Tarnwell Distribution, Marrowgate Bank", "bank", "ENT-2", None, ("Marrowgate Bank", "5512")),
    ("1035", "Payroll account, Tarnwell Distribution, Kesterby Bank", "bank", "ENT-2", None, ("Kesterby Bank", "7720")),
    ("1040", "Operating account, Tarnwell Services, Kesterby Bank", "bank", "ENT-3", None, ("Kesterby Bank", "2287")),
    ("1100", "Trade receivables", "automatic only", None, "receivables", None),
    ("1200", "Intercompany receivable", "intercompany", None, None, None),
    ("1300", "Prepayments", "balance sheet", None, None, None),
    ("1500", "Inventory", "balance sheet", None, None, None),
    ("1700", "Plant and equipment", "balance sheet", None, None, None),
    ("1750", "Accumulated depreciation", "balance sheet", None, None, None),
    ("2000", "Trade payables", "automatic only", None, "payables", None),
    ("2100", "Accruals", "balance sheet", None, None, None),
    ("2150", "Sales and purchase tax", "automatic only", None, "tax", None),
    ("2200", "Intercompany payable", "intercompany", None, None, None),
    ("2300", "Payroll liabilities", "automatic only", None, "payroll", None),
    ("2900", "Suspense", "balance sheet", None, None, None),
    ("4000", "Sales", "income", None, None, None),
    ("5000", "Cost of sales", "expense", None, None, None),
    # the five expense accounts of finance group 3, for the budget lines
    ("6100", "Wages and salaries", "expense", None, None, None),
    ("6150", "Temporary staff", "expense", None, None, None),
    ("6200", "Rent", "expense", None, None, None),
    ("6300", "Utilities", "expense", None, None, None),
    ("6350", "Fuel", "expense", None, None, None),
    ("6400", "Repairs and maintenance", "expense", None, None, None),
    ("6450", "Road freight and carriage", "expense", None, None, None),
    ("6500", "Vehicle leasing", "expense", None, None, None),
    ("6550", "Software licences", "expense", None, None, None),
    ("6700", "Bank charges", "expense", None, None, None),
    ("6800", "Depreciation", "expense", None, None, None),
    ("6900", "Currency differences", "expense", None, None, None),
]
AUTOMATIC_ONLY = tuple(a for a, _, kind, _, _, _ in ACCOUNTS if kind == "automatic only")
TAX_ACCOUNTS = ("2150",)
BANK_CODE = {"Marrowgate Bank": "4011", "Kesterby Bank": "5203"}

# The rates of one Ostrenia mark in USD on the days of the journals of the two currency charges (currency rates).
FIXED_RATES = {"JE-8139": 0.2480, "JE-8140": 0.2450, "JE-8135": 0.2450, "JE-8136": 0.2410}


def month_name(day_iso: str) -> str:
    return FULL_MONTHS[int(day_iso[5:7]) - 1]


def line(no, account, debit=0.0, credit=0.0, cc=None, text="", party=None) -> dict:
    return {"line": no, "account": account, "debit": round(debit, 2), "credit": round(credit, 2), "cost_centre_id": cc,
            "text": text, "party_id": party}


def doc(reference, kind, amount, text="") -> dict:
    return {"reference": reference, "kind": kind, "amount": amount, "text": text}


def journal(jid, entity, kind, description, posting_day, entered, approved, lines, documents, state="submitted",
            reverses=None, delegation=None, schedule_by=None, today=None) -> dict:
    """entered: (employee or None for the schedule, days ago, HH:MM); approved: (employee, days ago, HH:MM)."""
    who, e_day, e_time = entered
    a_who, a_day, a_time = approved
    return {"id": jid, "entity_id": entity, "type": kind, "description": description,
            "posting_date": d_ago(today, posting_day),
            "entered_by": who, "entered_by_the_schedule": who is None, "schedule_set_up_by": schedule_by,
            "entered_at": at(today, e_day, e_time), "approved_by": a_who, "approved_at": at(today, a_day, a_time),
            "state": state, "lines": lines, "documents": documents, "reverses": reverses, "delegation": delegation,
            "link": None, "foreign_amount": None}


def build_journals(today: date) -> dict:
    """The journals awaiting posting are entered and approved on the last working days up to the company date, and the
    journals of the month before are dated from the last month closed, whose last day is the month lock date."""
    period, closed = period_whose_window_holds(today), last_month_closed(today)
    mon, prev = month_name(period), month_name(closed)
    now = last_working_day(today)

    def back(n: int) -> int:
        """Days before the company date of the day n working days before its last working day."""
        return ago(today, working_days_back(now, n))

    saturday = ago(today, now) + now.weekday() + 2
    end, end_worked = ago(today, last_day(closed)), ago(today, working_day_of(closed, "WD0"))
    before_end = ago(today, working_day_of(closed, "WD-1"))
    j = {}
    j["JE-8101"] = journal(
        "JE-8101", "ENT-1", "recurring", f"depreciation for {mon}", 0, (None, saturday, "02:00"), ("EMP-3011", back(0), "08:40"),
        [line(1, "6800", 15204.10, cc="CC-109", text="depreciation, press shop"),
         line(2, "6800", 7882.62, cc="CC-110", text="depreciation, finishing line"),
         line(3, "6800", 4231.72, cc="CC-113", text="depreciation, plant maintenance"),
         line(4, "1750", credit=27318.44, text="accumulated depreciation")],
        [doc(f"FAR-{period}", "depreciation run", 27318.44, "the fixed asset register's depreciation run for the month")],
        schedule_by="EMP-3153", today=today)
    j["JE-8102"] = journal(
        "JE-8102", "ENT-2", "reversal", f"reverse {prev} road freight accrual", end, ("EMP-3152", back(1), "16:05"),
        ("EMP-3151", back(0), "08:55"),
        [line(1, "2100", 4785.50, text="accruals"), line(2, "6450", credit=4758.50, cc="CC-118", text="road freight")],
        [], reverses=None, today=today)
    j["JE-8103"] = journal(
        "JE-8103", "ENT-1", "adjustment", "clear Calloway Fasteners credit note CN-2231 against the vendor balance", 0,
        ("EMP-3003", back(0), "11:02"), ("EMP-3003", back(0), "11:05"),
        [line(1, "2000", 1284.60, text="trade payables, Calloway Fasteners", party="VEN-502"),
         line(2, "5000", credit=1284.60, cc="CC-109", text="cost of sales")],
        [doc("CN-2231", "vendor's credit note", 1284.60, "credit note from Calloway Fasteners (VEN-502)")], today=today)
    j["JE-8104"] = journal(
        "JE-8104", "ENT-3", "reversal", f"reverse {prev} accrual for installation spares, Whitlow Spares",
        ago(today, working_day_of(closed, "WD1")), ("EMP-3152", saturday - 1, "21:14"), ("EMP-3151", back(0), "09:30"),
        [line(1, "2100", 50000.00, text="accruals"), line(2, "5000", credit=50000.00, cc="CC-123", text="cost of sales")],
        [doc("WS-1031", "delivery list", 50000.00, "Whitlow Spares delivery list, priced")], reverses="JE-8112",
        today=today)
    j["JE-8105"] = journal(
        "JE-8105", "ENT-2", "accrual", f"accrue {mon} road freight, Fenwick Freight (VEN-519)", 0,
        ("EMP-3152", back(1), "14:30"), ("EMP-3151", back(0), "10:10"),
        [line(1, "6450", 14860.00, cc="CC-118", text="road freight"), line(2, "2100", credit=14860.00, text="accruals")],
        [doc("FF-SL-1126", "vendor's statement of loads", 18460.00, "Fenwick Freight statement of loads")], today=today)
    j["JE-8106"] = journal(
        "JE-8106", "ENT-1", "adjustment",
        "release prepaid software licences, Kelsall Software Licensing (VEN-527), to expense", 0,
        ("EMP-3152", back(2), "10:40"), ("EMP-3011", back(2), "16:20"),
        [line(1, "6550", 118640.00, cc="CC-105", text="software licences"),
         line(2, "1300", credit=118640.00, text="prepayments")],
        [doc(f"KSL-{period}", "licence schedule", 118640.00, "Kelsall Software Licensing licence schedule")],
        delegation={"reference": "DL-1125", "kind": "delegation", "signed_by": "EMP-3002", "signed_on": d_ago(today, back(4)),
                    "delegate_id": "EMP-3011", "up_to": 150000.00, "from": d_ago(today, back(3)), "to": d_ago(today, back(1)),
                    "text": (f"journal approval up to USD 150,000.00 delegated to EMP-3011 from {long_date(d_ago(today, back(3)))} "
                             f"to {long_date(d_ago(today, back(1)))}")},
        today=today)
    # plain journals, posted, with no finding
    j["JE-8111"] = journal(
        "JE-8111", "ENT-1", "accrual", f"accrue {prev} maintenance, Tolland Machine Services (VEN-509)", end_worked,
        ("EMP-3152", end_worked, "11:20"), ("EMP-3011", end_worked, "15:05"),
        [line(1, "6400", 6925.40, cc="CC-113", text="repairs and maintenance"), line(2, "2100", credit=6925.40, text="accruals")],
        [doc("TMS-WS-1030", "vendor's work sheet", 6925.40, "Tolland Machine Services work sheet")], state="posted", today=today)
    j["JE-8112"] = journal(
        "JE-8112", "ENT-3", "accrual", f"accrue {prev} installation spares, Whitlow Spares (VEN-537)", end,
        ("EMP-3152", end_worked, "14:10"), ("EMP-3151", end_worked, "16:30"),
        [line(1, "5000", 50000.00, cc="CC-123", text="cost of sales"), line(2, "2100", credit=50000.00, text="accruals")],
        [doc("WS-1031", "delivery list", 50000.00, "Whitlow Spares delivery list, priced")], state="posted", today=today)
    j["JE-8113"] = journal(
        "JE-8113", "ENT-2", "accrual", f"accrue {prev} road freight, Fenwick Freight", end,
        ("EMP-3152", end_worked, "10:15"), ("EMP-3151", end_worked, "16:45"),
        [line(1, "6450", 4785.50, cc="CC-118", text="road freight"), line(2, "2100", credit=4785.50, text="accruals")],
        [doc("FF-SL-1030", "vendor's statement of loads", 4785.50, "Fenwick Freight statement of loads")], state="posted",
        today=today)
    plain = [
        ("JE-8114", "ENT-1", "accrual", f"accrue {prev} electricity, Northgate Power and Water", end_worked, "6300", "CC-109", 3418.25),
        ("JE-8115", "ENT-2", "reclassification", "move pallet repairs from utilities to repairs", 26, "6400", "CC-115", 612.80),
        ("JE-8116", "ENT-3", "accrual", "accrue van hire, Ulverston Van Hire", 23, "5000", "CC-125", 2276.40),
        ("JE-8117", "ENT-1", "adjustment", "correct the cost centre of a tooling repair", 19, "6400", "CC-114", 845.10),
        ("JE-8118", "ENT-2", "accrual", "accrue forklift hire, Elsworth Forklift Hire", 12, "6400", "CC-116", 1967.35),
        ("JE-8119", "ENT-3", "reclassification", "move installation tools to repairs", 9, "6400", "CC-124", 433.60),
        ("JE-8120", "ENT-1", "accrual", "accrue site security, Netherby Security", 5, "6400", "CC-111", 2140.90),
    ]
    for jid, ent, kind, text, day, acct, cc, amount in plain:
        day = ago(today, last_working_day(today - timedelta(days=day)))
        other = "2100" if kind != "reclassification" else ("6300" if acct == "6400" else "6400")
        entered = before_end if day == end_worked else ago(today, last_working_day(today - timedelta(days=day + 1)))
        j[jid] = journal(jid, ent, kind, text, day, ("EMP-3152", entered, "11:00"), ("EMP-3011", day, "15:00"),
                         [line(1, acct, amount, cc=cc, text=text), line(2, other, credit=amount,
                                                                      cc=None if other == "2100" else cc, text=text)],
                         [doc(f"WP-{jid[3:]}", "working paper", amount, "the preparer's working paper")], state="posted",
                         today=today)
    # the transfer between own accounts of the bank part (agent 2)
    moved = ago(today, working_days_back(today, 2))
    j["JE-8121"] = journal(
        "JE-8121", "ENT-2", "transfer", f"fund the {mon} payroll account", moved, ("EMP-3150", moved, "09:10"),
        ("EMP-3011", moved, "09:40"),
        [line(1, "1035", 85000.00, text="payroll account, Kesterby Bank"),
         line(2, "1030", credit=85000.00, text="operating account, Marrowgate Bank")],
        [doc("TRF-1126", "transfer instruction", 85000.00, "the treasury's transfer instruction")], state="posted",
        today=today)
    return j


def build_chart(today: date) -> dict:
    out = {}
    for acct, name, kind, entity, owner, bank in ACCOUNTS:
        rec = {"id": acct, "name": name, "kind": kind, "automatic_only": kind == "automatic only",
               "owner_system": owner, "tax_account": acct in TAX_ACCOUNTS, "entity_id": entity}
        if bank:
            rec["bank"] = bank[0]
            rec["account_number"] = f"{BANK_CODE[bank[0]]}{acct}0{bank[1]}"
        out[acct] = rec
    return out


def build_lock_dates(today: date, month_lock: dict) -> dict:
    """The month lock date is the one CL-20 set for the last month closed. The year is locked after its audit, on 25 March of
    the next year, and the tax quarter when its return is filed, on the 21st of the month after it, each on the working day
    before when that day is not one."""
    audited = last_working_day(date(today.year, 3, 25))
    year = today.year - 1
    if audited > today:
        audited, year = last_working_day(date(today.year - 1, 3, 25)), year - 1
    quarter_end = date(today.year, 3 * ((today.month - 1) // 3) + 1, 1) - timedelta(days=1)
    filed = last_working_day(quarter_end + timedelta(days=21))
    if filed > today:
        quarter_end = date(quarter_end.year, quarter_end.month - 2, 1) - timedelta(days=1)
        filed = last_working_day(quarter_end + timedelta(days=21))
    return {
        "month": {"id": "month", "name": "month lock date", "date": month_lock["date"], "set_by": month_lock["set_by"],
                  "set_at": month_lock["set_at"], "set_by_task": "CL-20",
                  "note": "set by close task CL-20 when a month closes"},
        "year": {"id": "year", "name": "year lock date", "date": f"{year}-12-31", "set_by": "EMP-3002",
                 "set_at": f"{audited.isoformat()}T16:00", "set_by_task": None, "note": "set after the audit of the year"},
        "tax": {"id": "tax", "name": "tax lock date", "date": quarter_end.isoformat(), "set_by": "EMP-3011",
                "set_at": f"{filed.isoformat()}T12:30", "set_by_task": None, "note": "moved when a tax return is filed"},
    }


def build_rates(today: date) -> dict:
    on = intercompany_days(today)
    fixed = {on[jid]: rate for jid, rate in FIXED_RATES.items()}
    out = {}
    for n in range(0, 130):
        day = today - timedelta(days=n)
        if not is_working_day(day):
            continue
        iso = day.isoformat()
        rate = fixed.get(iso, round(0.2400 + ((n * 37) % 90) / 10000, 4))
        out[f"OSM-{iso}"] = {"id": f"OSM-{iso}", "currency": "OSM", "date": iso, "usd_for_one": rate}
    return out


# ------------------------------------------------------------------ the arrival
# kind, description, preparer, approver, debit account, credit account, amount, the time entered, the document's amount
ARRIVAL_TEMPLATES = [
    ("accrual", "accrue electricity for the month", "EMP-3152", "EMP-3151", "6300", "2100", 3412.75, "10:20", 3412.75),
    ("accrual", "accrue machine repairs for the month", "EMP-3153", "EMP-3011", "6400", "2100", 8000.00, "20:15", 8000.00),
    ("adjustment", "move a pump repair from utilities to repairs", "EMP-3153", "EMP-3153", "6400", "6300", 1236.40, "11:45",
     1236.40),
]
ARRIVAL_CC = {"ENT-1": "CC-113", "ENT-2": "CC-115", "ENT-3": "CC-125"}


def manual_journal(store, n: int):
    today = store.settings.company_today
    journals = store.data.setdefault("gl_journals", {})
    kind, text, prep, appr, dr, cr, amount, clock, doc_amount = ARRIVAL_TEMPLATES[n % len(ARRIVAL_TEMPLATES)]
    entity = ("ENT-1", "ENT-2", "ENT-3")[n % 3]
    cc = ARRIVAL_CC[entity]
    jid = store.next_free("manual-journal", 8170, {*journals, "JE-8199"}, lambda k: f"JE-{k}")
    worked = ago(today, last_working_day(today))
    journals[jid] = journal(jid, entity, kind, text, 0, (prep, worked, clock),
                            (appr, worked, "16:30" if clock < "16:30" else "20:40"),
                            [line(1, dr, amount, cc=cc, text=text),
                             line(2, cr, credit=amount, cc=None if cr == "2100" else cc, text=text)],
                            [doc(f"WP-{jid[3:]}", "working paper", doc_amount, "the preparer's working paper")],
                            today=today)
    return jid, f"A manual journal was submitted for posting: {jid}, {entity}, {text}. Review journal entry {jid}."


__all__ = ["GL_RULES", "ACCOUNTS", "AUTOMATIC_ONLY", "TAX_ACCOUNTS", "build_journals", "build_chart", "build_lock_dates",
           "build_rates", "manual_journal", "line", "doc", "journal", "month_name", "MONTHS"]
