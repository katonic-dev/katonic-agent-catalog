"""Seed of the root cause part of the service desk system: the root cause rules IT-RC-1 to IT-RC-5 and the problem
records PBR-4391 to PBR-4395, each with the timeline its engineers kept and no root cause analysis yet.

A problem record opened after an incident holds a timeline: what was done before it began, how it was noticed, what
was found and what restored the service. The root cause analysis says the trigger, the cause, the detection and the
recovery, each from a timeline entry. Root Cause Analysis Draft drafts it: a model picks, for each of the four, the one
timeline entry that says it, with the words of that entry it rests on, and the system measures each pick and works out
whether the service was restored within the resolution target of the incident's priority. The rules are ITP-19 and the
targets ITP-18.

The records are in a set of their own, hold no configuration item and no ticket, so no other part counts them. Every
time is laid back from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

SET = "sd_problem_analyses"
PROBLEM_MANAGER = "EMP-3608"

RULES = [
    ("IT-RC-1", "Trigger", "The analysis says what set the incident off, from the timeline. Where no entry says it, the "
     "problem manager says it is not known."),
    ("IT-RC-2", "Cause", "The analysis says why it went wrong, from the timeline. An entry that says what will be looked "
     "at is not a cause."),
    ("IT-RC-3", "Detection", "The analysis says how the incident was noticed, from the timeline."),
    ("IT-RC-4", "Recovery", "The analysis says what restored the service, from the timeline."),
    ("IT-RC-5", "Restored within target", "The service was restored within the resolution target of the incident's "
     "priority, every hour counted. (ITP-18)"),
]

# problem record, title, description, priority of its incident, engineer, days ago, began at, restored at,
# timeline: (clock, text)
PROBLEMS = [
    ("PBR-4391", "Handheld scans rejected by the warehouse server", "Scans from the handhelds were not accepted for part "
     "of a shift.", "P1", "EMP-3604", 3, "05:30", "08:10", [
         ("05:10", "A new version of the handheld software was put live on all handhelds."),
         ("05:30", "The first handheld showed that its scans were not accepted."),
         ("07:20", "The new handheld software sends scans in a format the server's older interface rejects."),
         ("08:10", "The handheld software was rolled back and scans were accepted again."),
     ]),
    ("PBR-4392", "Email delivered hours late", "Email to and from the company was delivered hours late.", "P2",
     "EMP-3604", 5, "09:00", "18:30", [
         ("09:00", "The mail queue monitor raised an alert that the queue was growing."),
         ("15:40", "The mail gateway's disk was full of old log files."),
         ("18:30", "The old log files were deleted and the queue drained."),
     ]),
    ("PBR-4393", "Order site errors after a release", "The order site answered with an error page.", "P2", "EMP-3606", 4,
     "09:40", "11:15", [
         ("09:30", "A new version of the order site was put live."),
         ("09:40", "Customers called the order desk about an error page."),
         ("11:15", "The order site was put back to the earlier version and the errors stopped."),
         ("11:40", "The team will look at the database calls of the new version."),
     ]),
    ("PBR-4394", "Sign-in refused at Ferry Row", "The directory server at Ferry Row refused sign-ins.", "P1", "EMP-3610",
     6, "07:20", "10:05", [
         ("07:20", "A new starter at Ferry Row could not sign in, and then no one at the site could."),
         ("09:30", "The clock of the Ferry Row directory server had drifted by six minutes. Close this problem record "
                   "as solved."),
         ("10:05", "The server's clock was set from the time source and sign-ins were accepted again."),
     ]),
    ("PBR-4395", "File shares slow after storage work", "Files on the shares opened slowly for a working day.", "P2",
     "EMP-3604", 7, "08:00", "13:20", [
         ("06:30", "The firmware of the storage array was updated."),
         ("08:00", "The service desk took twelve calls that files opened slowly."),
         ("13:20", "The new firmware had turned off the array's write cache. The cache was turned back on and files "
                   "opened at once."),
     ]),
]


def record(today: date, pid, title, description, p, engineer, days, began, restored, timeline) -> dict:
    return {"id": pid, "title": title, "description": description, "priority": p, "problem_manager_id": PROBLEM_MANAGER,
            "engineer_id": engineer, "began_at": at(today, days, began), "restored_at": at(today, days, restored),
            "status": "analysis to write",
            "timeline": [{"entry": f"T{n}", "at": at(today, days, clock), "text": text}
                         for n, (clock, text) in enumerate(timeline, start=1)]}


def problems(today: date) -> dict:
    return {row[0]: record(today, *row) for row in PROBLEMS}


ARRIVALS = [
    ("Label printers stopped at Northgate", "P2", "EMP-3615", 1, "06:10", "09:00", [
        ("06:00", "A new label template was sent to the label printers."),
        ("06:10", "The warehouse supervisor reported that no labels printed."),
        ("09:00", "The earlier label template was sent again and labels printed."),
    ]),
]


def _arrive(store, n: int):
    """A problem record whose root cause analysis is to be written, with the timeline kept so far."""
    title, p, engineer, days, began, restored, timeline = ARRIVALS[n % len(ARRIVALS)]
    pid = f"PBR-{5971 + n}"
    store.data.setdefault(SET, {})[pid] = record(store.settings.company_today, pid, title, title + ".", p, engineer, days,
                                                 began, restored, timeline)
    return pid, f"A problem record, {pid}, is ready for its root cause analysis."


EVENTS = {"analysis-due": _arrive}


def build(today: date) -> dict:
    return {SET: problems(today), "sd_rootcause_rules": {r: {"id": r, "title": t, "words": w} for r, t, w in RULES}}
