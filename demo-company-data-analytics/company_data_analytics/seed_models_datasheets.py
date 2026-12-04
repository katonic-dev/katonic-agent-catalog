"""Seed of the datasheets part of the model operations system: the datasheet rules DT-DH-1 to DT-DH-7 and the datasheet
requests DTDH-601 to DTDH-603, each asking for the datasheet of one training data set.

Training Data Datasheet reads one request with each field of the datasheet filled from the training data set and the
data catalogue, or marked blank where the records are silent. The training data sets are in seed_models_registry; a
column is personal data where the catalogue's classification register holds it as personal.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-DH-1", "Motivation", "The permitted uses are on file where the training data set holds them, and blank "
     "otherwise."),
    ("DT-DH-2", "Composition", "The tables, columns, rows and period of the training data set."),
    ("DT-DH-3", "Collection", "How the data was collected is on file where the training data set holds it, and blank "
     "otherwise."),
    ("DT-DH-4", "Known gaps", "The known gaps are on file where the training data set holds them, and blank otherwise. "
     "None known, written down, is on file."),
    ("DT-DH-5", "Personal data", "A column of the set is personal data where the data catalogue's classification "
     "register holds it as personal in a table of the set. A column the register does not hold as personal is not "
     "named."),
    ("DT-DH-6", "Owner", "The owner of the training data set."),
    ("DT-DH-7", "Decision", "The data set owner fills each blank field and publishes the datasheet. The draft publishes "
     "nothing and fills no blank."),
]
STATUS = "open, awaiting the data set owner"
REQUESTS = [("DTDH-601", "DTDS-2"), ("DTDH-602", "DTDS-3"), ("DTDH-603", "DTDS-4")]


def build(today: date) -> dict:
    return {
        "mo_datasheet_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_datasheet_requests": {r: {"id": r, "training_set_id": s, "opened_at": at(today, 0, "05:55"),
                                      "status": STATUS} for r, s in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"datasheet requests": len(d.get("mo_datasheet_requests", {}))}


def _arrive(store, n: int):
    """A new datasheet request, a copy of DTDH-601 for the same training data set."""
    rid = f"DTDH-{901 + n}"
    source = store.data["mo_datasheet_requests"]["DTDH-601"]
    store.data["mo_datasheet_requests"][rid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                                "id": rid, "opened_at": at(store.settings.company_today, 0, "06:00")}
    return rid, f"A datasheet request, {rid}, was opened for DTDS-2. It awaits the data set owner."


EVENTS = {"datasheet-request": _arrive}
