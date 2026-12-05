"""Seed of the procurement system, the notices part: contracts the authority has awarded and signed whose contract details
notice is not yet published (AWD-), each with the award as decided and the contract as signed, and the notice rules CN-1
to CN-9. Merged in seed_procurement.build_procurement.

An award keeps the tender it came from, the supplier, the value as awarded, the number of bids received and whether the
supplier is a small or medium business, as the procurement team recorded them; the contract keeps the value as signed,
the period and the day it was signed. A field the team did not record is None. Nothing here publishes a notice.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

PUBLISH_WITHIN_DAYS = 30

NOTICE_RULES = [
    ("CN-1", "Title", "The contract's title as signed."),
    ("CN-2", "Buyer and procedure", "The buyer, the procedure used and the tender the contract came from."),
    ("CN-3", "Supplier", "The supplier's name and its registered address, as the registry holds them."),
    ("CN-4", "Small or medium business", "Whether the supplier is a small or medium business, as recorded at award."),
    ("CN-5", "Value", "The contract's value. The value as awarded and the value as signed must agree."),
    ("CN-6", "Contract period", "The start and end dates of the contract as signed."),
    ("CN-7", "Award and signature", "The day the contract was awarded and the day it was signed."),
    ("CN-8", "Bids received", "The number of bids received for the contract."),
    ("CN-9", "Publication", f"The notice is published within {PUBLISH_WITHIN_DAYS} days of the day the contract was signed."),
]


def _award(today, aid, tender, title, supplier, awarded, signed_value, awarded_on, signed_on, start, end, *, bids=4,
           small=True):
    return {"id": aid, "tender_id": tender, "procedure": "open procedure", "buyer": "Port Ilvane Municipality",
            "title": title, "supplier_id": supplier, "value_awarded_usd": awarded, "awarded_on": d_ago(today, awarded_on),
            "bids_received": bids, "supplier_small_or_medium": small,
            "contract": {"value_usd": signed_value, "signed_on": d_ago(today, signed_on),
                         "period": {"startDate": d_ago(today, start), "endDate": d_ago(today, end)}},
            "notice_published_on": None}


def award_records(today: date) -> list[dict]:
    a = lambda *x, **k: _award(today, *x, **k)  # noqa: E731
    return [
        # Every field recorded, the value agrees, the notice not yet due.
        a("AWD-9401", "TND-9120", "Footway resurfacing, Old Harbour 2027", "BUS-2154", 215000.0, 215000.0, 14, 6, -31, -396),
        # Neither the number of bids nor the supplier's size was recorded.
        a("AWD-9402", "TND-9121", "Cleaning of the city depots 2027", "BUS-2161", 86400.0, 86400.0, 16, 9, -23, -388,
          bids=None, small=None),
        # The value as signed is not the value as awarded.
        a("AWD-9403", "TND-9122", "Gully cleaning 2027", "BUS-2158", 98000.0, 104500.0, 12, 5, -33, -398),
        # Signed 41 days ago and the notice not published.
        a("AWD-9404", "TND-9123", "Repainting of the Kiln Quarter footbridges", "BUS-2163", 72500.0, 72500.0, 48, 41, 20,
          -150, bids=3, small=True),
    ]


def build_notices(today: date) -> dict:
    return {"pr_awards": {r["id"]: r for r in award_records(today)}}
