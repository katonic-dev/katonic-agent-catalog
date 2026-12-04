"""Seed of the advisory part of the exposure register: the advisory rules SE-AD-1 to SE-AD-4 and the published
advisories SEAD-9601 and up.

A software maker publishes an advisory as text: the product, the versions affected, the version that fixes the weakness
and whether attacks have been seen. An advisory holds that text as received. Security Advisory Exposure Check reads one
advisory: a model picks the product from the products of the asset inventory, the fixed version from the versions the
text names, and whether the text says the weakness is exploited; the system lists the assets that run the product
below the fixed version.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("SE-AD-1", "Product affected", "The one product of the asset inventory the advisory is about, or that the "
     "company runs none of the products it names."),
    ("SE-AD-2", "Fixed version", "The version the advisory says fixes the weakness, from the versions its text names, "
     "or none stated."),
    ("SE-AD-3", "Exploitation", "Whether the advisory says attacks using the weakness have been seen."),
    ("SE-AD-4", "Matching assets", "Every asset that runs the product in a version below the fixed version, with its "
     "owner. With no fixed version stated, every asset that runs the product, with its version to check."),
]

# advisory: id, received (days ago, minute), title, text
ADVISORIES = [
    ("SEAD-9601", (1, "09:00"), "Tessaly web server: request handling weakness",
     "A weakness in the request handling of Tessaly web server lets a remote caller read files outside the web root. "
     "Versions 2.6.0 to 2.8.9 are affected. The weakness is fixed in version 2.9.0. Attacks using this weakness have "
     "been seen against servers reachable from the internet. Tessaly file services is not affected."),
    ("SEAD-9602", (2, "14:30"), "Dunmere backup: agent sign-in weakness",
     "The agent sign-in of Dunmere backup accepts an expired token. Versions before 8.1.3 are affected, and version "
     "8.1.3 fixes the weakness. The maker knows of no attack that uses it. Dunmere print services does not use the "
     "agent and is not affected."),
    ("SEAD-9603", (0, "08:15"), "Halvard workflow engine: script step weakness",
     "A script step of Halvard workflow engine runs with the engine's own rights. Versions 3.0 to 3.4 are affected "
     "and version 3.5 fixes the weakness. No attack that uses it is known."),
    ("SEAD-9604", (0, "10:40"), "Corvane desktop: document preview weakness",
     "Opening a crafted document in the preview pane of Corvane desktop runs code as the signed-in user. Every "
     "supported version is affected and no fixed version is available. Attacks using crafted documents have been "
     "seen. The maker advises turning off the preview pane until a fix is published."),
]


def advisory_record(today: date, aid, received, title, text) -> dict:
    return {"id": aid, "received_at": at(today, *received), "title": title, "text": text,
            "status": "awaiting an exposure check"}


def build(today: date) -> dict:
    return {
        "ex_advisory_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ex_advisories": {a[0]: advisory_record(today, *a) for a in ADVISORIES},
    }


def counts(d: dict) -> dict:
    return {"advisories": len(d.get("ex_advisories", {}))}


def _arrive(store, n: int):
    """A new advisory: the text of SEAD-9602 published again."""
    aid = f"SEAD-{9691 + n}"
    store.data["ex_advisories"][aid] = advisory_record(store.settings.company_today, *((aid,) + ADVISORIES[1][1:]))
    return aid, f"An advisory is published and received as {aid}. It awaits an exposure check."


EVENTS = {"advisory-published": _arrive}
