"""Seed of the passenger system: the bookings with their passengers, flights and rebookings, and what each agent of the
passenger desk adds (compensation claims, baggage claims with the bags' tracing records, the passenger policies).

A booking names its lead passenger, how many passengers it holds (party_size), the flights of the journey in order
(segments) and any rebooking operations control's rebooking desk recorded after a disruption: the flight it was
rebooked from, the flights it was rebooked onto and how many seats are confirmed. Each function takes the company date,
so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at


def _bkg(bid, lead, party, segments, rebooked=None) -> dict:
    return {"id": bid, "lead_passenger": lead, "party_size": party, "segments": segments, "status": "confirmed",
            "rebookings": rebooked or []}


def _reb(today: date, days_ago: int, clock_: str, from_flight: str, onto: list[str], seats: int) -> dict:
    return {"from_flight": from_flight, "onto": onto, "seats_confirmed": seats, "recorded_at": at(today, days_ago, clock_)}


def disruption_bookings(today: date) -> list[dict]:
    """The bookings on the disrupted flights LEG-4101 to LEG-4105 (Flight Disruption Summary)."""
    t = today
    return [
        # LEG-4101, cancelled: every group rebooked
        _bkg("BKG-5101", "Orla Penhaligon", 2, ["LEG-4101"], [_reb(t, 1, "06:20", "LEG-4101", ["LEG-4113"], 2)]),
        _bkg("BKG-5102", "Dafydd Marrable", 1, ["LEG-4101"], [_reb(t, 1, "06:22", "LEG-4101", ["LEG-4113"], 1)]),
        _bkg("BKG-5103", "Ines Calloway", 3, ["LEG-4101", "LEG-4111"],
             [_reb(t, 1, "06:30", "LEG-4101", ["LEG-4113", "LEG-4112"], 3)]),
        # LEG-4102, delayed 190 minutes
        _bkg("BKG-5111", "Torben Ashwell", 2, ["LEG-4102"]),
        _bkg("BKG-5112", "Marisol Fenwick", 4, ["LEG-4102"]),
        _bkg("BKG-5113", "Henrik Vosper", 2, ["LEG-4102", "LEG-4114"], [_reb(t, 1, "16:40", "LEG-4102", ["LEG-4115"], 2)]),
        _bkg("BKG-5114", "Leocadia Brune", 3, ["LEG-4102", "LEG-4114"]),
        _bkg("BKG-5115", "Caius Merriweather", 1, ["LEG-4102", "LEG-4116"]),
        # LEG-4103, diverted
        _bkg("BKG-5121", "Philippa Raske", 2, ["LEG-4103"]),
        _bkg("BKG-5122", "Ottmar Velling", 2, ["LEG-4103"]),
        _bkg("BKG-5123", "Rosheen Dunmore", 1, ["LEG-4103", "LEG-4111"],
             [_reb(t, 2, "19:30", "LEG-4103", ["LEG-4117", "LEG-4111"], 1)]),
        # LEG-4104, cancelled: one rebooking onto a flight the system does not hold
        _bkg("BKG-5131", "Anselm Grebe", 2, ["LEG-4104"], [_reb(t, 0, "06:00", "LEG-4104", ["LEG-4999"], 2)]),
        _bkg("BKG-5132", "Wilhelmina Tarr", 1, ["LEG-4104"], [_reb(t, 0, "06:05", "LEG-4104", ["LEG-4118"], 1)]),
        # LEG-4105, delayed 25 minutes
        _bkg("BKG-5141", "Barnaby Quell", 2, ["LEG-4105"]),
        _bkg("BKG-5142", "Sunniva Brask", 1, ["LEG-4105", "LEG-4119"]),
    ]


def booking_records(today: date) -> list[dict]:
    return disruption_bookings(today)


# ------------------------------------------------------------------ build
def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def build_passenger(today: date) -> dict:
    return {"ps_bookings": _keyed(booking_records(today))}


def counts(d: dict) -> dict:
    return {"bookings": len(d.get("ps_bookings", {}))}


EVENTS: dict = {}


# ------------------------------------------------------------------ helpers other systems import
def booking_of(d: dict, bid: str | None) -> dict | None:
    return d.get("ps_bookings", {}).get((bid or "").strip().upper())


def bookings_on(d: dict, flight_id: str) -> list[dict]:
    """Every booking whose journey holds the flight, in id order."""
    return sorted((b for b in d.get("ps_bookings", {}).values() if flight_id in b.get("segments", [])), key=lambda b: b["id"])
