"""Operations: the airline's operations control system. The stations it flies to with their slots and curfews, the
fleet, and the flights with their times, status, cause and events as operations control records them. The parts of the
agents register their operations on the same app (the modules named in PARTS).

A named member of staff can move a cargo booking to another flight (ops_cargo_move) and decide a schedule change request
(ops_schedule_decide). Every other save is a draft, and nothing here delays, cancels or rebooks a flight or files a slot.
"""

from __future__ import annotations

from fastapi import Path, Query

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_common import long_time
from ..seed_operations import aircraft_of, flight_of, name_of, station_of
from . import (ops_cargo, ops_cargo_move, ops_catering, ops_delay, ops_disruption, ops_fuel, ops_quote, ops_recovery,
               ops_schedule, ops_schedule_decide, ops_slots)
from .shared import flat, looked_for, words

KEY = "operations"
TITLE = "Operations"
LINE = "Operations control: stations with slots and curfews, the fleet, flights with their times, status, cause and events."
# the modules that register an agent's operations, and those of the named staff's changes, on this app
PARTS: list = [ops_disruption, ops_schedule, ops_schedule_decide, ops_cargo, ops_cargo_move, ops_catering, ops_delay, ops_fuel,
               ops_slots, ops_recovery, ops_quote]


def flight_whole(d: dict, f: dict) -> dict:
    """A flight with its stations, its aircraft and its times written out."""
    return {**f, "added_by_the_system": {
        "origin_name": name_of(d, f["origin"]), "destination_name": name_of(d, f["destination"]),
        "aircraft_name": name_of(d, f.get("aircraft_id")),
        "scheduled_departure_written_out": long_time(f["scheduled_departure"]),
        "scheduled_arrival_written_out": long_time(f["scheduled_arrival"]),
        "actual_departure_written_out": long_time(f["actual_departure"]) if f.get("actual_departure") else None,
        "actual_arrival_written_out": long_time(f["actual_arrival"]) if f.get("actual_arrival") else None}}


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The operations control system of the simulated airline Wrenmoor Airways, whose home base is the simulated Marlow "
        "Reach Airport. It holds the stations the airline flies to (each with whether its slots are coordinated, its night "
        "curfew and its distance from the home base), the fleet (each aircraft with its seats and its cargo capacity) and "
        "the flights (each with its number, its stations, its scheduled and actual times, its status, the cause category "
        "operations control recorded and its events). What the system works out sits under added_by_the_system. The saves "
        "are drafts for a named manager. Two operations change a record, each in the name of a member of staff and refused "
        "where a rule forbids it: a cargo booking is moved to another flight, and a schedule change request is approved or "
        "rejected. Nothing here delays, cancels or rebooks a flight or files a slot."))
    st = ctx.store

    def d() -> dict:
        return st.data

    # ------------------------------------------------------------ stations
    @reg(app, "get", "/stations", "list_stations", "List the stations",
         "List the stations the airline flies to: id, name, place, kind (home base, domestic or international), "
         "slot_coordinated (yes or no), curfew (from and to, with the rule in words, or empty when there is none), "
         "distance_km_from_home and, at the home base, minimum_connection_minutes. It reads only.")
    def list_stations():
        items = list(d().get("op_stations", {}).values())
        return listing(items, sentence=f"The airline flies to {len(items)} stations, the home base among them.")

    @reg(app, "get", "/stations/{station_id}", "get_station", "Get one station",
         "Read one station: id, name, place, kind, slot_coordinated, curfew, distance_km_from_home and "
         "minimum_connection_minutes. An id the system does not hold answers 404 with the id written out. It reads only.")
    def get_station(station_id: str = Path(..., description="The station's id, for example STN-11.")):
        s = station_of(d(), station_id)
        if s is None:
            raise not_found("station", station_id.strip().upper(), "The operations system holds no station with that id.")
        return s

    # ------------------------------------------------------------ fleet
    @reg(app, "get", "/aircraft", "list_aircraft", "List the fleet",
         "List the aircraft of the fleet: id, name, kind, seats, cargo_capacity_kg, cargo_capacity_m3 and base. It reads "
         "only.")
    def list_aircraft():
        items = list(d().get("op_aircraft", {}).values())
        return listing(items, sentence=f"The fleet holds {len(items)} aircraft.")

    @reg(app, "get", "/aircraft/{aircraft_id}", "get_aircraft", "Get one aircraft of the fleet",
         "Read one aircraft: id, name, kind, seats, cargo capacity and base. Its technical record and deferred defects "
         "are in the engineering system. An id the system does not hold answers 404 with the id written out. It reads "
         "only.")
    def get_aircraft(aircraft_id: str = Path(..., description="The aircraft's id, for example ACF-301.")):
        a = aircraft_of(d(), aircraft_id)
        if a is None:
            raise not_found("aircraft", aircraft_id.strip().upper(), "The operations system holds no aircraft with that id.")
        return a

    # ------------------------------------------------------------ flights
    @reg(app, "get", "/flights", "list_flights", "List or search the flights",
         "List the flights: id, flight_number, origin, destination, scheduled and actual times, aircraft_id, status "
         "(scheduled, departed, arrived, delayed, cancelled, diverted), cause_category and events. Filters, all optional: "
         "a status, a station (as origin or destination), an aircraft and words. The words match any word, never all of "
         "them, over the id, the flight number and the events; with no words everything is listed. A list that finds "
         "nothing answers 200 with an empty list and a sentence. It reads only.")
    def list_flights(status: str | None = Query(None, description="Only flights with this status, for example cancelled."),
                     station_id: str | None = Query(None, description="Only flights from or to this station, for example STN-14."),
                     aircraft_id: str | None = Query(None, description="Only flights of this aircraft, for example ACF-301."),
                     q: str | None = Query(None, description="Words to look for. Any word matches. Leave empty to list everything.")):
        want = set(words(q))
        items = []
        for f in d().get("op_flights", {}).values():
            if status and flat(f.get("status")) != flat(status):
                continue
            if station_id and station_id.strip().upper() not in (f["origin"], f["destination"]):
                continue
            if aircraft_id and f.get("aircraft_id") != aircraft_id.strip().upper():
                continue
            text = " ".join([f["id"], f["flight_number"]] + [e.get("text", "") for e in f.get("events", [])])
            if want and not want & set(words(text)):
                continue
            items.append({k: v for k, v in f.items() if not k.endswith("_drafts")})
        what = looked_for(want, status=status, station=station_id, aircraft=aircraft_id)
        return listing(items, sentence=(f"Looked for: {what}. Found {len(items)}." if items else
                                        f"Looked for: {what}. The operations system holds no flight that matches."))

    @reg(app, "get", "/flights/{flight_id}", "get_flight", "Get one flight",
         "Read one flight as operations control records it: id, flight_number, origin, destination, scheduled_departure, "
         "scheduled_arrival, actual_departure, actual_arrival, aircraft_id, status, cause_category (as recorded; empty when "
         "none is recorded) and events (each with its time, kind and text). Under added_by_the_system: the stations and "
         "the aircraft by name, and each time written out. An id the system does not hold answers 404 with the id written "
         "out. It reads only.")
    def get_flight(flight_id: str = Path(..., description="The flight's id, for example LEG-4001.")):
        f = flight_of(d(), flight_id)
        if f is None:
            raise not_found("flight", flight_id.strip().upper(), "The operations system holds no flight with that id. "
                                                                 "Nothing else was looked up and nothing was saved.")
        return flight_whole(d(), {k: v for k, v in f.items() if not k.endswith("_drafts")})

    for part in PARTS:
        part.register(app, ctx)
    return app
