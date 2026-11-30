"""Seed data for the inventory: sites, equipment, links, services, and what depends on what.

The network is small on purpose. Two core routers in Port Ilvane. Four aggregation routers, each with one link
to each core router. Six access sites behind them. One access site (Saltmarsh Lane) is reached only through
another (Lantern Wharf), so that one link carries two sites.

The functions at the end answer "what depends on this" for every other system. They work it out from the
links: nothing is typed in twice.

The orders area adds to this network: a fibre cabinet in Marlow Reach with five line terminals, an aggregation router in
Tallowby, and eight single lines. Every added piece of equipment has links of its own to both core routers, straight or
through another added piece, and no link to anything else. So nothing that was there before depends on it, and nothing that
was there before gains a second path through it. What the network itself reports, the ports and the records behind the
reconciliation are in seed_inventory_network.py.
"""

from __future__ import annotations

import copy
from datetime import date

from .seed_common import at, d_ago, long_time

CORE_ROUTERS = ("RES-2001", "RES-2003")
CUSTOMER_PREMISES = "customer premises"
HOME_LINE, MOBILE_LINE = "home broadband line", "mobile line"
SINGLE_LINE_KINDS = (HOME_LINE, MOBILE_LINE)   # one customer's line, where a block or a cell is many lines counted together

MODELS = {
    "LR-9": "core router LR-9",
    "AR-4": "aggregation router AR-4",
    "AS-2": "access switch AS-2",
    "RU-7": "radio unit RU-7",
    "FT-3": "fibre line terminal FT-3",
    "LS-2": "log collection server LS-2",
    "OL-10": "optical link OL-10",
    "OL-1": "optical link OL-1",
}


def _sites():
    rows = [
        ("SIT-101", "Port Ilvane Core North", "Port Ilvane", "core site", "2 Quayside Row, Port Ilvane", "mains with generator"),
        ("SIT-102", "Port Ilvane Core South", "Port Ilvane", "core site", "71 Tanners Embankment, Port Ilvane", "mains with generator"),
        ("SIT-103", "Port Ilvane East Exchange", "Port Ilvane", "aggregation site", "14 Ropewalk Street, Port Ilvane", "mains with generator"),
        ("SIT-104", "Marlow Reach Exchange", "Marlow Reach", "aggregation site", "5 Corn Market, Marlow Reach", "mains with generator"),
        ("SIT-105", "Tallowby Exchange", "Tallowby", "aggregation site", "33 Chandlers Row, Tallowby", "mains with generator"),
        ("SIT-106", "Marlow Reach South Exchange", "Marlow Reach", "aggregation site", "9 Weir Lane, Marlow Reach", "mains with battery"),
        ("SIT-107", "Kestrel Hill radio site", "Marlow Reach", "access site (radio site)", "Kestrel Hill Track, Marlow Reach", "mains with battery"),
        ("SIT-108", "Fenwick Lane cabinet", "Marlow Reach", "access site (fibre cabinet)", "Fenwick Lane at Mill Road, Marlow Reach", "mains with battery"),
        ("SIT-109", "Tallowby Down radio site", "Tallowby", "access site (radio site)", "Down Farm Road, Tallowby", "mains with battery"),
        ("SIT-110", "Orchard Road cabinet", "Tallowby", "access site (fibre cabinet)", "Orchard Road at Bell Street, Tallowby", "mains with battery"),
        ("SIT-111", "Lantern Wharf radio site", "Port Ilvane", "access site (radio site)", "Lantern Wharf, Port Ilvane", "mains with battery"),
        ("SIT-112", "Saltmarsh Lane cabinet", "Port Ilvane", "access site (fibre cabinet)", "Saltmarsh Lane at Ferry Road, Port Ilvane", "mains with battery"),
    ]
    rows += [  # added by the orders area
        ("SIT-152", "Abbots Yard cabinet", "Marlow Reach", "access site (fibre cabinet)", "Abbots Yard at Tannery Lane, Marlow Reach", "mains with battery"),
        ("SIT-153", "Tallowby East Exchange", "Tallowby", "aggregation site", "8 Wheelwrights Lane, Tallowby", "mains with generator"),
    ]
    return {sid: {"id": sid, "name": name, "region": region, "kind": kind, "address": f"{address}, Meridia", "power": power}
            for sid, name, region, kind, address, power in rows}


def _equipment():
    # id, name, role, model, software version, site, attached to (equipment at the same site it reaches the network through)
    rows = [
        ("RES-2001", "PIL-CORE-01", "core router", "LR-9", "9.4.2", "SIT-101", None),
        ("RES-2002", "PIL-LOG-01", "log collection server", "LS-2", "3.1.0", "SIT-101", "RES-2001"),
        ("RES-2003", "PIL-CORE-02", "core router", "LR-9", "9.4.2", "SIT-102", None),
        ("RES-2011", "PIE-AGG-01", "aggregation router", "AR-4", "6.2.1", "SIT-103", None),
        ("RES-2012", "LWH-ACC-01", "access switch", "AS-2", "4.0.7", "SIT-111", None),
        ("RES-2013", "LWH-RAD-01", "radio unit", "RU-7", "2.8.3", "SIT-111", "RES-2012"),
        ("RES-2014", "SML-FLT-01", "fibre line terminal", "FT-3", "5.5.0", "SIT-112", None),
        ("RES-2021", "MRX-AGG-01", "aggregation router", "AR-4", "6.3.0", "SIT-104", None),
        ("RES-2022", "MRS-AGG-01", "aggregation router", "AR-4", "6.2.1", "SIT-106", None),
        ("RES-2041", "KHL-ACC-01", "access switch", "AS-2", "4.0.7", "SIT-107", None),
        ("RES-2042", "KHL-RAD-01", "radio unit", "RU-7", "2.8.3", "SIT-107", "RES-2041"),
        ("RES-2043", "FWL-ACC-01", "access switch", "AS-2", "4.0.7", "SIT-108", None),
        ("RES-2044", "FWL-FLT-01", "fibre line terminal", "FT-3", "5.5.0", "SIT-108", "RES-2043"),
        ("RES-2051", "TLB-AGG-01", "aggregation router", "AR-4", "6.2.1", "SIT-105", None),
        ("RES-2061", "TDN-ACC-01", "access switch", "AS-2", "4.0.6", "SIT-109", None),
        ("RES-2062", "TDN-RAD-01", "radio unit", "RU-7", "2.8.3", "SIT-109", "RES-2061"),
        ("RES-2063", "ORD-FLT-01", "fibre line terminal", "FT-3", "5.4.1", "SIT-110", None),
    ]
    out = {}
    for rid, name, role, model, version, site, attached in rows:
        out[rid] = {"id": rid, "name": name, "role": role, "model": MODELS[model], "model_code": model, "software_version": version,
                    "site_id": site, "attached_to": attached, "is_link": False, "ends": None, "capacity_gbps": None,
                    "administrativeState": "unlocked", "operationalState": "enabled", "usageState": "active"}
    return out


def _links():
    # id, name, model, capacity in Gbit/s, end A, end B
    rows = [
        ("RES-2101", "Port Ilvane Core North to Marlow Reach Exchange", "OL-10", 10, "RES-2001", "RES-2021"),
        ("RES-2102", "Port Ilvane Core North to Tallowby Exchange", "OL-10", 10, "RES-2001", "RES-2051"),
        ("RES-2103", "Port Ilvane Core South to Marlow Reach South Exchange", "OL-10", 10, "RES-2003", "RES-2022"),
        ("RES-2104", "Marlow Reach Exchange to Kestrel Hill", "OL-1", 1, "RES-2021", "RES-2041"),
        ("RES-2105", "Tallowby Exchange to Tallowby Down", "OL-1", 1, "RES-2051", "RES-2061"),
        ("RES-2106", "Port Ilvane Core South to Tallowby Exchange", "OL-10", 10, "RES-2003", "RES-2051"),
        ("RES-2107", "Port Ilvane Core South to Marlow Reach Exchange", "OL-10", 10, "RES-2003", "RES-2021"),
        ("RES-2108", "Port Ilvane Core North to Marlow Reach South Exchange", "OL-10", 10, "RES-2001", "RES-2022"),
        ("RES-2109", "Port Ilvane Core North to Port Ilvane East Exchange", "OL-10", 10, "RES-2001", "RES-2011"),
        ("RES-2110", "Port Ilvane Core South to Port Ilvane East Exchange", "OL-10", 10, "RES-2003", "RES-2011"),
        ("RES-2111", "Port Ilvane Core North to Port Ilvane Core South", "OL-10", 10, "RES-2001", "RES-2003"),
        ("RES-2112", "Marlow Reach South Exchange to Fenwick Lane", "OL-1", 1, "RES-2022", "RES-2043"),
        ("RES-2113", "Tallowby Exchange to Orchard Road", "OL-1", 1, "RES-2051", "RES-2063"),
        ("RES-2114", "Port Ilvane East Exchange to Lantern Wharf", "OL-1", 1, "RES-2011", "RES-2012"),
        ("RES-2115", "Lantern Wharf to Saltmarsh Lane", "OL-1", 1, "RES-2012", "RES-2014"),
        ("RES-2116", "Port Ilvane East Exchange to the premises of Ilvane Cold Stores", "OL-1", 1, "RES-2011", CUSTOMER_PREMISES),
        ("RES-2117", "Tallowby Exchange to the premises of Downland Freight", "OL-1", 1, "RES-2051", CUSTOMER_PREMISES),
    ]
    out = {}
    for rid, name, model, capacity, a, b in rows:
        out[rid] = {"id": rid, "name": name, "role": "link", "model": MODELS[model], "model_code": model, "software_version": None,
                    "site_id": None, "attached_to": None, "is_link": True, "ends": [a, b], "capacity_gbps": capacity,
                    "administrativeState": "unlocked", "operationalState": "enabled", "usageState": "active"}
    return out


def _services():
    # id, name, kind, customer id, customer name, contract id, home lines, mobile lines, path in order from the customer's end
    # to the core, and a second way in where the service has one: (the equipment it joins, the link it uses to get there)
    B_S2S, B_NET, CELL, HOME = "business site-to-site connection", "business internet access", "mobile cell coverage", "block of home broadband lines"
    rows = [
        ("SVC-3001", "Garnock Marine Supplies: Lantern Wharf depot to head office", B_S2S, "CUS-1127", "Garnock Marine Supplies", "CTR-4811", 0, 0,
         ["RES-2012", "RES-2114", "RES-2011", "RES-2109", "RES-2001"], None),
        ("SVC-3002", "Ilvane Cold Stores: internet access", B_NET, "CUS-1128", "Ilvane Cold Stores", "CTR-4812", 0, 0,
         ["RES-2012", "RES-2114", "RES-2011", "RES-2109", "RES-2001"], ("RES-2011", "RES-2116")),
        ("SVC-3003", "Mobile coverage: Lantern Wharf cell", CELL, None, None, None, 0, 1840,
         ["RES-2013", "RES-2012", "RES-2114", "RES-2011", "RES-2109", "RES-2001"], None),
        ("SVC-3004", "Home broadband: Saltmarsh Lane cabinet", HOME, None, None, None, 96, 0,
         ["RES-2014", "RES-2115", "RES-2012", "RES-2114", "RES-2011", "RES-2109", "RES-2001"], None),
        ("SVC-3005", "Mobile coverage: Kestrel Hill cell", CELL, None, None, None, 0, 2260,
         ["RES-2042", "RES-2041", "RES-2104", "RES-2021", "RES-2101", "RES-2001"], None),
        ("SVC-3006", "Kestrel Print Works: internet access", B_NET, "CUS-1129", "Kestrel Print Works", "CTR-4813", 0, 0,
         ["RES-2041", "RES-2104", "RES-2021", "RES-2101", "RES-2001"], None),
        ("SVC-3007", "Home broadband: Fenwick Lane cabinet", HOME, None, None, None, 212, 0,
         ["RES-2044", "RES-2043", "RES-2112", "RES-2022", "RES-2103", "RES-2003"], None),
        ("SVC-3008", "Marlow Reach Dairy Cooperative: creamery to head office", B_S2S, "CUS-1130", "Marlow Reach Dairy Cooperative", "CTR-4814", 0, 0,
         ["RES-2021", "RES-2101", "RES-2001"], None),
        ("SVC-3009", "Fenwick Lane Veterinary Group: internet access", B_NET, "CUS-1131", "Fenwick Lane Veterinary Group", "CTR-4815", 0, 0,
         ["RES-2043", "RES-2112", "RES-2022", "RES-2103", "RES-2003"], None),
        ("SVC-3010", "Reach Valley Timber: sawmill to sales office", B_S2S, "CUS-1132", "Reach Valley Timber", None, 0, 0,
         ["RES-2022", "RES-2103", "RES-2003"], None),
        ("SVC-3011", "Orchard Road Surgery: internet access", B_NET, "CUS-1133", "Orchard Road Surgery", "CTR-4816", 0, 0,
         ["RES-2063", "RES-2113", "RES-2051", "RES-2102", "RES-2001"], None),
        ("SVC-3012", "Tallowby Seed Merchants: internet access", B_NET, "CUS-1134", "Tallowby Seed Merchants", "CTR-4817", 0, 0,
         ["RES-2063", "RES-2113", "RES-2051", "RES-2102", "RES-2001"], None),
        ("SVC-3013", "Home broadband: Orchard Road cabinet", HOME, None, None, None, 140, 0,
         ["RES-2063", "RES-2113", "RES-2051", "RES-2102", "RES-2001"], None),
        ("SVC-3014", "Mobile coverage: Tallowby Down cell", CELL, None, None, None, 0, 1480,
         ["RES-2062", "RES-2061", "RES-2105", "RES-2051", "RES-2102", "RES-2001"], None),
        ("SVC-3015", "Downland Freight: depot to head office", B_S2S, "CUS-1135", "Downland Freight", "CTR-4818", 0, 0,
         ["RES-2061", "RES-2105", "RES-2051", "RES-2102", "RES-2001"], ("RES-2051", "RES-2117")),
        ("SVC-3016", "Quayside Chambers: internet access", B_NET, "CUS-1136", "Quayside Chambers", "CTR-4819", 0, 0,
         ["RES-2011", "RES-2109", "RES-2001"], None),
        ("SVC-3017", "Tallowby Agricultural College: internet access", B_NET, "CUS-1137", "Tallowby Agricultural College", None, 0, 0,
         ["RES-2051", "RES-2102", "RES-2001"], None),
        ("SVC-3018", "Home broadband: Kestrel Hill fixed wireless", HOME, None, None, None, 64, 0,
         ["RES-2042", "RES-2041", "RES-2104", "RES-2021", "RES-2101", "RES-2001"], None),
    ]
    out = {}
    for sid, name, kind, cus, cus_name, contract, home, mobile, path, second in rows:
        out[sid] = {"id": sid, "name": name, "kind": kind, "state": "active",
                    "customer_id": cus, "customer_name": cus_name, "contract_id": contract,
                    "home_lines": home, "mobile_lines": mobile, "path": path,
                    "second_way_in": {"joins": second[0], "by_link": second[1]} if second else None}
    return out


# ------------------------------------------------------------------ added by the orders area

DISABLED_ROUTER = "RES-2520"
DISABLED_SINCE = (1, "01:40")   # days before the operator date, and the time


def _added_equipment(today: date) -> dict:
    """Five line terminals in the Abbots Yard cabinet and one aggregation router at Tallowby East. The router does not answer:
    its operationalState is disabled, with the time since when. Only these six records carry operational_state_since and
    operational_state_sentence: the records that were there before are left exactly as they were."""
    rows = [
        ("RES-2511", "ABY-FLT-01", "fibre line terminal", "FT-3", "5.5.0", "SIT-152"),
        ("RES-2512", "ABY-FLT-02", "fibre line terminal", "FT-3", "5.5.0", "SIT-152"),
        ("RES-2520", "TLE-AGG-01", "aggregation router", "AR-4", "6.2.1", "SIT-153"),
        ("RES-2530", "ABY-FLT-03", "fibre line terminal", "FT-3", "5.5.0", "SIT-152"),
        ("RES-2531", "ABY-FLT-04", "fibre line terminal", "FT-3", "5.5.0", "SIT-152"),
        ("RES-2532", "ABY-FLT-05", "fibre line terminal", "FT-3", "5.5.0", "SIT-152"),
    ]
    out = {}
    for rid, name, role, model, version, site in rows:
        down = rid == DISABLED_ROUTER
        out[rid] = {"id": rid, "name": name, "role": role, "model": MODELS[model], "model_code": model, "software_version": version,
                    "site_id": site, "attached_to": None, "is_link": False, "ends": None, "capacity_gbps": None,
                    "administrativeState": "unlocked", "operationalState": "disabled" if down else "enabled",
                    "usageState": "idle" if down else "active",
                    "operational_state_since": at(today, *DISABLED_SINCE) if down else None,
                    "operational_state_sentence": (f"{rid} has been disabled since {long_time(at(today, *DISABLED_SINCE))}. "
                                                   "The inventory holds the state and the time, not the reason."
                                                   if down else None)}
    return out


def _added_links() -> dict:
    """The cabinet's five terminals sit on one ring between the two core routers, so each has two ways to the core.
    The router at Tallowby East has one link to each core router. No added link ends at equipment that was there before,
    other than a core router."""
    rows = [
        ("RES-2540", "Port Ilvane Core North to Abbots Yard cabinet", "OL-1", 1, "RES-2001", "RES-2511"),
        ("RES-2541", "Abbots Yard cabinet, line terminal 1 to line terminal 2", "OL-1", 1, "RES-2511", "RES-2512"),
        ("RES-2542", "Abbots Yard cabinet, line terminal 2 to line terminal 3", "OL-1", 1, "RES-2512", "RES-2530"),
        ("RES-2543", "Abbots Yard cabinet, line terminal 3 to line terminal 4", "OL-1", 1, "RES-2530", "RES-2531"),
        ("RES-2544", "Abbots Yard cabinet, line terminal 4 to line terminal 5", "OL-1", 1, "RES-2531", "RES-2532"),
        ("RES-2545", "Port Ilvane Core South to Abbots Yard cabinet", "OL-1", 1, "RES-2003", "RES-2532"),
        ("RES-2546", "Port Ilvane Core North to Tallowby East Exchange", "OL-10", 10, "RES-2001", "RES-2520"),
        ("RES-2547", "Port Ilvane Core South to Tallowby East Exchange", "OL-10", 10, "RES-2003", "RES-2520"),
    ]
    out = {}
    for rid, name, model, capacity, a, b in rows:
        out[rid] = {"id": rid, "name": name, "role": "link", "model": MODELS[model], "model_code": model, "software_version": None,
                    "site_id": None, "attached_to": None, "is_link": True, "ends": [a, b], "capacity_gbps": capacity,
                    "administrativeState": "unlocked", "operationalState": "enabled", "usageState": "active"}
    return out


MOBILE_LINE_RECORD_ON = "RES-2003"   # the core router the record of a mobile line is kept on


def _added_services(today: date) -> dict:
    """Eight single lines. A home broadband line rests on its line terminal: its path names the terminal and nothing that
    was there before, so the figures of the older equipment do not move. Which port it is on is held in the port records,
    not here. A mobile line is not tied to one piece of equipment: its path is empty and resource_id names the core router
    its record is kept on. The inventory holds no customer on a single line: the customer and orders systems hold whose it is.
    in_service_since is None for a line that is designed and not yet in service."""
    # id, plan, state, terminal, days before the operator date since when it is in service
    rows = [
        ("SVC-3511", "Home Fibre 300", "active", "RES-2511", 259),
        ("SVC-3514", "Mobile Start", "designed", None, None),
        ("SVC-3518", "Home Fibre 1000", "designed", "RES-2512", None),
        ("SVC-3530", "Home Fibre 300", "active", "RES-2531", 292),
        ("SVC-3531", "Home Fibre 300", "active", "RES-2530", 179),
        ("SVC-3532", "Home Fibre 300", "active", "RES-2530", 418),
        ("SVC-3533", "Home Fibre 1000", "designed", "RES-2532", None),
        ("SVC-3534", "Home Fibre 300", "active", "RES-2531", 533),
    ]
    out = {}
    for sid, plan, state, terminal, days in rows:
        mobile = terminal is None
        out[sid] = {"id": sid, "name": (f"Mobile line: {plan}" if mobile else f"Home broadband line: {plan}, Abbots Yard cabinet"),
                    "kind": MOBILE_LINE if mobile else HOME_LINE, "state": state,
                    "customer_id": None, "customer_name": None, "contract_id": None,
                    "home_lines": 0 if mobile else 1, "mobile_lines": 1 if mobile else 0,
                    "path": [] if mobile else [terminal], "second_way_in": None,
                    "single_line": True, "plan_name": plan, "resource_id": MOBILE_LINE_RECORD_ON if mobile else terminal,
                    "in_service_since": d_ago(today, days) if days is not None else None}
    return out


def build_inventory(today: date) -> dict:
    from .seed_inventory_network import build_network   # the ports, what the network reports, and the records behind the rows
    from . import seed_inventory_serviceability as sv     # the business customers area: access sites, contract services, serviceability
    resources = {**_equipment(), **_links(), **_added_equipment(today), **_added_links(), **sv.added_resources()}
    from .seed_inventory_field import extend   # the sites, equipment and lines the service assurance and field area adds
    return extend({"inv_sites": {**_sites(), **sv.added_sites()}, "inv_resources": dict(sorted(resources.items())),
                   "inv_services": {**_services(), **_added_services(today), **sv.added_services()}, **build_network(today),
                   **sv.build_serviceability()}, today)


def counts(d: dict) -> dict:
    return {"sites": len(d["inv_sites"]),
            "pieces_of_equipment": sum(1 for r in d["inv_resources"].values() if not r["is_link"]),
            "links": sum(1 for r in d["inv_resources"].values() if r["is_link"]),
            "services": len(d["inv_services"]),
            "ports": len(d.get("inv_ports", {})),
            "reconciliation_findings_saved": sum(len(x.get("findings", [])) for x in d.get("inv_net_drafts", {}).values())}


# ------------------------------------------------------------------ what depends on what

def region_of(d: dict, resource_id: str) -> str | None:
    """The region of a piece of equipment is its site's. The region of a link is that of the end farther from the core."""
    r = d["inv_resources"].get(resource_id)
    if r is None:
        return None
    if not r["is_link"]:
        return d["inv_sites"][r["site_id"]]["region"]
    ends = [e for e in r["ends"] if e != CUSTOMER_PREMISES]
    far = ends[-1]
    return d["inv_sites"][d["inv_resources"][far]["site_id"]]["region"]


def sites_of(d: dict, resource_id: str) -> list[str]:
    """The site of a piece of equipment, or the sites at the two ends of a link."""
    r = d["inv_resources"][resource_id]
    if not r["is_link"]:
        return [r["site_id"]]
    return [d["inv_resources"][e]["site_id"] for e in r["ends"] if e != CUSTOMER_PREMISES]


def _neighbours(d: dict, without: str | None) -> dict:
    """Which equipment reaches which, leaving out one piece of equipment or one link."""
    res = d["inv_resources"]
    near = {rid: set() for rid, r in res.items() if not r["is_link"] and rid != without}
    for rid, r in res.items():
        if rid == without:
            continue
        if r["is_link"]:
            a, b = r["ends"]
            if a in near and b in near:
                near[a].add((b, rid))
                near[b].add((a, rid))
        elif r["attached_to"] and r["attached_to"] in near:
            near[rid].add((r["attached_to"], None))
            near[r["attached_to"]].add((rid, None))
    return near


def _route_to_core(d: dict, start: str, without: str | None) -> list[str] | None:
    """The shortest way from a piece of equipment to a core router, as equipment and link ids in order. None when there is none."""
    near = _neighbours(d, without)
    if start not in near:
        return None
    seen, queue = {start}, [(start, [start])]
    while queue:
        node, route = queue.pop(0)
        if node in CORE_ROUTERS:
            return route
        for other, link in sorted(near[node], key=lambda x: (x[0], x[1] or "")):
            if other not in seen:
                seen.add(other)
                queue.append((other, route + ([link] if link else []) + [other]))
    return None


def cut_off_by(d: dict, resource_id: str) -> list[str]:
    """Equipment and links that lose every way to the core when this one fails. The failed one itself is not listed."""
    res = d["inv_resources"]
    lost = [rid for rid, r in res.items()
            if not r["is_link"] and rid != resource_id and _route_to_core(d, rid, resource_id) is None]
    for rid, r in res.items():
        if r["is_link"] and rid != resource_id and any(e in lost for e in r["ends"]):
            lost.append(rid)
    return sorted(lost)


def service_on(d: dict, service: dict, resource_id: str) -> dict | None:
    """How one service stands if this equipment or link fails. None when the service does not rest on it."""
    second = service["second_way_in"]
    rests_on = list(service["path"]) + ([second["by_link"]] if second else [])
    if resource_id not in rests_on:
        return None
    path = service["path"]
    ways = []
    if resource_id != path[0]:
        route = _route_to_core(d, path[0], resource_id)
        if route:
            ways.append(route)
    if second and second["by_link"] != resource_id and second["joins"] != resource_id:
        route = _route_to_core(d, second["joins"], resource_id)
        if route:
            ways.append([second["by_link"]] + route)
    if resource_id == (second or {}).get("by_link"):
        return {"service_id": service["id"], "name": service["name"], "kind": service["kind"], "second_path": True,
                "second_path_through": path[1] if len(path) > 1 else path[0],
                "standing": f"has a second path through {path[1] if len(path) > 1 else path[0]}",
                "sentence": f"{service['id']} uses {resource_id} only as its second way in. Its first path does not pass through it."}
    if not ways:
        return {"service_id": service["id"], "name": service["name"], "kind": service["kind"], "second_path": False,
                "second_path_through": None, "standing": "no second path",
                "sentence": f"{service['id']} rests on {resource_id} and has no other way to the core."}
    best = ways[0]
    through = next((x for x in best if x not in path and d["inv_resources"][x]["is_link"]), None) or best[0]
    return {"service_id": service["id"], "name": service["name"], "kind": service["kind"], "second_path": True,
            "second_path_through": through, "standing": f"has a second path through {through}",
            "sentence": f"{service['id']} rests on {resource_id} and has a second path through {through}."}


def dependents(d: dict, resource_id: str) -> dict:
    """Everything that depends on one piece of equipment or one link, as figures. Used by every system."""
    services = [s for s in (service_on(d, svc, resource_id) for svc in d["inv_services"].values()) if s]
    by_id = d["inv_services"]
    business, home, mobile, home_cut, mobile_cut = [], 0, 0, 0, 0
    for s in services:
        svc = by_id[s["service_id"]]
        home += svc["home_lines"]
        mobile += svc["mobile_lines"]
        if not s["second_path"]:
            home_cut += svc["home_lines"]
            mobile_cut += svc["mobile_lines"]
        if svc["customer_id"]:
            business.append({"customer_id": svc["customer_id"], "customer_name": svc["customer_name"],
                             "service_id": svc["id"], "contract_id": svc["contract_id"], "standing": s["standing"]})
    lost = cut_off_by(d, resource_id)
    equipment_at: dict = {}
    for rid, r in d["inv_resources"].items():
        if not r["is_link"]:
            equipment_at.setdefault(r["site_id"], []).append(rid)
    # A site is lost when equipment at it is cut off and nothing at it still reaches the core.
    lost_sites = sorted(site for site, held in equipment_at.items()
                        if any(rid in lost for rid in held) and all(rid in lost or rid == resource_id for rid in held)
                        and resource_id not in held)
    no_second = [s["service_id"] for s in services if not s["second_path"]]
    with_second = [s["service_id"] for s in services if s["second_path"]]
    sentence = (f"Services that rest on {resource_id}: {len(services)}. With no second path: {len(no_second)}. "
                f"With a second path: {len(with_second)}. Services of business customers among them: {len(business)}. "
                f"Home lines carried: {home:,}. Mobile lines carried: {mobile:,}. "
                f"Other sites that lose every way to the core if it fails: {len(lost_sites)}"
                + (f" ({', '.join(lost_sites)})." if lost_sites else "."))
    if not services:
        sentence = f"No service rests on {resource_id}."
    return {
        "services_depending": services,
        "services_with_no_second_path": no_second,
        "services_with_a_second_path": with_second,
        "customers_depending": {"business_customers": business, "business_customer_count": len(business),
                                "home_lines": home, "mobile_lines": mobile,
                                "home_lines_with_no_second_path": home_cut, "mobile_lines_with_no_second_path": mobile_cut},
        "downstream_resources": lost,
        "downstream_sites": lost_sites,
        "sentence": sentence,
    }


def resource_view(d: dict, resource_id: str) -> dict:
    """One piece of equipment or one link, with its site, its region and its ends named. No dependency figures."""
    r = copy.deepcopy(d["inv_resources"][resource_id])
    r["region"] = region_of(d, resource_id)
    if r["is_link"]:
        r["ends_named"] = [e if e == CUSTOMER_PREMISES else f"{e} ({d['inv_resources'][e]['name']}, {d['inv_resources'][e]['role']})"
                           for e in r["ends"]]
        r["site_ids"] = sites_of(d, resource_id)
    else:
        r["site_name"] = d["inv_sites"][r["site_id"]]["name"]
    return r
