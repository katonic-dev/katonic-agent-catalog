"""Seed of the reply part of the service desk system: the reply rules IT-RD-1 to IT-RD-4, the open questions
SDT-4801 to SDT-4806 that staff raised on the service portal, and the record of IT help pages that disagree.

A question is a ticket that asks how to do something with the company's IT. It is triaged and waits in the service
desk's queue for a reply. Service Desk Reply Draft drafts the reply: a model picks the one IT help page that answers
the question, with the words of the ticket it rests on, and the system gives the page's own words as the reply,
checks the record of pages that disagree, and checks whether the question names one person's own record, which a page
cannot answer. The rules are ITP-18 and the IT help pages.

The questions hold no configuration item, and their group is the service desk, whose queue no scan reads, so no other
part of the service desk counts them.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at
from .seed_servicedesk import free_id

SET = "sd_tickets_replies"

RULES = [
    ("IT-RD-1", "Page", "A reply to a question is written from the one IT help page that answers it, chosen by what "
     "the person who raised the ticket wrote. Where no page answers it, the reply is written by hand."),
    ("IT-RD-2", "The reply", "The reply gives the page's own words, whole, and adds nothing of its own."),
    ("IT-RD-3", "Pages that disagree", "Where the service desk holds a page as disagreeing with another page, the IT "
     "compliance lead settles which one applies before a reply is sent from it."),
    ("IT-RD-4", "One person's record", "A question about one person's own ticket, request, account or device is "
     "answered from the records by the service desk analyst, not from a page."),
]

# the pages the service desk holds as disagreeing, and what they disagree on (kept, not settled)
DISAGREE = [
    ("HD-1", ["ITP-3", "HOW-3"], "the length of a password", "ITP-3 says at least 14 characters and HOW-3 says at least "
     "12 characters"),
]

# ticket, title, description, who raised it, minutes after 07:00 on the company date it was opened
TICKETS = [
    ("SDT-4801", "Authenticator app on my new phone",
     "I have a new company phone. How do I set up the authenticator app on it so that I can sign in?", "EMP-3044", 60),
    ("SDT-4802", "Tablet left on the train",
     "I left my company tablet on the train on my way in. What do I need to do?", "EMP-3052", 80),
    ("SDT-4803", "Length of a new password",
     "I have to change my password. How long does the new password have to be?", "EMP-3041", 100),
    ("SDT-4804", "Access to the quality folder",
     "How do I get access to the quality team's shared folder? My request ARQ-6003 has had no answer "
     "yet.", "EMP-3047", 115),
    ("SDT-4805", "Canteen menu app",
     "The canteen menu app on the intranet still shows the menu of the week before. Who updates it?", "EMP-3003", 125),
    ("SDT-4806", "Working from home for a week",
     "I will work from home for a week from the first of next month. How do I reach the file shares and the ERP from there?", "EMP-3033", 150),
]

# the patterns of one person's own records, which a page cannot answer
OWN_RECORDS = r"\b(?:SDT|ARQ|ACC|DEV|AST|LAP|PHN|TAB)-\d+\b"


def _clock(minutes: int) -> str:
    hours, rest = divmod(7 * 60 + minutes, 60)
    return f"{hours:02d}:{rest:02d}"


def tickets(today: date) -> dict:
    out = {}
    for tid, title, description, raised_by, minutes in TICKETS:
        out[tid] = {"id": tid, "kind": "question", "title": title, "description": description, "category_id": None,
                    "service_id": None, "configuration_item_id": None, "impact": "one person",
                    "urgency": "work can go on", "priority": "P4", "support_group_id": "SDG-1", "assignee_id": None,
                    "opened_by": raised_by, "opened_at": at(today, 0, _clock(minutes)), "first_response_at": None,
                    "waits": [], "status": "waiting for a reply"}
    return out


# what a question raised on the service portal says, in turn: title, description, who raised it
ARRIVALS = [
    ("Printing from my laptop", "How do I print a document from my laptop at the Northgate office?", "EMP-3044"),
    ("Software for a new project", "How do I ask for a piece of software for a new project?", "EMP-3041"),
    ("Forgotten password", "I have forgotten my password. What do I do?", "EMP-3052"),
]


def _arrive(store, n: int):
    """A new question raised on the service portal, waiting for a reply."""
    title, description, raised_by = ARRIVALS[n % len(ARRIVALS)]
    tid = free_id(store, "SDT", 5951 + n)
    store.data.setdefault(SET, {})[tid] = {
        "id": tid, "kind": "question", "title": title, "description": description, "category_id": None,
        "service_id": None, "configuration_item_id": None, "impact": "one person", "urgency": "work can go on",
        "priority": "P4", "support_group_id": "SDG-1", "assignee_id": None, "opened_by": raised_by,
        "opened_at": at(store.settings.company_today, 0, _clock(200 + n)), "first_response_at": None, "waits": [],
        "status": "waiting for a reply"}
    return tid, f"A question, {tid}, was raised on the service portal. It waits for a reply."


EVENTS = {"question-raised": _arrive}


def build(today: date) -> dict:
    return {SET: tickets(today),
            "sd_reply_rules": {r: {"id": r, "title": t, "words": w} for r, t, w in RULES},
            "sd_help_disagreements": {h: {"id": h, "pages": p, "on": on, "words": w} for h, p, on, w in DISAGREE}}
