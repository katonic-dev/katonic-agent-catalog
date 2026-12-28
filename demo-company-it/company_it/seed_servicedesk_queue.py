"""Seed of the queue part of the service desk system: the breach rules IT-BR-1 to IT-BR-4, the open tickets SDT-4211 to
SDT-4252 and the queue scans SDQ-4501 to SDQ-4505, one for each of five support groups.

A queue scan is what the service desk tool runs each morning for one support group: the open tickets in its queue at
that moment, by id. Each ticket has a priority from its impact and urgency, a time it was opened, a first response or
none yet, and the times it waited: on the person who raised it, which stops the clock, or on someone else. The
clock of a P1 or P2 ticket runs every hour; the clock of a P3 or P4 ticket runs in working hours. Every time is laid
back from the scan on the ticket's own clock, so the minutes used hold whatever the company date. The rules are ITP-18.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import at, working_minutes_back

RULES = [
    ("IT-BR-1", "The targets", "A ticket's first response and its resolution are due within the targets of its priority. "
     "(ITP-18)"),
    ("IT-BR-2", "The clock", "The clock of a P1 or P2 ticket runs every hour of every day; the clock of a P3 or P4 ticket "
     "runs from 08:00 to 18:00 on working days. (ITP-18)"),
    ("IT-BR-3", "Waiting on the person who raised it", "The clock stops while a ticket waits on the person who raised it. "
     "(ITP-18)"),
    ("IT-BR-4", "At risk", "A ticket with a quarter of a target's time or less left is at risk. (ITP-18)"),
]
WALL_CLOCK = ("P1", "P2")
REQUESTER = "the person who raised it"
SCAN_CLOCK = "10:00"


def back(priority: str, last: str, minutes: int) -> str:
    """The time the given minutes before the last time, on the clock of the priority."""
    if priority in WALL_CLOCK:
        return (datetime.fromisoformat(last) - timedelta(minutes=minutes)).isoformat(timespec="minutes")
    return working_minutes_back(last, minutes)


# ticket, kind, title, category, service, impact, urgency, priority, group, assignee, who raised it, the clock minutes
# from opening to the first response (None: none yet), the clock minutes the ticket ran before a wait that lasts to the
# scan or before the scan, and that wait (who it waits on, clock minutes before the scan it began) or None
TICKETS = [
    ("SDT-4211", "incident", "Docking station gives no picture on the desk screens", "SDC-4", "SVC-107", "one person",
     "work has stopped", "P3", "SDG-2", None, "EMP-3041", None, 300, None,
     "The laptop charges on the docking station but neither desk screen shows a picture."),
    ("SDT-4212", "incident", "Calendar invites arrive twice", "SDC-3", "SVC-101", "a team or a site", "work can go on",
     "P3", "SDG-2", "EMP-3615", "EMP-3044", None, 150, None,
     "Every invite to the customer service team arrives twice, and declining one declines both."),
    ("SDT-4213", "incident", "Second floor printer jams on every job", "SDC-7", "SVC-108", "a team or a site",
     "work is slowed", "P3", "SDG-2", "EMP-3019", "EMP-3003", 30, 600, (REQUESTER, 900),
     "The printer by the finance office jams on every job. The service desk asked for the printer's asset tag."),
    ("SDT-4221", "incident", "Warehouse pick lists do not print at Northgate", "SDC-9", "SVC-105",
     "the whole company or a tier 1 service", "work has stopped", "P1", "SDG-6", "EMP-3604", "EMP-3033", 12, 200, None,
     "No pick list prints at Northgate since the morning shift began; the pickers work from the screens."),
    ("SDT-4222", "incident", "Month-end ERP report runs for hours", "SDC-8", "SVC-103",
     "the whole company or a tier 1 service", "work is slowed", "P2", "SDG-6", "EMP-3614", "EMP-3004", 25, 360, None,
     "The month-end balance report has run for three hours and holds other reports in the queue."),
    ("SDT-4223", "incident", "Field service app lists the previous day's jobs first", "SDC-11", "SVC-110", "a team or a site",
     "work is slowed", "P3", "SDG-6", "EMP-3604", "EMP-3052", 45, 500, None,
     "The engineers' job list opens on the day before; they scroll to find the day's jobs."),
    ("SDT-4231", "incident", "Ferry Row internet line drops every afternoon", "SDC-6", "SVC-102", "a team or a site",
     "work is slowed", "P3", "SDG-4", "EMP-3605", "EMP-3047", 20, 300, ("the line supplier", 700),
     "The Ferry Row site loses its internet line for a few minutes each afternoon. The line supplier is testing it."),
    ("SDT-4232", "incident", "Meeting room 3 wifi drops video calls", "SDC-6", "SVC-102", "a team or a site",
     "work can go on", "P3", "SDG-4", "EMP-3605", "EMP-3058", 60, 400, None,
     "Video calls in meeting room 3 freeze for a few seconds every few minutes."),
    ("SDT-4241", "incident", "Cannot sign in after the phone was replaced", "SDC-1", "SVC-111", "one person",
     "work has stopped", "P3", "SDG-1", "EMP-3601", "EMP-3046", 15, 90, None,
     "The authenticator app was on the old phone. The person is confirmed by video call before any reset."),
    ("SDT-4242", "request", "Authenticator app to move to a new phone", "SDC-1", "SVC-111", "one person",
     "work is slowed", "P4", "SDG-1", "EMP-3602", "EMP-3040", 120, 400, None,
     "A new company phone arrived; the authenticator app is to move to it before the old one is returned."),
    ("SDT-4251", "request", "Access to the quality share for a visiting auditor", "SDC-2", "SVC-111", "one person",
     "work is slowed", "P4", "SDG-5", "EMP-3610", "EMP-3028", 700, 900, None,
     "A visiting auditor needs to read the quality share for two weeks; an access request is to follow."),
    ("SDT-4252", "request", "Group changes for a team moving floors", "SDC-2", "SVC-111", "a team or a site",
     "work can go on", "P3", "SDG-5", "EMP-3610", "EMP-3055", 100, 1400, None,
     "The service planning team moves to the third floor and needs the floor's printer and room groups."),
]

# scan, support group, tickets it found
SCANS = [
    ("SDQ-4501", "SDG-2", ["SDT-4211", "SDT-4212", "SDT-4213"]),
    ("SDQ-4502", "SDG-6", ["SDT-4221", "SDT-4222", "SDT-4223"]),
    ("SDQ-4503", "SDG-4", ["SDT-4231", "SDT-4232"]),
    ("SDQ-4504", "SDG-1", ["SDT-4241", "SDT-4242"]),
    ("SDQ-4505", "SDG-5", ["SDT-4251", "SDT-4252"]),
]


def tickets(today: date) -> dict:
    scan_at = at(today, 0, SCAN_CLOCK)
    out = {}
    for (tid, kind, title, cat, svc, impact, urgency, priority, group, assignee, raised_by, first, ran, wait,
         text) in TICKETS:
        waits = []
        if wait:
            on, began = wait
            wait_from = back(priority, scan_at, began)
            opened = back(priority, wait_from, ran)
            waits.append({"on": on, "from": wait_from, "to": None})
        else:
            opened = back(priority, scan_at, ran)
        response = back(priority, scan_at, ran - first + (wait[1] if wait else 0)) if first is not None else None
        status = "open" if not wait else ("waiting on the person who raised it" if wait[0] == REQUESTER
                                          else f"waiting on {wait[0]}")
        out[tid] = {"id": tid, "kind": kind, "title": title, "category_id": cat, "service_id": svc,
                    "configuration_item_id": None, "impact": impact, "urgency": urgency, "priority": priority,
                    "support_group_id": group, "assignee_id": assignee, "opened_by": raised_by, "opened_at": opened,
                    "first_response_at": response, "waits": waits, "status": status, "description": text}
    return out


def build(today: date) -> dict:
    scan_at = at(today, 0, SCAN_CLOCK)
    return {
        "sd_breach_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "sd_tickets_queue": tickets(today),
        "sd_queue_scans": {s: {"id": s, "support_group_id": g, "scanned_at": scan_at, "ticket_ids": list(ids),
                               "status": "awaiting the service desk lead"} for s, g, ids in SCANS},
    }


def counts(d: dict) -> dict:
    return {"queue scans": len(d.get("sd_queue_scans", {}))}


def _arrive(store, n: int):
    """A new queue scan: the morning scan of a support group run again, finding the group's open tickets."""
    groups = ["SDG-2", "SDG-6", "SDG-4"]
    group = groups[n % len(groups)]
    sid = f"SDQ-{4901 + n}"
    scan_at = at(store.settings.company_today, 0, f"10:{(5 + n * 7) % 60:02d}")
    found = sorted(t["id"] for k, v in store.data.items() if (k == "sd_tickets" or k.startswith("sd_tickets_"))
                   and isinstance(v, dict) for t in v.values()
                   if t.get("support_group_id") == group and t.get("status") not in ("resolved", "closed") and t["opened_at"] <= scan_at)
    store.data["sd_queue_scans"][sid] = {"id": sid, "support_group_id": group, "scanned_at": scan_at, "ticket_ids": found,
                                         "status": "awaiting the service desk lead"}
    return sid, f"A queue scan, {sid}, finished for {group}. It awaits the service desk lead."


EVENTS = {"queue-scan": _arrive}
