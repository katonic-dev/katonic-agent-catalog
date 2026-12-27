"""Seed of the resolution part of the service desk system: the resolution rules IT-RS-1 to IT-RS-4, the resolved tickets
SDT-4611 to SDT-4617, each with the work notes its technician kept and no resolution note yet, and the closed tickets
SDT-4618 and SDT-4619, each with its note.

A technician keeps work notes on a ticket while working it: what was found, what was done, what the person said. When
the ticket is resolved, the resolution note says in short what the cause was, what fixed it and whether the person
confirmed it works. Resolution Notes drafts that note: a model picks, for the cause, the fix and the confirmation, the
one work note that says it, with the words of that note it rests on, and the system measures each pick and works out
whether the ticket was resolved within the target of its priority. The rules are ITP-18.

The tickets hold no configuration item and are in no queue scan, so no other part counts them. Every time is laid back
from the company date on the ticket's own clock. SDT-4616 to SDT-4619 are for closing and reopening a ticket
(systems/servicedesk_decisions.py): the two closed ones stand on both sides of the 14 days in which IT-AU-14 lets a ticket
be reopened.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import at, d_ago, working_minutes_back
from .seed_servicedesk import free_id

SET = "sd_tickets_resolution"
WALL_CLOCK = ("P1", "P2")

RULES = [
    ("IT-RS-1", "Cause", "The resolution note says what the cause was, from the work notes. Where no note says it, the "
     "technician writes it or says it is not known."),
    ("IT-RS-2", "Fix", "The resolution note says what fixed it, from the work notes."),
    ("IT-RS-3", "Confirmed", "A ticket is closed only once the person who raised it confirms it works, and a work note "
     "says so. (ITP-18)"),
    ("IT-RS-4", "Within target", "The ticket was resolved within the resolution target of its priority, on its clock. "
     "(ITP-18)"),
]


def back(priority: str, last: str, minutes: int) -> str:
    if priority in WALL_CLOCK:
        return (datetime.fromisoformat(last) - timedelta(minutes=minutes)).isoformat(timespec="minutes")
    return working_minutes_back(last, minutes)


# ticket, title, description, priority, group, technician, who raised it, clock minutes from opening to resolving,
# work notes: (clock minutes before resolving, text)
TICKETS = [
    ("SDT-4611", "Remote access client will not connect", "The remote access client stops at connecting and then fails.",
     "P3", "SDG-4", "EMP-3605", "EMP-3047", 420, [
         (400, "Called the person. The client says the device certificate has expired."),
         (300, "Renewed the device certificate from device management and restarted the client."),
         (30, "The person confirmed the client connects and the file shares open."),
     ]),
    ("SDT-4612", "Printer by the finance office jams", "The printer by the finance office jams on every job.",
     "P3", "SDG-2", "EMP-3019", "EMP-3003", 600, [
         (580, "Asked for the printer's asset tag."),
         (400, "A torn label was stuck in the rear tray. Took it out."),
         (380, "Printed ten test pages without a jam."),
     ]),
    ("SDT-4613", "Email will not send", "Emails stay in the outbox. Receiving works.", "P4", "SDG-2", "EMP-3615",
     "EMP-3052", 900, [
         (880, "Asked the person for a screenshot of the outbox."),
         (600, "The mailbox is over its size limit, so sending is blocked."),
         (500, "Archived the items older than two years. The mailbox is now under its limit."),
         (60, "The person confirmed that emails send again."),
     ]),
    ("SDT-4614", "Laptop fan runs loud and the laptop is hot", "The laptop is hot and the fan never stops.",
     "P3", "SDG-2", "EMP-3019", "EMP-3044", 2400, [
         (2300, "Ordered a new fan from the supplier."),
         (200, "The fan had failed. Fitted the new fan."),
         (40, "The person confirmed the laptop runs cool and quiet."),
     ]),
    ("SDT-4615", "Month-end report runs for hours", "The month-end report has run for three hours and holds the queue.",
     "P2", "SDG-6", "EMP-3614", "EMP-3004", 300, [
         (280, "Looked at the report server. Nothing in its logs."),
         (120, "Restarted the report service. The report ran in four minutes."),
         (20, "The person confirmed the month-end report runs and the queue is clear."),
     ]),
    ("SDT-4616", "Remote access drops on the train", "The remote access session ends each time the train changes mast.",
     "P3", "SDG-4", "EMP-3605", "EMP-3047", 420, [
         (400, "The client was set to end the session when the address changes."),
         (300, "Turned on the setting that keeps the session when the address changes."),
         (30, "The person confirmed the session stayed up on the way to work."),
     ]),
    ("SDT-4617", "Printer by the goods-in desk prints faint", "Labels from the printer by the goods-in desk are hard to read.",
     "P3", "SDG-2", "EMP-3019", "EMP-3047", 600, [
         (580, "Asked for the printer's asset tag."),
         (400, "The toner was nearly empty. Fitted a new one."),
         (380, "Printed ten test labels, all dark."),
     ]),
]
# ticket, title, description, technician, who raised it, days ago it was resolved and closed, its work notes; each P3 with
# the service desk, opened 4 working hours before it was resolved
CLOSED = [
    ("SDT-4618", "Signed out of email every hour", "The mail site asks for a sign-in every hour.", "EMP-3601", "EMP-3047", 14, [
        (200, "The browser was set to clear its cookies every hour."),
        (150, "Took the mail site off the list the browser clears."),
        (20, "The person confirmed they stay signed in."),
    ]),
    ("SDT-4619", "Shared calendar is missing", "The shared calendar of the team is gone from the list.", "EMP-3602", "EMP-3047", 15, [
        (200, "The calendar was hidden in the person's own list."),
        (150, "Showed the calendar again in the list."),
        (20, "The person confirmed the calendar is back."),
    ]),
]


def ticket(resolved: str, tid, title, description, p, group, tech, raised_by, minutes, notes) -> dict:
    return {"id": tid, "kind": "incident", "title": title, "description": description, "category_id": None,
            "service_id": None, "configuration_item_id": None, "impact": None, "urgency": None, "priority": p,
            "support_group_id": group, "assignee_id": tech, "opened_by": raised_by,
            "opened_at": back(p, resolved, minutes), "first_response_at": back(p, resolved, minutes - 10),
            "resolved_at": resolved, "waits": [], "status": "resolved", "resolution_note": None,
            "work_notes": [{"note": f"N{n}", "at": back(p, resolved, m), "by": tech, "text": text}
                           for n, (m, text) in enumerate(notes, start=1)]}


def note_of(**parts) -> dict:
    """A resolution note as a closed ticket holds it: for the cause, the fix and the confirmation, the work note and its
    words. The note is None for a cause the technician wrote, where no work note says it."""
    return {part: {"note": note, "words": words} for part, (note, words) in parts.items()}


def tickets(today: date) -> dict:
    out = {row[0]: ticket(at(today, 0, "09:30"), *row) for row in TICKETS}
    for tid, title, description, tech, raised_by, ago, notes in CLOSED:
        words = [(f"N{n}", text.rstrip(".")) for n, (_, text) in enumerate(notes, start=1)]
        out[tid] = {**ticket(at(today, ago, "17:00"), tid, title, description, "P3", "SDG-1", tech, raised_by, 240, notes),
                    "status": "closed", "closed_on": d_ago(today, ago),
                    "resolution_note": note_of(cause=words[0], fix=words[1], confirmed=words[2])}
    return out


ARRIVALS = [
    ("Sign-in loops back to the start page", "P3", "SDG-1", "EMP-3601", "EMP-3041", 240, [
        (230, "The browser held an old sign-in cookie."),
        (200, "Cleared the browser's cookies for the sign-in page."),
        (20, "The person confirmed that sign-in works."),
    ]),
]


def _arrive(store, n: int):
    """A ticket just resolved, with its work notes and no resolution note yet."""
    title, p, group, tech, raised_by, minutes, notes = ARRIVALS[n % len(ARRIVALS)]
    tid = free_id(store, "SDT", 5981 + n)
    resolved = at(store.settings.company_today, 0, "11:00")
    store.data.setdefault(SET, {})[tid] = {
        "id": tid, "kind": "incident", "title": title, "description": title + ".", "category_id": None,
        "service_id": None, "configuration_item_id": None, "impact": None, "urgency": None, "priority": p,
        "support_group_id": group, "assignee_id": tech, "opened_by": raised_by, "opened_at": back(p, resolved, minutes),
        "first_response_at": back(p, resolved, minutes - 10), "resolved_at": resolved, "waits": [], "status": "resolved",
        "resolution_note": None,
        "work_notes": [{"note": f"N{k}", "at": back(p, resolved, m), "by": tech, "text": text}
                       for k, (m, text) in enumerate(notes, start=1)]}
    return tid, f"A ticket, {tid}, was resolved. Its resolution note is to be written."


EVENTS = {"ticket-resolved": _arrive}


def build(today: date) -> dict:
    return {SET: tickets(today), "sd_resolution_rules": {r: {"id": r, "title": t, "words": w} for r, t, w in RULES}}
