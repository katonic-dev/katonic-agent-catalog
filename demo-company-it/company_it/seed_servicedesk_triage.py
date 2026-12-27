"""Seed of the triage part of the service desk system: the triage rules IT-TR-1 to IT-TR-5 and the new tickets
SDT-4701 to SDT-4706, which nobody has triaged yet.

A new ticket holds only what the person who raised it wrote: a title and a description. Its category, impact, urgency,
priority and support group are empty until it is triaged. Service Desk Ticket Triage proposes them: a model picks the
category, the impact and the urgency from closed lists, each with the words of the ticket it rests on, and the system
measures each pick and works out the priority from the matrix and the support group from the category. The rules are
ITP-18 and the categories of the service desk.

The tickets hold no configuration item and no support group, so no other part of the service desk (the queue scans,
the post-change checks, the problem candidates, the alert reports) counts them.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at
from .seed_servicedesk import free_id

SET = "sd_tickets_triage"

RULES = [
    ("IT-TR-1", "Category", "A new ticket is given one of the service desk's categories, SDC-1 to SDC-12, from what the "
     "person who raised it wrote. Where no category fits, the ticket is triaged by hand."),
    ("IT-TR-2", "Impact", "Impact is how many are stopped or slowed: one person, a team or a site, or the whole company "
     "or a tier 1 service. (ITP-18)"),
    ("IT-TR-3", "Urgency", "Urgency is how soon it hurts: work can go on, work is slowed, or work has stopped. (ITP-18)"),
    ("IT-TR-4", "Priority", "The priority is the one the priority matrix gives for the impact and the urgency. (ITP-18)"),
    ("IT-TR-5", "Support group", "The ticket goes to the support group of its category."),
]
WORDS_RULE = ("A proposed category, impact or urgency rests on words copied from the ticket's title or description. A "
              "pick whose words are not there is for the service desk lead to check before the triage is accepted.")

# ticket, kind, title, description, who raised it, minutes after 07:00 on the company date it was opened
TICKETS = [
    ("SDT-4701", "incident", "Account locked after a password change",
     "I changed my password at the start of the day and now the sign-in page says my account is locked. I cannot open anything "
     "and cannot work.", "EMP-3047", 75),
    ("SDT-4702", "incident", "Warehouse system down at every site",
     "Since 06:10 the warehouse management screens show server not reachable at Northgate and at every other site. No "
     "order can be picked or shipped anywhere.", "EMP-3033", 20),
    ("SDT-4703", "incident", "Ferry Row printers print nothing",
     "None of the printers at the Ferry Row office has printed since the start of the shift. The team walks to the Northgate "
     "office to print the delivery notes, which slows the dispatch.", "EMP-3052", 95),
    ("SDT-4704", "request", "Drawing viewer for my laptop",
     "Please install the drawing viewer on my laptop. I need it for a supplier meeting next month, so there is no "
     "rush.", "EMP-3041", 110),
    ("SDT-4705", "incident", "Coffee machine leaks on the second floor",
     "The coffee machine in the second floor kitchen leaks water onto the floor.", "EMP-3044", 130),
    ("SDT-4706", "incident", "No network at the Ferry Row site",
     "Since 09:15 nobody at the Ferry Row site can reach the network: no email, no ERP and no file shares. The other "
     "sites work.", "EMP-3003", 140),
]


def _clock(minutes: int) -> str:
    hours, rest = divmod(7 * 60 + minutes, 60)
    return f"{hours:02d}:{rest:02d}"


def tickets(today: date) -> dict:
    out = {}
    for tid, kind, title, description, raised_by, minutes in TICKETS:
        out[tid] = {"id": tid, "kind": kind, "title": title, "description": description, "category_id": None,
                    "service_id": None, "configuration_item_id": None, "impact": None, "urgency": None, "priority": None,
                    "support_group_id": None, "assignee_id": None, "opened_by": raised_by,
                    "opened_at": at(today, 0, _clock(minutes)), "first_response_at": None, "waits": [],
                    "status": "new, not triaged"}
    return out


# what a ticket raised on the service portal says, in turn: kind, title, description, who raised it
ARRIVALS = [
    ("incident", "Laptop will not start", "My laptop shows a black screen and does not start, even on the charger. I "
     "cannot work.", "EMP-3044"),
    ("request", "Access to the quality folder", "Please give me access to the quality team's shared folder. I join the "
     "team on the first of next month.", "EMP-3041"),
    ("incident", "Email will not send", "Emails I send stay in the outbox. Receiving works. I can work but it slows "
     "me down.", "EMP-3052"),
]


def _arrive(store, n: int):
    """A new ticket raised on the service portal: the words of the person who raised it, nothing triaged."""
    kind, title, description, raised_by = ARRIVALS[n % len(ARRIVALS)]
    tid = free_id(store, "SDT", 4901 + n)
    store.data.setdefault(SET, {})[tid] = {
        "id": tid, "kind": kind, "title": title, "description": description, "category_id": None, "service_id": None,
        "configuration_item_id": None, "impact": None, "urgency": None, "priority": None, "support_group_id": None,
        "assignee_id": None, "opened_by": raised_by, "opened_at": at(store.settings.company_today, 0, _clock(180 + n)),
        "first_response_at": None, "waits": [], "status": "new, not triaged"}
    return tid, f"A new ticket, {tid}, was raised on the service portal. It awaits triage."


EVENTS = {"ticket-raised": _arrive}


def build(today: date) -> dict:
    return {SET: tickets(today),
            "sd_triage_rules": {r: {"id": r, "title": t, "words": w, "source": "ITP-18" if "ITP-18" in w else
                                    "the categories of the service desk"} for r, t, w in RULES}}
