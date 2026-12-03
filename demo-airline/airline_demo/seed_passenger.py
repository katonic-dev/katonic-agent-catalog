"""Seed of the passenger system: the bookings with their passengers, flights and rebookings, and what each agent of the
passenger desk adds (compensation claims, baggage claims with the bags' tracing records, the passenger policies).

A booking names its lead passenger, how many passengers it holds (party_size), the flights of the journey in order
(segments) and any rebooking operations control's rebooking desk recorded after a disruption: the flight it was
rebooked from, the flights it was rebooked onto and how many seats are confirmed. Each function takes the company date,
so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, d_ago


def _bkg(bid, lead, party, segments, rebooked=None, paid=None) -> dict:
    return {"id": bid, "lead_passenger": lead, "party_size": party, "segments": segments, "status": "confirmed",
            "rebookings": rebooked or [], "compensation_paid": paid or []}


def _paid(today: date, days_ago: int, flight_id: str, amount: int, reference: str) -> dict:
    return {"flight_id": flight_id, "amount_usd": amount, "paid_on": d_ago(today, days_ago), "reference": reference}


def _reb(today: date, days_ago: int, clock_: str, from_flight: str, onto: list[str], seats: int) -> dict:
    return {"from_flight": from_flight, "onto": onto, "seats_confirmed": seats, "recorded_at": at(today, days_ago, clock_)}


def disruption_bookings(today: date) -> list[dict]:
    """The bookings on the disrupted flights LEG-4101 to LEG-4105 (Flight Disruption Summary)."""
    t = today
    return [
        # LEG-4101, cancelled: every group rebooked
        _bkg("BKG-5101", "Orla Penhaligon", 2, ["LEG-4101"], [_reb(t, 1, "06:20", "LEG-4101", ["LEG-4113"], 2)],
             [_paid(t, 0, "LEG-4101", 500, "CPA-77012")]),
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


def compensation_bookings(today: date) -> list[dict]:
    """The bookings on the late flights LEG-4121, LEG-4123 and LEG-4124 (Passenger Compensation Eligibility Check)."""
    return [
        _bkg("BKG-5151", "Ysolde Harrowgate", 1, ["LEG-4121"]),
        _bkg("BKG-5152", "Corentin Vale", 2, ["LEG-4123"]),
        _bkg("BKG-5153", "Thaddeus Ollerby", 1, ["LEG-4124"]),
    ]


def booking_records(today: date) -> list[dict]:
    return disruption_bookings(today) + compensation_bookings(today)


# ------------------------------------------------------------------ compensation claims
# The compensation rules of the airline's passenger charter, CE-1 to CE-6, as the claims desk applies them.
COMPENSATION_RULES = [
    ("CE-1", "On the booking", "The flight claimed for is a flight of the booking's journey."),
    ("CE-2", "Claimed in time", "The claim is received within 60 days of the flight's scheduled departure date. A claim "
                                "received on the 60th day is in time."),
    ("CE-3", "Delay or cancellation", "The flight was cancelled or diverted, or it arrived 180 minutes or more after its "
                                      "scheduled arrival. Exactly 180 minutes is enough."),
    ("CE-4", "Cause within the airline's control", "The cause category operations control recorded is technical, crew, "
                                                   "ground handling or schedule. Weather, air traffic control restriction, "
                                                   "security and airport closure are outside the airline's control and no "
                                                   "compensation is due. With no cause recorded the rule cannot be applied."),
    ("CE-5", "Not paid before", "No compensation has been paid on the booking for the same flight."),
    ("CE-6", "Amount by distance", "By the distance of the route from the home base, for each passenger of the booking: "
                                   "up to 1,500 km, USD 250; more than 1,500 km and up to 3,500 km, USD 400; more than "
                                   "3,500 km, USD 600."),
]
WITHIN_CONTROL = ("technical", "crew", "ground handling", "schedule")
OUTSIDE_CONTROL = ("weather", "air traffic control restriction", "security", "airport closure")


def _cmp(today: date, cid: str, booking: str, flight_id: str, claimant: str, days_ago: int, statement: str) -> dict:
    return {"id": cid, "booking_id": booking, "flight_id": flight_id, "claimant": claimant,
            "received_on": d_ago(today, days_ago), "statement": statement, "status": "received, awaiting assessment"}


def compensation_claims(today: date) -> list[dict]:
    t = today
    return [
        _cmp(t, "CMC-5101", "BKG-5114", "LEG-4102", "Leocadia Brune", 0,
             "Our flight from Ostravale arrived more than three hours late and we missed our connection."),
        _cmp(t, "CMC-5102", "BKG-5151", "LEG-4121", "Ysolde Harrowgate", 1,
             "The flight from Kellmoor was three hours late."),
        _cmp(t, "CMC-5103", "BKG-5131", "LEG-4104", "Anselm Grebe", 0,
             "Our morning flight was cancelled and we lost a day."),
        _cmp(t, "CMC-5104", "BKG-5152", "LEG-4123", "Corentin Vale", 2,
             "The evening flight from Port Ilvane was over three hours late."),
        _cmp(t, "CMC-5105", "BKG-5111", "LEG-4101", "Torben Ashwell", 0,
             "The morning flight from Ostravale was cancelled."),
        _cmp(t, "CMC-5106", "BKG-5153", "LEG-4124", "Thaddeus Ollerby", 1,
             "We waited at the stand for three and a half hours and nobody told us why."),
        _cmp(t, "CMC-5107", "BKG-5101", "LEG-4101", "Orla Penhaligon", 0,
             "Our flight from Ostravale was cancelled because of a technical problem."),
    ]


# ------------------------------------------------------------------ build
def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def build_passenger(today: date) -> dict:
    return {"ps_bookings": _keyed(booking_records(today)),
            "ps_compensation_rules": {rid: {"id": rid, "title": title, "text": text} for rid, title, text in COMPENSATION_RULES},
            "ps_compensation_claims": _keyed(compensation_claims(today))}


def counts(d: dict) -> dict:
    return {"bookings": len(d.get("ps_bookings", {})),
            "compensation claims awaiting assessment": sum(1 for c in d.get("ps_compensation_claims", {}).values()
                                                           if c["status"].startswith("received"))}


# ------------------------------------------------------------------ the arrivals
CLAIM_TEMPLATES = [
    # booking, flight, claimant, statement
    ("BKG-5112", "LEG-4102", "Marisol Fenwick", "The flight from Ostravale landed over three hours late."),
    ("BKG-5121", "LEG-4103", "Philippa Raske", "Our flight was diverted and we reached home a day late."),
    ("BKG-5153", "LEG-4124", "Thaddeus Ollerby", "A second claim for the same long wait at the stand."),
]


def _new_compensation_claim(store, n: int):
    today = store.settings.airline_today
    claims = store.data.setdefault("ps_compensation_claims", {})
    booking, flight_id, claimant, statement = CLAIM_TEMPLATES[n % len(CLAIM_TEMPLATES)]
    cid = store.next_free("compensation-claim", 5170, claims, lambda k: f"CMC-{k}")
    claims[cid] = _cmp(today, cid, booking, flight_id, claimant, 0, statement)
    return cid, (f"A compensation claim was received: {cid}, from {claimant} on booking {booking} for flight {flight_id}. "
                 "Check its eligibility.")


EVENTS: dict = {"compensation-claim": _new_compensation_claim}


# ------------------------------------------------------------------ helpers other systems import
def booking_of(d: dict, bid: str | None) -> dict | None:
    return d.get("ps_bookings", {}).get((bid or "").strip().upper())


def compensation_claim_of(d: dict, cid: str | None) -> dict | None:
    return d.get("ps_compensation_claims", {}).get((cid or "").strip().upper())


def bookings_on(d: dict, flight_id: str) -> list[dict]:
    """Every booking whose journey holds the flight, in id order."""
    return sorted((b for b in d.get("ps_bookings", {}).values() if flight_id in b.get("segments", [])), key=lambda b: b["id"])
