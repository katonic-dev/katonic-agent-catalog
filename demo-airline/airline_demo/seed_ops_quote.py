"""Seed of the operations system, the part of Air Cargo Quote Draft: the cargo enquiries forwarders sent, each as they
wrote it, the cargo tariff of each route, the surcharges, the dangerous goods the airline's list holds with what it allows
on a passenger aircraft, and one more cargo booking on LEG-4162.

The space free on a flight is its aircraft's cargo capacity less the weight of the bookings on it, so it comes from the
cargo bookings of seed_ops_cargo and from CGB-4221 here, which leaves LEG-4162 exactly 840 kg free. CQE-5399 is not held.
Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, d_ahead, long_date

# A piece's volume weight is its length by width by height in centimetres, divided by this. The chargeable weight is
# the higher of the actual weight and the volume weight.
VOLUME_DIVISOR = 6000
CURRENCY = "USD"
# A flight is offered for this many days from the company date.
DAYS_AHEAD = 7

TARIFF = [
    {"id": "TRF-1114", "origin": "STN-11", "destination": "STN-14", "minimum_charge": "85.00",
     "breaks": [{"from_kg": 0, "rate_per_kg": "4.20"}, {"from_kg": 100, "rate_per_kg": "3.60"},
                {"from_kg": 500, "rate_per_kg": "3.10"}, {"from_kg": 1000, "rate_per_kg": "2.80"}]},
    {"id": "TRF-1112", "origin": "STN-11", "destination": "STN-12", "minimum_charge": "40.00",
     "breaks": [{"from_kg": 0, "rate_per_kg": "1.90"}, {"from_kg": 100, "rate_per_kg": "1.60"},
                {"from_kg": 500, "rate_per_kg": "1.30"}]},
]

SURCHARGES = {"fuel_per_kg": "0.85", "security_per_kg": "0.15", "dangerous_goods_per_consignment": "150.00"}

DANGEROUS_GOODS = [
    {"un_number": "UN3480", "name": "lithium ion batteries", "class": "9", "passenger_aircraft": False,
     "passenger_aircraft_limit_kg": None},
    {"un_number": "UN1263", "name": "paint", "class": "3", "passenger_aircraft": True, "passenger_aircraft_limit_kg": 60},
]


def cargo_enquiries(today: date) -> list[dict]:
    fly = long_date(d_ahead(today, 1))   # the day after the company date
    return [
        {"id": "CQE-5301", "forwarder": "Orrinwell Freight Forwarding", "received_on": d_ago(today, 0),
         "text": ("Good morning. We have a consignment of machine parts for Ostravale Machine Works. It is 6 pieces, "
                  "840 kg in total, each piece 120 x 100 x 80 cm. Please quote from Marlow Reach to Ostravale for "
                  f"{fly}. The goods are not dangerous.")},
        {"id": "CQE-5302", "forwarder": "Brindlecote Logistics", "received_on": d_ago(today, 0),
         "text": ("Please quote for 4 pieces of lithium ion batteries packed alone, UN3480, class 9. The total weight is "
                  "96 kg and each piece is 50 x 40 x 30 cm. Route: Marlow Reach Airport to Ostravale Airport, on "
                  f"{fly}.")},
        {"id": "CQE-5303", "forwarder": "Orrinwell Freight Forwarding", "received_on": d_ago(today, 0),
         "text": ("Hello, we need space for paint in tins, UN1263, class 3. There are 2 pieces, 60 kg in total, each "
                  f"40 x 30 x 30 cm. From Marlow Reach to Port Ilvane, flying {fly}.")},
    ]


def quote_bookings(today: date) -> list[dict]:
    """A booking on LEG-4162 that leaves its hold 840 kg free."""
    return [{"id": "CGB-4221", "flight_id": "LEG-4162", "shipper": "Halvery Components",
             "consignee": "Ostravale Machine Works", "contents": "Gearbox casings", "pieces": 16, "weight_kg": 2560,
             "dangerous_goods": None, "documents_on_file": ["air waybill"], "status": "booked"}]


def build_quote(today: date) -> dict:
    return {"op_cargo_enquiries": cargo_enquiries(today),
            "op_cargo_tariff": [dict(x) for x in TARIFF],
            "op_cargo_surcharges": dict(SURCHARGES),
            "op_dangerous_goods": [dict(x) for x in DANGEROUS_GOODS]}


# ------------------------------------------------------------------ the arrivals
ENQUIRY_TEMPLATES = [
    # chargeable by its actual weight, exactly at a weight break
    ("Orrinwell Freight Forwarding", "Please quote from Marlow Reach to Ostravale for {fly}. We have 5 pieces of gear "
     "wheels, 500 kg in total, each piece 100 x 80 x 60 cm. The goods are not dangerous."),
    # one kilogram over what a passenger aircraft may carry of UN1263
    ("Brindlecote Logistics", "We need space for paint in tins, UN1263, class 3. There are 2 pieces, 61 kg in total, each "
     "40 x 30 x 30 cm. From Marlow Reach to Port Ilvane, flying {fly}."),
]


def new_cargo_enquiry(store, n: int):
    """The arrival cargo-enquiry: a forwarder's enquiry received on the company date for the day after it."""
    today = store.settings.airline_today
    held = store.data.setdefault("op_cargo_enquiries", [])
    forwarder, text = ENQUIRY_TEMPLATES[n % len(ENQUIRY_TEMPLATES)]
    eid = store.next_free("cargo-enquiry", 5370, {x["id"] for x in held}, lambda k: f"CQE-{k}")
    held.append({"id": eid, "forwarder": forwarder, "received_on": d_ago(today, 0),
                 "text": text.format(fly=long_date(d_ahead(today, 1)))})
    return eid, f"A cargo enquiry was received: {eid}, from {forwarder}. Draft the quote."
