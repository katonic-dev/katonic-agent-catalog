"""Seed of the support system, group 4: the service desk's six later agents, each with records of its own.

- Service Level Breach Review: the end-of-day queues of five days, each holding the tickets QTK-47xx open at the close of
  that day with their team, priority, opening time and first response, and the rules SLB-1 to SLB-6.

Every date and time is built from the company date with at(today, days_ago, "HH:MM"); nothing here is a fixed date. No
record of this group is a ticket of su_tickets, so no count, load or list of the other parts changes.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

RULE_TEXT = {
    "SLB-1": "The review reads the open queue the ticketing system recorded at the close of the day named: every ticket "
             "open at that close, with its customer, team, priority, opening time and first response.",
    "SLB-2": "The first response is due by SV-1 at the ticket's priority, from the time the ticket was opened. A first "
             "response recorded at or before the time due is within; one recorded after it is breached; none recorded, with "
             "the time due on a date before the day reviewed, is breached.",
    "SLB-3": "The resolution is due by SV-2 at the ticket's priority, from the time the ticket was opened. A ticket in the "
             "queue is not resolved: its resolution due on a date before the day reviewed is breached.",
    "SLB-4": "A target neither met nor breached whose time due falls on the day reviewed or on the next calendar day is "
             "about to breach. A time due two or more calendar days after the day reviewed is within.",
    "SLB-5": "A ticket with no priority recorded has no target, so its targets cannot be told.",
    "SLB-6": "One row for each ticket of the queue, in the order of the ticket ids. A ticket is marked by the worse of its "
             "two targets: breached, then about to breach, then within.",
}

# day of the queue (days before the company date) -> its tickets:
# (ticket, customer, team, priority, opened (days before, clock), first response (days before, clock) or None)
QUEUES = {
    7: [("QTK-4701", "CUS-601", "Orders and deliveries", "normal", (7, "08:00"), (7, "10:00")),
        ("QTK-4702", "CUS-605", "Accounts and invoices", "low", (8, "14:00"), (7, "09:00")),
        ("QTK-4703", "CUS-611", "Installation and maintenance", "high", (10, "10:00"), (10, "12:30"))],
    6: [("QTK-4711", "CUS-602", "Orders and deliveries", "normal", (8, "15:00"), None),
        ("QTK-4712", "CUS-604", "Installation and maintenance", "urgent", (6, "08:00"), (6, "09:30")),
        ("QTK-4713", "CUS-616", "Returns and refunds", "high", (7, "09:00"), (7, "18:00"))],
    5: [("QTK-4721", "CUS-603", "Returns and refunds", "normal", (16, "09:00"), (16, "15:00")),
        ("QTK-4722", "CUS-617", "Orders and deliveries", "high", (9, "11:00"), (9, "13:00")),
        ("QTK-4723", "CUS-620", "Accounts and invoices", "low", (5, "10:00"), None)],
    4: [("QTK-4731", "CUS-606", "Orders and deliveries", "normal", (5, "16:00"), None),
        ("QTK-4732", "CUS-608", "Installation and maintenance", "normal", (10, "09:00"), (10, "11:00"))],
    3: [("QTK-4741", "CUS-609", "Accounts and invoices", None, (3, "08:30"), None),
        ("QTK-4742", "CUS-615", "Orders and deliveries", "normal", (4, "10:00"), (4, "12:00"))],
}


def queues(today: date) -> dict:
    out = {}
    for back, lines in QUEUES.items():
        day = d_ago(today, back)
        out[day] = {"id": day, "closed_at": at(today, back, "18:00"),
                    "tickets": [{"id": tid, "customer_id": cus, "team": team, "priority": pri,
                                 "opened_at": at(today, *opened), "first_response_at": at(today, *fr) if fr else None,
                                 "state": "open"} for tid, cus, team, pri, opened, fr in lines]}
    return {"su_queue_days": out}


def rules() -> dict:
    return {"su_rules": {rid: {"id": rid, "text": text} for rid, text in RULE_TEXT.items()}}


def build_service(today: date) -> dict:
    out = {**queues(today), **rules(), "su_breach_reviews": {}}
    return out


def counts(d: dict) -> dict:
    return {"end-of-day queues": len(d.get("su_queue_days", {}))}


EVENTS: dict = {}
