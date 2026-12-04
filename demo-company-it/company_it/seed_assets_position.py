"""Seed of the position part of the assets system: the position rules IT-LP-1 to IT-LP-3, the installs the software
inventory found for four products, and the licence position runs LPR-8601 to LPR-8604.

A licence position run is the software inventory of one product: the device management service lists every install of
the product on a company device, by id. An install carries its device, its edition (full or viewer), its version and
the day it was installed. The seats are those of the assets system: a seat of the device's holder covers the install.
The rules are ITP-14.
"""

from __future__ import annotations

from datetime import date

from .seed_assets import build_assets
from .seed_common import d_ago

RULES = [
    ("IT-LP-1", "An install has a seat", "Each install of a product licensed per user is covered by a seat of the device's "
     "holder. (ITP-14)"),
    ("IT-LP-2", "One seat, every device", "A seat covers its holder's installs on every device the holder holds. (ITP-14)"),
    ("IT-LP-3", "A device in stock", "An install on a device in stock is removed. (ITP-14)"),
]
SCAN_WORDS = "every install of the product on a company device"
VERSIONS = {"SWP-3": "2026.1", "SWP-6": "29.0", "SWP-8": "5.4", "SWP-12": "6.2"}

# install, product, device, edition, installed days ago (or the day the device was bought, when that is later)
INSTALLS = [
    ("INS-9101", "SWP-12", "DVC-3030", "full", 380),
    ("INS-9102", "SWP-12", "DVC-3031", "full", 380),
    ("INS-9103", "SWP-12", "DVC-3246", "full", 380),
    ("INS-9104", "SWP-12", "DVC-3254", "full", 30),
    ("INS-9105", "SWP-12", "DVC-3050", "full", 380),
    ("INS-9106", "SWP-12", "DVC-3050-2", "full", 200),
    ("INS-9107", "SWP-12", "DVC-3051", "full", 380),
    ("INS-9108", "SWP-12", "DVC-3052", "full", 380),
    ("INS-9109", "SWP-12", "DVC-3053", "full", 380),
    ("INS-9121", "SWP-6", "DVC-3013", "full", 400),
    ("INS-9122", "SWP-6", "DVC-3028", "full", 600),
    ("INS-9123", "SWP-6", "DVC-3029", "full", 500),
    ("INS-9124", "SWP-6", "DVC-3252", "full", 150),
    ("INS-9125", "SWP-6", "DVC-3010", "full", 70),
    ("INS-9126", "SWP-6", "DVC-3011", "full", 64),
    ("INS-9127", "SWP-6", "DVC-3150", "full", 41),
    ("INS-9141", "SWP-3", "DVC-3028", "full", 610),
    ("INS-9142", "SWP-3", "DVC-3029", "full", 130),
    ("INS-9143", "SWP-3", "DVC-3030", "full", 700),
    ("INS-9144", "SWP-3", "DVC-3031", "full", 700),
    ("INS-9145", "SWP-3", "DVC-3246", "full", 400),
    ("INS-9146", "SWP-3", "DVC-3254", "full", 170),
    ("INS-9147", "SWP-3", "DVC-9004", "full", 50),
    ("INS-9161", "SWP-8", "DVC-3044", "full", 380),
    ("INS-9162", "SWP-8", "DVC-3207", "full", 380),
    ("INS-9163", "SWP-8", "DVC-3208", "full", 380),
    ("INS-9164", "SWP-8", "DVC-3209", "full", 380),
    ("INS-9165", "SWP-8", "DVC-3210", "full", 380),
    ("INS-9166", "SWP-8", "DVC-3380", "full", 380),
    ("INS-9167", "SWP-8", "DVC-3381", "full", 380),
    ("INS-9168", "SWP-8", "DVC-3382", "full", 90),
    ("INS-9169", "SWP-8", "DVC-3383", "full", 380),
    ("INS-9170", "SWP-8", "DVC-3384", "full", 380),
    ("INS-9171", "SWP-8", "DVC-3385", "full", 380),
    ("INS-9172", "SWP-8", "DVC-3386", "full", 380),
    ("INS-9173", "SWP-8", "DVC-3043", "viewer", 60),
]

# run, product, installs the scan found
RUNS = [
    ("LPR-8601", "SWP-12", ["INS-9101", "INS-9102", "INS-9103", "INS-9104", "INS-9105", "INS-9106", "INS-9107", "INS-9108",
                            "INS-9109"]),
    ("LPR-8602", "SWP-6", ["INS-9121", "INS-9122", "INS-9123", "INS-9124", "INS-9125", "INS-9126", "INS-9127"]),
    ("LPR-8603", "SWP-3", ["INS-9141", "INS-9142", "INS-9143", "INS-9144", "INS-9145", "INS-9146", "INS-9147"]),
    ("LPR-8604", "SWP-8", ["INS-9161", "INS-9162", "INS-9163", "INS-9164", "INS-9165", "INS-9166", "INS-9167", "INS-9168",
                           "INS-9169", "INS-9170", "INS-9171", "INS-9172", "INS-9173"]),
]
ARRIVAL_PRODUCTS = ["SWP-6", "SWP-3", "SWP-12"]


def run(today: date, rid: str, product: str, found: list) -> dict:
    return {"id": rid, "product_id": product, "scanned_on": d_ago(today, 0), "scan": SCAN_WORDS,
            "installs_found": list(found), "status": "awaiting the IT asset manager"}


def build(today: date) -> dict:
    devices = build_assets(today)["as_devices"]
    installs = {}
    for iid, product, device, edition, installed in INSTALLS:
        if device not in devices:
            raise ValueError(f"{iid} is on {device}, which the assets system does not hold")
        installs[iid] = {"id": iid, "product_id": product, "device_id": device, "edition": edition,
                         "version": VERSIONS[product],
                         "installed_on": max(d_ago(today, installed), devices[device]["purchased_on"])}
    for rid, product, found in RUNS:
        mine = sorted(i for i, x in installs.items() if x["product_id"] == product)
        if mine != found:
            raise ValueError(f"{rid} lists {found}, and the inventory holds {mine} for {product}")
    return {
        "as_position_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "as_installs_position": installs,
        "as_position_runs": {r: run(today, r, p, found) for r, p, found in RUNS},
    }


def counts(d: dict) -> dict:
    return {"licence position runs": len(d.get("as_position_runs", {})), "installs": len(d.get("as_installs_position", {}))}


def _arrive(store, n: int):
    """A new licence position run: the software inventory of a product run again."""
    product = ARRIVAL_PRODUCTS[n % len(ARRIVAL_PRODUCTS)]
    rid = f"LPR-{8901 + n}"
    found = sorted(i for i, x in store.data["as_installs_position"].items() if x["product_id"] == product)
    store.data["as_position_runs"][rid] = run(store.settings.company_today, rid, product, found)
    return rid, f"A licence position run, {rid}, arrived for {product}. It awaits the IT asset manager."


EVENTS = {"licence-position-run": _arrive}
