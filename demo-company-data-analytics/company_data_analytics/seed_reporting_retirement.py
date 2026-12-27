"""Seed of the retirement part of the reporting and metrics system: the retirement rules DT-DR-1 to DT-DR-3, the view
log of each dashboard (its last view and its views over the last 90 days), the BI workspaces, and the retirement
reviews: DTRV-301 to DTRV-304, one for each workspace, and DTRV-305 over dashboards of two of them, which
decide_dashboard_retirement is tried on.

Dashboard Retirement Review reads one review with every dashboard of its workspace measured against the window: in
use, unused, or owner missing. It deletes nothing.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago

WINDOW = 90
RULES = [
    ("DT-DR-1", "Use", f"A dashboard is in use where it was viewed in the {WINDOW} days before the review, and unused "
     f"otherwise. A last view exactly {WINDOW} days before the review is within the window."),
    ("DT-DR-2", "Owner", "A dashboard with no owner on file is marked owner missing, whatever its use: the BI lead "
     "finds it an owner or decides on its retirement."),
    ("DT-DR-3", "Data sets", "Each dashboard is listed with the tables it reads, so that the owners of those tables "
     "know what a retirement would touch."),
]
# dashboard, published days back, last viewed days back (None: never viewed), views over the last 90 days
VIEWS = [
    ("DTB-1", 900, 0, 5400), ("DTB-2", 820, 0, 2100), ("DTB-3", 700, 1, 940), ("DTB-4", 640, 3, 180),
    ("DTB-5", 610, 0, 760), ("DTB-6", 520, 2, 25), ("DTB-7", 300, 0, 310), ("DTB-8", 420, WINDOW, 1),
    ("DTB-9", 1100, 141, 0), ("DTB-10", 760, 233, 0), ("DTB-11", 160, None, 0),
]
WORKSPACES = {"sales": ["DTB-1", "DTB-5", "DTB-8", "DTB-9", "DTB-10"], "operations": ["DTB-2", "DTB-7"],
              "service": ["DTB-3", "DTB-6"], "finance and people": ["DTB-4", "DTB-11"],
              "sales and people": ["DTB-1", "DTB-8", "DTB-9", "DTB-10", "DTB-11"]}
STATUS = "open, awaiting the BI lead"
REVIEWS = [("DTRV-301", "sales"), ("DTRV-302", "operations"), ("DTRV-303", "service"),
           ("DTRV-304", "finance and people"), ("DTRV-305", "sales and people")]


def build(today: date) -> dict:
    return {
        "rp_retirement_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rp_view_logs": {f"DTVL-{b.split('-')[1]}": {"id": f"DTVL-{b.split('-')[1]}", "dashboard_id": b,
                                                     "published_on": d_ago(today, pub),
                                                     "last_viewed_on": d_ago(today, last) if last is not None else None,
                                                     "views_90_days": views}
                         for b, pub, last, views in VIEWS},
        "rp_retirement_reviews": {r: {"id": r, "workspace": w, "dashboards": list(WORKSPACES[w]), "window_days": WINDOW,
                                      "opened_at": at(today, 0, "07:00"), "status": STATUS}
                                  for r, w in REVIEWS},
    }


def counts(d: dict) -> dict:
    return {"retirement reviews": len(d.get("rp_retirement_reviews", {}))}


def _arrive(store, n: int):
    """A new quarterly retirement review of the sales workspace, a copy of DTRV-301 over the dashboards not
    retired."""
    rid = f"DTRV-{901 + n}"
    source = build(store.settings.company_today)["rp_retirement_reviews"]["DTRV-301"]  # as at the start, undecided
    store.data["rp_retirement_reviews"][rid] = {**source,
                                                "id": rid, "opened_at": at(store.settings.company_today, 0, "07:30"),
                                                "dashboards": [b for b in source["dashboards"]
                                                               if not store.data["rp_dashboards"][b].get("retired_on")]}
    return rid, f"A retirement review, {rid}, was opened for the sales workspace. It awaits the BI lead."


EVENTS = {"retirement-review": _arrive}
