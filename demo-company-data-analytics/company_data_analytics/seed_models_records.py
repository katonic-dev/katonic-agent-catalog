"""Seed of the records part of the model operations system: the model record rules DT-MR-1 to DT-MR-6 and the model
record requests DTMD-701 to DTMD-706, each asking for the model record of one registry entry before it is signed.
sign_model_record is tried on DTMD-704 to DTMD-706.

Model Record Draft reads one request with each field of the record filled from the registry, or marked blank where the
registry lacks it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-MR-1", "Intended use", "The intended use is on file where the registry entry holds it, and blank otherwise."),
    ("DT-MR-2", "Training data", "The training data is on file where the entry names a training data set the registry "
     "holds, with its tables, period and rows."),
    ("DT-MR-3", "Metrics", "The record holds one metrics field for each segment the entry expects. A segment is on file "
     "where an evaluation of the entry on that segment is on file, and blank otherwise."),
    ("DT-MR-4", "Limits", "The limits are on file where the registry entry holds them, and blank otherwise."),
    ("DT-MR-5", "Owner", "The owner is on file where the registry entry names one, and blank otherwise."),
    ("DT-MR-6", "Decision", "The model owner fills each blank field and signs the record. The draft signs nothing and "
     "fills no blank."),
]
STATUS = "open, awaiting the model owner"
REQUESTS = [("DTMD-701", "DTRG-2"), ("DTMD-702", "DTRG-3"), ("DTMD-703", "DTRG-1"),
            ("DTMD-704", "DTRG-7"), ("DTMD-705", "DTRG-8"), ("DTMD-706", "DTRG-9")]


def build(today: date) -> dict:
    return {
        "mo_record_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_record_requests": {r: {"id": r, "entry_id": e, "opened_at": at(today, 0, "05:40"), "status": STATUS}
                               for r, e in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"model record requests": len(d.get("mo_record_requests", {}))}


def _arrive(store, n: int):
    """A new model record request, a copy of DTMD-701 for the same registry entry."""
    rid = f"DTMD-{901 + n}"
    source = build(store.settings.company_today)["mo_record_requests"]["DTMD-701"]  # as at the start, undecided
    store.data["mo_record_requests"][rid] = {**source,
                                             "id": rid, "opened_at": at(store.settings.company_today, 0, "06:00")}
    return rid, f"A model record request, {rid}, was opened for DTRG-2. It awaits the model owner."


EVENTS = {"model-record": _arrive}
