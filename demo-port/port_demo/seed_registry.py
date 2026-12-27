"""Seed of the registry: the fixed register every other system reads and none changes.

One function gives the records of each kind: party_records, vessel_records, location_records (berths, yard blocks, the
warehouse, depots), location_code_records, country_records, driver_records and vehicle_records; the members of staff and the
decision rules are in seed_authority. A later group adds its
records by appending to the list its kind's function returns: group 2 adds parties PTY-1150 to PTY-1169 and the simulated
countries; group 3 adds parties PTY-1170 to PTY-1190, drivers from DRV-640 and vehicles from VEH-740. Each function takes
the operator date, so every date it holds is built from it.

The helpers at the end (party_of, vessel_of, location_of, driver_of, vehicle_of, name_of, check_digit, container_number,
read_container_number and the rest) are what the other systems import. Each reads with .get, so it works while a record set
is empty. check_digit is the standard check digit of a container number: each of the ten characters takes a value (a
digit its own value; a letter 10 for A upward, passing over 11, 22 and 33), each value is multiplied by 2 to the power of its
place (0 to 9), the sum is divided by 11, and the remainder is the digit (a remainder of 10 gives 0).
"""

from __future__ import annotations

import string
from datetime import date

from .seed_authority import decision_rule_records, staff_records

OPERATOR = "Ilvane Ports and Logistics"
OWN_FLEET = "own fleet"


# ------------------------------------------------------------------ parties
def _pty(pid, name, kind) -> dict:
    return {"id": pid, "name": name, "kind": kind, "country": "Meridia"}


PARTIES = [
    ("PTY-1101", "Corvane Line", "shipping line"),
    ("PTY-1102", "Saltreach Shipping", "shipping line"),
    ("PTY-1103", "Brindlemoor Sea Lines", "shipping line"),
    ("PTY-1104", "Teskar Container Line", "shipping line"),
    ("PTY-1105", "Quillon Feeder Services", "shipping line (feeder)"),
    ("PTY-1106", "Merrowind Offshore", "vessel operator (cable laying)"),
    ("PTY-1107", "Ilvane Paint Works", "customer (shipper and consignee)"),
    ("PTY-1108", "Northgate Pool Supplies", "customer"),
    ("PTY-1109", "Kestrin Chemicals", "customer"),
    ("PTY-1110", "Ardmoor Hygiene Products", "customer"),
    ("PTY-1111", "Vellacott Agrochemicals", "customer"),
    ("PTY-1112", "Larkfield Furniture Imports", "customer"),
    ("PTY-1113", "Pellmoor Research Supplies", "customer"),
    ("PTY-1114", "Ropewalk Electronics Trading", "customer"),
    ("PTY-1115", "Saltmarsh Tyre Distributors", "customer"),
    ("PTY-1116", "Coppervane Appliances", "customer"),
    ("PTY-1117", "Heronsgate Foods", "customer"),
    ("PTY-1118", "Ferry Row Textiles", "customer"),
    ("PTY-1119", "Old Harbour Coffee Traders", "customer"),
    ("PTY-1120", "Tannery Lane Leather Goods", "customer"),
    ("PTY-1121", "Marlow Reach Building Supplies", "customer"),
    ("PTY-1122", "Cinder Hill Auto Parts", "customer"),
    ("PTY-1123", "Lanternhill Pharmaceuticals", "customer"),
    ("PTY-1124", "Quayside Fresh Produce", "customer"),
    ("PTY-1125", "Wharfside Customs Brokers", "customs broker"),
    ("PTY-1126", "Northgate Clearing Agency", "customs broker"),
    ("PTY-1127", "Harbour Gate Brokerage", "customs broker"),
    ("PTY-1128", "Meridia Trade Filings", "customs broker"),
    ("PTY-1129", "Greyfell Transport", "carrier (road)"),
    ("PTY-1130", "Copsey Road Freight", "carrier (road)"),
    ("PTY-1131", "Swanmere Logistics", "carrier (road)"),
    ("PTY-1132", "Duncastle Haulage", "carrier (road)"),
    ("PTY-1133", "Orrin Valley Carriers", "carrier (road)"),
    ("PTY-1134", "Tarnside Rail Freight", "carrier (rail)"),
    ("PTY-1135", "Brennick Garden Supplies", "customer"),
    ("PTY-1136", "Kilnworth Ceramics", "customer"),
    ("PTY-1137", "Sennet Bay Batteries", "customer"),
    ("PTY-1138", "Rowanbrook Cleaning Supplies", "customer"),
    ("PTY-1139", "Heathmere Wines", "customer"),
    ("PTY-1140", "Alderfold Paper Mills", "customer"),
]


# Group 2, customs and trade: importers, consignees and free zone depositors in Meridia, and overseas consignors, each
# consignor in one of the simulated countries of country_records.
PARTIES_CUSTOMS = [
    ("PTY-1150", "Quellmoor Seafoods", "customer (importer)", "Meridia"),
    ("PTY-1151", "Pellbury Agri Supplies", "customer (importer)", "Meridia"),
    ("PTY-1152", "Brannock Tile Supply", "customer (importer)", "Meridia"),
    ("PTY-1153", "Fenwold Interiors", "customer (importer; free zone depositor)", "Meridia"),
    ("PTY-1154", "Corrow Cycles", "customer (importer)", "Meridia"),
    ("PTY-1155", "Tamsin Hollow Trading", "customer (consignee)", "Meridia"),
    ("PTY-1156", "Marrable Kitchenware", "customer (consignee)", "Meridia"),
    ("PTY-1157", "Larchmere Foods", "customer (consignee)", "Meridia"),
    ("PTY-1158", "Sorrel Quay Hardware", "customer (consignee)", "Meridia"),
    ("PTY-1159", "Veldane Cold Store Trading", "customer (free zone depositor)", "Meridia"),
    ("PTY-1160", "Wrenlow Garments", "customer (free zone depositor)", "Meridia"),
    ("PTY-1161", "Ambrel Electronics", "customer (free zone depositor)", "Meridia"),
    ("PTY-1162", "Olvessa Foods", "customer (free zone depositor)", "Meridia"),
    ("PTY-1163", "Coldwater Fisheries of Ostrenia", "consignor", "Ostrenia"),
    ("PTY-1164", "Calvaro Crop Care", "consignor", "Calvaro"),
    ("PTY-1165", "Tessaro Tileworks", "consignor", "Calvaro"),
    ("PTY-1166", "Ostrenia Kiln Works", "consignor", "Ostrenia"),
    ("PTY-1167", "Belmark Frameworks", "consignor", "Belmark"),
    ("PTY-1168", "Dravin Export House", "consignor", "Belmark"),
    ("PTY-1169", "Kessick Metalworks", "consignor", "Ostrenia"),
]


# Group 3, freight and fleet: customers of the freight arm. PTY-1180 to PTY-1185 are the customers the arrivals use;
# PTY-1186 to PTY-1190 stay free.
PARTIES_FREIGHT = [
    ("PTY-1170", "Brackwater Home Stores", "customer"),
    ("PTY-1171", "Fallowmere Garden Centres", "customer"),
    ("PTY-1172", "Ostley Industrial Cleaning", "customer"),
    ("PTY-1173", "Quarrington Office Supplies", "customer"),
    ("PTY-1174", "Lindenhay Electronics", "customer"),
    ("PTY-1175", "Mossgrove Pharmacy Wholesale", "customer"),
    ("PTY-1176", "Wyecombe Builders Merchants", "customer"),
    ("PTY-1177", "Hollinmere Bakeries", "customer"),
    ("PTY-1178", "Tarrowby Hardware", "customer"),
    ("PTY-1179", "Ashwend Community Kitchen", "customer"),
    ("PTY-1180", "Pellbrook Toy Wholesale", "customer"),
    ("PTY-1181", "Elmscar Flooring", "customer"),
    ("PTY-1182", "Ravensettle Stationers", "customer"),
    ("PTY-1183", "Cobbmoor Cycles", "customer"),
    ("PTY-1184", "Mardlewick Kitchenware", "customer"),
    ("PTY-1185", "Sallowmere Outdoor", "customer"),
]


def party_records(today: date) -> list[dict]:
    """Group 1's parties, then group 2's PTY-1150 to PTY-1169, then group 3's PTY-1170 to PTY-1185. PTY-1199 is never held."""
    out = [_pty(*row) for row in PARTIES]
    out += [{**_pty(pid, name, kind), "country": country} for pid, name, kind, country in PARTIES_CUSTOMS]
    out += [_pty(*row) for row in PARTIES_FREIGHT]
    return out


# ------------------------------------------------------------------ vessels
VESSELS = [
    # id, name, operator, type, length overall (m), maximum draught (m)
    ("VSL-201", "Corvane Ardent", "PTY-1101", "container ship", 300.0, 13.8),
    ("VSL-202", "Saltreach Pilgrim", "PTY-1102", "container ship", 294.0, 13.5),
    ("VSL-203", "Brindlemoor Crest", "PTY-1103", "container ship", 285.0, 13.2),
    ("VSL-204", "Teskar Valiant", "PTY-1104", "container ship", 298.0, 13.9),
    ("VSL-205", "Corvane Lumen", "PTY-1101", "container ship", 276.0, 13.0),
    ("VSL-206", "Teskar Tolvar", "PTY-1104", "container ship", 290.0, 13.4),
    ("VSL-207", "Brindlemoor Ash", "PTY-1103", "container ship", 250.0, 12.0),
    ("VSL-208", "Teskar Quill", "PTY-1104", "container ship", 255.0, 12.2),
    ("VSL-209", "Corvane Sorrel", "PTY-1101", "container ship", 210.0, 10.6),
    ("VSL-210", "Quillon Dart", "PTY-1105", "feeder", 168.0, 9.0),
    ("VSL-211", "Quillon Wisp", "PTY-1105", "feeder", 172.0, 9.2),
    ("VSL-212", "Brindlemoor Thorn", "PTY-1103", "container ship", 248.0, 12.1),
    ("VSL-213", "Teskar Morrow", "PTY-1104", "container ship", 218.0, 11.4),
    ("VSL-214", "Brindlemoor Gale", "PTY-1103", "container ship", 240.0, 11.8),
    ("VSL-215", "Corvane Tarn", "PTY-1101", "container ship", 305.0, 14.6),
    ("VSL-216", "Quillon Skerry", "PTY-1105", "feeder", 150.0, 8.4),
    ("VSL-217", "Saltreach Larch", "PTY-1102", "container ship", 230.0, 11.0),
    ("VSL-218", "Teskar Rook", "PTY-1104", "container ship", 280.0, 13.1),
    ("VSL-219", "Merrowind Spool", "PTY-1106", "cable-laying vessel", 140.0, 7.2),
    ("VSL-220", "Quillon Fen", "PTY-1105", "feeder", 160.0, 8.8),
]


def vessel_records(today: date) -> list[dict]:
    return [{"id": vid, "name": name, "operator_id": op, "type": kind, "length_overall_m": length, "maximum_draught_m": draught}
            for vid, name, op, kind, length, draught in VESSELS]


# ------------------------------------------------------------------ locations
QUAY_CRANES = 10  # the terminal holds 10 quay cranes in all

BERTHS = [
    # id, name, maximum length (m), maximum draught (m), cranes the berth takes
    ("BER-31", "Main Quay 1", 300.0, 14.0, 4),
    ("BER-32", "Main Quay 2", 300.0, 14.0, 4),
    ("BER-33", "Main Quay 3", 260.0, 12.5, 3),
    ("BER-34", "North Quay", 220.0, 11.0, 2),
    ("BER-35", "Feeder Quay", 180.0, 9.5, 2),
    ("BER-36", "Lay-by Quay", 200.0, 10.0, 0),
]
BLOCKS = [
    # id, use, capacity (TEU), reefer plugs
    ("BLK-A1", "import, dry", 400, 0),
    ("BLK-A2", "import, dry", 400, 0),
    ("BLK-B1", "export, dry", 400, 0),
    ("BLK-B2", "export, dry", 400, 0),
    ("BLK-C1", "reefer", 240, 120),
    ("BLK-C2", "reefer", 120, 60),
    ("BLK-D1", "dangerous goods", 120, 0),
    ("BLK-D2", "dangerous goods", 120, 0),
    ("BLK-E1", "empty containers", 600, 0),
    ("BLK-F1", "customs examination and hold", 80, 0),
]
DEPOTS = [
    ("DEP-51", "Kiln Road Empty Depot", "empty depot"),
    ("DEP-52", "Northgate Empty Depot", "empty depot"),
    ("DEP-53", "Marsh Road Container Depot", "container depot (empty returns)"),
    ("DEP-54", "Ropewalk Inland Depot", "inland depot (rail and road)"),
    ("DEP-55", "Ilvane Fleet Yard", "the own fleet's base"),
    ("DEP-56", "Tannery Lane Reefer Depot", "reefer depot"),
    ("DEP-57", "Furnace Row Repair Depot", "repair depot"),
    ("DEP-58", "Saltmarsh Cross-dock", "cross-dock"),
    ("DEP-59", "Eastquay Distribution Centre", "distribution centre"),
]


def location_records(today: date) -> list[dict]:
    out = [{"id": bid, "kind": "berth", "name": name, "maximum_length_m": length, "maximum_draught_m": draught,
            "cranes_the_berth_takes": cranes, "cargo_work": cranes > 0, "site": "Port Ilvane"}
           for bid, name, length, draught, cranes in BERTHS]
    out += [{"id": kid, "kind": "yard block", "name": f"Yard block {kid[4:]}", "use": use, "capacity_teu": cap,
             "reefer_plugs": plugs, "site": "Port Ilvane"} for kid, use, cap, plugs in BLOCKS]
    out.append({"id": "WHS-41", "kind": "warehouse", "name": "Northgate Free Zone Bonded Warehouse", "pallet_positions": 4800,
                "site": "Northgate Free Zone", "bonded": True})
    out += [{"id": did, "kind": "depot", "name": name, "use": use} for did, name, use in DEPOTS]
    return out


def location_code_records(today: date) -> list[dict]:
    """The operator's own simulated location codes. QM is from the range kept for user assignment: no real country's."""
    return [
        {"code": "QMILV", "name": "Port Ilvane", "functions": ["port"], "country_code": "QM"},
        {"code": "QMRWD", "name": "Ropewalk Inland Depot", "functions": ["rail terminal", "road terminal"], "country_code": "QM",
         "location_id": "DEP-54"},
        {"code": "QMNGZ", "name": "Northgate Free Zone", "functions": ["road terminal"], "country_code": "QM",
         "location_id": "WHS-41"},
    ]


def country_records(today: date) -> list[dict]:
    """The simulated countries. Group 1 holds Meridia; group 2 appends the three countries of its trade, each with the names
    the customs system takes as the same country (also_written). The codes are from the range kept for user assignment."""
    out = [{"code": "QM", "name": "Meridia", "home": True}]
    out += [
        {"code": "QO", "name": "Ostrenia", "home": False,
         "also_written": ["Ostrenia", "Republic of Ostrenia", "Rep. of Ostrenia"]},
        {"code": "QV", "name": "Calvaro", "home": False, "also_written": ["Calvaro", "Calvaro Islands"]},
        {"code": "QW", "name": "Belmark", "home": False, "also_written": ["Belmark"]},
    ]
    return out


# ------------------------------------------------------------------ drivers and vehicles
DRIVERS = [
    ("DRV-601", "Anselm Coyle", OWN_FLEET, True), ("DRV-602", "Brisa Halden", OWN_FLEET, True),
    ("DRV-603", "Cormac Lisle", OWN_FLEET, False), ("DRV-604", "Dagny Rourke", OWN_FLEET, False),
    ("DRV-605", "Emeric Thorne", OWN_FLEET, True), ("DRV-606", "Fenna Quarles", OWN_FLEET, False),
    ("DRV-607", "Gethin Marsh", OWN_FLEET, False), ("DRV-608", "Hallie Brookes", OWN_FLEET, True),
    ("DRV-609", "Ivo Pennick", OWN_FLEET, False), ("DRV-610", "Jorun Tate", OWN_FLEET, False),
    ("DRV-611", "Kasper Wyle", OWN_FLEET, True), ("DRV-612", "Lenka Moreau", OWN_FLEET, False),
    ("DRV-613", "Milo Sackett", OWN_FLEET, False), ("DRV-614", "Nerys Fallon", OWN_FLEET, False),
    ("DRV-615", "Oskar Brede", "PTY-1129", True), ("DRV-616", "Petra Quist", "PTY-1129", False),
    ("DRV-617", "Quentin Hale", "PTY-1130", False), ("DRV-618", "Rosalie Venn", "PTY-1131", True),
    ("DRV-619", "Stellan Moss", "PTY-1132", False), ("DRV-620", "Tove Arkell", "PTY-1133", False),
]


# Group 3: one driver of the own fleet. Her heavy goods licence is issued in Calvaro; the licence is a record of the
# freight system, as every licence is.
DRIVERS_FREIGHT = [("DRV-640", "Ulla Brenner", OWN_FLEET, False)]


def driver_records(today: date) -> list[dict]:
    """Group 1's drivers, then group 3's DRV-640."""
    return [{"id": did, "name": name, "employer": employer, "heavy_goods_licence": True, "dangerous_goods_trained": dg}
            for did, name, employer, dg in DRIVERS + DRIVERS_FREIGHT]


def vehicle_records(today: date) -> list[dict]:
    """Group 1's vehicles. Group 3 appends from VEH-740."""
    out = []
    for n in range(701, 713):
        out.append({"id": f"VEH-{n}", "kind": "tractor unit", "owner": OWN_FLEET, "gross_combined_tonnes": 44,
                    "dangerous_goods_equipped": n in (707, 708)})
    for n in range(713, 717):
        out.append({"id": f"VEH-{n}", "kind": "rigid truck", "owner": OWN_FLEET, "gross_combined_tonnes": 26,
                    "dangerous_goods_equipped": False})
    for vid, kind, owner, tonnes in (("VEH-717", "tractor unit", "PTY-1129", 44), ("VEH-718", "tractor unit", "PTY-1130", 44),
                                     ("VEH-719", "rigid truck", "PTY-1131", 18), ("VEH-720", "tractor unit", "PTY-1132", 44)):
        out.append({"id": vid, "kind": kind, "owner": owner, "gross_combined_tonnes": tonnes, "dangerous_goods_equipped": False})
    return out


# ------------------------------------------------------------------ the register
def build_registry(today: date) -> dict:
    return {
        "rg_parties": {x["id"]: x for x in party_records(today)},
        "rg_vessels": {x["id"]: x for x in vessel_records(today)},
        "rg_locations": {x["id"]: x for x in location_records(today)},
        "rg_location_codes": {x["code"]: x for x in location_code_records(today)},
        "rg_countries": {x["code"]: x for x in country_records(today)},
        "rg_drivers": {x["id"]: x for x in driver_records(today)},
        "rg_vehicles": {x["id"]: x for x in vehicle_records(today)},
        "rg_staff": {x["id"]: x for x in staff_records()},
        "rg_decision_rules": {x["id"]: x for x in decision_rule_records()},
    }


def counts(d: dict) -> dict:
    return {"parties in the register": len(d.get("rg_parties", {})),
            "vessels in the register": len(d.get("rg_vessels", {})),
            "drivers in the register": len(d.get("rg_drivers", {})),
            "members of staff in the register": len(d.get("rg_staff", {}))}


EVENTS: dict = {}


# ------------------------------------------------------------------ helpers other systems import
def _key(ident: str | None) -> str:
    return (ident or "").strip().upper()


def party_of(d: dict, party_id: str | None) -> dict | None:
    return d.get("rg_parties", {}).get(_key(party_id))


def vessel_of(d: dict, vessel_id: str | None) -> dict | None:
    return d.get("rg_vessels", {}).get(_key(vessel_id))


def location_of(d: dict, location_id: str | None) -> dict | None:
    return d.get("rg_locations", {}).get(_key(location_id))


def location_code_of(d: dict, code: str | None) -> dict | None:
    return d.get("rg_location_codes", {}).get(_key(code))


def country_of(d: dict, code: str | None) -> dict | None:
    return d.get("rg_countries", {}).get(_key(code))


def driver_of(d: dict, driver_id: str | None) -> dict | None:
    return d.get("rg_drivers", {}).get(_key(driver_id))


def vehicle_of(d: dict, vehicle_id: str | None) -> dict | None:
    return d.get("rg_vehicles", {}).get(_key(vehicle_id))


def staff_of(d: dict, staff_id: str | None) -> dict | None:
    return d.get("rg_staff", {}).get(_key(staff_id))


def name_of(d: dict, any_id: str | None) -> str | None:
    """The name of a party, a vessel, a location, a location code, a driver or a member of staff, or None when
    the register holds no such id."""
    for rec in (party_of(d, any_id), vessel_of(d, any_id), location_of(d, any_id), location_code_of(d, any_id),
                driver_of(d, any_id), staff_of(d, any_id)):
        if rec:
            return rec.get("name")
    return None


def named(d: dict, any_id: str | None) -> str:
    """'Corvane Line (PTY-1101)', or the id alone when the register holds no name for it."""
    name = name_of(d, any_id)
    return f"{name} ({any_id})" if name else str(any_id)


def kind_of(d: dict, party_id: str | None) -> str | None:
    return (party_of(d, party_id) or {}).get("kind")


def berths(d: dict) -> list[dict]:
    return [x for x in d.get("rg_locations", {}).values() if x.get("kind") == "berth"]


def yard_blocks(d: dict) -> list[dict]:
    return [x for x in d.get("rg_locations", {}).values() if x.get("kind") == "yard block"]


def employer_text(d: dict, employer: str | None) -> str:
    return "the operator's own fleet" if employer == OWN_FLEET else named(d, employer)


# ------------------------------------------------------------------ container numbers
_LETTER_VALUES: dict = {}
_v = 10
for _c in string.ascii_uppercase:
    if _v % 11 == 0:
        _v += 1
    _LETTER_VALUES[_c] = _v
    _v += 1


def check_digit(owner_code: str, serial: str) -> int:
    """The standard check digit of a container number from its four letters (owner code and category) and six digits."""
    text = (owner_code + serial).upper()
    if len(text) != 10 or not text[:4].isalpha() or not text[4:].isdigit():
        raise ValueError("a container number has four letters and six digits before its check digit")
    total = sum((_LETTER_VALUES[ch] if ch.isalpha() else int(ch)) * (2 ** i) for i, ch in enumerate(text))
    return total % 11 % 10


def container_number(owner_code: str, serial: str) -> str:
    """'ILVU', '400311' -> 'ILVU 400311 1', the check digit worked out."""
    return f"{owner_code.upper()} {serial} {check_digit(owner_code, serial)}"


def read_container_number(text: str | None) -> dict:
    """Reads a container number as written (spaces, hyphens and case do not matter) and says whether its check digit is right.
    Returns: written (the number as 'ILVU 400311 1' or None when it cannot be read), owner_code, serial, check_digit_given,
    check_digit_worked_out, check_digit_right (yes or no as True or False, None when it cannot be read), sentence."""
    raw = "".join(c for c in str(text or "").upper() if c.isalnum())
    if len(raw) != 11 or not raw[:4].isalpha() or not raw[4:].isdigit():
        return {"written": None, "owner_code": None, "serial": None, "check_digit_given": None, "check_digit_worked_out": None,
                "check_digit_right": None,
                "sentence": f"{text!s} cannot be read as a container number: a container number is four letters, six digits "
                            "and a check digit."}
    owner, serial, given = raw[:4], raw[4:10], int(raw[10])
    worked = check_digit(owner, serial)
    right = worked == given
    written = f"{owner} {serial} {given}"
    return {"written": written, "owner_code": owner, "serial": serial, "check_digit_given": given,
            "check_digit_worked_out": worked, "check_digit_right": right,
            "sentence": (f"The check digit of {written} is right." if right else
                         f"The check digit of {written} is not right: the digits give {worked}, so the number would be "
                         f"{owner} {serial} {worked}.")}
