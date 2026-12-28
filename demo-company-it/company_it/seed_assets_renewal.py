"""Seed of the renewal part of the assets system: the renewal rules IT-RN-1 to IT-RN-5, the software products SWP-7 to
SWP-12 bought for one team each, their seats, and the software renewals RNW-8501 to RNW-8510.

A software renewal is raised by the assets system when a product's yearly term nears its end. It carries the day the
term ends, the vendor's notice date (the last day the seats can be lowered for the new term), the vendor's price for the
new term and the contract's minimum of seats, if it has one. The seats bought and the price of the running term are on
the product. Each seat carries the day it was assigned and the day it was last used. The rules are ITP-14.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago
from .seed_identity import HELD_ELSEWHERE, number
from .seed_register import build_register

RULES = [
    ("IT-RN-1", "Seats in use", "A renewal is decided on the seats in use: a seat assigned to a person and used in the 90 "
     "days before the brief, or assigned in them. A seat last used exactly 90 days before the brief is not in use. "
     "(ITP-14)"),
    ("IT-RN-2", "Seats not assigned", "A seat bought and assigned to no one is not in use. (ITP-14)"),
    ("IT-RN-3", "The contract's minimum", "No fewer seats are renewed than the contract's minimum. (ITP-14)"),
    ("IT-RN-4", "Before the notice date", "A renewal is decided before the vendor's notice date, after which the seats "
     "cannot be lowered for the new term. A brief on the notice date is in time. (ITP-14)"),
    ("IT-RN-5", "The cost", "A renewal that costs more for the new term than for the term before is approved by the IT "
     "finance manager. (ITP-14)"),
]
DAYS = 90
ASSIGNED = 400

# product, name, metric, approved catalogue, seats bought, price per seat per year in USD, owner of the contract
SOFTWARE = [
    ("SWP-7", "Survey tool", "per user", True, 12, 60.0, "EMP-3014"),
    ("SWP-8", "Screen recording tool", "per user", True, 15, 84.0, "EMP-3043"),
    ("SWP-9", "Quality management software", "per user", True, 10, 540.0, "EMP-3028"),
    ("SWP-10", "Fleet tracking dashboard", "per user", True, 10, 150.0, "EMP-3036"),
    ("SWP-11", "E-signature service", "per user", True, 25, 36.0, "EMP-3059"),
    ("SWP-12", "Maintenance planning tool", "per user", True, 8, 220.0, "EMP-3030"),
]

# product: the people who hold a seat
HOLDERS = {
    "SWP-7": ["EMP-3014", "EMP-3015", "EMP-3016", "EMP-3017", "EMP-3108", "EMP-3109", "EMP-3211", "EMP-3212", "EMP-3265",
              "EMP-3266", "EMP-3267", "EMP-3057"],
    "SWP-8": ["EMP-3044", "EMP-3207", "EMP-3208", "EMP-3209", "EMP-3210", "EMP-3380", "EMP-3381", "EMP-3382", "EMP-3383",
              "EMP-3384", "EMP-3385", "EMP-3386"],
    "SWP-9": ["EMP-3028", "EMP-3029", "EMP-3252", "EMP-3023", "EMP-3024", "EMP-3025", "EMP-3026", "EMP-3027", "EMP-3240",
              "EMP-3250"],
    "SWP-10": ["EMP-3036", "EMP-3037", "EMP-3038", "EMP-3245", "EMP-3253", "EMP-3032", "EMP-3033", "EMP-3034", "EMP-3035",
               "EMP-3202"],
    "SWP-11": ["EMP-3057", "EMP-3058", "EMP-3059", "EMP-3060", "EMP-3440", "EMP-3441", "EMP-3442", "EMP-3443", "EMP-3444",
               "EMP-3445", "EMP-3446", "EMP-3001", "EMP-3002", "EMP-3003", "EMP-3004", "EMP-3005", "EMP-3006", "EMP-3007",
               "EMP-3008", "EMP-3009", "EMP-3010", "EMP-3011"],
    "SWP-12": ["EMP-3030", "EMP-3031", "EMP-3246", "EMP-3254", "EMP-3050", "EMP-3051", "EMP-3052", "EMP-3053"],
}

# (product, holder): assigned days ago, last used days ago (None: never used). Every other seat was assigned 400 days
# ago, or on the day its holder started when that is later, and used in the 70 days before the company date.
SET_APART = {
    ("SWP-8", "EMP-3380"): (ASSIGNED, 90),
    ("SWP-8", "EMP-3381"): (ASSIGNED, 140),
    ("SWP-8", "EMP-3382"): (200, None),
    ("SWP-9", "EMP-3027"): (ASSIGNED, 100),
    ("SWP-10", "EMP-3202"): (ASSIGNED, 95),
    ("SWP-10", "EMP-3035"): (ASSIGNED, 120),
    ("SWP-10", "EMP-3038"): (ASSIGNED, 180),
    ("SWP-10", "EMP-3034"): (300, None),
    ("SWP-11", "EMP-3443"): (ASSIGNED, 130),
    ("SWP-11", "EMP-3005"): (ASSIGNED, 95),
    ("SWP-12", "EMP-3031"): (ASSIGNED, 89),
    ("SWP-12", "EMP-3254"): (30, None),
}

# renewal, product, the term ends in days, the notice date in days (negative: passed), the vendor's price per seat for
# the new term, the contract's minimum of seats
RENEWALS = [
    ("RNW-8501", "SWP-7", 61, 31, 60.0, None),
    ("RNW-8502", "SWP-8", 50, 20, 88.0, None),
    ("RNW-8503", "SWP-9", 75, 45, 640.0, None),
    ("RNW-8504", "SWP-10", 40, 10, 150.0, 10),
    ("RNW-8505", "SWP-11", 25, -5, 38.0, None),
    ("RNW-8506", "SWP-12", 30, 0, 220.0, None),
    ("RNW-8507", "SWP-7", 61, 31, 60.0, None),
    ("RNW-8508", "SWP-7", 61, 31, 66.0, None),
    ("RNW-8509", "SWP-12", 30, -1, 220.0, None),
    ("RNW-8510", "SWP-12", 30, 0, 220.0, None),
]
ARRIVAL_PRODUCTS = ["SWP-8", "SWP-7", "SWP-12"]


def seats(today: date) -> dict:
    people = build_register(today)["rg_employees"]
    today_iso = today.isoformat()
    out = {}
    for product, holders in HOLDERS.items():
        for emp in holders:
            person = people[emp]
            if person["start_date"] > today_iso or emp in HELD_ELSEWHERE:
                raise ValueError(f"{emp} cannot hold a seat of {product}: not started, or written by another part")
            n = number(emp)
            assigned_ago, used_ago = SET_APART.get((product, emp), (ASSIGNED, (n * 7) % 70 + 1))
            assigned = d_ago(today, assigned_ago)
            if assigned < person["start_date"]:
                if (product, emp) in SET_APART:
                    raise ValueError(f"{emp} started on {person['start_date']}, after the seat of {product} was assigned")
                assigned = person["start_date"]
            used = None
            if used_ago is not None:
                used = max(d_ago(today, used_ago), assigned)
            sid = f"SEAT-{product.split('-')[1]}-{n}"
            out[sid] = {"id": sid, "product_id": product, "employee_id": emp, "assigned_on": assigned, "last_used": used}
    return out


def renewal(today: date, rid: str, product: str, ends: int, notice: int, price: float, minimum) -> dict:
    return {"id": rid, "product_id": product, "raised_on": d_ago(today, 0), "term_ends": d_ago(today, -ends),
            "notice_date": d_ago(today, -notice), "new_price_per_seat_per_year": price, "minimum_seats": minimum,
            "status": "awaiting the contract owner"}


def build(today: date) -> dict:
    return {
        "as_renewal_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "as_software_renewal": {p: {"id": p, "name": n, "metric": m, "approved": a, "seats_bought": s,
                                    "price_per_seat_per_year": price, "contract_owner_id": o}
                                for p, n, m, a, s, price, o in SOFTWARE},
        "as_seats_renewal": seats(today),
        "as_renewals": {r[0]: renewal(today, *r) for r in RENEWALS},
    }


def counts(d: dict) -> dict:
    return {"software renewals": len(d.get("as_renewals", {}))}


def _arrive(store, n: int):
    """A new software renewal: a product's term nears its end, at the price of the running term."""
    product = ARRIVAL_PRODUCTS[n % len(ARRIVAL_PRODUCTS)]
    rid = f"RNW-{8901 + n}"
    price = store.data["as_software_renewal"][product]["price_per_seat_per_year"]
    store.data["as_renewals"][rid] = renewal(store.settings.company_today, rid, product, 60, 30, price, None)
    return rid, f"A software renewal, {rid}, was raised for {product}. It awaits the contract owner."


EVENTS = {"renewal-due": _arrive}
