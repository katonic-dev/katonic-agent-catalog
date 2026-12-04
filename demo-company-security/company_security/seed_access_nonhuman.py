"""Seed of the non-human identity part of access security: the identity rules SE-NH-1 to SE-NH-4, the permissions
SEPM-1 and up, the non-human identities SENH-8811 and up (app registrations, AI agents and tokens) and the identity
reviews SENR-8801 to SENR-8803.

A non-human identity is an app registration, an AI agent or a token that acts on the company's systems without a
person signing in. Each holds its owner, the day it was last used, or none where it never was, and the permissions it
was granted. A permission is broad where it reaches every mailbox, every file or every calendar of the company. An
identity review covers a list of identities. Non-Human Identity Review reads one review with each identity measured.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

UNUSED_DAYS = 90
RULES = [
    ("SE-NH-1", "Owner", "Each non-human identity has an owner who has not left."),
    ("SE-NH-2", "Broad grants", "A permission that reaches every mailbox, every file or every calendar of the company is "
     "broad, and is kept only where its owner says it is needed."),
    ("SE-NH-3", "Unused", "An identity not used in 90 days or more is unused. Exactly 90 days counts."),
    ("SE-NH-4", "Broad and unused", "An unused identity with a broad grant is proposed to its owner for the grant's "
     "revoking."),
]

PERMISSIONS = [
    ("SEPM-1", "Read all mailboxes", True),
    ("SEPM-2", "Read and write all files", True),
    ("SEPM-3", "Read all calendars", True),
    ("SEPM-4", "Read files of the Finance share", False),
    ("SEPM-5", "Read service desk tickets", False),
    ("SEPM-6", "Send mail as the service desk mailbox", False),
    ("SEPM-7", "Read and write the build pipeline", False),
    ("SEPM-8", "Read the reporting database", False),
    ("SEPM-9", "Read contract files of Procurement", False),
]

# identity: kind, name, owner (None: none), made days ago, last used days ago (None: never), permissions
IDENTITIES = [
    ("SENH-8811", "app registration", "invoice-capture", "EMP-3003", 700, 2, ["SEPM-4"]),
    ("SENH-8812", "app registration", "mail-archiver", "EMP-3018", 1200, 5, ["SEPM-1"]),
    ("SENH-8813", "app registration", "staff-survey", "EMP-3170", 900, 30, ["SEPM-3"]),
    ("SENH-8814", "app registration", "calendar-sync", "EMP-3016", 800, 90, ["SEPM-3"]),
    ("SENH-8821", "AI agent", "service desk assistant", "EMP-3019", 200, 0, ["SEPM-5", "SEPM-6"]),
    ("SENH-8822", "AI agent", "finance research assistant", "EMP-3013", 120, 3, ["SEPM-2"]),
    ("SENH-8823", "AI agent", "meeting notes pilot", "EMP-3015", 150, 89, ["SEPM-3"]),
    ("SENH-8824", "AI agent", "contract summariser", None, 40, None, ["SEPM-9"]),
    ("SENH-8831", "token", "build pipeline token", "EMP-3706", 300, 1, ["SEPM-7"]),
    ("SENH-8832", "token", "report export token", "EMP-3011", 600, 120, ["SEPM-8"]),
]

# review: scope, identities, opened days ago
REVIEWS = [
    ("SENR-8801", "the app registrations", ["SENH-8811", "SENH-8812", "SENH-8813", "SENH-8814"], 2),
    ("SENR-8802", "the AI agents", ["SENH-8821", "SENH-8822", "SENH-8823", "SENH-8824"], 2),
    ("SENR-8803", "the tokens", ["SENH-8831", "SENH-8832"], 1),
]
STATUS = "open"


def review_record(today: date, rid, scope, identities, opened) -> dict:
    return {"id": rid, "scope": scope, "identity_ids": list(identities), "opened_on": d_ago(today, opened),
            "status": STATUS}


def build(today: date) -> dict:
    return {
        "ac_identity_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ac_permissions": {p: {"id": p, "name": n, "broad": b} for p, n, b in PERMISSIONS},
        "ac_nonhuman_identities": {i: {"id": i, "kind": k, "name": n, "owner_id": o, "made_on": d_ago(today, made),
                                       "last_used_on": d_ago(today, used) if used is not None else None,
                                       "permission_ids": list(perms)}
                                   for i, k, n, o, made, used, perms in IDENTITIES},
        "ac_identity_reviews": {row[0]: review_record(today, *row) for row in REVIEWS},
    }


def counts(d: dict) -> dict:
    return {"non-human identities": len(d.get("ac_nonhuman_identities", {})),
            "identity reviews": len(d.get("ac_identity_reviews", {}))}


def _arrive(store, n: int):
    """A new review: the AI agents again, opened on the company date."""
    rid = f"SENR-{8901 + n}"
    store.data["ac_identity_reviews"][rid] = review_record(store.settings.company_today, rid, *REVIEWS[1][1:3], 0)
    return rid, f"A non-human identity review is opened, {rid}. It awaits the identity security engineer."


EVENTS = {"identity-review": _arrive}
