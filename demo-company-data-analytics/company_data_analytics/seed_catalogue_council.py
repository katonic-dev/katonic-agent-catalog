"""Seed of the council part of the data catalogue, where the governance office keeps its register: the council pack
rules DT-GC-1 to DT-GC-4, the agenda items the governance office logs (DTGI-1 to DTGI-8), each reporting on a quality
incident, a scorecard, a policy exception, an access review or a lineage check, and the monthly council packs DTGC-201
to DTGC-203.

Data Governance Council Pack reads one pack with each of its items measured: a decision needed, a decision carried
over from an earlier pack, or for noting.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, month_name, period_of

RULES = [
    ("DT-GC-1", "Decision needed", "An item that asks the council for a decision, with none on file, needs a decision."),
    ("DT-GC-2", "Carried over", "An item that needs a decision and was in an earlier pack is carried over, with the "
     "earlier pack named."),
    ("DT-GC-3", "For noting", "An item that asks for no decision, or whose decision is on file, is for noting."),
    ("DT-GC-4", "Decision", "The chief data officer and the council decide each item. The pack decides nothing."),
]
# {last} and {before} in a title stand for the names of the two calendar months before the company date's.
# item, kind, the record it reports on (None: none), title, words, owner, the decision asked (None), the decision on file
ITEMS = [
    ("DTGI-1", "quality issue", "DTI-405", "Stock movements loaded with no site",
     "Stock movements arrived with no Site above the limit of 1.0%, and the stock cover figures of that day were wrong.",
     "EMP-3033", "Agree whether the stock system must refuse a movement with no site.", None),
    ("DTGI-2", "quality scorecard", "DTSC-801", "Sales domain validity below target in {last}",
     "The validity of the sales domain's data was 95.8 percent against the target of 98.0, down from 98.9 percent over "
     "the quarter before.", "EMP-3350", None, None),
    ("DTGI-3", "policy exception", None, "Customer emails kept in a reporting copy past 365 days",
     "The sales team asks to keep customer emails in a reporting copy for 90 more days, past the 365 days the "
     "retention standard allows.", "EMP-3350",
     "Grant or refuse the exception for 90 days.", None),
    ("DTGI-4", "access review", "DTRT-501", "Finance grants awaiting recertification",
     "The finance data owner's recertification is open, with grants unused for 90 days among them.", "EMP-3151",
     None, None),
    ("DTGI-5", "lineage gap", "DTLC-801", "A job with no record in the sales lineage",
     "The job DTP-9 feeds a critical sales table and is not on file, so lineage to source is broken.", "EMP-3724",
     "Name an owner for the job DTP-9.", None),
    ("DTGI-6", "quality issue", None, "Duplicate stock movements",
     "Stock movements were loaded twice on one night; the load was rerun and the duplicates removed.", "EMP-3033",
     "Agree whether the stock load needs a duplicate check before it publishes.",
     "Agreed: a duplicate check goes into the stock load."),
    ("DTGI-7", "quality scorecard", None, "Finance domain quality on target in {before}",
     "The finance domain scored 99.2 against the target of 98.0.", "EMP-3151", None, None),
    ("DTGI-8", "access review", None, "People data grants recertified",
     "The recertification of the people data grants closed with every grant kept or revoked.", "EMP-3015", None, None),
]
STATUS = "drafted, awaiting the chief data officer"
# pack, how many months before the company date's month, items
PACKS = [
    ("DTGC-201", 0, ["DTGI-1", "DTGI-3", "DTGI-5", "DTGI-2", "DTGI-4"]),
    ("DTGC-202", 1, ["DTGI-1", "DTGI-6"]),
    ("DTGC-203", 2, ["DTGI-7", "DTGI-8"]),
]


def build(today: date) -> dict:
    names = {word: month_name(period_of(today, back)).split()[0] for word, back in (("last", 1), ("before", 2))}
    return {
        "ca_council_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ca_council_items": {i: {"id": i, "kind": k, "record_id": rec, "title": t.format(**names), "words": w, "owner_id": o,
                                 "asks": asks, "decided": dec}
                             for i, k, rec, t, w, o, asks, dec in ITEMS},
        "ca_council_packs": {p: {"id": p, "month": period_of(today, back), "item_ids": list(items), "opened_at": at(today, 0, "06:10"),
                                 "status": STATUS} for p, back, items in PACKS},
    }


def counts(d: dict) -> dict:
    return {"council packs": len(d.get("ca_council_packs", {}))}


def _arrive(store, n: int):
    """A new council pack, a copy of DTGC-201 over the same items."""
    pid = f"DTGC-{901 + n}"
    source = store.data["ca_council_packs"]["DTGC-201"]
    store.data["ca_council_packs"][pid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                           "id": pid, "opened_at": at(store.settings.company_today, 0, "06:30")}
    return pid, f"A council pack, {pid}, was drafted. It awaits the chief data officer."


EVENTS = {"council-pack": _arrive}
