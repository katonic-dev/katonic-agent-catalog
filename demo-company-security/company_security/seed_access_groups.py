"""Seed of the group change part of access security: the group change rules SE-GC-1 to SE-GC-4, the directory's groups
SEAG-1 and up, the directory audit log of group changes SEGC-8711 and up, the access tickets SEKT-301 and up, and the
group change reviews SEGR-8701 to SEGR-8704.

The audit log holds each change to a group's members: the minute, the group, whether a member was added or removed,
the member's account, the account that made the change and the ticket it names, or none. An access ticket asks for one
change to one group's members and holds who approved it and when. A group change review covers the changes of a window.
Privileged Group Change Review reads one review with each change to an administrator group matched to its ticket.
The changes in the window of SEGR-8704 are the ones the change decide_group_change is tried on.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

WINDOW_DAYS = 7
RULES = [
    ("SE-GC-1", "Administrator groups", "Each change to the members of an administrator group is reviewed. Changes to "
     "other groups are not."),
    ("SE-GC-2", "Ticket", "A change matches a ticket that names the same group, the same member and the same action, and "
     "is approved."),
    ("SE-GC-3", "Timing", "A change is made on or after the ticket's approval and no more than 7 days after it. Exactly "
     "7 days counts."),
    ("SE-GC-4", "Approver", "The person who approves a ticket is not the person whose account is added."),
]

GROUPS = [
    ("SEAG-1", "Directory administrators", True),
    ("SEAG-2", "Server administrators", True),
    ("SEAG-3", "Firewall administrators", True),
    ("SEAG-9", "Finance report readers", False),
]

# ticket: group, member account, action, approved by, approved days ago and clock, status
TICKETS = [
    ("SEKT-301", "SEAG-1", "SEU-8112", "added", "EMP-3700", 13, "09:10", "approved"),
    ("SEKT-302", "SEAG-3", "SEU-8119", "removed", "EMP-3018", 12, "11:00", "approved"),
    ("SEKT-303", "SEAG-3", "SEU-8120", "added", "EMP-3700", 10, "10:00", "approved"),
    ("SEKT-304", "SEAG-1", "SEU-8118", "added", "EMP-3700", 11, "09:00", "approved"),
    ("SEKT-305", "SEAG-1", "SEU-8113", "added", "EMP-3700", 5, "14:00", "approved"),
    ("SEKT-306", "SEAG-2", "SEU-8111", "added", "EMP-3018", 4, "08:30", "approved"),
    ("SEKT-307", "SEAG-2", "SEU-8115", "added", "EMP-3700", 23, "10:00", "approved"),
    ("SEKT-308", "SEAG-1", "SEU-8116", "removed", "EMP-3709", 22, "15:00", "approved"),
    ("SEKT-309", "SEAG-2", "SEU-8112", "added", "EMP-3700", 17, "09:00", "approved"),
]

# change: days ago and clock, group, action, member account, made by account, ticket named
CHANGES = [
    ("SEGC-8711", 11, "10:05", "SEAG-1", "added", "SEU-8112", "SEU-8111", "SEKT-301"),
    ("SEGC-8712", 10, "16:40", "SEAG-2", "added", "SEU-8117", "SEU-8113", None),
    ("SEGC-8713", 9, "09:30", "SEAG-3", "removed", "SEU-8119", "SEU-8111", "SEKT-302"),
    ("SEGC-8714", 9, "12:15", "SEAG-9", "added", "SEU-8131", "SEU-8113", None),
    ("SEGC-8721", 3, "10:00", "SEAG-3", "added", "SEU-8120", "SEU-8111", "SEKT-303"),
    ("SEGC-8722", 4, "10:00", "SEAG-1", "added", "SEU-8118", "SEU-8111", "SEKT-304"),
    ("SEGC-8723", 2, "11:20", "SEAG-2", "added", "SEU-8113", "SEU-8111", "SEKT-305"),
    ("SEGC-8724", 2, "15:05", "SEAG-2", "added", "SEU-8111", "SEU-8111", "SEKT-306"),
    ("SEGC-8731", 21, "11:00", "SEAG-2", "added", "SEU-8115", "SEU-8111", "SEKT-307"),
    ("SEGC-8732", 20, "09:45", "SEAG-1", "removed", "SEU-8116", "SEU-8111", "SEKT-308"),
    ("SEGC-8741", 17, "14:20", "SEAG-3", "added", "SEU-8117", "SEU-8113", None),
    ("SEGC-8742", 16, "10:00", "SEAG-2", "added", "SEU-8112", "SEU-8111", "SEKT-309"),
    ("SEGC-8743", 15, "16:30", "SEAG-2", "added", "SEU-8162", "SEU-8111", None),
]

# review: window from days ago, window to days ago, opened days ago
REVIEWS = [("SEGR-8701", 14, 8, 7), ("SEGR-8702", 7, 1, 0), ("SEGR-8703", 24, 18, 17),
           ("SEGR-8704", 17, 15, 14)]
STATUS = "open"


def review_record(today: date, rid, start, end, opened) -> dict:
    return {"id": rid, "window_from": d_ago(today, start), "window_to": d_ago(today, end),
            "opened_on": d_ago(today, opened), "status": STATUS}


def build(today: date) -> dict:
    return {
        "ac_group_change_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ac_groups": {g: {"id": g, "name": n, "administrator": adm} for g, n, adm in GROUPS},
        "ac_access_tickets": {t: {"id": t, "group_id": g, "account_id": acc, "action": act, "approved_by": by,
                                  "approved_at": at(today, days, clock), "status": status}
                              for t, g, acc, act, by, days, clock, status in TICKETS},
        "ac_group_changes": {c: {"id": c, "at": at(today, days, clock), "group_id": g, "action": act,
                                 "account_id": acc, "made_by": by, "ticket_id": tk}
                             for c, days, clock, g, act, acc, by, tk in CHANGES},
        "ac_group_change_reviews": {row[0]: review_record(today, *row) for row in REVIEWS},
    }


def counts(d: dict) -> dict:
    return {"group changes": len(d.get("ac_group_changes", {})),
            "group change reviews": len(d.get("ac_group_change_reviews", {}))}


def _arrive(store, n: int):
    """A new review: the window of SEGR-8702 again, opened on the company date."""
    rid = f"SEGR-{8901 + n}"
    store.data["ac_group_change_reviews"][rid] = review_record(store.settings.company_today, rid, 7, 1, 0)
    return rid, f"A group change review is opened, {rid}. It awaits the identity security engineer."


EVENTS = {"group-change-review": _arrive}
