"""Seed of the code lists part of the master data hub: the code list rules DT-CL-1 to DT-CL-4, the external code lists
DTCL-1 to DTCL-5 each with its version in use and a new version, the internal code list (DTIC-*) that maps the company's
own codes to the external ones, where each internal code is used in the warehouse (DTCU-*), and the code list reviews
DTRL-601 to DTRL-605, one for each new version. decide_code_list_version is tried on DTRL-604 and DTRL-605.

Reference Code List Change Review reads one review with each external code added, renamed or retired measured, with
the tables and dashboards that use it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-CL-1", "Added and retired", "A code is added where the new version holds it and the version in use does not, and "
     "retired where the version in use holds it and the new version does not."),
    ("DT-CL-2", "Renamed", "A code is renamed where both versions hold it with different labels."),
    ("DT-CL-3", "In use", "A changed code is in use where an internal code maps to it and a table of the warehouse holds "
     "that internal code; the tables built from it, near or far, and the dashboards that read any of them use it too."),
    ("DT-CL-4", "Decision", "The reference data owner decides whether and when the new version is taken, and what a "
     "retired code in use becomes. The review changes no code list and no data."),
]
# external list, name, owner, version in use with its codes, new version with its codes
LISTS = [
    ("DTCL-1", "Visit outcome codes", "EMP-3737",
     ("v3", {"FX": "Fixed", "SV": "Second visit needed", "PO": "Parts ordered", "NA": "No access"}),
     ("v4", {"FX": "Fixed", "SV": "Second visit needed", "PO": "Awaiting parts", "CA": "Cancelled by customer"})),
    ("DTCL-2", "Customer segment codes", "EMP-3732",
     ("v1", {"RT": "Retail", "TR": "Trade", "KA": "Key account"}),
     ("v2", {"RT": "Retail", "TR": "Trade", "KA": "Key account", "PB": "Public body"})),
    ("DTCL-3", "Account classes", "EMP-3727",
     ("v5", {"AS": "Asset", "LI": "Liability", "EQ": "Equity", "RV": "Revenue", "EX": "Expense", "SU": "Suspense"}),
     ("v6", {"AS": "Asset", "LI": "Liability", "EQ": "Equity", "RV": "Revenue", "EX": "Operating expense"})),
    ("DTCL-4", "Contact topic codes", "EMP-3737",
     ("v2", {"BI": "Billing", "DL": "Delivery", "RP": "Repair", "OT": "Other"}),
     ("v3", {"BI": "Billing", "DL": "Delivery", "RP": "Repair", "GQ": "General question"})),
    ("DTCL-5", "Region codes", "EMP-3732",
     ("v1", {"N": "North", "S": "South", "E": "East", "W": "West"}),
     ("v2", {"N": "North", "S": "South", "E": "East", "W": "West", "C": "Central"})),
]
# internal code list: external list, internal code, external code it maps to
INTERNAL = [
    ("DTCL-1", "fixed", "FX"), ("DTCL-1", "second visit", "SV"), ("DTCL-1", "parts ordered", "PO"),
    ("DTCL-1", "no access", "NA"),
    ("DTCL-2", "retail", "RT"), ("DTCL-2", "trade", "TR"), ("DTCL-2", "key account", "KA"),
    ("DTCL-3", "asset", "AS"), ("DTCL-3", "liability", "LI"), ("DTCL-3", "equity", "EQ"), ("DTCL-3", "revenue", "RV"),
    ("DTCL-3", "expense", "EX"), ("DTCL-3", "suspense", "SU"),
    ("DTCL-4", "billing", "BI"), ("DTCL-4", "delivery", "DL"), ("DTCL-4", "other", "OT"),
    ("DTCL-5", "north", "N"), ("DTCL-5", "south", "S"), ("DTCL-5", "east", "E"), ("DTCL-5", "west", "W"),
]
# where an internal code is held: use, external list, internal code, table, column, rows
USES = [
    ("DTCU-1", "DTCL-1", "no access", "DTT-19", "Outcome", 212),
    ("DTCU-2", "DTCL-1", "parts ordered", "DTT-19", "Outcome", 640),
    ("DTCU-3", "DTCL-1", "fixed", "DTT-19", "Outcome", 9120),
    ("DTCU-4", "DTCL-2", "retail", "DTT-13", "Segment", 3410),
    ("DTCU-5", "DTCL-2", "trade", "DTT-13", "Segment", 1220),
    ("DTCU-6", "DTCL-3", "expense", "DTT-15", "AccountCode", 48210),
    ("DTCU-7", "DTCL-1", "second visit", "DTT-19", "Outcome", 1480),
    ("DTCU-8", "DTCL-4", "other", "DTT-24", "Topic", 310),
]
STATUS = "open, awaiting the reference data owner"
REVIEWS = [("DTRL-601", "DTCL-1"), ("DTRL-602", "DTCL-2"), ("DTRL-603", "DTCL-3"), ("DTRL-604", "DTCL-4"),
           ("DTRL-605", "DTCL-5")]


def build(today: date) -> dict:
    return {
        "ma_code_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ma_code_lists": {c: {"id": c, "name": n, "owner_id": o, "in_use": {"version": v0, "codes": dict(c0)},
                              "new": {"version": v1, "codes": dict(c1)}}
                          for c, n, o, (v0, c0), (v1, c1) in LISTS},
        "ma_internal_codes": {f"DTIC-{n}": {"id": f"DTIC-{n}", "list_id": lst, "code": code, "maps_to": ext}
                              for n, (lst, code, ext) in enumerate(INTERNAL, start=1)},
        "ma_code_uses": {u: {"id": u, "list_id": lst, "code": code, "table_id": t, "column": col, "rows": rows}
                         for u, lst, code, t, col, rows in USES},
        "ma_code_reviews": {r: {"id": r, "list_id": lst, "opened_at": at(today, 0, "06:15"), "status": STATUS}
                            for r, lst in REVIEWS},
    }


def counts(d: dict) -> dict:
    return {"code list reviews": len(d.get("ma_code_reviews", {}))}


def _arrive(store, n: int):
    """A new review of the visit outcome codes, a copy of DTRL-601. Where the new version is taken already, the review
    holds nothing to decide and arrives decided."""
    rid = f"DTRL-{901 + n}"
    source = build(store.settings.company_today)["ma_code_reviews"]["DTRL-601"]  # as at the start, undecided
    store.data["ma_code_reviews"][rid] = {**source,
                                          "id": rid, "opened_at": at(store.settings.company_today, 0, "06:40")}
    opened = f"A code list review, {rid}, was opened for a new version of DTCL-1."
    earlier = store.data["ma_code_lists"]["DTCL-1"].get("new_version_decision")
    if earlier and earlier["decision"] == "take":
        store.data["ma_code_reviews"][rid]["status"] = "decided"
        return rid, (f"{opened} {earlier['version']} of DTCL-1 was already taken on {earlier['review_id']}, so it holds "
                     "nothing to decide.")
    return rid, f"{opened} It awaits the reference data owner."


EVENTS = {"code-list-review": _arrive}
