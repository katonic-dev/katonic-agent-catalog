"""Seed of the passenger system, the part of Delayed Bag Follow-Up List: the delayed bag files the bag service offices
opened (DBF-8101 to DBF-8131), each with the scans the tracing system recorded since, and the airline's own tracing
procedure.

A file names the bag's tag, the passenger, the flight, the station where it was reported, the day it was reported and
whether it is open or closed. A scan names the day, the station that holds the bag and what was done. Each function
takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# The tracing procedure of the simulated airline: a bag not found by the end of this many days from the report is
# declared lost and the file passes to the baggage claims desk. Exactly this many days is the day to declare it.
DECLARE_AFTER = 21
# Until this many days from the report the bag is traced by its tag; from then on it is searched for by its contents.
CONTENTS_FROM = 5

PROCEDURE = [
    ("TR-1", "Trace by tag", f"Days 0 to {CONTENTS_FROM - 1} from the report: trace the tag at every station on the route."),
    ("TR-2", "Search by contents", f"Days {CONTENTS_FROM} to {DECLARE_AFTER - 1}: search by the contents the passenger "
                                   "described, across the network."),
    ("TR-3", "Forward a found bag", "A bag a station holds is forwarded to the passenger's address."),
    ("TR-4", "Declare lost", f"On day {DECLARE_AFTER} with no bag found: declare the bag lost and pass the file to the "
                             "baggage claims desk."),
]


def _file(today: date, fid: str, tag: str, passenger: str, number: int, station: str, days_ago: int | None,
          scans: list[tuple], status: str = "open") -> dict:
    return {"id": fid, "tag": tag, "passenger": passenger, "flight_number": f"Wrenmoor {number}",
            "reported_at": station, "reported_on": None if days_ago is None else d_ago(today, days_ago), "status": status,
            "scans": [{"on": d_ago(today, n), "station_id": s, "text": text} for n, s, text in scans]}


def bag_files(today: date) -> list[dict]:
    t = today
    return [
        # Reported at the home base: one found, one on the day to declare lost, two in tracing, one closed
        _file(t, "DBF-8101", "400201", "Corisande Vell", 302, "STN-11", 6,
              [(5, "STN-14", "Found unloaded in the transfer area and held at the bag service office.")]),
        _file(t, "DBF-8102", "400202", "Ambrose Tillary", 316, "STN-11", 21, []),
        _file(t, "DBF-8103", "400203", "Henrike Oswin", 101, "STN-11", 2, []),
        _file(t, "DBF-8104", "400204", "Peregrine Lusk", 123, "STN-11", 20, []),
        _file(t, "DBF-8105", "400205", "Tamsin Galloway", 131, "STN-11", 30,
              [(28, "STN-11", "Delivered to the passenger's address.")], status="closed"),
        # Reported at Port Ilvane: one found at the home base, one searched for by contents
        _file(t, "DBF-8111", "400211", "Oriel Panton", 102, "STN-12", 3,
              [(2, "STN-11", "Found left behind in the baggage hall and held at the bag service office.")]),
        _file(t, "DBF-8112", "400212", "Wilhelmina Starke", 104, "STN-12", 5, []),
        # Reported at Ostravale: the day of the report not recorded
        _file(t, "DBF-8121", "400221", "Leopold Faraway", 301, "STN-14", None, []),
        # Reported at Tallowby: one in tracing
        _file(t, "DBF-8131", "400231", "Isaura Penhale", 121, "STN-13", 1, []),
    ]


def build_bags(today: date) -> dict:
    return {"ps_bag_files": {x["id"]: x for x in bag_files(today)},
            "ps_tracing_procedure": [{"id": i, "title": title, "text": text} for i, title, text in PROCEDURE],
            # The bag service office of each station, which holds the follow-up drafts. A list, so the station ids stay
            # the operations system's record set alone.
            "ps_bag_offices": [{"id": s} for s in ("STN-11", "STN-12", "STN-13", "STN-14", "STN-15", "STN-16")]}
