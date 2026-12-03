"""Seed of the operations system, the base: what is monitored and the maintenance windows in which work on production
systems may be done.

The operations system is where monitoring and backup keep their records. A part adds its own records beside these, each
in a module seed_operations_<part>.py, found by file name: alerts, availability, backup jobs and runs, restore tests. A
part never changes a record of this file.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# configuration item (from the service desk system), how it is watched
MONITORED = [
    ("CI-2001", "mail flow and queue length"), ("CI-2002", "port status and load"), ("CI-2003", "sessions and load"),
    ("CI-2004", "link status and loss"), ("CI-2005", "response time and errors"), ("CI-2006", "storage, load and replication"),
    ("CI-2008", "response time and errors"), ("CI-2009", "response time and errors"), ("CI-2010", "access points"),
    ("CI-2011", "storage and load"), ("CI-2012", "print queues"), ("CI-2013", "control loop and load"),
    ("CI-2014", "control loop and load"), ("CI-2015", "response time and errors"), ("CI-2016", "replication and load"),
    ("CI-2017", "sign-in errors"), ("CI-2018", "job results and storage"), ("CI-2020", "check-ins"),
]

# window, name, hours, days from the company date of its next four dates, the services it is for, what it is for
WINDOWS = [
    ("MW-1", "Weekly infrastructure window", "02:00 to 06:00", (6, 13, 20, 27), ["SVC-102", "SVC-106", "SVC-111", "SVC-112"],
     "planned changes of any risk"),
    ("MW-2", "Monthly ERP and warehouse window", "01:00 to 05:00", (6, 34, 62, 97), ["SVC-103", "SVC-105"],
     "planned changes to the ERP and the warehouse system"),
    ("MW-3", "Monthly plant floor window, while the lines are stopped", "22:00 to 04:00 the next day", (12, 40, 68, 103),
     ["SVC-109"], "planned changes to the plant floor systems"),
    ("MW-4", "Daily end-user devices window", "12:00 to 13:30 and 18:00 to 22:00", (1, 2, 3, 4), ["SVC-107", "SVC-101"],
     "updates of laptops, tablets and phones"),
]


def build_operations(today: date) -> dict:
    return {
        "op_monitored": [{"configuration_item_id": c, "watched_for": w} for c, w in MONITORED],
        "op_windows": {w: {"id": w, "name": n, "hours": hours, "next_dates": [d_ago(today, -k) for k in ahead],
                           "services": list(s), "for": f} for w, n, hours, ahead, s, f in WINDOWS},
    }


def build(today: date) -> dict:
    return build_operations(today)


def counts(d: dict) -> dict:
    return {"monitored items": len(d.get("op_monitored", {}))}


EVENTS: dict = {}
