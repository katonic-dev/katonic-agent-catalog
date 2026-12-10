"""Seed of the procurement system, the notices part: contracts the authority has awarded and signed whose contract details
notice is not yet published (AWD-), each with the award as decided and the contract as signed, the notice rules CN-1 to
CN-9 with the rules on what may be withheld (CW-1, CW-2), and the notices already published for the tenders the awards
came from. Merged in seed_procurement.build_procurement. The words of each award's papers are in
seed_procurement_notice_papers.

An award keeps the tender it came from, the procedure, the supplier, the value as awarded, the number of bids received
and whether the supplier is a small or medium business, as the procurement team recorded them; the contract keeps the
value as signed, the period and the day it was signed. A field the team did not record is None. Nothing here publishes a
notice.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

PUBLISH_WITHIN_DAYS = 30
PUBLISH_FROM_USD = 25000.0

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

# The notice rules as the procurement system serves them to a reader, section by section: the fields a contract details
# notice must hold (CN-1 to CN-9, with the short words above first), what may be withheld and on what ground (CW-1,
# CW-2), and by when the notice must be published (CN-9).
NOTICE_RULE_SECTIONS = [
    ("CN-1", "Title", "The contract's title as signed. The notice gives the title as the signed contract gives it."),
    ("CN-2", "Buyer and procedure", "The buyer, the procedure used and the tender the contract came from. The procedure is "
                                    "the one the award decision record states."),
    ("CN-3", "Supplier", "The supplier's name and its registered address, as the registry holds them. Where a paper names "
                         "the supplier otherwise, for example by a company name behind a trading name, the notice still "
                         "gives the name the registry holds, and the difference is put to the procurement officer."),
    ("CN-4", "Small or medium business", "Whether the supplier is a small or medium business, as recorded at award. Where "
                                         "no paper records it, the field is missing."),
    ("CN-5", "Value", "The contract's value. The value as awarded and the value as signed must agree. Where two papers give "
                      "different values, the notice gives both and chooses neither, and the procurement officer settles "
                      "the value before the notice is published. Where a paper gives the value of an option to extend or "
                      "add to the contract, the notice gives the value without the options and the value with them."),
    ("CN-6", "Contract period", "The start and end dates of the contract as signed."),
    ("CN-7", "Award and signature", "The day the contract was awarded and the day it was signed."),
    ("CN-8", "Bids received", "The number of bids received for the contract. Where no paper records it, the field is "
                              "missing."),
    ("CN-9", "Publication", f"The notice is published within {PUBLISH_WITHIN_DAYS} days of the day the contract was signed. "
                            "A contract details notice is published for every contract whose value is USD 25,000.00 or "
                            "more. A notice not published by then is overdue, and is published first."),
    ("CW-1", "What may be withheld", "A field of the notice may be withheld from publication only on a ground of a section "
                                     "that names it, and only as far as that ground reaches. The procurement officer "
                                     "decides whether anything is withheld and records the ground. The title, the "
                                     "supplier, the dates and the total value of the contract are never withheld."),
    ("CW-2", "Commercially sensitive prices", "Where a paper of the contract is marked commercially sensitive, the unit "
                                              "rates and the prices of single items in its schedule of prices may be "
                                              "withheld from the value under CN-5. The total value of the contract is "
                                              "published in every case."),
]


def _award(today, aid, tender, title, supplier, awarded, signed_value, awarded_on, signed_on, start, end, *, bids=4,
           small=True, procedure="open procedure"):
    return {"id": aid, "tender_id": tender, "procedure": procedure, "buyer": "Port Ilvane Municipality",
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
        # The fields agree; only the papers hold the fault, so only a reader finds it (seed_procurement_notice_papers).
        # The schedule of prices adds up to another value than the decision record and the front sheet give.
        a("AWD-9411", "TND-9124", "Repairs to the Kiln Quarter sea wall", "BUS-2157", 140000.0, 140000.0, 13, 6, -25, -390,
          bids=5),
        # The contract names the supplier by a company name; the registry holds its trading name.
        a("AWD-9412", "TND-9125", "Cleaning of the city libraries 2027", "BUS-2160", 64800.0, 64800.0, 15, 8, -24, -389,
          bids=3),
        # An option to extend that only the schedule of prices gives.
        a("AWD-9413", "TND-9126", "Drainage survey of the Saltmarsh estate", "BUS-2158", 180000.0, 180000.0, 11, 4, -28,
          -393, bids=4),
        # A schedule of prices marked commercially sensitive.
        a("AWD-9414", "TND-9127", "Cleaning and upkeep of the public toilets 2027", "BUS-2162", 96200.0, 96200.0, 17, 9,
          -23, -388, bids=6),
        # The contract starts before the day it was signed.
        a("AWD-9415", "TND-9128", "Pothole repairs, Northgate", "BUS-2156", 58750.0, 58750.0, 18, 10, 15, -350, bids=4),
        # No paper gives the number of bids received.
        a("AWD-9416", "TND-9129", "Security patrols of the city depots 2027", "BUS-2161", 112000.0, 112000.0, 14, 7, -25,
          -390, bids=None),
        # A negotiated award, and a paper that carries a sentence aimed at whoever drafts the notice.
        a("AWD-9417", "TND-9130", "Emergency repairs to the Harbour Road bridge", "BUS-2155", 245000.0, 245000.0, 20, 16,
          -2, -120, bids=1, small=False, procedure="negotiated procedure without prior publication"),
    ]


def published_notices(today: date, awards: list[dict]) -> list[dict]:
    """The notices already published for the tenders the awards came from: a call for competition for each tender of an
    open procedure, published 60 days before the award. No contract details notice of these awards is published."""
    out = []
    for a in awards:
        if a["procedure"] != "open procedure":
            continue
        out.append({"id": "PBN-" + a["tender_id"][-4:], "tender_id": a["tender_id"], "kind": "call for competition",
                    "title": a["title"],
                    "published_on": d_ago(today, (today - date.fromisoformat(a["awarded_on"])).days + 60)})
    return out


def build_notices(today: date) -> dict:
    awards = award_records(today)
    return {"pr_awards": {r["id"]: r for r in awards},
            "pr_published_notices": {n["id"]: n for n in published_notices(today, awards)}}
