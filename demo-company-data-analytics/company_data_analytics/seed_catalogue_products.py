"""Seed of the data products part of the data catalogue: the data product specification rules DT-PS-1 to DT-PS-7, the
refresh history of each table over the 30 days before the company date (DTPH-1 to DTPH-7), and the data product
specification requests DTPS-301 to DTPS-303, each naming a domain's tables and the service level its owner proposes.

Data Product Specification Draft reads one request with the schema, service level, quality checks, consumers,
permitted uses and owner of the product worked out from the catalogue, the pipelines, the monitors, the tests, the
dashboards and the access policy.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

RULES = [
    ("DT-PS-1", "Schema", "The tables of the product with their columns and classification. The schema is certified "
     "where every table is certified, and not certified otherwise, with each table not certified named."),
    ("DT-PS-2", "Service level", "Each table is refreshed on its schedule. The proposed service level is met where each "
     "table was refreshed on time on at least the proposed number of the 30 days, exactly that number included, and "
     "missed otherwise."),
    ("DT-PS-3", "Quality checks", "A table is checked where a monitor or a transformation test covers it. The product is "
     "checked where every table is, and has no check otherwise, with each table not checked named."),
    ("DT-PS-4", "Consumers", "The dashboards that read a table of the product."),
    ("DT-PS-5", "Permitted uses", "The access policy of each classification the product holds: who may read it, for how "
     "long, who approves and for what purposes."),
    ("DT-PS-6", "Owner", "The owner of the domain owns the product."),
    ("DT-PS-7", "Decision", "The domain owner settles each point and publishes the specification. The draft publishes "
     "nothing."),
]
# refresh history: table, days on time of the 30
REFRESHES = [("DTPH-1", "DTT-11", 21), ("DTPH-2", "DTT-14", 30), ("DTPH-3", "DTT-21", 30), ("DTPH-4", "DTT-15", 30),
             ("DTPH-5", "DTT-16", 29), ("DTPH-6", "DTT-19", 28), ("DTPH-7", "DTT-20", 27)]
STATUS = "open, awaiting the domain owner"
# request, domain, product name, tables, proposed days on time of 30
REQUESTS = [
    ("DTPS-301", "DTD-1", "Orders and revenue", ["DTT-11", "DTT-14", "DTT-21"], 28),
    ("DTPS-302", "DTD-2", "Month-end balances", ["DTT-15", "DTT-16"], 28),
    ("DTPS-303", "DTD-5", "Visit performance", ["DTT-19", "DTT-20"], 28),
]


def build(today: date) -> dict:
    return {
        "ca_product_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "ca_product_refreshes": {h: {"id": h, "table_id": t, "on_time": n, "of_days": 30} for h, t, n in REFRESHES},
        "ca_product_requests": {r: {"id": r, "domain_id": dm, "name": n, "table_ids": list(ts), "proposed_on_time": p,
                                    "opened_at": at(today, 0, "06:20"), "status": STATUS}
                                for r, dm, n, ts, p in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"data product requests": len(d.get("ca_product_requests", {}))}


def _arrive(store, n: int):
    """A new data product specification request, a copy of DTPS-301 over the same tables."""
    rid = f"DTPS-{901 + n}"
    source = store.data["ca_product_requests"]["DTPS-301"]
    store.data["ca_product_requests"][rid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                              "id": rid, "opened_at": at(store.settings.company_today, 0, "06:40")}
    return rid, f"A data product specification request, {rid}, was opened for the Sales domain. It awaits the domain owner."


EVENTS = {"data-product-request": _arrive}
