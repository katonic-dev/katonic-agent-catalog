"""Seed of the matches part of the master data hub: the match rules DT-MM-1 to DT-MM-4, the weights of the fields each
entity is matched on (DTMW-1 to DTMW-3), the golden records DTMR-1 to DTMR-19, the candidate match pairs DTMP-1 to
DTMP-10 and the match reviews: DTMB-301 to DTMB-303, one for each entity, and DTMB-304, whose pairs decide_match_pair is
tried on: two pairs share a record, so a merge of the first moves the second.

Master Data Match Review reads one review with each candidate pair scored: a merge proposed, a keep proposed, or
unclear for the steward to look at.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-MM-1", "Fields that agree", "Two values of a field agree where they are the same once capitals, spaces and "
     "punctuation are set aside, and the words Ltd and Limited are dropped. A field empty on either side neither agrees "
     "nor differs."),
    ("DT-MM-2", "Score", "A pair scores the weights of the fields that agree, out of 100."),
    ("DT-MM-3", "Proposal", "A pair that scores 80 or more, exactly 80 included, is proposed to merge; one that scores "
     "less than 50 is proposed to keep apart; one in between is unclear, for the steward to look at."),
    ("DT-MM-4", "Decision", "The steward merges or keeps each pair. The review merges nothing."),
]
MERGE_AT, KEEP_BELOW = 80, 50
WEIGHTS = {
    "DTE-1": [("Name", 30), ("Email", 40), ("Phone", 20), ("Postcode", 10)],
    "DTE-2": [("Name", 30), ("TaxNumber", 50), ("Country", 10), ("Postcode", 10)],
    "DTE-3": [("Description", 30), ("Gtin", 50), ("Unit", 10), ("Brand", 10)],
}
# golden record, entity, fields
RECORDS = [
    ("DTMR-1", "DTE-1", {"Name": "Pellow Garden Supplies Ltd", "Email": "orders@pellowgarden.example",
                         "Phone": "01632 960301", "Postcode": "TR1 2AB"}),
    ("DTMR-2", "DTE-1", {"Name": "Pellow Garden Supplies Limited", "Email": "orders@pellowgarden.example",
                         "Phone": "01632 960301", "Postcode": "TR1 2AB"}),
    ("DTMR-3", "DTE-1", {"Name": "Kitto Hardware", "Email": "sales@kitto.example", "Phone": "01632 960410",
                         "Postcode": "TR15 3QE"}),
    ("DTMR-4", "DTE-1", {"Name": "Kitto Hardware", "Email": "accounts@kitto.example", "Phone": "01632 960410",
                         "Postcode": "TR15 3QE"}),
    ("DTMR-5", "DTE-1", {"Name": "Vosper Building", "Email": "hello@vosperbuilding.example", "Phone": "01632 960522",
                         "Postcode": "PL1 4DX"}),
    ("DTMR-6", "DTE-1", {"Name": "Vosper Builders", "Email": "office@vosperbuilders.example", "Phone": "01632 960577",
                         "Postcode": "PL4 8NQ"}),
    ("DTMR-7", "DTE-2", {"Name": "Harrow Fasteners Ltd", "TaxNumber": "TN-58213", "Country": "GB", "Postcode": ""}),
    ("DTMR-8", "DTE-2", {"Name": "Harrow Fasteners", "TaxNumber": "TN-58213", "Country": "IE", "Postcode": "D02 X285"}),
    ("DTMR-9", "DTE-2", {"Name": "Lantry Freight", "TaxNumber": "TN-60321", "Country": "GB", "Postcode": "EX4 1AA"}),
    ("DTMR-10", "DTE-2", {"Name": "Lantry Freight Services", "TaxNumber": "TN-60321", "Country": "GB",
                          "Postcode": "EX4 1AA"}),
    ("DTMR-11", "DTE-3", {"Description": "Hex bolt M8 x 40", "Gtin": "5012345000017", "Unit": "box of 100",
                          "Brand": "Harrow"}),
    ("DTMR-12", "DTE-3", {"Description": "Hex Bolt M8x40", "Gtin": "5012345000017", "Unit": "Box of 100",
                          "Brand": "Harrow"}),
    ("DTMR-13", "DTE-3", {"Description": "Pallet wrap 500mm", "Gtin": "5012345000024", "Unit": "roll",
                          "Brand": "Coldwell"}),
    ("DTMR-14", "DTE-3", {"Description": "Pallet wrap 450mm", "Gtin": "5012345000031", "Unit": "roll",
                          "Brand": "Coldwell"}),
    ("DTMR-15", "DTE-1", {"Name": "Hocking Boatyard Ltd", "Email": "yard@hocking.example", "Phone": "",
                          "Postcode": "TR11 3PQ"}),
    ("DTMR-16", "DTE-1", {"Name": "Hocking Boatyard", "Email": "yard@hocking.example", "Phone": "01632 960811",
                          "Postcode": "TR11 3PQ"}),
    ("DTMR-17", "DTE-1", {"Name": "Hocking Boat Yard", "Email": "accounts@hocking.example", "Phone": "01632 960811",
                          "Postcode": "TR11 3PQ"}),
    ("DTMR-18", "DTE-1", {"Name": "Skewes Roofing", "Email": "info@skewesroofing.example", "Phone": "01632 960822",
                          "Postcode": "TR4 8AA"}),
    ("DTMR-19", "DTE-1", {"Name": "Skewes Joinery", "Email": "info@skewesjoinery.example", "Phone": "01632 960833",
                          "Postcode": "TR4 8AA"}),
]
PAIRS = [("DTMP-1", "DTMB-301", "DTMR-1", "DTMR-2"), ("DTMP-2", "DTMB-301", "DTMR-3", "DTMR-4"),
         ("DTMP-3", "DTMB-301", "DTMR-5", "DTMR-6"), ("DTMP-4", "DTMB-302", "DTMR-7", "DTMR-8"),
         ("DTMP-5", "DTMB-302", "DTMR-9", "DTMR-10"), ("DTMP-6", "DTMB-303", "DTMR-11", "DTMR-12"),
         ("DTMP-7", "DTMB-303", "DTMR-13", "DTMR-14"),
         ("DTMP-8", "DTMB-304", "DTMR-15", "DTMR-16"), ("DTMP-9", "DTMB-304", "DTMR-16", "DTMR-17"),
         ("DTMP-10", "DTMB-304", "DTMR-18", "DTMR-19")]
STATUS = "open, awaiting the steward"
REVIEWS = [("DTMB-301", "DTE-1"), ("DTMB-302", "DTE-2"), ("DTMB-303", "DTE-3"), ("DTMB-304", "DTE-1")]


def build(today: date) -> dict:
    return {
        "ma_match_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ma_match_weights": {f"DTMW-{n}": {"id": f"DTMW-{n}", "entity_id": e,
                                           "fields": [{"field": f, "weight": w} for f, w in ws]}
                             for n, (e, ws) in enumerate(WEIGHTS.items(), start=1)},
        "ma_records": {r: {"id": r, "entity_id": e, "fields": dict(f)} for r, e, f in RECORDS},
        "ma_match_pairs": {p: {"id": p, "review_id": rv, "first_id": a, "second_id": b} for p, rv, a, b in PAIRS},
        "ma_match_reviews": {r: {"id": r, "entity_id": e, "opened_at": at(today, 0, "05:30"), "status": STATUS}
                             for r, e in REVIEWS},
    }


def counts(d: dict) -> dict:
    return {"match reviews": len(d.get("ma_match_reviews", {}))}


def _arrive(store, n: int):
    """A new match review of the customer records, a copy of DTMB-301 over the same pairs, less any with a
    record that is merged into another."""
    rid = f"DTMB-{901 + n}"
    source = build(store.settings.company_today)["ma_match_reviews"]["DTMB-301"]  # as at the start, undecided
    store.data["ma_match_reviews"][rid] = {**source,
                                           "id": rid, "opened_at": at(store.settings.company_today, 0, "06:00")}
    records = store.data["ma_records"]
    for p in [p for p in build(store.settings.company_today)["ma_match_pairs"].values() if p["review_id"] == "DTMB-301"]:
        if any(records[p[side]].get("merged_into") for side in ("first_id", "second_id")):
            continue
        pid = f"{p['id']}-{901 + n}"
        store.data["ma_match_pairs"][pid] = {**p, "id": pid, "review_id": rid}
    return rid, f"A match review of the customer records, {rid}, was opened. It awaits the steward."


EVENTS = {"match-review": _arrive}
