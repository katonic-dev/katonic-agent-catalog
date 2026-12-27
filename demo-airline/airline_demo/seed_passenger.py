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


def _bkg(bid, lead, party, segments, rebooked=None, paid=None, bags=None) -> dict:
    return {"id": bid, "lead_passenger": lead, "party_size": party, "segments": segments, "status": "confirmed",
            "rebookings": rebooked or [], "compensation_paid": paid or [], "checked_bags": bags or []}


def _bag(tag: str, flight_id: str) -> dict:
    return {"tag": tag, "flight_id": flight_id}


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
        _bkg("BKG-5112", "Marisol Fenwick", 4, ["LEG-4102"], bags=[_bag("400102", "LEG-4102")]),
        _bkg("BKG-5113", "Henrik Vosper", 2, ["LEG-4102", "LEG-4114"], [_reb(t, 1, "16:40", "LEG-4102", ["LEG-4115"], 2)],
             bags=[_bag("400101", "LEG-4102")]),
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
        _bkg("BKG-5141", "Barnaby Quell", 2, ["LEG-4105"], bags=[_bag("400104", "LEG-4105")]),
        _bkg("BKG-5142", "Sunniva Brask", 1, ["LEG-4105", "LEG-4119"], bags=[_bag("400106", "LEG-4105")]),
    ]


def compensation_bookings(today: date) -> list[dict]:
    """The bookings on the late flights LEG-4121, LEG-4123 and LEG-4124 (Passenger Compensation Eligibility Check)."""
    return [
        _bkg("BKG-5151", "Ysolde Harrowgate", 1, ["LEG-4121"], bags=[_bag("400103", "LEG-4121")]),
        _bkg("BKG-5152", "Corentin Vale", 2, ["LEG-4123"]),
        _bkg("BKG-5153", "Thaddeus Ollerby", 1, ["LEG-4124"]),
    ]


def baggage_bookings(today: date) -> list[dict]:
    """The booking whose bag arrived damaged on LEG-4131 (Baggage Claim Assessment)."""
    return [_bkg("BKG-5161", "Wendeline Strutt", 1, ["LEG-4131"], bags=[_bag("400105", "LEG-4131")])]


def booking_records(today: date) -> list[dict]:
    from .seed_ps_rebook import rebooking_bookings

    return disruption_bookings(today) + compensation_bookings(today) + baggage_bookings(today) + rebooking_bookings(today)


# ------------------------------------------------------------------ baggage claims and the tracing records
# The baggage rules of the passenger charter, BG-1 to BG-5, as the baggage claims desk applies them.
BAGGAGE_RULES = [
    ("BG-1", "Bag on the booking", "The bag's tag is recorded on the booking as checked for the flight claimed for."),
    ("BG-2", "Claim agrees with tracing", "The kind of claim agrees with the bag's tracing record: a delayed bag was "
                                          "delivered after the flight's arrival day, a lost bag was declared lost, a damaged "
                                          "bag was delivered."),
    ("BG-3", "Reported in time", "Damage is reported within 7 days of the flight's arrival; a delayed bag within 21 days "
                                 "of its delivery; a lost bag within 21 days of being declared lost. The last day is in "
                                 "time."),
    ("BG-4", "Receipts", "Every item claimed at more than USD 100 has a receipt. With no such item the rule does not "
                         "apply."),
    ("BG-5", "Within the limit", "The total claimed is at most USD 1,800 for one claim. Exactly USD 1,800 is within it."),
]
BAGGAGE_LIMIT = 1800
RECEIPT_ABOVE = 100


def _trace(today: date, tag: str, flight_id: str, status: str, days_ago: int | None, events: list[tuple]) -> dict:
    key = {"delivered": "delivered_on", "declared lost": "declared_lost_on"}.get(status)
    out = {"tag": tag, "flight_id": flight_id, "status": status, "delivered_on": None, "declared_lost_on": None,
           "events": [{"on": d_ago(today, n), "text": text} for n, text in events]}
    if key:
        out[key] = d_ago(today, days_ago)
    return out


def bag_traces(today: date) -> list[dict]:
    t = today
    return [
        _trace(t, "400101", "LEG-4102", "delivered", 0, [(1, "Not loaded at Ostravale Airport; found there and sent on "
                                                            "the next flight."), (0, "Delivered to the passenger's address.")]),
        _trace(t, "400102", "LEG-4102", "delivered", 1, [(1, "Left behind at Ostravale Airport and flown on."),
                                                         (1, "Delivered to the passenger's address.")]),
        _trace(t, "400103", "LEG-4121", "delivered", 2, [(3, "Not loaded at Kellmoor Airport."),
                                                         (2, "Delivered to the passenger's address.")]),
        _trace(t, "400104", "LEG-4105", "declared lost", 0, [(0, "No trace found after the search; declared lost.")]),
        _trace(t, "400105", "LEG-4131", "delivered", 10, [(10, "Delivered at the carousel on arrival.")]),
    ]


def _item(name: str, amount: int, receipt: bool) -> dict:
    return {"item": name, "amount_usd": amount, "receipt": receipt}


def _bgc(today: date, cid: str, booking: str, flight_id: str, tag: str, kind: str, claimant: str, days_ago: int,
         items: list[dict], statement: str) -> dict:
    return {"id": cid, "booking_id": booking, "flight_id": flight_id, "tag": tag, "kind": kind, "claimant": claimant,
            "reported_on": d_ago(today, days_ago), "items": items, "statement": statement,
            "status": "received, awaiting assessment"}


def baggage_claims(today: date) -> list[dict]:
    t = today
    return [
        _bgc(t, "BGC-5201", "BKG-5113", "LEG-4102", "400101", "delayed", "Henrik Vosper", 0,
             [_item("Toiletries", 45, False), _item("Change of clothes", 160, True)],
             "My suitcase came a day late and I had to buy clothes for a meeting."),
        _bgc(t, "BGC-5202", "BKG-5112", "LEG-4102", "400102", "lost", "Marisol Fenwick", 0,
             [_item("Suitcase and contents", 950, True)], "My suitcase never arrived."),
        _bgc(t, "BGC-5203", "BKG-5151", "LEG-4121", "400103", "delayed", "Ysolde Harrowgate", 1,
             [_item("Business suit", 420, False), _item("Shoes", 180, False), _item("Toiletries", 60, False)],
             "I had to replace my suit for a conference; I did not keep the receipts."),
        _bgc(t, "BGC-5204", "BKG-5141", "LEG-4105", "400104", "lost", "Barnaby Quell", 0,
             [_item("Suitcase", 340, True), _item("Camera", 1250, True), _item("Clothes", 550, True)],
             "Our bag with the camera is gone."),
        _bgc(t, "BGC-5205", "BKG-5161", "LEG-4131", "400105", "damaged", "Wendeline Strutt", 1,
             [_item("Suitcase, cracked shell", 280, True)], "The shell of my case was cracked when I unpacked it."),
        _bgc(t, "BGC-5206", "BKG-5142", "LEG-4105", "400106", "delayed", "Sunniva Brask", 0,
             [_item("Toiletries", 38, True)], "My bag did not come off the carousel."),
    ]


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
    from .seed_ps_policy import build_policy  # the policy sections copy the charter rules above, so they import this module

    from .seed_ps_bags import build_bags
    from .seed_ps_decisions import build_decisions
    from .seed_ps_rebook import build_rebook

    return {**build_policy(), **build_bags(today), **build_rebook(today), **build_decisions(today),
            "ps_bookings": _keyed(booking_records(today)),
            "ps_compensation_rules": {rid: {"id": rid, "title": title, "text": text} for rid, title, text in COMPENSATION_RULES},
            "ps_compensation_claims": _keyed(compensation_claims(today)),
            "ps_baggage_rules": {rid: {"id": rid, "title": title, "text": text} for rid, title, text in BAGGAGE_RULES},
            "ps_bag_traces": {r["tag"]: r for r in bag_traces(today)},
            "ps_baggage_claims": _keyed(baggage_claims(today))}


def counts(d: dict) -> dict:
    return {"bookings": len(d.get("ps_bookings", {})),
            "compensation claims awaiting assessment": sum(1 for c in d.get("ps_compensation_claims", {}).values()
                                                           if c["status"].startswith("received")),
            "baggage claims awaiting assessment": sum(1 for c in d.get("ps_baggage_claims", {}).values()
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


BAGGAGE_TEMPLATES = [
    # booking, flight, tag, kind, claimant, items, statement
    ("BKG-5113", "LEG-4102", "400101", "delayed", "Henrik Vosper", [("Phone charger", 30, False)],
     "I also had to buy a charger while my bag was missing."),
    ("BKG-5141", "LEG-4105", "400104", "lost", "Barnaby Quell", [("Suitcase", 340, True), ("Clothes", 550, True)],
     "A claim for the lost bag without the camera."),
    ("BKG-5151", "LEG-4121", "400103", "delayed", "Ysolde Harrowgate",
     [("Walking boots", 100, False), ("Conference outfit", 1700, True)],
     "Two more things I had to buy while I waited for my bag."),
]


def _new_baggage_claim(store, n: int):
    today = store.settings.airline_today
    claims = store.data.setdefault("ps_baggage_claims", {})
    booking, flight_id, tag, kind, claimant, items, statement = BAGGAGE_TEMPLATES[n % len(BAGGAGE_TEMPLATES)]
    cid = store.next_free("baggage-claim", 5270, claims, lambda k: f"BGC-{k}")
    claims[cid] = _bgc(today, cid, booking, flight_id, tag, kind, claimant, 0, [_item(*x) for x in items], statement)
    return cid, (f"A baggage claim was received: {cid}, a {kind} bag claim from {claimant} on booking {booking} for flight "
                 f"{flight_id}. Assess it.")


EVENTS: dict = {"compensation-claim": _new_compensation_claim, "baggage-claim": _new_baggage_claim}


# ------------------------------------------------------------------ helpers other systems import
def booking_of(d: dict, bid: str | None) -> dict | None:
    return d.get("ps_bookings", {}).get((bid or "").strip().upper())


def compensation_claim_of(d: dict, cid: str | None) -> dict | None:
    return d.get("ps_compensation_claims", {}).get((cid or "").strip().upper())


def baggage_claim_of(d: dict, cid: str | None) -> dict | None:
    return d.get("ps_baggage_claims", {}).get((cid or "").strip().upper())


def bookings_on(d: dict, flight_id: str) -> list[dict]:
    """Every booking whose journey holds the flight, in id order."""
    return sorted((b for b in d.get("ps_bookings", {}).values() if flight_id in b.get("segments", [])), key=lambda b: b["id"])
