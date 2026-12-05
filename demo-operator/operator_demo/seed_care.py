"""Seed data for the care system: complaints, the complaints code with the public holidays, and call-back requests.

Four record sets: the complaints CMP-15xx as they were received, the complaints code CC-1 to CC-9, the four public
holidays of Meridia, and the call-back requests CB-18xx. The people of the complaints are given to the customer system by
customer_records, with the contacts on their accounts. A complaint names its customer, its account and its line by id and
keeps no copy of them. Dates of birth are fixed dates. Every other date is built from the operator date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import MERIDIA_HOLIDAYS, MONTHS, d_ago, d_ahead, long_date
from .seed_customer import account, contact, customer, line

ACK_WORKING_DAYS = 2      # CC-3
FINAL_DAYS = 30           # CC-4
OMBUDSMAN_DAYS = 56       # CC-6
CONTACT_DAYS = 180        # how far back the read of a complaint lists the contacts on the account
CATEGORIES = ("billing", "service quality", "sales and contract", "customer service", "privacy")
OMBUDSMAN = "Communications Ombudsman of Meridia"
AUTHORITY = "Meridia Communications Authority"

RECEIVED, ACKNOWLEDGED, ANSWERED, CLOSED = "received", "acknowledged", "final response given", "closed"

PLANS = {"PLN-01": ("Mobile Start", "mobile postpaid"), "PLN-02": ("Mobile Plus", "mobile postpaid"),
         "PLN-03": ("Mobile Max", "mobile postpaid"), "PLN-05": ("Home Fibre 300", "home fibre")}

# id number, name, date of birth, identity document number, service address, plan, days since the account was opened,
# months of the minimum term
PEOPLE = [
    (21, "Winifred Calloway", "1984-06-12", "MID-362-190-44", "14 Saltmarsh Lane, Port Ilvane, Meridia", "PLN-02", 498, 12),
    (22, "Leopold Varnham", "1971-02-27", "MID-207-845-63", "6 Quarry Bank, Tallowby, Meridia", "PLN-01", 1310, 12),
    (23, "Beatrix Ormsby", "1989-11-03", "MID-594-021-78", "33 Ferry Road, Marlow Reach, Meridia", "PLN-05", 39, 24),
    (24, "Cuthbert Ainsley", "1996-08-21", "MID-680-337-15", "2 Cinder Path, Tallowby, Meridia", "PLN-03", 201, 12),
    (25, "Philippa Strand", "1978-04-16", "MID-143-768-29", "58 Customs Quay, Port Ilvane, Meridia", "PLN-02", 934, 12),
    (26, "Anselm Corby", "1967-09-08", "MID-455-602-91", "11 Mill Lane, Marlow Reach, Meridia", "PLN-01", 1675, 12),
    (27, "Octavia Renshaw", "1982-01-30", "MID-826-419-06", "9 Orchard Rise, Marlow Reach, Meridia", "PLN-05", 412, 24),
]

# The customers care staff recorded as vulnerable, by the operator's own procedure: id number, and the days before the
# operator date the marker was recorded. The marker carries no reason.
RECORDED_AS_VULNERABLE = {24: 150}


def _term_ends(today: date, opened_days: int, months: int) -> str:
    """The day the minimum term ends: the months of the term after the day the line was opened, counted as 365 days a year."""
    return d_ahead(today, months * 365 // 12 - opened_days)


def customer_records(today: date) -> dict:
    """The seven people of the complaints: CUS-1021 to CUS-1027, each with one account and one line, and the contacts
    CON-1321 to CON-1339 on their accounts."""
    customers, accounts, lines = [], [], []
    for n, name, born, document, address, plan, opened_days, term in PEOPLE:
        number = f"+999 555 22{n}"
        opened = d_ago(today, opened_days)
        plan_name, kind = PLANS[plan]
        marked = RECORDED_AS_VULNERABLE.get(n)
        customers.append(customer(f"CUS-10{n}", name, date_of_birth=born, document_number=document,
                                  recorded_as_vulnerable_on=None if marked is None else d_ago(today, marked)))
        accounts.append(account(f"ACC-13{n}", f"CUS-10{n}", opened=opened, service_address=address, contact_number=number))
        lines.append(line(f"LIN-12{n}", f"ACC-13{n}", number, opened=opened, kind=kind, plan_id=plan, plan_name=plan_name,
                          sim_last_changed=f"{opened}T10:00", opened_with_document_number=document, opened_at_address=address,
                          minimum_term_ends=_term_ends(today, opened_days, term),
                          status_history=[{"status": "active", "from": opened, "to": None, "reason": "line opened"}]))
    fault_from, fault_to = long_date(d_ago(today, 12)), long_date(d_ago(today, 9))
    rows = [
        # the contacts the complaints turn on
        ("CON-1321", 21, 25, "phone", "care agent", "Roam Pass",
         "The customer asked for the Roam Pass zone 2 to be removed from the line. Told her it would be removed."),
        ("CON-1322", 22, 45, "phone", "care agent", "dropped calls",
         "Reported calls dropping at home in Tallowby. A line test was run from the desk and passed."),
        ("CON-1323", 22, 31, "chat", "care agent", "dropped calls",
         "Reported dropped calls at home again. Advised to restart the handset and to report back."),
        ("CON-1324", 22, 19, "phone", "care agent", "dropped calls",
         "Third report of dropped calls at home in Tallowby. Passed to the network team. No reply from the network team is recorded."),
        ("CON-1325", 23, 39, "shop visit", "shop assistant", "sale of home fibre",
         "Home Fibre 300 sold in the Larkstone shop, Marlow Reach. The minimum term of 24 months was explained and the "
         "customer signed the order."),
        ("CON-1326", 24, 18, "phone", "care agent", "leaving early",
         "The customer asked about leaving before the minimum term ends. The early termination fee of USD 50.00 was "
         "explained. It applies."),
        ("CON-1327", 27, 12, "phone", "care agent", "fibre fault",
         f"Reported the home fibre line down since the morning of {fault_from}. Fault raised with the network team."),
        ("CON-1328", 27, 9, "phone", "care agent", "fibre fault",
         f"The customer called to say the line works again. Fault closed on {fault_to}."),
        # plain contacts around them
        ("CON-1329", 21, 88, "chat", "care agent", "data usage", "Asked how to see data usage in the app. Shown."),
        ("CON-1330", 21, 180, "email", "care agent", "copy of a bill", "Asked for a copy of a bill by email. Sent."),
        ("CON-1331", 21, 181, "shop visit", "shop assistant", "SIM size", "Asked for a SIM in the smaller size. Given in the shop."),
        ("CON-1332", 22, 140, "email", "care agent", "contact details", "Asked for bills to go to a new email address. Changed."),
        ("CON-1333", 23, 36, "phone", "care agent", "installation",
         "Asked when the engineer would install the fibre line. The appointment was confirmed."),
        ("CON-1334", 24, 96, "chat", "care agent", "roaming", "Asked whether the plan can be used in Veshara. Answered from the catalogue."),
        ("CON-1335", 25, 75, "phone", "care agent", "late payment fee",
         "Asked why a late payment fee was charged. Told that the payment arrived after the due date."),
        ("CON-1336", 25, 47, "letter", "complaints officer", "complaint file",
         "Letter from the customer asking for a copy of the complaint file. A copy was posted."),
        ("CON-1337", 26, 52, "shop visit", "shop assistant", "handset", "Asked about the price of a new handset. No order made."),
        ("CON-1338", 27, 120, "phone", "care agent", "bill day", "Asked what day of the month the bill is made. Answered."),
        ("CON-1339", 22, 200, "phone", "care agent", "add-on", "Asked about the Device Care add-on. Did not take it."),
    ]
    contacts = [contact(cid, f"ACC-13{n}", date=d_ago(today, days), channel=channel, note=note, line_id=f"LIN-12{n}",
                        author_role=role, about=about)
                for cid, n, days, channel, role, about, note in rows]
    return {"customers": customers, "accounts": accounts, "lines": lines, "contacts": contacts}


# ------------------------------------------------------------------ the complaints code and the holidays

def _code() -> dict:
    clauses = [
        ("CC-1", "What a complaint is",
         "A complaint is any expression of dissatisfaction with Larkstone that expects a response. A question, and a report of "
         "a fault with no dissatisfaction expressed, are not complaints and go to their own teams.",
         "Read from the words of the customer. The system does not read them and does not say whether a record is a complaint.",
         None, None),
        ("CC-2", "Categories",
         "A complaint has one main category: billing, service quality, sales and contract, customer service, or privacy. It may "
         "have a second.",
         "Read from the words of the customer. The system does not sort a complaint.", None, None),
        ("CC-3", "Acknowledgement",
         "A complaint is acknowledged in writing within 2 working days after the day it is received. On the second working day "
         "it is in time.",
         "The system counts the working days after the day received, which is day 0. A working day is not the sixth or the "
         "seventh day of the week and not a public holiday of Meridia.",
         {"value": ACK_WORKING_DAYS, "unit": "working days"},
         "An acknowledgement on the second working day after the day received is in time."),
        ("CC-4", "Final response",
         "The final response is given within 30 days after the day received, weekends and holidays counted. On day 30 it is due "
         "and not late.",
         "The system counts every day after the day received, which is day 0.",
         {"value": FINAL_DAYS, "unit": "days"},
         "On day 30 the final response is due and not late. On day 31 it is late."),
        ("CC-5", "What the final response holds",
         "The final response holds the decision on each point raised, the reasons, any remedies, and the customer's right to go "
         "to the ombudsman with the date from which they may.",
         "Read from the draft by the complaints officer. The system gives the date.", None, None),
        ("CC-6", "The ombudsman",
         f"The customer may go to the {OMBUDSMAN} once they have the final response, or from the day 56 days after the day "
         "received where no final response was given.",
         "The system gives the first day: the day of the final response where one was given, otherwise the day 56 days after "
         "the day received.",
         {"value": OMBUDSMAN_DAYS, "unit": "days"},
         "The customer may go on the day 56 days after the day received, and on any day after it."),
        ("CC-7", "A complaint with an outside body",
         f"A complaint that is with the ombudsman or with the {AUTHORITY} is handled by the regulatory affairs team from the day "
         "Larkstone learns of it. The care desk drafts nothing on it.",
         "The record of a complaint names the outside body, the date and its reference. A draft response is refused on such a "
         "complaint.", None, None),
        ("CC-8", "A medical or safety device",
         "A complaint in which the customer says a medical or safety device depends on the service goes to the senior complaints "
         "officer on the day received.",
         "Read from the words of the customer. The system does not read them.", None, None),
        ("CC-9", "What is given back",
         "A charge the complaints officer finds was billed in error is refunded in full. All other remedies are the complaints "
         "officer's decision.",
         "Decided by the complaints officer. The system decides nothing.", None, None),
    ]
    return {cid: {"id": cid, "title": title, "text": text, "how_it_is_judged": judged, "limit": limit, "exactly_on_the_limit": on_limit}
            for cid, title, text, judged, limit, on_limit in clauses}


def _holidays(today: date) -> dict:
    """The four public holidays of Meridia, each with its date in the operator's year and in the year after."""
    out = {}
    for i, ((month, day), name) in enumerate(sorted(MERIDIA_HOLIDAYS.items()), 1):
        out[f"HOL-{i}"] = {"id": f"HOL-{i}", "name": name, "each_year_on": f"{day} {MONTHS[month - 1]}",
                           "this_year": date(today.year, month, day).isoformat(),
                           "next_year": date(today.year + 1, month, day).isoformat()}
    return out


# ------------------------------------------------------------------ complaints

def complaint(cid: str, *, customer_id: str, account_id: str, line_id: str, received: str, channel: str, about: str, text: str,
              acknowledged: str | None = None, final_response_given: str | None = None, closed: str | None = None,
              bill_ids: list | None = None, external_body: dict | None = None, further_letters: list | None = None) -> dict:
    """One complaint as it was received and logged. about is the few words the member of staff who logged it wrote.
    text is the customer's own words. The record holds no category: nobody has sorted it."""
    status = CLOSED if closed else ANSWERED if final_response_given else ACKNOWLEDGED if acknowledged else RECEIVED
    return {"id": cid, "status": status, "customer_id": customer_id, "account_id": account_id, "line_id": line_id,
            "made_by": "the account holder", "channel": channel, "received": received, "acknowledged": acknowledged,
            "final_response_given": final_response_given, "closed": closed, "about": about, "text": text,
            "bill_ids": list(bill_ids or []), "external_body": external_body, "further_letters": list(further_letters or []),
            "responses_sent": [], "remedies": []}


def _mine(cid: str, n: int, **fields) -> dict:
    return complaint(cid, customer_id=f"CUS-10{n}", account_id=f"ACC-13{n}", line_id=f"LIN-12{n}", **fields)


def _complaints(today: date) -> dict:
    def on(days: int) -> str:
        return long_date(d_ago(today, days))

    out = [
        _mine("CMP-1501", 21, received=d_ago(today, 2), channel="email", about="charge for a Roam Pass", bill_ids=["BIL-4121"],
              text="My latest bill charges me for a Roam Pass zone 2. I rang you on " + on(25) + " and asked for the pass to be "
                   "taken off my line, and I was told it would be. I am unhappy to be charged for something I asked you to "
                   "remove. Please put this right and write to me."),
        _mine("CMP-1502", 22, received=d_ago(today, 15), acknowledged=d_ago(today, 10), channel="letter", about="dropped calls at home",
              text="Calls on my mobile have been dropping at home in Tallowby since " + on(45) + ". I have contacted you three "
                   "times and nothing has changed. My mother's fall alarm uses this line, so a call that drops is a danger to "
                   "her. I expect this to be fixed and I expect an answer in writing."),
        _mine("CMP-1503", 23, received=d_ago(today, 30), acknowledged=d_ago(today, 29), channel="web form", about="length of the minimum term",
              text="I bought home fibre in your shop in Marlow Reach on " + on(39) + ". The assistant told me the contract was "
                   "for 12 months. My paperwork now says 24 months. I would not have signed for 24 months. I want the term put "
                   "to 12 months as I was told."),
        _mine("CMP-1504", 24, received=d_ago(today, 10), channel="email", about="early termination fee",
              text="On " + on(18) + " one of your care agents told me by phone that the early termination fee would be waived "
                   "if I left. I have now been told that the fee of USD 50.00 applies. I was given a promise and I am angry "
                   "that you are going back on it. I do not accept the charge."),
        _mine("CMP-1505", 25, received=d_ago(today, 68), acknowledged=d_ago(today, 67), final_response_given=d_ago(today, 43),
              channel="letter", about="late payment fee",
              text="You charged me a late payment fee although I paid my bill. I asked your care agent on " + on(75) + " and was "
                   "told my payment arrived late. It did not. I want the fee taken off and an apology.",
              external_body={"body": OMBUDSMAN, "kind": "the ombudsman", "date": d_ago(today, 19), "reference": "OMB-M-44718"},
              further_letters=[{"date": d_ago(today, 3), "channel": "letter",
                                "text": "I have taken my complaint to the ombudsman. I am still waiting for the fee to be taken off "
                                        "and I would like to know what you intend to do."}]),
        _mine("CMP-1506", 26, received=d_ago(today, 1), channel="web form", about="fibre in Mill Lane, Marlow Reach",
              text="Could you tell me when fibre will reach Mill Lane in Marlow Reach? I would like to order it when it does."),
        _mine("CMP-1507", 27, received=d_ago(today, 4), acknowledged=d_ago(today, 3), channel="email", about="fibre fault and lost working time",
              text="My home fibre was down from " + on(12) + " to " + on(9) + ". I work from home and could not work on those "
                   "days. This is not good enough. I ask for USD 200.00 for the working time I lost."),
        # two plain complaints by a customer of another area's case: answered and closed
        complaint("CMP-1508", customer_id="CUS-1115", account_id="ACC-1315", line_id="LIN-1325", received=d_ago(today, 61),
                  acknowledged=d_ago(today, 60), final_response_given=d_ago(today, 46), closed=d_ago(today, 46), channel="phone",
                  about="dropped calls",
                  text="My calls keep dropping in the middle of a conversation. I pay for a service that does not work "
                       "properly and I want it looked at."),
        complaint("CMP-1509", customer_id="CUS-1115", account_id="ACC-1315", line_id="LIN-1325", received=d_ago(today, 23),
                  acknowledged=d_ago(today, 22), final_response_given=d_ago(today, 11), closed=d_ago(today, 11), channel="email",
                  about="dropped calls",
                  text="I complained before about dropped calls and they are back. Several calls were cut off again. "
                       "I am not satisfied and I ask you to deal with it."),
    ]
    return {c["id"]: c for c in out}


# ------------------------------------------------------------------ call-back requests

def call_back(cid: str, *, requested_on: str, what_is_asked: str, time_given: str = "none given", asked_by: str = "the customer",
              about: str = "", customer_id: str | None = None, account_id: str | None = None, line_id: str | None = None,
              bill_id: str | None = None, noted_by: str = "agent") -> dict:
    """One request that a member of the care team rings a customer. It books nothing and promises no time."""
    return {"id": cid, "status": "requested", "requested_on": requested_on, "asked_by": asked_by, "customer_id": customer_id,
            "account_id": account_id, "line_id": line_id, "bill_id": bill_id, "about": about, "what_is_asked": what_is_asked,
            "time_given": time_given or "none given", "noted_by": noted_by}


def _call_backs(today: date) -> dict:
    out = [
        call_back("CB-1801", requested_on=d_ago(today, 2), customer_id="CUS-1022", account_id="ACC-1322", line_id="LIN-1222",
                  about="dropped calls at home", noted_by="care agent",
                  what_is_asked="Please have somebody from the network team ring me about the calls that drop.",
                  time_given=f"after 17:00 on {long_date(d_ahead(today, 2))}"),
        call_back("CB-1802", requested_on=d_ago(today, 1), customer_id="CUS-1026", account_id="ACC-1326", line_id="LIN-1226",
                  about="fibre in Mill Lane, Marlow Reach", noted_by="care agent",
                  what_is_asked="Can someone call me when you know the date for fibre in my street?"),
    ]
    return {c["id"]: c for c in out}


def build_care(today: date) -> dict:
    return {"cr_complaints": _complaints(today), "cr_code": _code(), "cr_holidays": _holidays(today),
            "cr_call_backs": _call_backs(today)}


def counts(d: dict) -> dict:
    complaints = d.get("cr_complaints", {}).values()
    return {"complaints": len(d.get("cr_complaints", {})),
            "complaints_with_no_final_response": sum(1 for c in complaints if not c.get("final_response_given")),
            "call_back_requests": len(d.get("cr_call_backs", {}))}


# ------------------------------------------------------------------ arrivals

def _new_complaint(store, n: int) -> tuple[str, str]:
    """A new complaint arrives on the operator date, from one of this system's own customers, and waits to be acknowledged."""
    today = store.settings.operator_today
    templates = [
        (26, "email", "monthly fee charged twice",
         "My bank statement shows the monthly fee taken twice for one month. I am not happy about it. Please return the second "
         "payment and tell me why it happened."),
        (23, "phone", "long wait on the care line",
         "I waited more than forty minutes on your care line and the call was then cut off. Nobody rang me back. That is poor "
         "service and I want an explanation."),
        (27, "web form", "slow fibre in the evenings",
         "My home fibre is far slower in the evenings than the speed I pay for. I have restarted the router many times. "
         "I am dissatisfied and I ask you to fix it."),
    ]
    who, channel, about, text = templates[n % len(templates)]
    complaints = store.data["cr_complaints"]
    cid = store.next_free("complaint", 1521, complaints, lambda k: f"CMP-{k}")
    complaints[cid] = _mine(cid, who, received=today.isoformat(), channel=channel, about=about, text=text)
    person = store.data.get("cu_customers", {}).get(f"CUS-10{who}", {})
    return cid, (f"A new complaint was logged: {cid}, from {person.get('name', 'a customer')} (CUS-10{who}, line LIN-12{who}), "
                 f"received by {channel} on {long_date(today.isoformat())}, about: {about}. It is not acknowledged. It waits for "
                 "a draft response for the complaints officer.")


EVENTS = {"complaint": _new_complaint}
