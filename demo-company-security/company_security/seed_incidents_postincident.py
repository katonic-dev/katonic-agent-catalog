"""Seed of the post-incident part of the security incident register: the post-incident rules SE-PI-1 to SE-PI-5, the
company's controls SEKC-1 and up, each with its owner and standard action, and the closing reviews SEPI-7601 and up.

When an incident is closed, its lead writes a closing account in free text: what happened, what held and what did not.
A closing review holds that account beside the minutes of the incident: the earliest known activity, the detection,
the containment and the close. Security Post-Incident Report reads one closing review: a model picks, from closed lists,
what worked, the control gap and the root cause the account states, and the system writes the timeline and proposes an
action with an owner and a day it is due.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

ACTION_DAYS = 30
WORKED = ("detection", "playbook", "containment", "recovery")
CAUSES = ("a phishing mail answered", "software not patched", "a setting left open", "a password reused or guessed",
          "not established")
RULES = [
    ("SE-PI-1", "Timeline", "The minutes of the incident in order: earliest known activity, detection, containment and "
     "close, with the time from activity to detection and from detection to containment."),
    ("SE-PI-2", "What worked", "The one thing the closing account says worked, of detection, playbook, containment and "
     "recovery, or none stated."),
    ("SE-PI-3", "Control gap", "The one control the closing account says was missing or did not hold, from the "
     "company's controls, or none stated."),
    ("SE-PI-4", "Root cause", "The root cause the closing account states, or not established where the account says it "
     "is not known."),
    ("SE-PI-5", "Proposed action", f"The standard action for the control gap, with the control's owner, due "
     f"{ACTION_DAYS} days after the day of the review. With no control gap stated, no action is proposed."),
]

# control: id, name, owner, the standard action
CONTROLS = [
    ("SEKC-1", "multi-factor authentication", "EMP-3709",
     "Bring every account the gap names under multi-factor authentication."),
    ("SEKC-2", "patching", "EMP-3708", "Bring the system the gap names to a supported, patched version."),
    ("SEKC-3", "log retention", "EMP-3706", "Extend the retention of the log the gap names to 90 days."),
    ("SEKC-4", "access review", "EMP-3709", "Review the access the gap names and remove what is not needed."),
    ("SEKC-5", "staff awareness", "EMP-3711", "Add the incident's lure to the awareness training."),
]

# closing review: id, title, lead, earliest activity, detected, contained, closed (days ago, minute), closing account
REVIEWS = [
    ("SEPI-7601", "Sign-in to the shared purchasing mailbox from an unknown address", "EMP-3705",
     (40, "08:10"), (40, "08:14"), (40, "09:30"), (38, "15:00"),
     "The sign-in alert fired within four minutes of the first sign-in, which is what let us act before any mail was "
     "sent from the mailbox. The shared purchasing mailbox had been left out of the multi-factor rollout, so the "
     "password alone was enough. The password came from a phishing mail that a member of the purchasing team answered "
     "two days earlier."),
    ("SEPI-7602", "Path traversal attempts against the customer order portal", "EMP-3713",
     (12, "14:00"), (12, "14:20"), (12, "16:30"), (12, "16:45"),
     "The block at the site firewall held and no file was served. The portal was two versions behind and still "
     "carried an open path traversal finding. The requests targeted that finding: the portal's software had not been "
     "patched since the spring."),
    ("SEPI-7603", "Cloud access key of a reporting job used from a new address", "EMP-3701",
     (21, "06:05"), (21, "06:20"), (21, "07:10"), (19, "11:00"),
     "How the key left the company is not established: we found it in no repository and on no workstation. The cloud "
     "audit log is kept for only seven days, so any earlier use of the key cannot be seen. Replacing the key took "
     "under an hour."),
]


def review_record(today: date, rid, title, lead, first, detected, contained, closed, account) -> dict:
    return {"id": rid, "title": title, "lead_id": lead, "earliest_activity_at": at(today, *first),
            "detected_at": at(today, *detected), "contained_at": at(today, *contained),
            "closed_at": at(today, *closed), "closing_account": account, "status": "closed, report awaited"}


def build(today: date) -> dict:
    return {
        "ir_post_incident_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ir_controls": {c: {"id": c, "name": n, "owner_id": o, "standard_action": a} for c, n, o, a in CONTROLS},
        "ir_closing_reviews": {r[0]: review_record(today, *r) for r in REVIEWS},
    }


def counts(d: dict) -> dict:
    return {"closing reviews": len(d.get("ir_closing_reviews", {}))}


def _arrive(store, n: int):
    """An incident is closed: the closing review of SEPI-7602 again, under a new id."""
    rid = f"SEPI-{7691 + n}"
    store.data["ir_closing_reviews"][rid] = review_record(store.settings.company_today, *((rid,) + REVIEWS[1][1:]))
    return rid, f"An incident is closed and its closing review, {rid}, awaits its report."


EVENTS = {"incident-closed": _arrive}
