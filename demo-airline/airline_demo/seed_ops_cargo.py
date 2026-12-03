"""Seed of the operations system, the part of Cargo Booking Exception Review: the cargo bookings on the flights LEG-4141
to LEG-4145 of the day after the company date. The bookings under review are CGB-4201 to CGB-4205; CGB-4211 to CGB-4217
share their flights. CGB-4299 is not held.

A booking holds its flight, shipper, consignee, contents, pieces and weight as the cargo desk recorded them (a weight
not yet recorded is empty), any dangerous goods declared, and the documents on file. The flights themselves are in
seed_operations.cargo_flights.
"""

from __future__ import annotations

from datetime import date

AWB = "air waybill"
DGD = "shipper's declaration for dangerous goods"


def _cgb(cid, flight, shipper, consignee, what, pieces, kg, docs=(AWB,), dg=None) -> dict:
    return {"id": cid, "flight_id": flight, "shipper": shipper, "consignee": consignee, "contents": what,
            "pieces": pieces, "weight_kg": kg, "dangerous_goods": dg, "documents_on_file": list(docs),
            "status": "booked"}


def cargo_bookings(today: date) -> list[dict]:
    return [
        # LEG-4141, 3,400 kg booked against 3,400 kg: exactly at the capacity
        _cgb("CGB-4201", "LEG-4141", "Halvery Components", "Ostravale Machine Works", "Pump housings", 8, 1200),
        _cgb("CGB-4211", "LEG-4141", "Marlow Reach Print House", "Ostravale Book Traders", "Printed books", 40, 1400),
        _cgb("CGB-4212", "LEG-4141", "Tidemark Florals", "Ostravale Flower Market", "Cut flowers", 60, 800),
        # LEG-4142, 3,700 kg booked against 3,400 kg: over by 300 kg
        _cgb("CGB-4202", "LEG-4142", "Brackwater Textiles", "Ostravale Garment Co", "Bolts of cloth", 30, 1500),
        _cgb("CGB-4213", "LEG-4142", "Halvery Components", "Ostravale Machine Works", "Valve bodies", 12, 1300),
        _cgb("CGB-4214", "LEG-4142", "Fenwold Dairy", "Ostravale Cold Store", "Cheese in chilled boxes", 45, 900),
        # LEG-4143, a turboprop carrying passengers: a cargo-aircraft-only consignment declared
        _cgb("CGB-4203", "LEG-4143", "Corran Cell Supplies", "Tallowby Power Tools", "Lithium ion batteries packed alone",
             6, 120, docs=(AWB, DGD),
             dg={"class": "9", "description": "lithium ion batteries packed alone", "cargo_aircraft_only": True}),
        _cgb("CGB-4215", "LEG-4143", "Tallowby Seed Merchants", "Tallowby Garden Centre", "Seed sacks", 15, 300),
        # LEG-4144: no air waybill on file
        _cgb("CGB-4204", "LEG-4144", "Ashgrove Instruments", "Port Ilvane Clinic Supplies", "Laboratory glassware", 10, 220,
             docs=()),
        _cgb("CGB-4216", "LEG-4144", "Port Ilvane Courier Hub", "Port Ilvane Courier Hub", "Courier bags", 25, 340),
        # LEG-4145: no weight recorded
        _cgb("CGB-4205", "LEG-4145", "Kestle Bakeries", "Port Ilvane Bakers Guild", "Baking moulds", 14, None),
        _cgb("CGB-4217", "LEG-4145", "Port Ilvane Courier Hub", "Port Ilvane Courier Hub", "Courier bags", 20, 260),
    ]
