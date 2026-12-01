"""Seed data for the compliance system, its privacy part: the privacy procedure PP-1 to PP-8, the data map DM-1 to DM-6,
the data subject requests DSR-5601 to DSR-5607, and the record index each system keeps for the compliance system.

The seven people of the requests, CUS-1090 to CUS-1096, are given to the customer system by customer_records, with
their accounts, their lines and the contacts on their accounts, like the people of every other area. The compliance
system reads them there.

The other systems that hold personal data (billing, care, orders, assurance) report to the compliance system, for every
customer, an index of the records they hold on that person: one entry for each bill, each complaint, each order and each
ticket, and for call and usage records one entry for each line and month with the count. An entry holds the dates the
retention rule runs from and whether it belongs to a line another person uses. It holds no record's contents, except the
notes of a complaint, which are part of the complaint. The compliance system counts and dates from the index. The records
themselves stay in their systems.

Every date is built from the operator date. Dates of birth are fixed dates.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import d_ago, long_date
from .seed_customer import account, contact, customer, line

RESPONSE_DAYS = 30    # PP-5
DEATH_CERTIFICATE = "a death certificate of the account holder"


def add_months(day: date, months: int) -> date:
    """The same day of the month, months later (earlier when negative). A day the month does not have is its last day."""
    total = day.year * 12 + day.month - 1 + months
    year, month = divmod(total, 12)
    month += 1
    for d in (day.day, 30, 29, 28):
        try:
            return date(year, month, min(day.day, d))
        except ValueError:
            continue
    raise ValueError(day)


def add_years(day: date, years: int) -> date:
    return add_months(day, 12 * years)


# ------------------------------------------------------------------ the procedure and the map

def procedure() -> dict:
    steps = [
        ("PP-1", "Identity first", "The requester's identity is confirmed first. Until it is, nothing is assembled."),
        ("PP-2", "Who may ask", "A request is made by the account holder, or by a person whose written authority from the account holder is on file."),
        ("PP-3", "Other people", "Another person's data is taken out before anything is released: the other number in a call record, a line of "
                                 "the account that another person uses, a person named in a note."),
        ("PP-4", "What is kept", "What the law requires to be kept is kept, and the response says what is kept, why, and until when."),
        ("PP-5", "When the response is due", "The response is due 30 days after the request is received."),
        ("PP-6", "Open matters", "A record that belongs to an open complaint or an open disputed charge is kept until that is closed."),
        ("PP-7", "Approval", "The privacy officer approves every release and every erasure."),
        ("PP-8", "The end of retention", "A record whose retention period has ended is in scope for erasure. On the last day of its period a "
                                         "record is still kept."),
    ]
    return {sid: {"id": sid, "title": title, "text": text} for sid, title, text in steps}


def data_map() -> dict:
    rows = [
        ("DM-1", "customer", "the account, its lines and their users, the contact history",
         "No period: kept while the account is open, and erased on request after it is closed.", None, "the account is closed",
         "The account is needed while it is open."),
        ("DM-2", "billing", "bills and payments", "6 years from the date of the bill.", 72, "the date of the bill",
         "The billing records rule, OBL-08."),
        ("DM-3", "billing", "call and usage records", "12 months from the date of the call.", 12, "the date of the call or of the usage",
         "Kept for disputed charges."),
        ("DM-4", "care", "complaints with their notes", "3 years from the day the complaint is closed.", 36, "the day the complaint is closed",
         "The complaints code."),
        ("DM-5", "orders", "orders and porting requests", "No period after completion: erased on request.", 0, "the day the order is completed",
         "An order is needed only until it is completed."),
        ("DM-6", "assurance", "trouble tickets on the customer's services", "2 years from the day the ticket is closed.", 24,
         "the day the ticket is closed", "Kept to see the history of a service's faults."),
    ]
    return {eid: {"id": eid, "system": system, "holds": holds, "retention_rule": rule, "retention_months": months,
                  "runs_from": runs_from, "why": why}
            for eid, system, holds, rule, months, runs_from, why in rows}


# ------------------------------------------------------------------ the people, given to the customer system

# number, name, date of birth, document, address, line number, plan, kind of line, days the account has been open
PEOPLE = [
    (90, "Halvard Pennicott", "1975-03-14", "MID-731-208-55", "4 Rope Walk, Port Ilvane, Meridia", "+999 555 3901", "PLN-05",
     ("Home Fibre 300", "home fibre"), 760),
    (91, "Solveig Marrable", "1988-07-02", "MID-415-690-12", "21 Tanner's Row, Marlow Reach, Meridia", "+999 555 3902", "PLN-02",
     ("Mobile Plus", "mobile postpaid"), 1100),
    (92, "Tamsin Asplund", "1981-12-09", "MID-268-447-30", "7 Beacon Close, Tallowby, Meridia", "+999 555 3903", "PLN-01",
     ("Mobile Start", "mobile postpaid"), 1500),
    (93, "Ysolde Farrant", "1979-05-23", "MID-590-113-87", "16 Lantern Street, Port Ilvane, Meridia", "+999 555 0141", "PLN-03",
     ("Mobile Max", "mobile postpaid"), 640),
    (94, "Aldous Oxley", "1944-10-30", "MID-102-575-64", "3 Chapel Yard, Marlow Reach, Meridia", "+999 555 3904", "PLN-01",
     ("Mobile Start", "mobile postpaid"), 3200),
    (95, "Ottoline Varga", "1990-01-17", "MID-847-326-09", "52 Weir Lane, Tallowby, Meridia", "+999 555 3905", "PLN-02",
     ("Mobile Plus", "mobile postpaid"), 2600),
    (96, "Ignatius Thorley", "1969-08-11", "MID-379-951-46", "9 Gannet Road, Port Ilvane, Meridia", "+999 555 3906", "PLN-01",
     ("Mobile Start", "mobile postpaid"), 900),
]
# The two other lines of the family account of CUS-1093, each used by another person.
FAMILY_LINES = [("LIN-1397", "+999 555 0142", "Bram Farrant"), ("LIN-1398", "+999 555 0143", "Linnea Farrant")]
# How many contacts each account has on record.
CONTACTS = {90: 14, 91: 9, 92: 3, 93: 6, 94: 2, 95: 4, 96: 5}
CONTACT_NOTES = [
    ("phone", "bill", "Asked why the bill was higher than the month before. The bill was explained line by line."),
    ("chat", "payment", "Asked to change the day the payment is taken. Changed."),
    ("email", "copy of a bill", "Asked for a copy of a bill by email. Sent."),
    ("phone", "fault", "Reported the line slow in the evening. A line test was run from the desk and passed."),
    ("shop visit", "handset", "Asked about the price of a new handset. No order made."),
    ("phone", "plan", "Asked what other plans there are. Answered from the catalogue."),
    ("chat", "roaming", "Asked whether the plan can be used in Veshara. Answered from the catalogue."),
]


def closing_day(today: date, n: int) -> date | None:
    """The day the account of CUS-10n was closed, or None while it is open."""
    if n == 91:
        return today - timedelta(days=151)
    if n == 95:
        return _anchor_6606(today) + timedelta(days=3)
    return None


def _anchor_6606(today: date) -> date:
    """The last bill of CUS-1095: 28 months after the bill dated exactly 6 years before the operator date."""
    return add_months(add_years(today, -6), 28)


def customer_records(today: date) -> dict:
    """CUS-1090 to CUS-1096, each with one account (ACC-1390 to ACC-1396) and one line (LIN-1390 to LIN-1396), the two
    other lines of the family account of CUS-1093 (LIN-1397 and LIN-1398), and the contacts CON-1901 and up."""
    customers, accounts, lines, contacts = [], [], [], []
    k = 1901
    for n, name, born, document, address, number, plan, (plan_name, kind), opened_days in PEOPLE:
        opened = d_ago(today, opened_days)
        customers.append(customer(f"CUS-10{n}", name, date_of_birth=born, document_number=document))
        acc = account(f"ACC-13{n}", f"CUS-10{n}", opened=opened, service_address=address, contact_number=number)
        closed = closing_day(today, n)
        if closed:
            acc["status"] = "closed"
            acc["closed_on"] = closed.isoformat()
        accounts.append(acc)
        ln = line(f"LIN-13{n}", f"ACC-13{n}", number, opened=opened, kind=kind, plan_id=plan, plan_name=plan_name,
                  sim_last_changed=f"{opened}T11:00", opened_with_document_number=document, opened_at_address=address,
                  status="ceased" if closed else "active",
                  status_history=[{"status": "active", "from": opened, "to": closed.isoformat() if closed else None, "reason": "line opened"}]
                  + ([{"status": "ceased", "from": closed.isoformat(), "to": None, "reason": "account closed"}] if closed else []))
        ln["user_name"] = name
        lines.append(ln)
        for i in range(CONTACTS[n]):
            channel, about, note = CONTACT_NOTES[(n + i) % len(CONTACT_NOTES)]
            when = closed - timedelta(days=20 + 37 * i) if closed else today - timedelta(days=9 + 41 * i)
            contacts.append(contact(f"CON-{k}", f"ACC-13{n}", date=when.isoformat(), channel=channel, note=note,
                                    line_id=f"LIN-13{n}", about=about))
            k += 1
    for lid, number, user in FAMILY_LINES:
        opened = d_ago(today, 640)
        ln = line(lid, "ACC-1393", number, opened=opened, kind="mobile postpaid", plan_id="PLN-01", plan_name="Mobile Start",
                  sim_last_changed=f"{opened}T11:20", status_history=[{"status": "active", "from": opened, "to": None, "reason": "line opened"}])
        ln["user_name"] = user
        lines.append(ln)
    return {"customers": customers, "accounts": accounts, "lines": lines, "contacts": contacts}


# ------------------------------------------------------------------ the record index of the other systems

def _bills(last: date, count: int) -> list[dict]:
    return [{"kind": "bill", "date": add_months(last, -m).isoformat()} for m in range(count - 1, -1, -1)]


def _usage(line_id: str, kind: str, last_month: date, months: int, per_month: list[int], others_line: bool = False) -> list[dict]:
    """Call or usage records of one line, one entry for each month: the count and the first and last day of the month's records."""
    out = []
    for m in range(months - 1, -1, -1):
        first = add_months(last_month, -m).replace(day=1)
        end = min(add_months(first, 1) - timedelta(days=1), last_month)
        out.append({"kind": kind, "line_id": line_id, "first_date": first.isoformat(), "date": end.isoformat(),
                    "count": per_month[(months - 1 - m) % len(per_month)], "line_used_by_another_person": others_line})
    return out


def record_index(today: date) -> dict:
    """For each customer and each entry of the data map but DM-1 (which the customer system holds whole), the index entries.
    The customers are under "customers", so that no id of the customer system is a key of this record set."""
    t = today
    last_month = t - timedelta(days=3)
    idx: dict = {}

    # CUS-1090: a broadband customer. 24 bills, 12 monthly usage records, no call record, 2 orders, 3 tickets.
    idx["CUS-1090"] = {
        "DM-2": _bills(t - timedelta(days=8), 24),
        "DM-3": [{"kind": "monthly usage record", "line_id": "LIN-1390", "first_date": add_months(t, -m).replace(day=1).isoformat(),
                  "date": min(add_months(t, -m).replace(day=1) + timedelta(days=14), t - timedelta(days=1)).isoformat(), "count": 1,
                  "line_used_by_another_person": False} for m in range(11, -1, -1)],
        "DM-4": [],
        "DM-5": [{"kind": "order", "date": d_ago(t, 760), "what": "a new home fibre line"},
                 {"kind": "order", "date": d_ago(t, 300), "what": "a change of plan"}],
        "DM-6": [{"kind": "trouble ticket", "date": d_ago(t, 600)}, {"kind": "trouble ticket", "date": d_ago(t, 290)},
                 {"kind": "trouble ticket", "date": d_ago(t, 75)}],
    }

    # CUS-1091: account closed. 31 bills, the last on the day of closing. 2,040 call records of the last seven months.
    closed = closing_day(t, 91)
    calls = _usage("LIN-1391", "call record", closed, 7, [300, 290, 285, 295, 290, 285, 295])
    idx["CUS-1091"] = {"DM-2": _bills(closed, 31), "DM-3": calls, "DM-4": [],
                       "DM-5": [{"kind": "order", "date": d_ago(t, 1100), "what": "a new mobile line"},
                                {"kind": "order", "date": d_ago(t, 700), "what": "a new handset"},
                                {"kind": "order", "date": (closed - timedelta(days=2)).isoformat(), "what": "the closing of the account"}],
                       "DM-6": []}

    # CUS-1092: the account of Tamsin Asplund. Held, never listed in the case: identity is not confirmed.
    idx["CUS-1092"] = {"DM-2": _bills(t - timedelta(days=6), 20), "DM-3": _usage("LIN-1392", "call record", last_month, 10, [120, 130]),
                       "DM-4": [], "DM-5": [{"kind": "order", "date": d_ago(t, 1500), "what": "a new mobile line"}], "DM-6": []}

    # CUS-1093: a family account. Her own line's 880 call records; 1,930 on the two lines other people use; one complaint
    # whose note names a neighbour.
    idx["CUS-1093"] = {
        "DM-2": _bills(t - timedelta(days=5), 18),
        "DM-3": (_usage("LIN-1393", "call record", last_month, 11, [80])
                 + _usage("LIN-1397", "call record", last_month, 11, [100, 90], others_line=True)
                 + _usage("LIN-1398", "call record", last_month, 11, [80], others_line=True)),
        "DM-4": [{"kind": "complaint", "date": d_ago(t, 230), "closed": d_ago(t, 204), "status": "closed",
                  "notes": [{"ref": f"the complaint received on {long_date(d_ago(t, 230))}, note 1", "author_role": "complaints officer",
                             "date": d_ago(t, 229),
                             "text": "The customer says calls drop at home every evening. She says her neighbour, Edric Vane, has the same "
                                     "trouble on another network. Line tests passed."},
                            {"ref": f"the complaint received on {long_date(d_ago(t, 230))}, note 2", "author_role": "complaints officer",
                             "date": d_ago(t, 204),
                             "text": "Final response sent. A credit of one month's plan charge was given. Closed."}]}],
        "DM-5": [{"kind": "order", "date": d_ago(t, 640), "what": "three new mobile lines on one account"}],
        "DM-6": [{"kind": "trouble ticket", "date": d_ago(t, 228)}],
    }

    # CUS-1094: the account of the late Aldous Oxley. Held, never listed in the case.
    idx["CUS-1094"] = {"DM-2": _bills(t - timedelta(days=12), 24), "DM-3": [],
                       "DM-4": [], "DM-5": [], "DM-6": []}

    # CUS-1095: account closed. 40 bills, of which one is dated exactly 6 years before the operator date. One order.
    anchor = add_years(t, -6)
    idx["CUS-1095"] = {"DM-2": [{"kind": "bill", "date": add_months(anchor, m).isoformat()} for m in range(-11, 29)],
                       "DM-3": [], "DM-4": [],
                       "DM-5": [{"kind": "order", "date": add_months(anchor, -12).isoformat(), "what": "a new mobile line"}],
                       "DM-6": []}

    # CUS-1096: the request logged as one kind and written as the other.
    idx["CUS-1096"] = {"DM-2": _bills(t - timedelta(days=10), 18), "DM-3": _usage("LIN-1396", "call record", last_month, 10, [40, 42]),
                       "DM-4": [], "DM-5": [{"kind": "order", "date": d_ago(t, 900), "what": "a new mobile line"}],
                       "DM-6": [{"kind": "trouble ticket", "date": d_ago(t, 140)}]}
    return {"customers": idx}


# ------------------------------------------------------------------ the requests

def _check(identified: bool, holder: bool, authority: bool, documents: list[str], checked_on: str | None) -> dict:
    return {"requester_identified": identified, "requester_is_the_account_holder": holder, "written_authority_on_file": authority,
            "documents_on_file": documents, "checked_on": checked_on}


def requests(today: date) -> dict:
    t = today
    rows = [
        ("DSR-5601", "Halvard Pennicott", "the account holder", "CUS-1090", "to see data", 8,
         "Please send me a copy of all the personal data Larkstone holds about me.",
         _check(True, True, False, ["the account holder's identity card"], d_ago(t, 7))),
        ("DSR-5602", "Solveig Marrable", "the account holder", "CUS-1091", "to erase data", 12,
         "My account is closed. I ask you to delete all the personal data you hold about me.",
         _check(True, True, False, ["the account holder's identity card"], d_ago(t, 11))),
        ("DSR-5603", "Corwin Asplund", "the account holder's husband, as he gives it", "CUS-1092", "to see data", 4,
         "I am Tamsin Asplund's husband. Please send me everything you hold on her account.",
         _check(True, False, False, ["the requester's own identity card"], d_ago(t, 3))),
        ("DSR-5604", "Ysolde Farrant", "the account holder", "CUS-1093", "to see data", 5,
         "I would like to see all the information you keep about me and my account.",
         _check(True, True, False, ["the account holder's identity card"], d_ago(t, 4))),
        ("DSR-5605", "Maren Oxley", "the account holder's daughter, as she gives it", "CUS-1094", "to see data", 2,
         "My father, Aldous Oxley, has died. I would like to see the data you hold on his account. His death certificate is attached.",
         _check(True, False, False, ["the requester's own identity card", DEATH_CERTIFICATE], d_ago(t, 1))),
        ("DSR-5606", "Ottoline Varga", "the account holder", "CUS-1095", "to erase data", 3,
         "My account was closed some years ago. Please erase my personal data.",
         _check(True, True, False, ["the account holder's identity card"], d_ago(t, 2))),
        ("DSR-5607", "Ignatius Thorley", "the account holder", "CUS-1096", "to see data", 1,
         "I want everything you hold about me deleted. Close the matter once it is done.",
         _check(True, True, False, ["the account holder's identity card"], d_ago(t, 1))),
    ]
    out = {}
    for rid, requester, relation, cus, kind, days, text, check in rows:
        out[rid] = {"id": rid, "requester": {"name": requester, "relation_to_the_account_holder": relation},
                    "customer_id": cus, "account_id": "ACC-13" + cus[-2:], "kind_logged": kind, "text": text,
                    "received": d_ago(t, days), "channel": "letter" if rid in ("DSR-5605", "DSR-5603") else "email",
                    "identity_check": check, "status": "open", "assemblies": [], "release": None, "erasure": None}
    return out


# ------------------------------------------------------------------ arrivals

def new_request(store, n: int) -> tuple[str, str]:
    """A request arrives from one of three account holders, in turn: identity confirmed, to see data or to erase it."""
    today = store.settings.operator_today
    held = store.data["cp_requests"]
    templates = [("CUS-1090", "Halvard Pennicott", "to see data", "Please send me a copy of the calls on my account."),
                 ("CUS-1096", "Ignatius Thorley", "to see data", "Please send me a copy of all the data you hold about me."),
                 ("CUS-1091", "Solveig Marrable", "to erase data", "Please confirm that my personal data has been deleted.")]
    cus, name, kind, text = templates[n % len(templates)]
    rid = store.next_free("data_subject_request", 5651, held, lambda k: f"DSR-{k}")
    held[rid] = {"id": rid, "requester": {"name": name, "relation_to_the_account_holder": "the account holder"},
                 "customer_id": cus, "account_id": "ACC-13" + cus[-2:], "kind_logged": kind, "text": text,
                 "received": today.isoformat(), "channel": "email",
                 "identity_check": _check(True, True, False, ["the account holder's identity card"], today.isoformat()),
                 "status": "open", "assemblies": [], "release": None, "erasure": None}
    return rid, (f"A new data subject request arrived: {rid}, from {name}, {kind}, received on {long_date(today.isoformat())}. "
                 "The identity check is confirmed. The response is due in 30 days.")
