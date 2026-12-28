"""Seed of the finder part of the data catalogue: the trust rules DT-AF-1 to DT-AF-4, the state of each table and
dashboard (DTX-*: its topics, whether a dashboard is certified, its last refresh and its use over the last 30 days) and
the find requests DTA-701 to DTA-704, each asking what already covers one topic.

Trusted Data Asset Finder reads one find request with every asset that covers its topic, measured.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-AF-1", "Topic", "An asset covers a topic where the catalogue tags it with that topic. Every table and dashboard "
     "so tagged is listed, with its owner, its last refresh, its certification and its use over the last 30 days."),
    ("DT-AF-2", "Owner", "An asset with no owner on file is marked owner missing, whatever else is true of it."),
    ("DT-AF-3", "Refresh", "An asset is stale where its last refresh is older than its schedule allows at the time of "
     "the request: more than 1 hour for every 15 minutes, more than 2 hours for every hour, more than 26 hours for every night and more than 32 days for every "
     "month. An asset refreshed by hand is never stale. A refresh exactly on the limit is not stale."),
    ("DT-AF-4", "Certification", "An asset that has an owner and is not stale is trusted where it is certified, and not "
     "certified otherwise."),
]
TOPICS = ("revenue by region", "stock cover by site", "technician performance", "customer contact details")
STATUS = "open, awaiting the requester's pick"

# state, asset, topics, refresh, certified (dashboards; tables carry their own), last refresh, uses
# The last refresh is (days back, clock); None in place of the days is the first of the company date's month.
STATES = [
    ("DTX-1", "DTT-14", ["revenue by region"], None, None, (0, "09:00"), 410),
    ("DTX-2", "DTB-5", ["revenue by region"], "every month", True, (None, "06:00"), 240),
    ("DTX-3", "DTT-21", ["revenue by region"], None, None, (29, "06:00"), 52),
    ("DTX-4", "DTT-23", ["revenue by region"], None, None, (12, "15:40"), 3),
    ("DTX-5", "DTT-18", ["stock cover by site"], None, None, (0, "05:00"), 720),
    ("DTX-6", "DTB-2", ["stock cover by site"], "every hour", True, (0, "05:10"), 520),
    ("DTX-7", "DTB-7", ["stock cover by site"], "every hour", False, (0, "05:10"), 75),
    ("DTX-8", "DTT-20", ["technician performance"], None, None, (0, "02:30"), 30),
    ("DTX-9", "DTB-3", ["technician performance"], "every night", True, (1, "07:30"), 312),
    ("DTX-10", "DTB-6", ["technician performance"], "every 15 minutes", False, (0, "09:15"), 6),
    ("DTX-11", "DTT-5", ["customer contact details"], None, None, (1, "02:04"), 14),
    ("DTX-12", "DTT-13", ["customer contact details"], None, None, (1, "02:30"), 260),
    ("DTX-13", "DTB-1", ["revenue by region"], "every hour", True, (0, "08:00"), 1850),
]

# request, topic, requested by, days back, clock
REQUESTS = [
    ("DTA-701", "revenue by region", "EMP-3039", 0, "09:30"),
    ("DTA-702", "stock cover by site", "EMP-3034", 0, "09:30"),
    ("DTA-703", "technician performance", "EMP-3054", 0, "09:30"),
    ("DTA-704", "customer contact details", "EMP-3043", 0, "09:30"),
]


def build(today: date) -> dict:
    return {
        "ca_finder_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ca_asset_states": {s: {"id": s, "asset_id": a, "topics": list(topics), "refresh": refresh,
                                "certified": certified, "last_refreshed_at": at(today, today.day - 1 if back is None
                                                                                      else back, clock), "uses_30_days": uses}
                            for s, a, topics, refresh, certified, (back, clock), uses in STATES},
        "ca_find_requests": {r: {"id": r, "topic": topic, "requested_by": who, "requested_at": at(today, back, clock),
                                 "status": STATUS}
                             for r, topic, who, back, clock in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"find requests": len(d.get("ca_find_requests", {}))}


def _arrive(store, n: int):
    """A new find request for revenue by region."""
    rid = f"DTA-{901 + n}"
    store.data["ca_find_requests"][rid] = {"id": rid, "topic": "revenue by region", "requested_by": "EMP-3039",
                                           "requested_at": at(store.settings.company_today, 0, "09:45"),
                                           "status": STATUS}
    return rid, f"A find request, {rid}, was made for revenue by region. It awaits the requester's pick."


EVENTS = {"find-request": _arrive}
