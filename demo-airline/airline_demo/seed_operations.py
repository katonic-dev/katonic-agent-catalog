"""Seed of the operations system: the stations the airline flies to, the fleet, and the flights.

The stations, the fleet and the flights are what every other system reads: the passenger system's bookings, claims and
bags name a flight; the crew system's duties name flights; the engineering system's defects name an aircraft; the airport
system's turnarounds name a flight. Each function takes the company date, so every date is built from it.

A flight's times are built with seed_common.at: a day counted back from the company date and a time of day. A flight
number is the airline's name and a number ("Wrenmoor 101"): the simulated airline holds no code of a real register.

The helpers at the end (station_of, aircraft_of, flight_of, name_of) are what the other systems import. Each reads with
.get, so it works while a record set is empty.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, plus_minutes

HOME = "STN-11"


# ------------------------------------------------------------------ stations
def _stn(sid, name, place, kind, slot, curfew, km, mct=None) -> dict:
    return {"id": sid, "name": name, "place": place, "kind": kind, "slot_coordinated": slot,
            "curfew": curfew, "distance_km_from_home": km, "minimum_connection_minutes": mct}


def station_records(today: date) -> list[dict]:
    return [
        _stn("STN-11", "Marlow Reach Airport", "Marlow Reach, Meridia", "home base", True,
             {"from": "23:30", "to": "06:00", "words": "no departure or arrival from 23:30; a movement at 06:00 is allowed"},
             0, 45),
        _stn("STN-12", "Port Ilvane City Airport", "Port Ilvane, Meridia", "domestic", True, None, 410),
        _stn("STN-13", "Tallowby Airport", "Tallowby, Meridia", "domestic", False, None, 620),
        _stn("STN-14", "Ostravale Airport", "Ostravale", "international", True, None, 1480),
        _stn("STN-15", "Kellmoor Airport", "Kellmoor", "international", False, None, 2350),
        _stn("STN-16", "Varnsea Airport", "Varnsea", "international", True,
             {"from": "23:00", "to": "06:00", "words": "no departure or arrival from 23:00; a movement at 06:00 is allowed"},
             3900),
    ]


# ------------------------------------------------------------------ fleet
def _acf(aid, name, kind, seats, cargo_kg, cargo_m3) -> dict:
    return {"id": aid, "name": name, "kind": kind, "seats": seats, "cargo_capacity_kg": cargo_kg,
            "cargo_capacity_m3": cargo_m3, "base": HOME}


def aircraft_records(today: date) -> list[dict]:
    return [
        _acf("ACF-301", "Kittiwake", "narrowbody jet", 180, 3400, 32.0),
        _acf("ACF-302", "Fulmar", "narrowbody jet", 180, 3400, 32.0),
        _acf("ACF-303", "Shearwater", "narrowbody jet", 180, 3400, 32.0),
        _acf("ACF-304", "Petrel", "narrowbody jet", 180, 3400, 32.0),
        _acf("ACF-305", "Gannet", "regional turboprop", 72, 900, 9.0),
        _acf("ACF-306", "Skua", "regional turboprop", 72, 900, 9.0),
    ]


# ------------------------------------------------------------------ flights
def flight(today: date, fid: str, number: int, origin: str, dest: str, days_ago: int, dep: str, minutes: int,
           aircraft: str, status: str = "arrived", **extra) -> dict:
    """A flight with its scheduled times. status is scheduled, departed, arrived, delayed, cancelled or diverted."""
    departure = at(today, days_ago, dep)
    rec = {"id": fid, "flight_number": f"Wrenmoor {number}", "origin": origin, "destination": dest,
           "scheduled_departure": departure, "scheduled_arrival": plus_minutes(departure, minutes),
           "aircraft_id": aircraft, "status": status, "actual_departure": None, "actual_arrival": None,
           "cause_category": None, "events": []}
    rec.update(extra)
    return rec


def base_flights(today: date) -> list[dict]:
    """Plain flights that operated as planned: the records a read of the operations system finds first."""
    out = []
    for fid, number, origin, dest, days_ago, dep, minutes, acf in (
            ("LEG-4001", 101, "STN-11", "STN-12", 3, "07:10", 55, "ACF-301"),
            ("LEG-4002", 102, "STN-12", "STN-11", 3, "08:45", 55, "ACF-301"),
            ("LEG-4003", 301, "STN-11", "STN-14", 3, "09:30", 150, "ACF-302"),
            ("LEG-4004", 302, "STN-14", "STN-11", 3, "13:10", 150, "ACF-302")):
        f = flight(today, fid, number, origin, dest, days_ago, dep, minutes, acf)
        f["actual_departure"], f["actual_arrival"] = f["scheduled_departure"], f["scheduled_arrival"]
        out.append(f)
    return out


def flight_records(today: date) -> list[dict]:
    return base_flights(today)


# ------------------------------------------------------------------ build
def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def build_operations(today: date) -> dict:
    return {
        "op_stations": _keyed(station_records(today)),
        "op_aircraft": _keyed(aircraft_records(today)),
        "op_flights": _keyed(flight_records(today)),
    }


def counts(d: dict) -> dict:
    return {"flights": len(d.get("op_flights", {}))}


EVENTS: dict = {}


# ------------------------------------------------------------------ helpers other systems import
def station_of(d: dict, sid: str | None) -> dict | None:
    return d.get("op_stations", {}).get((sid or "").strip().upper())


def aircraft_of(d: dict, aid: str | None) -> dict | None:
    return d.get("op_aircraft", {}).get((aid or "").strip().upper())


def flight_of(d: dict, fid: str | None) -> dict | None:
    return d.get("op_flights", {}).get((fid or "").strip().upper())


def name_of(d: dict, any_id: str | None) -> str | None:
    """The name of a station or an aircraft, or a flight's number, or None when the system holds no such id."""
    for rec in (station_of(d, any_id), aircraft_of(d, any_id)):
        if rec:
            return rec["name"]
    f = flight_of(d, any_id)
    return f["flight_number"] if f else None


def route_words(d: dict, f: dict) -> str:
    """Wrenmoor 101 from Marlow Reach Airport to Port Ilvane City Airport."""
    return f"{f['flight_number']} from {name_of(d, f['origin'])} to {name_of(d, f['destination'])}"
