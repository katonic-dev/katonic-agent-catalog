"""Seed of the handover part of security monitoring: the handover rules SE-SH-1 to SE-SH-4, the shifts SESH-9701 and
up and the shift items SEHI-1 and up.

A shift of the security operations room runs eight hours and ends with a handover to the next. A shift item is a piece
of work on the shift's list: what it is, the case it belongs to, what changed during the shift, its owner for the
coming shift, its deadline and whether it was closed. Security Shift Handover reads one shift with each item measured
at the minute of the handover.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

SHIFT_MINUTES = 480
RULES = [
    ("SE-SH-1", "Overdue", "An open item is overdue when its deadline passed before the handover."),
    ("SE-SH-2", "No owner", "An open item with no owner for the coming shift is handed over with no owner, and the "
     "incoming shift lead names one."),
    ("SE-SH-3", "Due this shift", "An open item is due in the coming shift when its deadline falls in the eight hours "
     "after the handover. A deadline exactly eight hours after the handover counts."),
    ("SE-SH-4", "Order", "Overdue items come first, then items with no owner, then items due in the coming shift, then "
     "the other open items, then the items closed during the shift."),
]

# shift: id, name, from (days ago, minute), to (days ago, minute), outgoing lead, incoming lead, items
SHIFTS = [
    ("SESH-9701", "night shift", (1, "22:00"), (0, "06:00"), "EMP-3714", "EMP-3702",
     ["SEHI-1", "SEHI-2", "SEHI-3", "SEHI-4", "SEHI-5"]),
    ("SESH-9702", "late shift", (1, "14:00"), (1, "22:00"), "EMP-3703", "EMP-3714", ["SEHI-11", "SEHI-12"]),
    ("SESH-9703", "day shift", (0, "06:00"), (0, "14:00"), "EMP-3702", "EMP-3703",
     ["SEHI-21", "SEHI-22", "SEHI-23"]),
]

# item: id, what, case, changed during the shift, owner for the coming shift, deadline (days ago, minute), state
ITEMS = [
    ("SEHI-1", "Read the memory image of NG-WS-22", "SEC-6201", "The process tree was attached to the case at 02:35.",
     "EMP-3704", (0, "14:00"), "open"),
    ("SEHI-2", "Get the owner's word on the use of svc-filecopy", "SEC-6201", "IT was asked at 03:10 to disable the "
     "account until its owner confirms its use.", None, (0, "10:00"), "open"),
    ("SEHI-3", "Call back the Northgate stores office manager", "SEC-6201", "A call at 04:20 was not answered.",
     "EMP-3704", (0, "05:00"), "open"),
    ("SEHI-4", "Review the alert volume of SEDR-34", None, "Nothing changed during the shift.", "EMP-3706",
     (-2, "12:00"), "open"),
    ("SEHI-5", "Check the firewall refusals for WEB-ORD-01", None, "Checked at 23:15: both addresses are still "
     "refused.", "EMP-3714", (0, "02:00"), "closed"),
    ("SEHI-11", "Collect the other recipients of the mail in SEC-6204", "SEC-6204", "The mail team was asked at "
     "15:30.", "EMP-3703", (-3, "12:00"), "open"),
    ("SEHI-12", "Confirm the password reset of the account in SEC-6203", "SEC-6203", "IT confirmed the reset at "
     "16:45.", "EMP-3702", (1, "20:00"), "closed"),
    ("SEHI-21", "Close the evidence list of SEC-6202", "SEC-6202", "The memory image was attached at 11:43.",
     "EMP-3713", (0, "22:01"), "open"),
    ("SEHI-22", "Ask the owner of QA-LT-02 what ran on it", "SEC-6202", "The owner was away from the site during the "
     "shift.", "EMP-3713", None, "open"),
    ("SEHI-23", "Send the day's phishing counts to the awareness officer", None, "The counts were drawn at 13:00.",
     "EMP-3703", (0, "18:00"), "open"),
]


def shift_record(today: date, sid, name, start, end, outgoing, incoming, items) -> dict:
    return {"id": sid, "name": name, "from_at": at(today, *start), "to_at": at(today, *end),
            "outgoing_lead_id": outgoing, "incoming_lead_id": incoming, "item_ids": list(items)}


def build(today: date) -> dict:
    return {
        "mo_handover_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_shifts": {s[0]: shift_record(today, *s) for s in SHIFTS},
        "mo_shift_items": {i: {"id": i, "what": what, "case_id": case, "changed_during_the_shift": changed,
                               "owner_id": owner, "deadline_at": at(today, *deadline) if deadline else None,
                               "state": state}
                           for i, what, case, changed, owner, deadline, state in ITEMS},
    }


def counts(d: dict) -> dict:
    return {"shifts": len(d.get("mo_shifts", {})), "shift items": len(d.get("mo_shift_items", {}))}


def _arrive(store, n: int):
    """A shift ends: a second record of the late shift, with the same two items."""
    sid = f"SESH-{9791 + n}"
    store.data["mo_shifts"][sid] = shift_record(store.settings.company_today, sid, *SHIFTS[1][1:])
    return sid, f"A shift, {sid}, has ended. Its handover note awaits the incoming shift lead."


EVENTS = {"shift-ended": _arrive}
