"""Seed data the service assurance and field area adds to the inventory: seven sites, their equipment and links, and seven
home broadband lines.

SIT-170 to SIT-176, the equipment RES-2701 to RES-2712 and the links RES-2713 to RES-2719, and the services SVC-3701 to
SVC-3707. The aggregation router RES-2706 at SIT-170 has one link to each core router, and every other piece of equipment
added here reaches the network through it, by a link of its own or through equipment at its own site. So nothing that was
there before depends on what is added here, and nothing that was there before gains or loses a way to the core.

Each service is one customer's home broadband line, resting on a line terminal of the Old Town cabinet SIT-176. Its path
names the terminal, the terminal's link and RES-2706, and nothing that was there before, so the figures of the older
equipment do not move. The inventory holds no customer on a single line: the ticket and the fault report in the assurance
system name whose line it is.

An eighth line, SVC-3708, rests on RES-2711 as the others do. It carries the fault report TT-6708, on which the check of a
saved fault diagnosis is tested.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

HOME_LINE = "home broadband line"
ROUTER = "RES-2706"   # the aggregation router every piece of equipment of this area reaches the network through

MODELS = {
    "AR-5": "aggregation router AR-5",
    "AS-3": "access switch AS-3",
    "RU-7": "radio unit RU-7",
    "PB-48": "power unit PB-48",
    "FT-3": "fibre line terminal FT-3",
    "FL-2": "fibre link FL-2",
    "OL-10": "optical link OL-10",
    "OL-1": "optical link OL-1",
}


def _sites() -> dict:
    rows = [
        ("SIT-170", "Harbour Street Exchange", "Port Ilvane", "aggregation site", "40 Harbour Street, Port Ilvane", "mains with generator"),
        ("SIT-171", "Gull Point access site", "Port Ilvane", "access site", "Gull Point Road, Port Ilvane", "mains with battery"),
        ("SIT-172", "Weir Mill access site", "Marlow Reach", "access site", "Weir Mill Yard, Marlow Reach", "mains with battery"),
        ("SIT-173", "Northgate Hill radio site", "Port Ilvane", "access site (radio site)", "Northgate Hill Track, Port Ilvane",
         "mains with battery"),
        ("SIT-174", "Northgate Yard access site", "Port Ilvane", "access site (with a power room)", "3 Carters Yard, Port Ilvane",
         "mains with battery"),
        ("SIT-175", "Tallowby Common access site", "Tallowby", "access site", "Common Lane, Tallowby", "mains with battery"),
        ("SIT-176", "Old Town cabinet", "Port Ilvane", "access site (fibre cabinet)", "Lantern Street at Tannery Row, Port Ilvane",
         "mains with battery"),
    ]
    return {sid: {"id": sid, "name": name, "region": region, "kind": kind, "address": f"{address}, Meridia", "power": power}
            for sid, name, region, kind, address, power in rows}


def _equipment() -> dict:
    # id, name, role, model, software version, site, attached to (equipment at the same site it reaches the network through)
    rows = [
        ("RES-2702", "WML-PWR-01", "power unit", "PB-48", None, "SIT-172", "RES-2712"),
        ("RES-2703", "NGH-RAD-01", "radio unit", "RU-7", "7.1.4", "SIT-173", None),
        ("RES-2704", "TCM-ACC-01", "access switch", "AS-3", "3.2.0", "SIT-175", None),
        ("RES-2706", "HBS-AGG-01", "aggregation router", "AR-5", "5.0.3", "SIT-170", None),
        ("RES-2707", "NGY-PWR-01", "power unit", "PB-48", None, "SIT-174", "RES-2709"),
        ("RES-2708", "GPT-ACC-01", "access switch", "AS-3", "3.2.0", "SIT-171", None),
        ("RES-2709", "NGY-ACC-01", "access switch", "AS-3", "3.2.0", "SIT-174", None),
        ("RES-2710", "OTC-FLT-01", "fibre line terminal", "FT-3", "5.5.0", "SIT-176", None),
        ("RES-2711", "OTC-FLT-02", "fibre line terminal", "FT-3", "5.5.0", "SIT-176", None),
        ("RES-2712", "WML-ACC-01", "access switch", "AS-3", "3.2.0", "SIT-172", None),
    ]
    out = {}
    for rid, name, role, model, version, site, attached in rows:
        out[rid] = {"id": rid, "name": name, "role": role, "model": MODELS[model], "model_code": model, "software_version": version,
                    "site_id": site, "attached_to": attached, "is_link": False, "ends": None, "capacity_gbps": None,
                    "administrativeState": "unlocked", "operationalState": "enabled", "usageState": "active"}
    return out


def _links() -> dict:
    """The end nearer the core comes first, so the region of a link is that of its second end."""
    rows = [
        ("RES-2701", "Harbour Street Exchange to Gull Point", "FL-2", 10, ROUTER, "RES-2708"),
        ("RES-2705", "Harbour Street Exchange to Tallowby Common", "FL-2", 10, ROUTER, "RES-2704"),
        ("RES-2713", "Port Ilvane Core North to Harbour Street Exchange", "OL-10", 10, "RES-2001", ROUTER),
        ("RES-2714", "Port Ilvane Core South to Harbour Street Exchange", "OL-10", 10, "RES-2003", ROUTER),
        ("RES-2715", "Harbour Street Exchange to Old Town cabinet, line terminal 1", "OL-1", 1, ROUTER, "RES-2710"),
        ("RES-2716", "Harbour Street Exchange to Old Town cabinet, line terminal 2", "OL-1", 1, ROUTER, "RES-2711"),
        ("RES-2717", "Harbour Street Exchange to Northgate Hill radio site", "OL-1", 1, ROUTER, "RES-2703"),
        ("RES-2718", "Harbour Street Exchange to Northgate Yard", "OL-1", 1, ROUTER, "RES-2709"),
        ("RES-2719", "Harbour Street Exchange to Weir Mill", "OL-1", 1, ROUTER, "RES-2712"),
    ]
    out = {}
    for rid, name, model, capacity, a, b in rows:
        out[rid] = {"id": rid, "name": name, "role": "link", "model": MODELS[model], "model_code": model, "software_version": None,
                    "site_id": None, "attached_to": None, "is_link": True, "ends": [a, b], "capacity_gbps": capacity,
                    "administrativeState": "unlocked", "operationalState": "enabled", "usageState": "active"}
    return out


def _services(today: date) -> dict:
    # id, plan, terminal, its link, days before the operator date since when it is in service
    rows = [
        ("SVC-3701", "Home Fibre 300", "RES-2710", "RES-2715", 412),
        ("SVC-3702", "Home Fibre 300", "RES-2711", "RES-2716", 233),
        ("SVC-3703", "Home Fibre 1000", "RES-2711", "RES-2716", 618),
        ("SVC-3704", "Home Fibre 300", "RES-2711", "RES-2716", 97),
        ("SVC-3705", "Home Fibre 300", "RES-2711", "RES-2716", 341),
        ("SVC-3706", "Home Fibre 1000", "RES-2711", "RES-2716", 529),
        ("SVC-3707", "Home Fibre 300", "RES-2711", "RES-2716", 185),
        # added for the check of a saved fault diagnosis: the line of the fault report TT-6708
        ("SVC-3708", "Home Fibre 300", "RES-2711", "RES-2716", 264),
    ]
    out = {}
    for sid, plan, terminal, link, days in rows:
        out[sid] = {"id": sid, "name": f"Home broadband line: {plan}, Old Town cabinet", "kind": HOME_LINE, "state": "active",
                    "customer_id": None, "customer_name": None, "contract_id": None, "home_lines": 1, "mobile_lines": 0,
                    "path": [terminal, link, ROUTER], "second_way_in": None, "single_line": True, "plan_name": plan,
                    "resource_id": terminal, "in_service_since": d_ago(today, days)}
    return out


def extend(inventory: dict, today: date) -> dict:
    """The inventory with the sites, the equipment, the links and the services of this area added."""
    inventory["inv_sites"].update(_sites())
    inventory["inv_resources"] = dict(sorted({**inventory["inv_resources"], **_equipment(), **_links()}.items()))
    inventory["inv_services"].update(_services(today))
    return inventory
