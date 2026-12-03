"""Seed of the operations system, the part of Catering Uplift Reconciliation: the catering uplift records of the
departures from the home base on the four days before the company date. A day outside them is not held.

For each departure the caterer records the meals it loaded, and departure control the passengers who flew and the crew
on board. The meals ordered are one for each passenger and each crew member. The caterer may load up to SPARE_MEALS
over the order as spares; a load not yet recorded is empty. Each function takes the company date, so every day is built
from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

CATERER = "Reachside Flight Kitchens"
SPARE_MEALS = 2

# The departures of each day: id suffix, flight number, destination, departure time, passengers, crew.
DEPARTURES = [
    ("1", 101, "STN-12", "07:10", 168, 6),
    ("2", 301, "STN-14", "09:30", 172, 6),
    ("3", 121, "STN-13", "10:30", 64, 4),
    ("4", 611, "STN-16", "17:20", 175, 7),
]

# The meals loaded by day (days back) and departure: the order plus this many, or None for a load not recorded.
LOADED_OVER_ORDER = {
    1: {"1": 0, "2": 2, "3": 0, "4": 1},
    2: {"1": 0, "2": 12, "3": 0, "4": 0},
    3: {"1": 1, "2": 0, "3": 0, "4": -12},
    4: {"1": 0, "2": 0, "3": None, "4": 2},
}


def catering_days(today: date) -> list[dict]:
    out = []
    for back, loads in LOADED_OVER_ORDER.items():
        day = d_ago(today, back)
        uplifts = []
        for suffix, number, dest, dep, pax, crew in DEPARTURES:
            extra = loads[suffix]
            uplifts.append({"id": f"CTU-{back}{suffix}{number}", "flight_number": f"Wrenmoor {number}", "origin": "STN-11",
                            "destination": dest, "departure": dep, "passengers_flown": pax, "crew_on_board": crew,
                            "meals_loaded": None if extra is None else pax + crew + extra})
        out.append({"id": day, "caterer": CATERER, "uplifts": uplifts})
    return out
