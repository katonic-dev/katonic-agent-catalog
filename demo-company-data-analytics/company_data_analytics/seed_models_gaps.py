"""Seed of the gaps part of the model operations system: the registry gap rules DT-RG-1 to DT-RG-4 and the registry gap
reviews DTGP-501 to DTGP-503, one for each environment models are deployed to.

Model Registry Gap Review reads one review with each registry entry deployed to that environment checked for an owner,
a validation and a signed model record. The registry entries, validations and deployments are in seed_models_registry.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-RG-1", "Owner", "An entry deployed to any environment names an owner."),
    ("DT-RG-2", "Validation", "An entry deployed to production or to a pilot has a validation on file. An entry deployed "
     "only to staging needs none."),
    ("DT-RG-3", "Model record", "An entry deployed to any environment has a signed model record."),
    ("DT-RG-4", "Decision", "The machine learning lead decides what is done about each gap. The review changes no "
     "entry and no deployment."),
]
STATUS = "open, awaiting the machine learning lead"
REVIEWS = [("DTGP-501", "production"), ("DTGP-502", "pilot"), ("DTGP-503", "staging")]


def build(today: date) -> dict:
    return {
        "mo_gap_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "mo_gap_reviews": {r: {"id": r, "environment": env, "opened_at": at(today, 0, "05:50"), "status": STATUS}
                           for r, env in REVIEWS},
    }


def counts(d: dict) -> dict:
    return {"registry gap reviews": len(d.get("mo_gap_reviews", {}))}


def _arrive(store, n: int):
    """A new registry gap review of production, a copy of DTGP-501."""
    rid = f"DTGP-{901 + n}"
    source = store.data["mo_gap_reviews"]["DTGP-501"]
    store.data["mo_gap_reviews"][rid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                         "id": rid, "opened_at": at(store.settings.company_today, 0, "06:00")}
    return rid, f"A registry gap review of production, {rid}, was opened. It awaits the machine learning lead."


EVENTS = {"registry-gap-review": _arrive}
