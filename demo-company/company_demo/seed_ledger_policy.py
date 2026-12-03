"""Ledger, part 5: the finance policy, forty numbered sections FP-1 to FP-40, for Finance Policy Q&A
(agent 4).

Several sections restate rules of the systems. Their text is built from those rules' own text, so a section says word for
word what the rule says: FP-2 from the grades and the approval matrix AL-1 to AL-9 of the register; FP-3 from AP-1 to AP-3,
AP-7 and AP-9; FP-4 from AP-8; FP-5 from RN-1, RN-2, RN-4 and DP-1 to DP-6; FP-8, FP-9, FP-10 and FP-12 from the expense policy (its
table and EX-1 to EX-7); FP-16 from GL-1 to GL-3 and GL-5 to GL-7; FP-17 from GL-4; FP-21 from the close tasks and CK-1 to
CK-7; FP-25 from CR-1 to CR-7; FP-26 from DN-2, DN-5 and DN-6; FP-27 from DN-2, DN-8 and RV-1 to RV-6; FP-28 from DN-7; FP-29 from BV-4
and BV-5; FP-30 from BV-1 to BV-3; FP-39 from GL-9; FP-18 from AC-1 to AC-6;
FP-23 from FA-1 to FA-6; FP-38 from FC-1 to FC-7;
FP-33 from TX-1 to TX-6. FP-22 disagrees with FP-10 on purpose (30
days against 60). Sections written by their title only say so and give no rule.
"""

from __future__ import annotations

from datetime import date

from .seed_ledger_accruals import AC_RULES
from .seed_ledger_assets import FA_RULES
from .seed_ledger_cash import FC_RULES
from .seed_ledger_close import CK_RULES, TASKS
from .seed_ledger_journals import GL_RULES
from .seed_payables_expenses import EX_RULES, POLICY
from .seed_payables_invoices import AP_RULES
from .seed_payables_duplicates import DP_RULES
from .seed_payables_runs import RN_RULES
from .seed_payables_tax import TX_RULES
from .seed_receivables_refunds import RV_RULES
from .seed_receivables_rules import BV_RULES, CR_RULES, DN_RULES
from .seed_registry import APPROVAL_LIMITS, GRADES

RULE_TEXT = dict(GL_RULES + CK_RULES + EX_RULES + AP_RULES + RN_RULES + CR_RULES + DN_RULES + BV_RULES + AC_RULES + FA_RULES + DP_RULES + FC_RULES + TX_RULES + RV_RULES)
TITLE_ONLY = "This section is held by its title only. It gives no rule."

# section -> the rules it restates word for word, in order
COPIES = {
    "FP-3": ["AP-1", "AP-2", "AP-3", "AP-7", "AP-9"], "FP-4": ["AP-8"], "FP-5": ["RN-1", "RN-2", "RN-4", "DP-1", "DP-2", "DP-3", "DP-4", "DP-5", "DP-6"],
    "FP-8": ["EX-1", "EX-3"], "FP-9": ["EX-4"], "FP-10": ["EX-2", "EX-5", "EX-6", "EX-7"],
    "FP-16": ["GL-1", "GL-2", "GL-3", "GL-5", "GL-6", "GL-7"], "FP-17": ["GL-4"],
    "FP-21": ["CK-1", "CK-2", "CK-3", "CK-4", "CK-5", "CK-6", "CK-7"],
    "FP-25": ["CR-1", "CR-2", "CR-3", "CR-4", "CR-5", "CR-6", "CR-7"], "FP-26": ["DN-2", "DN-5", "DN-6"],
    "FP-27": ["DN-2", "DN-8", "RV-1", "RV-2", "RV-3", "RV-4", "RV-5", "RV-6"], "FP-28": ["DN-7"], "FP-29": ["BV-4", "BV-5"], "FP-30": ["BV-1", "BV-2", "BV-3"],
    "FP-39": ["GL-9"],
    "FP-18": ["AC-1", "AC-2", "AC-3", "AC-4", "AC-5", "AC-6"],
    "FP-38": ["FC-1", "FC-2", "FC-3", "FC-4", "FC-5", "FC-6", "FC-7"],
    "FP-33": ["TX-1", "TX-2", "TX-3", "TX-4", "TX-5", "TX-6"],
    "FP-23": ["FA-1", "FA-2", "FA-3", "FA-4", "FA-5", "FA-6"],
}
# FP-2 restates the approval matrix row by row; FP-8, FP-9 and FP-12 restate rows of the expense policy's table
MATRIX_ROWS = {"FP-2": [lid for lid, *_ in APPROVAL_LIMITS]}
EXPENSE_ROWS = {"FP-8": ["hotel", "meals (breakfast, lunch, dinner)"],
                "FP-9": ["taxi", "mileage in a private car", "parking and tolls"],
                "FP-12": ["phone and internet at home"]}
BANDS = ("G1 to G3", "G4 to G5", "G6 to G7")


def copied(section_id: str) -> str:
    return " ".join(f"{rid}: {RULE_TEXT[rid]}" for rid in COPIES.get(section_id, []))


def matrix_row(lid: str) -> str:
    _, held, what, up_to, _, _ = next(r for r in APPROVAL_LIMITS if r[0] == lid)
    return f"{lid}: {held} approves {what}, {up_to}."


def expense_row(category: str) -> str:
    name, how, limits, _ = next(p for p in POLICY if p[0] == category)
    if limits is None:
        return f"{name[0].upper()}{name[1:]}: {how}."
    if len(set(limits)) == 1:
        return f"{name[0].upper()}{name[1:]}, {how}: USD {limits[0]:,.0f} for every grade band."
    return (f"{name[0].upper()}{name[1:]}, {how}: " + "; ".join(f"{b} USD {x:,.0f}" for b, x in zip(BANDS, limits)) + ".")


def sections() -> list[tuple[str, str, str]]:
    grades = "; ".join(f"{g} {m}" for g, m in GRADES)
    matrix = " ".join(matrix_row(lid) for lid in MATRIX_ROWS["FP-2"])
    tasks = " ".join(f"{tid} {title}, due {wd}." for tid, title, _, wd, _ in TASKS)
    rows = {k: " ".join(expense_row(c) for c in v) for k, v in EXPENSE_ROWS.items()}
    return [
        ("FP-1", "About this policy",
         "This policy sets the finance rules of Tarnwell Group for its three entities and all staff. Each section has a "
         "number; quote it when you ask a question. The company's systems apply the rules the sections give. A question "
         "about one claim, one invoice, one journal or one customer goes to the approver or team the section names."),
        ("FP-2", "Approval limits",
         f"Grades: {grades}. An amount equal to a limit is within it, and a limit counts for the person who holds it on the "
         f"date of the approval. DEP-11 is the finance department. The approval matrix: {matrix}"),
        ("FP-3", "Purchase orders",
         "Raise a purchase order before you order goods or services, except for the supplies FP-4 lists. " + copied("FP-3")),
        ("FP-4", "Invoices with no purchase order", copied("FP-4")),
        ("FP-5", "Paying vendors",
         "The accounts payable manager proposes a payment run on the two run days of each week, and the finance controller "
         "releases it. " + copied("FP-5")),
        ("FP-6", "Vendor bank detail changes", TITLE_ONLY),
        ("FP-7", "Travel booking",
         "Book rail and air travel through the company's travel agent, in standard class; the company pays the actual fare. "
         "Book hotel rooms through the travel agent where you can. Travel outside Meridia needs your manager's approval "
         "before you book."),
        ("FP-8", "Hotels and meals",
         f"{rows['FP-8']} " + copied("FP-8")),
        ("FP-9", "Taxis, mileage and parking", f"{rows['FP-9']} " + copied("FP-9")),
        ("FP-10", "Expense claims",
         "Claim in the expense system. The expenses team checks each claim before it is approved. " + copied("FP-10")),
        ("FP-11", "Corporate cards",
         "A corporate card is given to staff of grade G4 and above who travel for work, on their manager's request. Use it "
         "for travel, hotels, meals and training under FP-7 to FP-9; never for personal spending or cash. Each transaction "
         "is at most USD 2,500.00, and the card's monthly limit is USD 10,000.00. Every card line is claimed in the expense "
         "system with its receipt, under the limits of FP-8 and FP-9. Report a lost card to the expenses team the same day."),
        ("FP-12", "Home working costs",
         f"Staff who work from home under an agreed arrangement may claim this, with a receipt. {rows['FP-12']}"),
        ("FP-13", "Gifts and hospitality", TITLE_ONLY),
        ("FP-14", "Training and conferences", TITLE_ONLY),
        ("FP-15", "Petty cash", TITLE_ONLY),
        ("FP-16", "Manual journals", "These are the ledger's rules for a manual journal. " + copied("FP-16")),
        ("FP-17", "Lock dates and posting periods",
         "There are three lock dates: the month lock date, set by the finance controller through close task CL-20 when a "
         "month closes; the year lock date, set after the year's audit; and the tax lock date, moved when a tax return is "
         "filed. " + copied("FP-17")),
        ("FP-18", "Reversals and recurring journals",
         "A month-end accrual is a journal for goods or services received and not yet invoiced, and it reverses on the "
         "first day of the next month. These are the ledger's rules for the month-end accruals. " + copied("FP-18")),
        ("FP-19", "Bank reconciliation", TITLE_ONLY),
        ("FP-20", "Intercompany charges", TITLE_ONLY),
        ("FP-21", "Month-end close timetable",
         "A month closes on the fifth working day of the next month, the close day. WD-2 is the third last working day of "
         "the month, WD0 its last working day, WD1 to WD5 the first five working days of the next month. The close tasks, "
         f"each with the working day it is due: {tasks} " + copied("FP-21")),
        ("FP-22", "Month-end deadlines for staff",
         "To reach the month's close: enter every goods receipt of the month by its last working day; issue every customer "
         "invoice of the month by its last working day; submit expense claims within 30 days of the expense."),
        ("FP-23", "Fixed assets",
         "An addition to the fixed assets is coded to 1700 plant and equipment before its invoice is posted. These are the "
         "ledger's capitalisation rules. " + copied("FP-23")),
        ("FP-24", "Customer payment terms",
         "A customer pays on the terms in the register: net 30 unless the register gives net 45 or net 60. The due date is "
         "the invoice date plus the terms, in calendar days, and is not moved for a weekend or a public holiday. An invoice "
         "prints the customer's terms in the register."),
        ("FP-25", "Customer credit limits",
         "Every customer has a credit limit. The credit controller reviews each request to set or raise a standing limit "
         "against these rules. " + copied("FP-25")),
        ("FP-26", "Collections and dunning",
         "The credit controller reviews overdue accounts once a week and approves every letter before it is sent. "
         + copied("FP-26")),
        ("FP-27", "Disputed invoices and credit notes",
         "A customer's dispute is recorded on the invoice with its reason. " + copied("FP-27")),
        ("FP-28", "Write-offs",
         "A customer balance is written off only with approval: the credit controller up to and including USD 500.00; the "
         "finance controller up to and including USD 25,000.00; the chief financial officer above. " + copied("FP-28")),
        ("FP-29", "Budgets", "Each cost centre has a budget for each month, by account. " + copied("FP-29")),
        ("FP-30", "Budget variance commentary",
         "The finance business partner writes a commentary on each cost centre's month on the sixth working day of the next "
         "month. " + copied("FP-30")),
        ("FP-31", "Capital expenditure", TITLE_ONLY),
        ("FP-32", "Foreign currency", TITLE_ONLY),
        ("FP-33", "Sales and purchase tax",
         "Sales tax in Meridia is 12%. The payables system holds each vendor's sales tax registration. These are the "
         "rules an incoming tax invoice is checked against. " + copied("FP-33")),
        ("FP-34", "Record keeping", TITLE_ONLY),
        ("FP-35", "Segregation of duties", TITLE_ONLY),
        ("FP-36", "Fraud and whistleblowing", TITLE_ONLY),
        ("FP-37", "Insurance", TITLE_ONLY),
        ("FP-38", "Cash and bank accounts",
         "The treasury analyst keeps a 13-week cash forecast of the group's bank accounts, prepared at the start of each "
         "week. These are the ledger's rules for it. " + copied("FP-38")),
        ("FP-39", "Delegation of authority",
         "The approval limits of FP-2 hold no delegation and no acting role. A limit counts only for the person who holds "
         "it. " + copied("FP-39")),
        ("FP-40", "Changes to this policy", TITLE_ONLY),
    ]


def policy_sections() -> list[tuple[str, str, str]]:
    return sections()


def build_policy(today: date) -> dict:
    out = {}
    for sid, title, text in sections():
        out[sid] = {"id": sid, "title": title, "text": text, "written_in_full": text != TITLE_ONLY,
                    "restates": COPIES.get(sid, []) + MATRIX_ROWS.get(sid, [])}
    return {"gl_policy": out}
