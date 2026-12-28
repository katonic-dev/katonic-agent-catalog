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
from .seed_ops_cargo import cargo_bookings
from .seed_ops_catering import catering_days
from .seed_ops_decisions import build_decision_rules
from .seed_ops_delay import build_delay
from .seed_ops_fuel import build_fuel
from .seed_ops_slots import build_slots
from .seed_ops_recovery import build_recovery
from .seed_ops_quote import build_quote, new_cargo_enquiry, quote_bookings
from .seed_ops_schedule import schedule_changes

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


def operated(f: dict, dep_late: int = 0, arr_late: int | None = None) -> dict:
    """The flight with its actual times: dep_late minutes after the scheduled departure, arr_late after the arrival."""
    f["actual_departure"] = plus_minutes(f["scheduled_departure"], dep_late)
    f["actual_arrival"] = plus_minutes(f["scheduled_arrival"], dep_late if arr_late is None else arr_late)
    return f


def ev(today: date, days_ago: int, clock_: str, kind: str, text: str) -> dict:
    return {"at": at(today, days_ago, clock_), "kind": kind, "text": text}


def disruption_flights(today: date) -> list[dict]:
    """Flight Disruption Summary: the disrupted flights LEG-4101 to LEG-4105 and the flights their passengers connect
    to or are rebooked onto, LEG-4111 to LEG-4119. LEG-4199 is not held."""
    t = today
    return [
        flight(t, "LEG-4101", 312, "STN-14", "STN-11", 1, "06:50", 150, "ACF-303", "cancelled", cause_category="technical",
               events=[ev(t, 1, "05:40", "technical", "A hydraulic leak was found on the walk-round and the aircraft was "
                                                       "withdrawn from service."),
                       ev(t, 1, "06:05", "cancelled", "Flight cancelled by operations control.")]),
        operated(flight(t, "LEG-4102", 316, "STN-14", "STN-11", 1, "15:20", 150, "ACF-304", "delayed",
                        cause_category="crew",
                        events=[ev(t, 1, "14:10", "crew", "The first officer reported sick; the standby first officer was "
                                                          "called out."),
                                ev(t, 1, "17:55", "boarding", "Boarding started with the standby first officer on board.")]),
                 190),
        flight(t, "LEG-4103", 318, "STN-16", "STN-11", 2, "13:40", 300, "ACF-301", "diverted", cause_category="weather",
               actual_departure=at(t, 2, "13:45"), actual_arrival=at(t, 2, "18:55"), diverted_to="STN-12",
               events=[ev(t, 2, "18:20", "weather", "Fog at Marlow Reach Airport below the landing limits; the crew "
                                                     "diverted to Port Ilvane City Airport."),
                       ev(t, 2, "18:55", "diverted", "Landed at Port Ilvane City Airport.")]),
        flight(t, "LEG-4104", 106, "STN-12", "STN-11", 0, "07:00", 55, "ACF-305", "cancelled", cause_category="weather",
               events=[ev(t, 0, "05:15", "weather", "Freezing fog at Port Ilvane City Airport; the aircraft could not be "
                                                     "de-iced in time."),
                       ev(t, 0, "05:50", "cancelled", "Flight cancelled by operations control.")]),
        operated(flight(t, "LEG-4105", 104, "STN-12", "STN-11", 0, "06:30", 55, "ACF-306", "delayed",
                        cause_category="air traffic control restriction",
                        events=[ev(t, 0, "06:20", "air traffic control", "A departure slot was given 25 minutes after the "
                                                                          "scheduled time.")]), 25),
        operated(flight(t, "LEG-4111", 121, "STN-11", "STN-13", 1, "10:30", 60, "ACF-305")),
        operated(flight(t, "LEG-4112", 123, "STN-11", "STN-13", 1, "16:30", 60, "ACF-305")),
        operated(flight(t, "LEG-4113", 314, "STN-14", "STN-11", 1, "12:30", 150, "ACF-302")),
        operated(flight(t, "LEG-4114", 131, "STN-11", "STN-13", 1, "19:10", 60, "ACF-306")),
        flight(t, "LEG-4115", 133, "STN-11", "STN-13", -1, "08:10", 60, "ACF-306", "scheduled"),
        operated(flight(t, "LEG-4116", 125, "STN-11", "STN-12", 1, "21:45", 55, "ACF-305")),
        operated(flight(t, "LEG-4117", 141, "STN-12", "STN-11", 1, "08:15", 55, "ACF-306")),
        flight(t, "LEG-4118", 108, "STN-12", "STN-11", 0, "11:20", 55, "ACF-305", "scheduled"),
        flight(t, "LEG-4119", 127, "STN-11", "STN-12", 0, "09:00", 55, "ACF-305", "scheduled"),
    ]


def compensation_flights(today: date) -> list[dict]:
    """Passenger Compensation Eligibility Check: the late flights LEG-4121, LEG-4123 and LEG-4124 its claims name, next
    to LEG-4101, LEG-4102 and LEG-4104 above."""
    t = today
    return [
        operated(flight(t, "LEG-4121", 512, "STN-15", "STN-11", 3, "10:00", 240, "ACF-304", "delayed",
                        cause_category="technical",
                        events=[ev(t, 3, "09:20", "technical", "A fuel quantity indication fault was found before departure "
                                                               "and the part was changed.")]), 180),
        operated(flight(t, "LEG-4123", 112, "STN-12", "STN-11", 75, "18:00", 55, "ACF-306", "delayed",
                        cause_category="technical",
                        events=[ev(t, 75, "17:30", "technical", "A bird strike inspection was needed after the inbound "
                                                                "flight.")]), 200),
        operated(flight(t, "LEG-4124", 612, "STN-16", "STN-11", 4, "09:00", 300, "ACF-303", "delayed",
                        events=[ev(t, 4, "08:40", "held", "Departure held at the stand.")]), 210),
    ]


def baggage_flights(today: date) -> list[dict]:
    """Baggage Claim Assessment: LEG-4131, a plain flight ten days back that a damaged bag arrived on. The other claims
    name LEG-4102, LEG-4105 and LEG-4121 above."""
    return [operated(flight(today, "LEG-4131", 304, "STN-14", "STN-11", 10, "11:40", 150, "ACF-304"))]


def cargo_flights(today: date) -> list[dict]:
    """Cargo Booking Exception Review: the flights LEG-4141 to LEG-4145 of the day after the company date, which the cargo
    bookings name."""
    t = today
    return [
        flight(t, "LEG-4141", 303, "STN-11", "STN-14", -1, "08:20", 150, "ACF-301", "scheduled"),
        flight(t, "LEG-4142", 305, "STN-11", "STN-14", -1, "14:10", 150, "ACF-302", "scheduled"),
        flight(t, "LEG-4143", 151, "STN-11", "STN-13", -1, "11:15", 60, "ACF-306", "scheduled"),
        flight(t, "LEG-4144", 153, "STN-11", "STN-12", -1, "13:30", 55, "ACF-305", "scheduled"),
        flight(t, "LEG-4145", 155, "STN-11", "STN-12", -1, "17:40", 55, "ACF-306", "scheduled"),
    ]


def flight_records(today: date) -> list[dict]:
    from .seed_ps_rebook import rebooking_flights  # it builds its flights with flight() and ev() above

    return (base_flights(today) + disruption_flights(today) + compensation_flights(today) + baggage_flights(today)
            + cargo_flights(today) + rebooking_flights(today))


# ------------------------------------------------------------------ build
def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def build_operations(today: date) -> dict:
    return {
        "op_stations": _keyed(station_records(today)),
        "op_aircraft": _keyed(aircraft_records(today)),
        "op_flights": _keyed(flight_records(today)),
        "op_schedule_changes": _keyed(schedule_changes(today)),
        "op_cargo_bookings": _keyed(cargo_bookings(today) + quote_bookings(today)),
        "op_catering_days": _keyed(catering_days(today)),
        **build_delay(today),
        **build_fuel(today),
        **build_slots(today),
        **build_recovery(today),
        **build_quote(today),
        **build_decision_rules(),
    }


def counts(d: dict) -> dict:
    return {"flights": len(d.get("op_flights", {}))}


EVENTS: dict = {"cargo-enquiry": new_cargo_enquiry}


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
