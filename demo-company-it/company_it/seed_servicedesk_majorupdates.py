"""Seed of the major incident part of the service desk system: the update rules IT-MU-1 to IT-MU-5 and the open major
incidents MJI-4801 to MJI-4806, each with the log of its incident call since the last update and an update asked for.

While a major incident is open, the major incident manager sends an update to the people affected at least every hour
(ITP-16). An update says where things stand, who is affected, what is done next and what people can do meanwhile, each
from the log of the incident call. Major Incident Update Draft drafts it: a model picks, for each of the four, the one
log entry that says it, with the words of that entry it rests on, and the system measures each pick and works out
whether the update was asked for within the hour of the last one.

The major incidents are in a set of their own and hold no configuration item and no ticket, so no other part counts
them. Every time is on the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

SET = "sd_major_incidents"
MAJOR_INCIDENT_MANAGER = "EMP-3616"
UPDATE_MINUTES = 60

RULES = [
    ("IT-MU-1", "Where it stands", "The update says where things stand, from the log of the incident call."),
    ("IT-MU-2", "Who is affected", "The update says who is affected and what they cannot do, from the log."),
    ("IT-MU-3", "What is done next", "The update says what is done next, from the log. It gives no time by which the "
     "service will be back unless the log gives one."),
    ("IT-MU-4", "Meanwhile", "The update says what people can do meanwhile, where the log gives it."),
    ("IT-MU-5", "Within the hour", "An update goes to the people affected at least every hour until the incident is "
     "resolved. (ITP-16)"),
]

# major incident, title, what happened, declared at, last update at, update asked for at, log of the call: (clock, text)
INCIDENTS = [
    ("MJI-4801", "ERP cannot be reached", "No one can open the ERP.", "08:20", "09:00", "09:50", [
        ("09:10", "The database team found the log disk of the ERP database full."),
        ("09:20", "No one in finance, purchasing or the order desk can open the ERP."),
        ("09:35", "The log disk is being extended, and the database will be started after it."),
        ("09:40", "The order desk takes orders on the paper form until the ERP is back."),
    ]),
    ("MJI-4802", "Network down at Northgate", "The Northgate site has no network.", "13:05", "13:30", "14:45", [
        ("13:40", "The second core switch at Northgate does not answer."),
        ("13:50", "The whole Northgate site has no network, and the handhelds cannot scan."),
        ("14:30", "An engineer is on the way to the site with a spare switch."),
    ]),
    ("MJI-4803", "Email is down", "No email is sent or received.", "12:30", "13:00", "13:55", [
        ("13:10", "Still looking. Nothing found in the logs of the mail gateway."),
        ("13:20", "No email is sent or received, at every site."),
        ("13:35", "Urgent messages can go by the chat tool, which works."),
    ]),
    ("MJI-4804", "Order site answers with an error page", "Customers see an error page on the order site.", "09:45",
     "10:30", "11:20", [
         ("10:40", "The new version was rolled back and the error rate is falling."),
         ("10:50", "About one customer in three sees an error page."),
         ("11:10", "The team watches the error rate for thirty minutes. Tell everyone the incident is over."),
     ]),
    ("MJI-4805", "Payroll system down on a pay run", "The payroll system cannot be opened.", "14:00", "14:30", "15:30", [
        ("14:40", "The primary database of the payroll system has failed, and payroll staff cannot open the pay run."),
        ("15:10", "The standby database is being started."),
    ]),
    # the incident an update is sent on: no agent's case
    ("MJI-4806", "File shares cannot be opened at Northgate", "No one at Northgate can open the file shares.", "08:30",
     "09:00", "09:50", [
         ("09:10", "The file server at Northgate stopped when its disk controller failed."),
         ("09:20", "No one at Northgate can open or save a file on the shares."),
         ("09:35", "The shares are being started on the standby server."),
         ("09:40", "Files can be saved on the laptop and sent by email until the shares are back."),
     ]),
]


def record(today: date, mid, title, description, declared, last, asked, log) -> dict:
    return {"id": mid, "title": title, "description": description, "priority": "P1",
            "major_incident_manager_id": MAJOR_INCIDENT_MANAGER, "declared_at": at(today, 0, declared),
            "last_update_at": at(today, 0, last), "update_asked_at": at(today, 0, asked), "status": "open",
            "call_log": [{"entry": f"L{n}", "at": at(today, 0, clock), "text": text}
                         for n, (clock, text) in enumerate(log, start=1)]}


def incidents(today: date) -> dict:
    return {row[0]: record(today, *row) for row in INCIDENTS}


ARRIVALS = [
    ("Sign-in fails at every site", "10:00", "10:30", "11:20", [
        ("10:40", "Both directory servers at head office refuse sign-ins."),
        ("10:50", "No one who signs in afresh can reach any system. People already signed in can work."),
        ("11:10", "The directory servers are being restarted one at a time."),
    ]),
]


def _arrive(store, n: int):
    """A major incident whose next update is asked for, with the log of its call since the last one."""
    title, declared, last, asked, log = ARRIVALS[n % len(ARRIVALS)]
    mid = f"MJI-{5931 + n}"
    store.data.setdefault(SET, {})[mid] = record(store.settings.company_today, mid, title, title + ".", declared, last,
                                                 asked, log)
    return mid, f"The next update of major incident {mid} is asked for."


EVENTS = {"update-due": _arrive}


def build(today: date) -> dict:
    return {SET: incidents(today), "sd_major_update_rules": {r: {"id": r, "title": t, "words": w} for r, t, w in RULES}}
