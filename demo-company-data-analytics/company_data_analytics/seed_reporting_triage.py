"""Seed of the triage part of the reporting and metrics system: the triage rules DT-AT-1 to DT-AT-5, the fixed list of
request types with the size of each, and the requests of the analytics queue DTRQ-501 to DTRQ-503.

Analytics Request Triage reads one request's question: the request's words and two closed lists, the request types
and the dashboards of the inventory. A model picks one of each, with the words of the request it rests on; the system
measures each pick, gives the tables the picked dashboard reads with their certification, and the size of the type.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-AT-1", "Request type", "The type is one of the fixed list, picked with the words of the request it rests on."),
    ("DT-AT-2", "Existing report", "A dashboard of the inventory that may answer the request, picked with the words of "
     "the request it rests on, or none."),
    ("DT-AT-3", "Data needed", "Where a dashboard is picked, the tables it reads, each certified or not. Where none is, "
     "the data is to scope."),
    ("DT-AT-4", "Size", "The size of the type, from the fixed list. Where the type is not proposed, the request is not "
     "sized."),
    ("DT-AT-5", "Decision", "The analytics lead assigns or declines the request. The triage note assigns nothing."),
]
WORDS_RULE = ("A pick rests on words of the request: a few words, copied as they stand, no more than one line. A pick "
              "whose words are not in the request is marked check the words. The "
              "words count as whole words, with three letters or figures or more.")
# type, what it means, size
TYPES = [
    ("question on a figure", "A question about a figure a report already shows.", "under 1 day"),
    ("data extract", "A file of records for another team, with no analysis.", "1 to 2 days"),
    ("change to a report", "A change to a dashboard that exists.", "1 to 3 days"),
    ("one-off analysis", "An analysis answered once, not kept up to date.", "2 to 5 days"),
    ("new dashboard", "A dashboard that is kept up to date.", "5 to 10 days"),
]
STATUS = "new, awaiting the analytics lead"
# request, asked by, words
REQUESTS = [
    ("DTRQ-501", "EMP-3039", "Could I have a one-off analysis of revenue by region and channel for the third quarter, "
     "set against the regional sales targets, for the regional managers' review?"),
    ("DTRQ-502", "EMP-3054", "Please build a new dashboard of first-time fix rate by technician each week, for the "
     "field service managers."),
    ("DTRQ-503", "EMP-3042", "We need an extract of every supplier with its payment terms, as a file for the "
     "procurement team."),
]


def build(today: date) -> dict:
    return {
        "rp_triage_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "rp_requests": {r: {"id": r, "asked_by": who, "words": w, "asked_at": at(today, 0, "07:50"),
                            "status": STATUS} for r, who, w in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"analytics requests": len(d.get("rp_requests", {}))}


def _arrive(store, n: int):
    """A new request in the analytics queue, a copy of DTRQ-501."""
    rid = f"DTRQ-{901 + n}"
    source = store.data["rp_requests"]["DTRQ-501"]
    store.data["rp_requests"][rid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")}, "id": rid,
                                      "asked_at": at(store.settings.company_today, 0, "08:30")}
    return rid, f"A request, {rid}, arrived in the analytics queue. It awaits the analytics lead."


EVENTS = {"analytics-request": _arrive}
