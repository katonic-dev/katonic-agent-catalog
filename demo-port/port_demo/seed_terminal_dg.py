"""Seed of the terminal, part 2: the operator's simulated dangerous goods class table, the segregation and declaration rules
SG-1 to SG-9, the dangerous goods declarations, and the containers that carry dangerous goods with their yard slots and
events.

A position in a yard block is metres east and north of the block's south-west corner; a position on board is metres along
the vessel from the stern and across it from the port side. The system measures straight-line distances between them.
"""

from __future__ import annotations

from datetime import date

from .seed_common import NEVER_HELD, at, long_date
from .seed_registry import container_number
from .seed_terminal_calls import arriving_serial

# class: what it covers, net quantity limit per container in kg, and the distances in metres it is kept apart from
CLASS_TABLE = {
    "K1": {"covers": "flammable liquids", "limit_kg": 18000, "apart_from": {"K2": 6, "K5": 12, "K6": 6}},
    "K2": {"covers": "flammable gases", "limit_kg": 12000, "apart_from": {"K1": 6, "K5": 12}},
    "K3": {"covers": "toxic substances", "limit_kg": 10000, "apart_from": {"K4": 6}},
    "K4": {"covers": "corrosive substances", "limit_kg": 16000, "apart_from": {"K3": 6, "K5": 6}},
    "K5": {"covers": "oxidising substances", "limit_kg": 14000, "apart_from": {"K1": 12, "K2": 12, "K4": 6}},
    "K6": {"covers": "lithium batteries", "limit_kg": 20000, "apart_from": {"K1": 6}},
}
SEGREGATION_RULES = [
    ("SG-1", "The declaration gives a class and a packing group (I, II or III)."),
    ("SG-2", "The declaration gives an emergency contact: a named person or office and a telephone number answered at all hours."),
    ("SG-3", "The net quantity in the container is at most the class's limit in the table. A quantity equal to the limit meets "
             "the rule."),
    ("SG-4", "In the yard, the container's slot stands at least the table's distance from every container of a class the table "
             "names for it, by the system's distance. Exactly the distance meets the rule."),
    ("SG-5", "On board, the planned stowage position stands at least the table's distance from every container of a class the "
             "table names for it in the call's stowage plan, by the system's distance. Exactly the distance meets the rule."),
    ("SG-6", "The shipper's declaration is signed, with the signer's name and the date."),
    ("SG-7", "A container marked limited quantity on the declaration and on the booking: SG-3, SG-4 and SG-5 do not apply. SG-1, "
             "SG-2, SG-6 and SG-8 still do."),
    ("SG-8", "The class on the declaration is the class on the booking."),
    ("SG-9", "The table holds classes K1 to K6. For any other class the rules hold no limit and no distance: SG-3, SG-4 and SG-5 "
             "are rules silent."),
]


def distance_between(a: dict, b: dict) -> float:
    """Straight-line metres between two positions, to one decimal place."""
    (ax, ay), (bx, by) = list(a.values())[:2], list(b.values())[:2]
    return round(((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5 + 1e-9, 1)


def ilvu(serial: str) -> str:
    return container_number("ILVU", serial)


def pos(east: float, north: float) -> dict:
    return {"east": east, "north": north}


def aboard(along: float, across: float) -> dict:
    return {"along": along, "across": across}


CONTACT = {"name": "the shipper's duty chemist", "telephone": "+00 41 555 0140", "answered_at_all_hours": True}


def contact(office: str, phone: str) -> dict:
    return {"name": office, "telephone": phone, "answered_at_all_hours": True}


# The dangerous goods containers in the yard blocks: serial, class, declaration, customer, call, arrived (day, time, how),
# left (day, time) or None, block, slot label, position.
YARD = [
    ("400311", "K1", "DGD-5220", "PTY-1107", "VC-5143", (18, "13:00", "discharged"), None, "BLK-D1", "D1-04", pos(32, 20)),
    ("400322", "K5", "DGD-5221", "PTY-1108", "VC-5140", (20, "20:30", "discharged"), None, "BLK-D1", "D1-03", pos(20, 20)),
    ("400366", "K3", "DGD-5224", "PTY-1111", "VC-5142", (12, "08:10", "discharged"), None, "BLK-D1", "D1-02", pos(11, 9.5)),
    ("400456", "K4", "DGD-5226", "PTY-1109", "VC-5141", (15, "21:00", "discharged"), None, "BLK-D1", "D1-05", pos(9, 16.5)),
    ("400377", "K4", "DGD-5227", "PTY-1110", "VC-5131", (2, "16:40", "discharged"), (1, "10:05"), "BLK-D1", "D1-01", pos(11, 5)),
    ("400333", "K2", "DGD-5222", "PTY-1121", "VC-5141", (15, "20:00", "discharged"), None, "BLK-D2", "D2-03", pos(20, 20)),
    ("400344", "K5", "DGD-5223", "PTY-1138", "VC-5133", (1, "08:15", "discharged"), None, "BLK-D2", "D2-04", pos(28, 20)),
    ("400423", "K1", "DGD-5225", "PTY-1122", "VC-5130", (4, "11:00", "discharged"), None, "BLK-D2", "D2-02", pos(14, 27)),
    ("400355", "K8", "DGD-5205", "PTY-1113", "VC-5124", (1, "14:20", "gated in"), None, "BLK-D2", "D2-07", pos(45, 22)),
]

# Every declaration: id, shipper, serial, size, proper shipping name, class, packing group, net kg, limited quantity on the
# declaration, booking class, limited quantity on the booking, direction, call, planned yard (block, slot, position) or None
# when the container is in the yard, planned stowage position or None, emergency contact, signer, signed (day), received day.
DECLARATIONS = [
    # the cases of Dangerous Goods Declaration Check
    ("DGD-5201", "PTY-1110", "400401", "40 ft", "hand sanitiser in 500 ml bottles", "K1", "II", 21000, True, "K1", True, "export",
     "VC-5122", ("BLK-B1", "B1-12", pos(10, 10)), aboard(44, 10), CONTACT, "Odile Branscombe, export manager", 1, 1),
    ("DGD-5202", "PTY-1108", "400412", "20 ft", "pool chlorine granules", "K5", "II", 14000, False, "K5", False, "export",
     "VC-5124", ("BLK-D2", "D2-05", pos(20, 35)), aboard(60, 20),
     contact("the shipper's safety office", "+00 41 555 0182"), "Ewart Lindqvist, logistics manager", 2, 2),
    ("DGD-5203", "PTY-1109", "400434", "20 ft", "industrial descaling acid", "K4", "III", 6000, False, "K4", False, "export",
     "VC-5122", ("BLK-D1", "D1-07", pos(3, 9.5)), aboard(40, 19), None, None, 1, 1),
    ("DGD-5204", "PTY-1111", "400445", "20 ft", "crop treatment liquid", "K3", "III", 8000, False, "K4", False, "export",
     "VC-5124", ("BLK-D1", "D1-06", pos(16, 17)), aboard(32, 20),
     contact("the shipper's emergency desk", "+00 41 555 0167"), "Marit Okonkwo, dispatch manager", 1, 1),
    ("DGD-5205", "PTY-1113", "400355", "20 ft", "self-heating powder", "K8", "II", 4200, False, "K8", False, "export",
     "VC-5124", None, aboard(100, 20), contact("the shipper's laboratory office", "+00 41 555 0193"),
     "Halvard Pryce, laboratory manager", 2, 2),
    # plain: the manifest containers of VC-5101, VC-5103 and VC-5104, arriving on board
    ("DGD-5210", "PTY-1107", "400501", "20 ft", "paint, flammable", "K1", "III", 15000, False, "K1", False, "import",
     "VC-5101", ("BLK-D1", "D1-20", pos(70, 30)), aboard(20, 10), contact("the shipper's duty officer", "+00 41 555 0111"),
     "Ines Calloway, shipping clerk", 4, 3),
    ("DGD-5211", "PTY-1109", "400512", "20 ft", "battery acid", "K4", "II", 12000, False, "K4", False, "import",
     "VC-5101", ("BLK-D1", "D1-21", pos(80, 30)), aboard(60, 10), contact("the shipper's safety office", "+00 41 555 0122"),
     "Torvald Ames, export clerk", 4, 3),
    ("DGD-5212", "PTY-1114", "400523", "40 ft", "lithium ion batteries in equipment", "K6", "II", 9000, False, "K6", False,
     "import", "VC-5101", ("BLK-D2", "D2-20", pos(70, 30)), aboard(100, 10),
     contact("the shipper's duty officer", "+00 41 555 0133"), "Lusia Varga, export manager", 4, 3),
    ("DGD-5213", "PTY-1107", "400534", "20 ft", "paint thinner", "K1", "II", 14000, False, "K1", False, "import",
     "VC-5103", ("BLK-D1", "D1-22", pos(90, 30)), aboard(20, 10), contact("the shipper's duty officer", "+00 41 555 0111"),
     "Ines Calloway, shipping clerk", 5, 4),
    ("DGD-5214", "PTY-1111", "400545", "20 ft", "pesticide concentrate", "K3", "II", 7000, False, "K3", False, "import",
     "VC-5103", ("BLK-D1", "D1-23", pos(100, 30)), aboard(60, 10),
     contact("the shipper's emergency desk", "+00 41 555 0167"), "Marit Okonkwo, dispatch manager", 5, 4),
    ("DGD-5215", "PTY-1108", "400556", "20 ft", "pool shock granules", "K5", "II", 11000, False, "K5", False, "import",
     "VC-5103", ("BLK-D2", "D2-21", pos(80, 30)), aboard(100, 10),
     contact("the shipper's safety office", "+00 41 555 0182"), "Ewart Lindqvist, logistics manager", 5, 4),
    ("DGD-5216", "PTY-1123", "400578", "20 ft", "laboratory reagent, toxic", "K3", "I", 3000, False, "K3", False, "import",
     "VC-5104", ("BLK-D1", "D1-24", pos(110, 30)), aboard(50, 10),
     contact("the shipper's pharmacist on call", "+00 41 555 0144"), "Rhoswen Achebe, quality manager", 5, 4),
    # plain: the dangerous goods containers in the yard blocks
    ("DGD-5220", "PTY-1107", "400311", "20 ft", "paint, flammable", "K1", "III", 16000, False, "K1", False, "import",
     "VC-5143", None, None, contact("the shipper's duty officer", "+00 41 555 0111"), "Ines Calloway, shipping clerk", 24, 23),
    ("DGD-5221", "PTY-1108", "400322", "20 ft", "pool shock granules", "K5", "II", 12000, False, "K5", False, "import",
     "VC-5140", None, None, contact("the shipper's safety office", "+00 41 555 0182"), "Ewart Lindqvist, logistics manager",
     26, 25),
    ("DGD-5222", "PTY-1121", "400333", "20 ft", "gas cylinders, flammable", "K2", "II", 9000, False, "K2", False, "import",
     "VC-5141", None, None, contact("the shipper's site office", "+00 41 555 0155"), "Corrin Sallow, site manager", 21, 20),
    ("DGD-5223", "PTY-1138", "400344", "20 ft", "bleaching granules, oxidising", "K5", "III", 10000, False, "K5", False,
     "import", "VC-5133", None, None, contact("the shipper's duty officer", "+00 41 555 0176"),
     "Bettany Krol, purchasing manager", 6, 5),
    ("DGD-5224", "PTY-1111", "400366", "20 ft", "pesticide concentrate", "K3", "II", 6500, False, "K3", False, "import",
     "VC-5142", None, None, contact("the shipper's emergency desk", "+00 41 555 0167"), "Marit Okonkwo, dispatch manager",
     18, 17),
    ("DGD-5225", "PTY-1122", "400423", "20 ft", "degreasing solvent", "K1", "II", 11000, False, "K1", False, "import",
     "VC-5130", None, None, contact("the shipper's duty officer", "+00 41 555 0188"), "Deverell Hythe, parts manager", 9, 8),
    ("DGD-5226", "PTY-1109", "400456", "20 ft", "battery acid", "K4", "II", 13000, False, "K4", False, "import",
     "VC-5141", None, None, contact("the shipper's safety office", "+00 41 555 0122"), "Torvald Ames, export clerk", 21, 20),
    ("DGD-5227", "PTY-1110", "400377", "20 ft", "drain cleaner, corrosive", "K4", "III", 8000, False, "K4", False, "import",
     "VC-5131", None, None, contact("the shipper's duty chemist", "+00 41 555 0140"), "Odile Branscombe, export manager", 8, 7),
]


def make_declaration(today: date, row) -> dict:
    (did, shipper, serial, size, name, klass, group, kg, lq, b_class, b_lq, direction, call, planned, stow, cont, signer,
     signed, received) = row
    return {
        "id": did, "shipper_id": shipper, "container": ilvu(serial), "container_size": size, "proper_shipping_name": name,
        "class": klass, "packing_group": group, "net_quantity": {"value": kg, "unit": "kg"}, "limited_quantity": lq,
        "booking": {"class": b_class, "limited_quantity": b_lq}, "direction": direction, "call_id": call,
        "planned_yard": ({"block_id": planned[0], "slot": planned[1], "position_m": planned[2]} if planned else None),
        "planned_stowage": ({"position_m": stow} if stow else None),
        "emergency_contact": cont,
        "signature": {"signer": signer, "signed_on": at(today, signed, "09:00")[:10]},
        "received_at": at(today, received, "10:00"),
    }


def yard_containers(today: date) -> list[dict]:
    out = []
    for serial, klass, did, customer, call, (n, hm, how), left, block, slot, where in YARD:
        events = [{"event": how, "at": at(today, n, hm), "call_id": call if how == "discharged" else None,
                   "record": "crane record" if how == "discharged" else "gate transaction record"}]
        if left:
            events.append({"event": "gate out", "at": at(today, left[0], left[1]), "call_id": None,
                           "record": "gate transaction record"})
        out.append({"id": ilvu(serial), "size": "20 ft", "kind": "tank" if klass in ("K1", "K3", "K4") else "dry",
                    "full": True, "direction": "import" if how == "discharged" else "export", "customer_id": customer,
                    "call_id": call, "dangerous_goods": {"class": klass, "declaration_id": did},
                    "yard": {"block_id": block, "slot": slot, "position_m": where}, "events": events, "holds": []})
    return out


def declared_containers(today: date, held: set) -> list[dict]:
    """The other declared containers: booked for export and not yet gated in, or on board an arriving vessel."""
    out = []
    for row in DECLARATIONS:
        did, shipper, serial, size, klass, direction, call = row[0], row[1], row[2], row[3], row[5], row[11], row[12]
        if ilvu(serial) in held:
            continue
        out.append({"id": ilvu(serial), "size": size, "kind": "dry", "full": True, "direction": direction,
                    "customer_id": shipper, "call_id": call, "dangerous_goods": {"class": klass, "declaration_id": did},
                    "yard": None, "events": [], "holds": []})
    return out


def build_dg(today: date) -> dict:
    yard = yard_containers(today)
    containers = yard + declared_containers(today, {c["id"] for c in yard})
    return {
        "tm_class_table": {k: {"class": k, **v} for k, v in CLASS_TABLE.items()},
        "tm_segregation_rules": {rid: {"id": rid, "text": text} for rid, text in SEGREGATION_RULES},
        "tm_dg_declarations": {row[0]: make_declaration(today, row) for row in DECLARATIONS},
        "tm_containers": {c["id"]: c for c in containers},
    }


# ------------------------------------------------------------------ the arrival: a dangerous goods declaration received
DG_TEMPLATES = [
    # shipper, size, name, class, group, kg, booking class, slot east, call, position on board
    ("PTY-1137", "20 ft", "lithium ion batteries", "K6", "II", 9000, "K6", 60, "VC-5111", aboard(30, 10)),
    ("PTY-1138", "20 ft", "drain cleaner, corrosive", "K4", "III", 17000, "K4", 70, "VC-5111", aboard(60, 10)),
    ("PTY-1135", "20 ft", "garden fertiliser, oxidising", "K5", "III", 8000, "K1", 80, "VC-5111", aboard(90, 10)),
]


def dg_declaration(store, n: int):
    today = store.settings.port_today
    decls = store.data.setdefault("tm_dg_declarations", {})
    containers = store.data.setdefault("tm_containers", {})
    shipper, size, name, klass, group, kg, b_class, east, call, stow = DG_TEMPLATES[n % len(DG_TEMPLATES)]
    did = store.next_free("dg-declaration", 5270, {*decls, *NEVER_HELD}, lambda k: f"DGD-{k}")
    serial = arriving_serial(store, "dg-container", 400770)
    block = "BLK-D2" if klass == "K6" else "BLK-D1"
    row = (did, shipper, serial, size, name, klass, group, kg, False, b_class, False, "export", call,
           (block, f"{block[4:]}-{int(did[4:]) - 5200}", pos(east, 60)), stow,
           contact("the shipper's duty officer", "+00 41 555 0199"), "Wenna Strand, export clerk", 0, 0)
    decls[did] = make_declaration(today, row)
    containers[decls[did]["container"]] = {"id": decls[did]["container"], "size": size, "kind": "dry", "full": True,
                                           "direction": "export", "customer_id": shipper, "call_id": call,
                                           "dangerous_goods": {"class": klass, "declaration_id": did}, "yard": None,
                                           "events": [], "holds": []}
    return did, (f"A dangerous goods declaration was received: {did} for {decls[did]['container']}, class {klass}, "
                 f"{name}, for {call}, received on {long_date(decls[did]['received_at'])}. Check dangerous goods declaration {did}.")
