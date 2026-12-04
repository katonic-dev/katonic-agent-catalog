"""Seed of the service level part of the service desk system: the service level rules IT-SL-1 to IT-SL-5, the tickets
closed in the last months, SDT-5101 to SDT-5503, the availability records AVL-1 to AVL-5, and the service level runs
SLR-8601 to SLR-8605.

A closed ticket is kept as the service desk closed it: its priority, the minutes on its clock to the first response and
to the resolution, and the reason on record where a target was missed. An availability record is what monitoring saved
for one service and one month: each time the service was down, for how long, and whether it was planned work. A service
level run is the monthly run for one service: it lists, by id, the tickets of the service closed in the month and names
the availability record. The rules are ITP-18 and ITP-28.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, period_of

RULES = [
    ("IT-SL-1", "Availability", "A tier 1 service is down for no more than 45 minutes in a month, a tier 2 service for no "
     "more than 240 and a tier 3 service for no more than 480. Planned work that was announced does not count. Exactly "
     "the limit meets the level. (ITP-28)"),
    ("IT-SL-2", "First response", "The level is met when 90% or more of the month's tickets had a first response within "
     "the target of their priority. A response exactly on the target is within it. (ITP-18, ITP-28)"),
    ("IT-SL-3", "Resolution", "The level is met when 90% or more of the month's tickets were resolved within the target "
     "of their priority. A resolution exactly on the target is within it. (ITP-18, ITP-28)"),
    ("IT-SL-4", "A miss has a reason", "A ticket that missed a target carries the reason on record. A miss with no "
     "reason on record goes back to the lead of the support group before the report is signed off. (ITP-28)"),
    ("IT-SL-5", "Sign-off", "The owner of the service signs the month's report off. (ITP-28)"),
]
LEVEL_PERCENT = 90
DOWN_ALLOWED = {1: 45, 2: 240, 3: 480}

# ticket, service, kind, title, priority, the day of the month it was opened, the minutes on its clock to the first
# response and to the resolution, the reason on record for a miss (None: none), and for a ticket resolved a second time
# the minutes on its clock to the second resolution
TICKETS = [
    ("SDT-5101", "SVC-110", "incident", "Job list does not load on tablets at the north depot", "P3", 2, 35, 410, None, None),
    ("SDT-5102", "SVC-110", "request", "Add two engineers to the field service app", "P4", 3, 120, 900, None, None),
    ("SDT-5103", "SVC-110", "incident", "Photos fail to upload from a job", "P3", 5, 60, 1320, None, None),
    ("SDT-5104", "SVC-110", "incident", "Parts list shows the wrong warehouse", "P3", 6, 240, 1800, None, None),
    ("SDT-5105", "SVC-110", "request", "New job type for boiler inspections", "P4", 8, 300, 2400, None, None),
    ("SDT-5106", "SVC-110", "incident", "Signature screen freezes on one tablet", "P4", 9, 90, 700, None, None),
    ("SDT-5107", "SVC-110", "incident", "Jobs do not sync for the whole south region", "P2", 14, 20, 530,
     "waited on the supplier", None),
    ("SDT-5108", "SVC-110", "incident", "Route map is blank", "P3", 16, 45, 600, None, None),
    ("SDT-5109", "SVC-110", "request", "Remove a leaver from the engineer list", "P4", 20, 200, 480, None, None),
    ("SDT-5110", "SVC-110", "incident", "Timesheet totals are a day behind", "P3", 23, 100, 1500, None, None),
    ("SDT-5201", "SVC-102", "incident", "Remote access drops every hour for the sales team", "P2", 4, 18, 300, None, None),
    ("SDT-5202", "SVC-102", "incident", "Wifi is slow in the plant office", "P3", 7, 150, 1100, None, None),
    ("SDT-5203", "SVC-102", "incident", "Site link to the east warehouse is down", "P1", 12, 15, 30, None, None),
    ("SDT-5204", "SVC-102", "request", "Guest wifi for an audit visit", "P4", 19, 240, 1300, None, None),
    ("SDT-5301", "SVC-103", "incident", "Purchase orders cannot be approved", "P2", 3, 22, 410, None, None),
    ("SDT-5302", "SVC-103", "incident", "ERP is down for every user", "P1", 9, 12, 262,
     "cause not found at the first attempt", None),
    ("SDT-5303", "SVC-103", "request", "New cost centre in the ERP", "P4", 13, 420, 2100, None, None),
    ("SDT-5304", "SVC-103", "incident", "Invoice run stops at the tax step", "P2", 17, 25, 440, None, None),
    ("SDT-5305", "SVC-103", "request", "Month-end report for the finance controller", "P3", 24, 130, 1650, None, None),
    ("SDT-5401", "SVC-107", "incident", "Laptop does not charge", "P4", 2, 180, 1400, None, None),
    ("SDT-5402", "SVC-107", "request", "Second screen for a planner", "P4", 4, 510, 2600, None, None),
    ("SDT-5403", "SVC-107", "incident", "Phone does not receive company mail", "P4", 6, 640, 1900,
     "routed to the wrong group first", None),
    ("SDT-5404", "SVC-107", "incident", "Laptop screen flickers", "P4", 10, 400, 2200, None, None),
    ("SDT-5405", "SVC-107", "request", "Tablet for a new engineer", "P4", 11, 600, 2950, None, None),
    ("SDT-5406", "SVC-107", "incident", "Shared laptop in the plant office will not start", "P3", 15, 250, 1700, None, None),
    ("SDT-5407", "SVC-107", "incident", "Keyboard keys stick", "P4", 18, 330, 1200, None, None),
    ("SDT-5408", "SVC-107", "request", "Headset for the customer service desk", "P4", 22, 90, 800, None, None),
    ("SDT-5501", "SVC-101", "incident", "Shared mailbox is missing for the order desk", "P3", 5, 70, 900, None, None),
    ("SDT-5502", "SVC-101", "incident", "Calendar invitations arrive a day late", "P3", 8, 110, 300, None, 2100),
    ("SDT-5503", "SVC-101", "request", "Mailing list for the service planners", "P4", 21, 260, 1000, None, None),
]

# availability record, service, the times down: the day of the month, minutes, planned work or not, what it was, the
# ticket it belongs to
AVAILABILITY = [
    ("AVL-1", "SVC-110", [(14, 95, False, "the sync service stopped", "SDT-5107"),
                          (26, 120, True, "the monthly release", None)]),
    ("AVL-2", "SVC-102", [(12, 30, False, "the site link to the east warehouse failed", "SDT-5203"),
                          (25, 15, False, "a core switch restarted", None),
                          (27, 90, True, "firmware of the core switches", None)]),
    ("AVL-3", "SVC-103", [(9, 62, False, "the database stopped", "SDT-5302")]),
    ("AVL-4", "SVC-107", []),
    ("AVL-5", "SVC-101", []),
]

# run, service
RUNS = [("SLR-8601", "SVC-110"), ("SLR-8602", "SVC-102"), ("SLR-8603", "SVC-103"), ("SLR-8604", "SVC-107"),
        ("SLR-8605", "SVC-101")]
ARRIVAL_SERVICES = ["SVC-110", "SVC-102", "SVC-103"]


def day_of(period: str, day: int) -> str:
    return f"{period}-{day:02d}"


def closed_in(held: list, service: str, period: str) -> list:
    """The tickets of a service closed in a month, by id."""
    return sorted(t["id"] for t in held if t["service_id"] == service and t["closed_in"] == period)


def record_of(held: list, service: str, period: str):
    return next((a["id"] for a in held if a["service_id"] == service and a["period"] == period), None)


def run(today: date, rid: str, service: str, period: str, ids: list, availability) -> dict:
    return {"id": rid, "service_id": service, "period": period, "run_on": d_ago(today, 0), "tickets": list(ids),
            "availability_id": availability, "status": "awaiting the service owner"}


def build(today: date) -> dict:
    period = period_of(today, 1)
    tickets = {}
    for tid, service, kind, title, priority, day, first, resolved, reason, again in TICKETS:
        tickets[tid] = {"id": tid, "kind": kind, "title": title, "service_id": service, "priority": priority,
                        "opened_on": day_of(period, day), "closed_in": period, "first_response_clock_minutes": first,
                        "resolution_clock_minutes": resolved, "miss_reason": reason,
                        "resolved_again_clock_minutes": again, "status": "closed"}
    availability = {i: {"id": i, "service_id": service, "period": period,
                        "times_down": [{"on": day_of(period, day), "minutes": minutes, "planned": planned, "what": what,
                                        "ticket_id": ticket} for day, minutes, planned, what, ticket in down]}
                    for i, service, down in AVAILABILITY}
    runs = {rid: run(today, rid, service, period, closed_in(list(tickets.values()), service, period),
                     record_of(list(availability.values()), service, period)) for rid, service in RUNS}
    return {
        "sd_level_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "sd_closed_tickets": tickets,
        "sd_availability": availability,
        "sd_level_runs": runs,
    }


def counts(d: dict) -> dict:
    return {"closed tickets": len(d.get("sd_closed_tickets", {})), "service level runs": len(d.get("sd_level_runs", {}))}


def _arrive(store, n: int):
    """A new service level run: the monthly run of one service, for the last full month, run again."""
    service = ARRIVAL_SERVICES[n % len(ARRIVAL_SERVICES)]
    today = store.settings.company_today
    period = period_of(today, 1)
    rid = f"SLR-{8901 + n}"
    ids = closed_in(list(store.data["sd_closed_tickets"].values()), service, period)
    record = record_of(list(store.data["sd_availability"].values()), service, period)
    store.data["sd_level_runs"][rid] = run(today, rid, service, period, ids, record)
    return rid, f"A service level run, {rid}, arrived for {service}. It awaits the service owner."


EVENTS = {"service-level-run": _arrive}
