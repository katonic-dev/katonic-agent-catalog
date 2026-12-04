"""Seed of the new sources part of the pipelines and data quality system: the onboarding rules DT-NS-1 to DT-NS-5 and
the new sources DTNS-301 to DTNS-303, each with its catalogue entry as proposed and the profile of a sample of its
rows: for each column its type, distinct values, empty values, range and a few sampled values.

New Source Onboarding Plan reads one source with its key, each column, and its load pattern measured.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_common import at, period_of

RULES = [
    ("DT-NS-1", "Key", "A column is a key where every sampled row holds a value and no two hold the same. Where no "
     "column is, the sample shows no key."),
    ("DT-NS-2", "Empty values", "For a column with empty values in the sample, the check proposed is a limit on its share "
     "of empty values: twice the share in the sample, and never below 0.5 percent. For a column never empty, the check "
     "proposed is not null."),
    ("DT-NS-3", "Likely personal data", "A column is likely personal data where its name is one used for a person's "
     "name, or where every sampled value matches the pattern of an email address or a phone number. The privacy "
     "steward classifies it."),
    ("DT-NS-4", "Load pattern", "The load is incremental where the source has a time of change (UpdatedAt or ChangedAt) "
     "that every sampled row holds; otherwise the source is reloaded whole."),
    ("DT-NS-5", "Acceptance", "The data engineer accepts or rejects the source from the plan. The plan builds no "
     "pipeline and loads nothing."),
]
NAME_COLUMNS = ("Name", "ContactName", "FullName", "FirstName", "LastName")
CHANGE_COLUMNS = ("UpdatedAt", "ChangedAt")
# column, type, distinct, empty, (lowest, highest) or None, sampled values
SOURCES = [
    ("DTNS-301", "Supplier records", "raw.Suppliers", "DTD-3", "EMP-3033", "EMP-3735", "internal", "EMP-3735", 2000, [
        ("SupplierId", "integer", 2000, 0, None, ["40112", "40113", "40187", "40231", "40302"]),
        ("SupplierName", "text", 1987, 0, None, ["Harrow Fasteners", "Coldwell Packaging", "Brenmoor Steel",
                                                 "Lantry Freight", "Oakhurst Paper"]),
        ("ContactName", "text", 1702, 120, None, ["Rowan Pellow", "Jory Kitto", "Morwenna Tregear", "Ellis Vosper",
                                                  "Tamsin Rowe"]),
        ("ContactEmail", "text", 1940, 40, None, ["accounts@harrow.example", "sales@coldwell.example",
                                                  "orders@brenmoor.example", "ops@lantry.example",
                                                  "buying@oakhurst.example"]),
        ("Country", "text", 14, 0, None, ["GB", "IE", "DE", "NL", "FR"]),
        ("PaymentTermsDays", "integer", 6, 0, (0, 90), ["30", "60", "30", "45", "90"]),
        ("UpdatedAt", "timestamp", 1998, 0, None, ["{d2} 14:05", "{d1} 09:12", "{d6} 17:40", "{d3} 11:03",
                                                   "{d1} 08:55"]),
    ]),
    ("DTNS-302", "Price list", "raw.PriceList", "DTD-1", "EMP-3350", "EMP-3726", "internal", "EMP-3726", 1500, [
        ("ProductCode", "text", 1480, 0, None, ["PR-1001", "PR-1002", "PR-1002", "PR-1017", "PR-1240"]),
        ("PriceBand", "text", 4, 0, None, ["A", "B", "B", "C", "D"]),
        ("ListPrice", "decimal", 611, 6, (0.5, 412.0), ["12.40", "0.50", "88.00", "412.00", "35.25"]),
        ("Currency", "text", 3, 0, None, ["USD", "EUR", "GBP", "USD", "USD"]),
        ("ValidFrom", "date", 9, 0, None, ["{m0}-01", "{m1}-01", "{m0}-01", "{m0}-01", "{m2}-01"]),
    ]),
    ("DTNS-303", "Product returns", "raw.Returns", "DTD-4", "EMP-3043", "EMP-3726", "internal", "EMP-3726", 1200, [
        ("ReturnId", "integer", 1200, 0, None, ["70011", "70012", "70013", "70014", "70015"]),
        ("OrderId", "integer", 1188, 0, None, ["510233", "510240", "510251", "510266", "510270"]),
        ("ProductCode", "text", 214, 0, None, ["PR-1001", "PR-1017", "PR-1240", "PR-1002", "PR-1310"]),
        ("Quantity", "integer", 12, 0, (1, 12), ["1", "2", "1", "12", "3"]),
        ("Reason", "text", 7, 4, None, ["damaged", "wrong item", "late", "damaged", "not wanted"]),
        ("ChangedAt", "timestamp", 1199, 0, None, ["{d1} 10:20", "{d1} 12:41", "{d2} 15:02", "{d4} 09:30",
                                                   "{d1} 16:18"]),
    ]),
]
STATUS = "profiled, awaiting the data engineer"


def _fill(value: str, today: date) -> str:
    out = value
    for n in range(10):
        out = out.replace("{d%d}" % n, (today - timedelta(days=n)).isoformat())
        out = out.replace("{m%d}" % n, period_of(today, n))
    return out


def build(today: date) -> dict:
    return {
        "pi_source_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "pi_new_sources": {s: {"id": s, "name": name, "proposed_table": table, "domain_id": dom, "owner_id": owner,
                               "steward_id": steward, "classification": cls, "engineer_id": eng,
                               "sampled_rows": rows, "profiled_at": at(today, 0, "07:50"), "status": STATUS,
                               "columns": [{"name": c, "type": t, "distinct": dist, "empty": empty,
                                            "lowest": rng[0] if rng else None, "highest": rng[1] if rng else None,
                                            "samples": [_fill(v, today) for v in samples]}
                                           for c, t, dist, empty, rng, samples in cols]}
                           for s, name, table, dom, owner, steward, cls, eng, rows, cols in SOURCES},
    }


def counts(d: dict) -> dict:
    return {"new sources": len(d.get("pi_new_sources", {}))}


def _arrive(store, n: int):
    """A new source profiled, a copy of DTNS-301."""
    sid = f"DTNS-{901 + n}"
    source = store.data["pi_new_sources"]["DTNS-301"]
    store.data["pi_new_sources"][sid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                         "id": sid, "profiled_at": at(store.settings.company_today, 0, "08:30")}
    return sid, f"A new source, {sid}, was profiled from a sample. It awaits the data engineer."


EVENTS = {"new-source": _arrive}
