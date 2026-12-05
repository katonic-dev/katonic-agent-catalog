"""The network model of the simulated utility: substations, feeders, the devices on them, the distribution
transformers with the customers behind each, the named usage points, the water supply zones and mains, and the
gas pressure areas. Every other system reads these records and uses the helpers below; none changes them.

The words are those of the common information model of IEC 61968 and 61970 (substation, feeder, breaker,
recloser, fuse, switch, power transformer, usage point). The utility is not an implementation of that standard.
"""

from __future__ import annotations

from datetime import date

from . import seed_network_connections
from . import seed_network_water_balance
from .seed_common import REGIONS

# --------------------------------------------------------------------- substations and feeders (11 kV)
SUBSTATIONS = [
    ("SUB-11", "Port Ilvane North zone substation", "Port Ilvane"),
    ("SUB-12", "Marlow Reach zone substation", "Marlow Reach"),
    ("SUB-13", "Tallowby zone substation", "Tallowby"),
]

FEEDERS = [  # id, substation, name
    ("FDR-111", "SUB-11", "Quayside feeder"),
    ("FDR-112", "SUB-11", "Saltings feeder"),
    ("FDR-121", "SUB-12", "Mill Cross feeder"),
    ("FDR-122", "SUB-12", "Tanner Row feeder"),
    ("FDR-131", "SUB-13", "Orchard Gate feeder"),
]

# Devices: id, kind, upstream device (None for the breaker at the substation), feeder, place.
# A transformer row adds: rating in kVA, peak load in kVA, customers behind it.
DEVICES = [
    # Port Ilvane, FDR-111
    ("CB-111", "circuit breaker", None, "FDR-111", "Port Ilvane North zone substation"),
    ("REC-1111", "recloser", "CB-111", "FDR-111", "Quay Terrace"),
    ("FUS-1112", "fuse", "CB-111", "FDR-111", "Beacon Hill"),
    # Port Ilvane, FDR-112
    ("CB-112", "circuit breaker", None, "FDR-112", "Port Ilvane North zone substation"),
    ("FUS-1121", "fuse", "CB-112", "FDR-112", "Saltings Road"),
    ("FUS-1122", "fuse", "CB-112", "FDR-112", "Ferry Lane"),
    # Marlow Reach, FDR-121
    ("CB-121", "circuit breaker", None, "FDR-121", "Marlow Reach zone substation"),
    ("REC-1211", "recloser", "CB-121", "FDR-121", "Mill Cross"),
    ("FUS-1212", "fuse", "REC-1211", "FDR-121", "Kiln Street"),
    ("FUS-1213", "fuse", "REC-1211", "FDR-121", "Cooper's Yard"),
    ("SEC-1214", "sectionalising switch", "CB-121", "FDR-121", "Harbour Rise"),
    ("TS-701", "tie switch", "SEC-1214", "FDR-121", "Harbour Rise, normally open to the Tanner Row feeder"),
    # Marlow Reach, FDR-122
    ("CB-122", "circuit breaker", None, "FDR-122", "Marlow Reach zone substation"),
    ("REC-1221", "recloser", "CB-122", "FDR-122", "Tanner Row"),
    ("FUS-1222", "fuse", "CB-122", "FDR-122", "Weir Lane"),
    # Tallowby, FDR-131
    ("CB-131", "circuit breaker", None, "FDR-131", "Tallowby zone substation"),
    ("REC-1311", "recloser", "CB-131", "FDR-131", "Orchard Gate"),
    ("FUS-1312", "fuse", "CB-131", "FDR-131", "Brook End"),
]

TRANSFORMERS = [  # id, upstream device, feeder, place, rating kVA, peak load kVA, customers
    ("TX-611", "REC-1111", "FDR-111", "Quay Terrace", 500, 362, 98),
    ("TX-612", "REC-1111", "FDR-111", "Chandlers Walk", 315, 235, 40),
    ("TX-613", "FUS-1112", "FDR-111", "Beacon Hill", 315, 188, 77),
    ("TX-641", "FUS-1121", "FDR-112", "Saltings Road", 200, 121, 38),
    ("TX-642", "FUS-1122", "FDR-112", "Ferry Lane", 315, 176, 55),
    ("TX-621", "FUS-1212", "FDR-121", "Mill Cross", 500, 341, 120),
    ("TX-622", "FUS-1212", "FDR-121", "Kiln Street", 500, 402, 146),
    ("TX-623", "FUS-1213", "FDR-121", "Cooper's Yard", 500, 377, 146),
    ("TX-624", "SEC-1214", "FDR-121", "Harbour Rise", 315, 160, 88),
    ("TX-631", "REC-1221", "FDR-122", "Tanner Row", 315, 214, 74),
    ("TX-632", "REC-1221", "FDR-122", "Lockgate", 200, 133, 52),
    ("TX-633", "FUS-1222", "FDR-122", "Weir Lane", 315, 190, 61),
    ("TX-651", "REC-1311", "FDR-131", "Orchard Gate", 315, 166, 63),
    ("TX-652", "REC-1311", "FDR-131", "Tallowby Down", 200, 118, 49),
    ("TX-653", "FUS-1312", "FDR-131", "Brook End", 315, 201, 70),
]

# Named usage points: id, transformer (or water zone / gas area), service, premises, class, meter, life support,
# contact by. Only the premises a case needs are named; the other customers behind a transformer are a count.
USAGE_POINTS = [
    ("UP-4101", "TX-621", "electricity", "4 Mill Cross Road, Marlow Reach", "residential", "MTR-5101", False, "text message"),
    ("UP-4102", "TX-621", "electricity", "17 Mill Cross Road, Marlow Reach", "residential", "MTR-5102", False, "text message"),
    ("UP-4103", "TX-622", "electricity", "2 Kiln Street, Marlow Reach", "residential", "MTR-5103", False, "email"),
    ("UP-4104", "TX-622", "electricity", "Kiln Street Bakery, 9 Kiln Street, Marlow Reach", "business", "MTR-5104", False, "email"),
    ("UP-4105", "TX-622", "electricity", "31 Kiln Street, Marlow Reach", "residential", "MTR-5105", True, "phone call"),
    ("UP-4106", "TX-623", "electricity", "6 Cooper's Yard, Marlow Reach", "residential", "MTR-5106", False, "text message"),
    ("UP-4107", "TX-623", "electricity", "Cooper's Yard Surgery, 1 Cooper's Yard, Marlow Reach", "business", "MTR-5107", False, "phone call"),
    ("UP-4108", "TX-624", "electricity", "12 Harbour Rise, Marlow Reach", "residential", "MTR-5108", False, "text message"),
    ("UP-4109", "TX-631", "electricity", "3 Tanner Row, Marlow Reach", "residential", "MTR-5109", False, "text message"),
    ("UP-4110", "TX-631", "electricity", "22 Tanner Row, Marlow Reach", "residential", "MTR-5110", False, "email"),
    ("UP-4111", "TX-612", "electricity", "Chandlers Walk Arcade, unit 4, Port Ilvane", "business", "MTR-5111", False, "email"),
    ("UP-4112", "TX-641", "electricity", "8 Saltings Road, Port Ilvane", "residential", "MTR-5112", True, "phone call"),
    ("UP-4113", "TX-641", "electricity", "15 Saltings Road, Port Ilvane", "residential", "MTR-5113", False, "text message"),
    ("UP-4114", "TX-633", "electricity", "5 Weir Lane, Marlow Reach", "residential", "MTR-5114", False, "text message"),
    ("UP-4115", "TX-651", "electricity", "40 Orchard Gate, Tallowby", "residential", "MTR-5115", False, "email"),
    ("UP-4116", "TX-653", "electricity", "11 Brook End, Tallowby", "residential", "MTR-5116", False, "text message"),
    ("UP-4117", "TX-623", "electricity", "19 Cooper's Yard, Marlow Reach", "residential", "MTR-5117", True, "phone call"),
    ("UP-4118", "TX-611", "electricity", "27 Quay Terrace, Port Ilvane", "residential", "MTR-5118", False, "text message"),
    ("UP-4119", "TX-652", "electricity", "2 Tallowby Down, Tallowby", "residential", "MTR-5119", False, "email"),
    ("UP-4120", "TX-642", "electricity", "Ferry Lane Cold Store, Port Ilvane", "business", "MTR-5120", False, "email"),
    ("UP-4121", "WZ-21", "water", "31 Kiln Street, Marlow Reach", "residential", "MTR-5121", True, "phone call"),
    ("UP-4122", "WZ-21", "water", "Kiln Street Bakery, 9 Kiln Street, Marlow Reach", "business", "MTR-5122", False, "email"),
    ("UP-4123", "WZ-21", "water", "6 Cooper's Yard, Marlow Reach", "residential", "MTR-5123", False, "text message"),
    ("UP-4124", "WZ-22", "water", "40 Orchard Gate, Tallowby", "residential", "MTR-5124", False, "email"),
    ("UP-4125", "GZ-31", "gas", "27 Quay Terrace, Port Ilvane", "residential", "MTR-5125", False, "text message"),
    ("UP-4126", "GZ-31", "gas", "15 Saltings Road, Port Ilvane", "residential", "MTR-5126", False, "text message"),
    ("UP-4127", "WZ-22", "water", "11 Brook End, Tallowby", "residential", "MTR-5127", False, "text message"),
    ("UP-4128", "GZ-31", "gas", "Chandlers Walk Arcade, unit 4, Port Ilvane", "business", "MTR-5128", False, "email"),
]

WATER_ZONES = [  # id, name, region, properties
    ("WZ-21", "Marlow Reach high zone", "Marlow Reach", 1240),
    ("WZ-22", "Tallowby zone", "Tallowby", 860),
]

WATER_MAINS = [  # id, zone, place, material, diameter mm, year laid
    ("WM-801", "WZ-21", "Mill Cross Road", "ductile iron", 150, 1994),
    ("WM-802", "WZ-21", "Tanner Row", "polyethylene", 125, 2011),
    ("WM-803", "WZ-22", "Orchard Gate", "polyethylene", 180, 2016),
    ("WM-804", "WZ-21", "Kiln Street", "cast iron", 100, 1958),
    ("WM-805", "WZ-22", "Brook End", "asbestos cement", 150, 1971),
]

GAS_AREAS = [  # id, name, region, properties, governor
    ("GZ-31", "Port Ilvane low pressure area", "Port Ilvane", 2100, "GOV-901"),
]

GAS_GOVERNORS = [  # id, area, place
    ("GOV-901", "GZ-31", "Quay Terrace"),
    ("GOV-902", "GZ-31", "Beacon Hill"),
]


def build_network(today: date) -> dict:
    """The model itself holds no date; the connection applications added below do, built from the utility date."""
    subs = {i: {"id": i, "name": n, "region": r, "kind": "zone substation"} for i, n, r in SUBSTATIONS}
    feeders = {i: {"id": i, "substation_id": s, "name": n, "voltage_kv": 11, "region": subs[s]["region"]} for i, s, n in FEEDERS}
    devices: dict = {}
    for i, kind, up, fdr, place in DEVICES:
        devices[i] = {"id": i, "kind": kind, "upstream_device_id": up, "feeder_id": fdr, "place": place,
                      "region": feeders[fdr]["region"], "normally_open": kind == "tie switch"}
    for i, up, fdr, place, rating, peak, customers in TRANSFORMERS:
        devices[i] = {"id": i, "kind": "distribution transformer", "upstream_device_id": up, "feeder_id": fdr, "place": place,
                      "region": feeders[fdr]["region"], "normally_open": False, "rating_kva": rating, "peak_load_kva": peak,
                      "customers": customers}
    ups = {}
    for i, conn, service, premises, klass, meter, life, contact in USAGE_POINTS:
        ups[i] = {"id": i, "connected_to": conn, "service": service, "premises": premises, "customer_class": klass,
                  "meter_id": meter, "life_support_registered": life, "contact_by": contact}
    zones = {i: {"id": i, "name": n, "region": r, "properties": p} for i, n, r, p in WATER_ZONES}
    mains = {i: {"id": i, "zone_id": z, "place": pl, "material": m, "diameter_mm": dia, "year_laid": y}
             for i, z, pl, m, dia, y in WATER_MAINS}
    gas = {i: {"id": i, "name": n, "region": r, "properties": p, "governor_id": g} for i, n, r, p, g in GAS_AREAS}
    govs = {i: {"id": i, "area_id": a, "place": pl} for i, a, pl in GAS_GOVERNORS}
    return {"nw_substations": subs, "nw_feeders": feeders, "nw_devices": devices, "nw_usage_points": ups,
            "nw_water_zones": zones, "nw_water_mains": mains, "nw_gas_areas": gas, "nw_gas_governors": govs,
            **seed_network_connections.build_network_connections(today),
            **seed_network_water_balance.build_network_water_balance(today)}


def counts(d: dict) -> dict:
    return {"feeders": len(d.get("nw_feeders", {})), "network devices": len(d.get("nw_devices", {})),
            **seed_network_connections.counts(d), **seed_network_water_balance.counts(d)}


EVENTS = {**seed_network_connections.EVENTS}


# --------------------------------------------------------------------- helpers every system uses
def upstream_path(d: dict, device_id: str) -> list[str]:
    """The device and every device above it, up to the breaker at the substation, nearest first."""
    devices = d.get("nw_devices", {})
    path, cur = [], device_id
    while cur and cur in devices and cur not in path:
        path.append(cur)
        cur = devices[cur]["upstream_device_id"]
    return path


def downstream(d: dict, device_id: str) -> list[str]:
    """Every device fed through this one, the device itself first. A normally open switch feeds nothing."""
    devices = d.get("nw_devices", {})
    if device_id not in devices:
        return []
    out, todo = [device_id], [device_id]
    while todo:
        cur = todo.pop(0)
        if devices[cur].get("normally_open"):
            continue
        for i, dev in devices.items():
            if dev["upstream_device_id"] == cur and i not in out:
                out.append(i)
                todo.append(i)
    return out


def transformers_behind(d: dict, device_id: str) -> list[str]:
    devices = d.get("nw_devices", {})
    return [i for i in downstream(d, device_id) if devices[i]["kind"] == "distribution transformer"]


def customers_behind(d: dict, device_id: str) -> int:
    """The electricity customers fed through the device: the sum of the customers behind each transformer below it."""
    devices = d.get("nw_devices", {})
    return sum(devices[t]["customers"] for t in transformers_behind(d, device_id))


def usage_points_behind(d: dict, device_id: str) -> list[dict]:
    """The named electricity usage points fed through the device."""
    behind = set(transformers_behind(d, device_id))
    return [u for u in d.get("nw_usage_points", {}).values() if u["connected_to"] in behind]


def lowest_common_device(d: dict, device_ids: list[str]) -> str | None:
    """The device nearest the given devices that all of them are fed through, or None when they share none
    (they are on different feeders)."""
    paths = [upstream_path(d, i) for i in device_ids if i in d.get("nw_devices", {})]
    if not paths:
        return None
    shared = set(paths[0]).intersection(*map(set, paths[1:]))
    for dev in paths[0]:
        if dev in shared:
            return dev
    return None


def region_of(d: dict, ident: str) -> str | None:
    for name in ("nw_devices", "nw_feeders", "nw_substations", "nw_water_zones", "nw_gas_areas"):
        rec = d.get(name, {}).get(ident)
        if rec:
            return rec.get("region")
    main = d.get("nw_water_mains", {}).get(ident)
    if main:
        return d["nw_water_zones"][main["zone_id"]]["region"]
    return None


def total_electricity_customers(d: dict) -> int:
    return sum(dev.get("customers", 0) for dev in d.get("nw_devices", {}).values())


assert {r for _, _, r in SUBSTATIONS} == set(REGIONS)
