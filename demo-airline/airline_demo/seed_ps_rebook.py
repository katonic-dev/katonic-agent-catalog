"""Seed of the passenger system, the part of Passenger Rebooking Options Draft: the flights cancelled on the company date
whose bookings wait for a new seat, those bookings, and the seats free on the later flights of the same routes.

The cancelled flights LEG-4151 to LEG-4153 and the later flights LEG-4161 to LEG-4163 are operations records, built here
and added to the operations system's flights. The seats free on a later flight are what the rebooking desk counted; a
flight not yet counted is left empty. Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_operations import ev, flight

# A later flight is an option when it flies the same route and departs no more than this many hours after the cancelled
# flight was due to. Exactly this many hours is within.
WITHIN_HOURS = 24


def rebooking_flights(today: date) -> list[dict]:
    t = today
    return [
        flight(t, "LEG-4151", 307, "STN-11", "STN-14", 0, "15:00", 150, "ACF-303", "cancelled", cause_category="technical",
               events=[ev(t, 0, "12:40", "technical", "A bleed air fault could not be cleared before departure."),
                       ev(t, 0, "13:10", "cancelled", "Flight cancelled by operations control.")]),
        flight(t, "LEG-4152", 109, "STN-12", "STN-11", 0, "12:00", 55, "ACF-305", "cancelled", cause_category="weather",
               events=[ev(t, 0, "10:30", "weather", "Freezing rain at Port Ilvane City Airport closed the runway."),
                       ev(t, 0, "10:45", "cancelled", "Flight cancelled by operations control.")]),
        flight(t, "LEG-4153", 157, "STN-11", "STN-13", 0, "18:00", 60, "ACF-306", "cancelled", cause_category="crew",
               events=[ev(t, 0, "15:20", "crew", "The captain reported sick and no standby captain was free."),
                       ev(t, 0, "15:40", "cancelled", "Flight cancelled by operations control.")]),
        flight(t, "LEG-4161", 309, "STN-11", "STN-14", 0, "19:30", 150, "ACF-302", "scheduled"),
        flight(t, "LEG-4162", 311, "STN-11", "STN-14", -1, "15:00", 150, "ACF-304", "scheduled"),
        flight(t, "LEG-4164", 313, "STN-11", "STN-14", -1, "16:30", 150, "ACF-302", "scheduled"),
        flight(t, "LEG-4163", 111, "STN-12", "STN-11", 0, "16:00", 55, "ACF-305", "scheduled"),
    ]


def _bkg(bid: str, lead: str, party: int, segments: list[str]) -> dict:
    return {"id": bid, "lead_passenger": lead, "party_size": party, "segments": segments, "status": "confirmed",
            "rebookings": [], "compensation_paid": [], "checked_bags": []}


def rebooking_bookings(today: date) -> list[dict]:
    return [
        # LEG-4151: two parties onto the evening flight, one onto the next day's exactly 24 hours later, one with no seat
        _bkg("BKG-5151", "Maren Oakhurst", 4, ["LEG-4151"]),
        _bkg("BKG-5152", "Tobiah Velling", 2, ["LEG-4151"]),
        _bkg("BKG-5153", "Ysolde Brackwater", 3, ["LEG-4151"]),
        _bkg("BKG-5154", "Caspian Threlkeld", 2, ["LEG-4151"]),
        # LEG-4152: the later flight's seats not yet counted
        _bkg("BKG-5161", "Odile Fenwright", 1, ["LEG-4152"]),
        _bkg("BKG-5162", "Ruairi Stannard", 2, ["LEG-4152"]),
        # LEG-4153: every party seated on the next morning's flight
        _bkg("BKG-5171", "Linnea Garrowby", 2, ["LEG-4153"]),
        _bkg("BKG-5172", "Ewart Pellinore", 1, ["LEG-4153"]),
    ]


def seats_free(today: date) -> list[dict]:
    return [{"id": "LEG-4161", "seats_free": 6}, {"id": "LEG-4141", "seats_free": 0}, {"id": "LEG-4142", "seats_free": 1},
            {"id": "LEG-4162", "seats_free": 3}, {"id": "LEG-4164", "seats_free": 30},
            {"id": "LEG-4163", "seats_free": None}, {"id": "LEG-4115", "seats_free": 20}]


def build_rebook(today: date) -> dict:
    return {"ps_seats_free": seats_free(today),
            "ps_rebooking_queues": [{"id": fid} for fid in ("LEG-4151", "LEG-4152", "LEG-4153")]}
