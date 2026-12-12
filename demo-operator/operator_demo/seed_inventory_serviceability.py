"""Seed data for the part of the inventory the business customers area adds: five access sites, the equipment and links
at them, the five services of the business contracts, and serviceability by address.

The five access sites SIT-160 to SIT-164 serve the addresses a business customer may ask a quote for. Each has one piece
of equipment with a link of its own to each core router, as the orders area did for its additions, and no link to
anything that was there before. A service of a contract rests on the equipment of its site and names nothing that was
there before. So nothing that was there before depends on anything added here, and no figure of the older equipment moves.

Serviceability is a record for each address the inventory knows: by which access the address is served (fibre or fixed
wireless), the top speed, the lead time in working days, whether the address has a second path, and the access site
that serves it. An address the inventory does not hold is "address not found". The inventory never gives a nearby
address in place of the one asked for: on purpose it holds 4 Quarry Lane in Tallowby, and not a Quarry Lane in Dunmere.
"""

from __future__ import annotations

from .seed_inventory import MODELS

FIBRE, FIXED_WIRELESS = "fibre", "fixed wireless"
CONFIRMED, SPEED_ABOVE, NOT_FOUND = "confirmed", "speed above what the address takes", "address not found"
SERVICES = ("Business Internet", "Site Connect", "Voice Lines")
SPEED_SERVICES = ("Business Internet", "Site Connect")   # Voice Lines are sold in blocks of channels and have no speed


def speed_words(mbps: int | None) -> str:
    """1000 as 1 Gbps, 300 as 300 Mbps."""
    if mbps is None:
        return "no speed"
    return f"{mbps // 1000} Gbps" if mbps >= 1000 and mbps % 1000 == 0 else f"{mbps} Mbps"


def speed_mbps(text) -> int | None:
    """'1 Gbps' as 1000, '500 Mbps' as 500, '10Gbps' as 10000. None when the text gives no speed in those words."""
    if text is None:
        return None
    if isinstance(text, (int, float)):
        return int(text)
    words = "".join(c if c.isalnum() or c == "." else " " for c in str(text).lower()).replace("gbps", " gbps").replace("mbps", " mbps").split()
    for i, word in enumerate(words[:-1]):
        try:
            figure = float(word)
        except ValueError:
            continue
        if words[i + 1] == "gbps":
            return int(round(figure * 1000))
        if words[i + 1] == "mbps":
            return int(round(figure))
    return None


def address_key(text: str) -> tuple:
    """An address as the inventory matches it: its words, with capital letters, commas and spacing left aside, and the name
    of the country at the end left out. The number, the street and the town must all be the same."""
    words = "".join(c.lower() if c.isalnum() else " " for c in str(text or "")).split()
    if words and words[-1] == "meridia":
        words = words[:-1]
    return tuple(words)


def service_named(text: str) -> str | None:
    """A service of the price list by its name, with capital letters and spacing left aside."""
    want = " ".join(str(text or "").lower().split())
    return next((s for s in SERVICES if s.lower() == want), None)


def _sites() -> dict:
    rows = [
        ("SIT-160", "Creamery Lane cabinet", "Port Ilvane", "access site (fibre cabinet)", "Creamery Lane at Dock Road, Port Ilvane"),
        ("SIT-161", "Mill Race cabinet", "Marlow Reach", "access site (fibre cabinet)", "Mill Race at Inkwell Street, Marlow Reach"),
        ("SIT-162", "Granary Road cabinet", "Tallowby", "access site (fibre cabinet)", "Granary Road at Wagon Way, Tallowby"),
        ("SIT-163", "Moor Lane radio site", "Tallowby", "access site (radio site)", "Moor Lane Top, Tallowby"),
        ("SIT-164", "Science Park access node", "Marlow Reach", "access site (fibre cabinet)", "Science Park Gate, Marlow Reach"),
    ]
    return {sid: {"id": sid, "name": name, "region": region, "kind": kind, "address": f"{address}, Meridia", "power": "mains with battery"}
            for sid, name, region, kind, address in rows}


def _equipment() -> dict:
    rows = [
        ("RES-2560", "CRL-ACC-01", "access switch", "AS-2", "4.0.7", "SIT-160"),
        ("RES-2561", "MLR-ACC-01", "access switch", "AS-2", "4.0.7", "SIT-161"),
        ("RES-2562", "GRR-ACC-01", "access switch", "AS-2", "4.0.7", "SIT-162"),
        ("RES-2563", "MRL-RAD-01", "radio unit", "RU-7", "2.8.3", "SIT-163"),
        ("RES-2564", "SCP-ACC-01", "access switch", "AS-2", "4.0.7", "SIT-164"),
    ]
    return {rid: {"id": rid, "name": name, "role": role, "model": MODELS[model], "model_code": model, "software_version": version,
                  "site_id": site, "attached_to": None, "is_link": False, "ends": None, "capacity_gbps": None,
                  "administrativeState": "unlocked", "operationalState": "enabled", "usageState": "active"}
            for rid, name, role, model, version, site in rows}


def _links() -> dict:
    """Each added piece of equipment has one link to each core router and no other link."""
    rows = [
        ("RES-2570", "Port Ilvane Core North to Creamery Lane cabinet", "OL-1", 1, "RES-2001", "RES-2560"),
        ("RES-2571", "Port Ilvane Core South to Creamery Lane cabinet", "OL-1", 1, "RES-2003", "RES-2560"),
        ("RES-2572", "Port Ilvane Core North to Mill Race cabinet", "OL-1", 1, "RES-2001", "RES-2561"),
        ("RES-2573", "Port Ilvane Core South to Mill Race cabinet", "OL-1", 1, "RES-2003", "RES-2561"),
        ("RES-2574", "Port Ilvane Core North to Granary Road cabinet", "OL-1", 1, "RES-2001", "RES-2562"),
        ("RES-2575", "Port Ilvane Core South to Granary Road cabinet", "OL-1", 1, "RES-2003", "RES-2562"),
        ("RES-2576", "Port Ilvane Core North to Moor Lane radio site", "OL-1", 1, "RES-2001", "RES-2563"),
        ("RES-2577", "Port Ilvane Core South to Moor Lane radio site", "OL-1", 1, "RES-2003", "RES-2563"),
        ("RES-2578", "Port Ilvane Core North to Science Park access node", "OL-10", 10, "RES-2001", "RES-2564"),
        ("RES-2579", "Port Ilvane Core South to Science Park access node", "OL-10", 10, "RES-2003", "RES-2564"),
    ]
    return {rid: {"id": rid, "name": name, "role": "link", "model": MODELS[model], "model_code": model, "software_version": None,
                  "site_id": None, "attached_to": None, "is_link": True, "ends": [a, b], "capacity_gbps": capacity,
                  "administrativeState": "unlocked", "operationalState": "enabled", "usageState": "active"}
            for rid, name, model, capacity, a, b in rows}


def _services() -> dict:
    """One service for each contract of the business customers area. Its path names the equipment of its access site alone."""
    B_S2S, B_NET = "business site-to-site connection", "business internet access"
    rows = [
        ("SVC-3550", "Marlow Reach Cold Chain: internet access", B_NET, "CUS-1076", "Marlow Reach Cold Chain", "CTR-4801", "RES-2561"),
        ("SVC-3551", "Wexcombe Timber: sawmill to sales office", B_S2S, "CUS-1077", "Wexcombe Timber", "CTR-4802", "RES-2562"),
        ("SVC-3552", "Tallowby Grain Exchange: internet access", B_NET, "CUS-1078", "Tallowby Grain Exchange", "CTR-4803", "RES-2562"),
        ("SVC-3553", "Ilvane Port Logistics: depot to head office", B_S2S, "CUS-1079", "Ilvane Port Logistics", "CTR-4804", "RES-2560"),
        ("SVC-3554", "Pellmoor Dairies: internet access", B_NET, "CUS-1069", "Pellmoor Dairies", "CTR-4805", "RES-2560"),
        ("SVC-3555", "Harrowgate Print Works: internet access", B_NET, "CUS-1070", "Harrowgate Print Works", "CTR-4806", "RES-2561"),
        ("SVC-3556", "Tessaly and Vane Solicitors: internet access", B_NET, "CUS-1071", "Tessaly and Vane Solicitors", "CTR-4807", "RES-2561"),
        ("SVC-3557", "Ostler and Wray Laboratories: internet access", B_NET, "CUS-1073", "Ostler and Wray Laboratories", "CTR-4808", "RES-2560"),
        ("SVC-3558", "Fennimore Cold Storage: internet access", B_NET, "CUS-1074", "Fennimore Cold Storage", "CTR-4809", "RES-2560"),
        ("SVC-3559", "Halewood Brewing: internet access", B_NET, "CUS-1075", "Halewood Brewing", "CTR-4810", "RES-2561"),
    ]
    return {sid: {"id": sid, "name": name, "kind": kind, "state": "active", "customer_id": cus, "customer_name": cus_name,
                  "contract_id": contract, "home_lines": 0, "mobile_lines": 0, "path": [resource], "second_way_in": None}
            for sid, name, kind, cus, cus_name, contract, resource in rows}


def _serviceability() -> dict:
    # id, address, access, top speed in Mbit/s, lead time in working days, second path, access site
    rows = [
        ("ADR-6101", "12 Creamery Lane, Port Ilvane", FIBRE, 1000, 20, False, "SIT-160"),
        ("ADR-6102", "3 Mill Race, Marlow Reach", FIBRE, 1000, 20, False, "SIT-161"),
        ("ADR-6103", "40 Granary Road, Tallowby", FIBRE, 1000, 30, False, "SIT-162"),
        ("ADR-6104", "8 Inkwell Street, Marlow Reach", FIBRE, 1000, 20, False, "SIT-161"),
        ("ADR-6105", "2 Moor Lane, Tallowby", FIXED_WIRELESS, 300, 10, False, "SIT-163"),
        ("ADR-6106", "21 Chancery Row, Port Ilvane", FIBRE, 1000, 20, False, "SIT-160"),
        ("ADR-6107", "5 Dock Road, Port Ilvane", FIBRE, 1000, 20, False, "SIT-160"),
        ("ADR-6108", "17 Wagon Way, Tallowby", FIBRE, 1000, 20, False, "SIT-162"),
        ("ADR-6109", "1 Science Park, Marlow Reach", FIBRE, 10000, 30, True, "SIT-164"),
        ("ADR-6110", "30 Icehouse Lane, Port Ilvane", FIBRE, 1000, 20, False, "SIT-160"),
        ("ADR-6111", "6 Frost Street, Marlow Reach", FIBRE, 1000, 20, False, "SIT-161"),
        ("ADR-6112", "2 Malt Street, Marlow Reach", FIBRE, 1000, 20, False, "SIT-161"),
        ("ADR-6113", "9 Tannery Row, Marlow Reach", FIBRE, 1000, 20, False, "SIT-161"),
        # plain records around the cases: a Quarry Lane in another town than the one asked for, and one more address
        ("ADR-6114", "4 Quarry Lane, Tallowby", FIBRE, 1000, 20, False, "SIT-162"),
        ("ADR-6115", "11 Harbour Parade, Port Ilvane", FIBRE, 1000, 20, False, "SIT-160"),
        ("ADR-6116", "7 Moor Lane, Tallowby", FIXED_WIRELESS, 300, 10, False, "SIT-163"),
        # the addresses of the requirements that arrived as documents, REQ-4608 to REQ-4612
        ("ADR-6117", "14 Sawmill Road, Tallowby", FIXED_WIRELESS, 300, 10, False, "SIT-163"),
        ("ADR-6118", "3 Market Square, Port Ilvane", FIBRE, 1000, 20, False, "SIT-160"),
        ("ADR-6119", "5 Corn Street, Tallowby", FIBRE, 1000, 20, False, "SIT-162"),
        ("ADR-6120", "22 Granary Road, Tallowby", FIBRE, 1000, 30, False, "SIT-162"),
        ("ADR-6121", "8 Barley Lane, Tallowby", FIBRE, 1000, 20, False, "SIT-162"),
        ("ADR-6122", "9 Quay Street, Port Ilvane", FIBRE, 1000, 20, False, "SIT-160"),
        ("ADR-6123", "12 Frost Street, Marlow Reach", FIBRE, 1000, 20, False, "SIT-161"),
        ("ADR-6124", "4 Frost Street, Marlow Reach", FIBRE, 1000, 20, False, "SIT-161"),
        ("ADR-6125", "19 Ferry Road, Marlow Reach", FIBRE, 1000, 20, False, "SIT-161"),
    ]
    return {rid: {"id": rid, "address": f"{address}, Meridia", "access": access, "top_speed_mbps": top, "top_speed": speed_words(top),
                  "lead_time_working_days": lead, "second_path": second, "access_site_id": site,
                  "services_offered": list(SERVICES)}
            for rid, address, access, top, lead, second, site in rows}


def build_serviceability() -> dict:
    """The record set of serviceability by address. The sites, equipment, links and services are given to the inventory's
    own record sets by build_inventory."""
    return {"inv_serviceability": _serviceability()}


def added_sites() -> dict:
    return _sites()


def added_resources() -> dict:
    return {**_equipment(), **_links()}


def added_services() -> dict:
    return _services()


def serviceability(d: dict, address: str, service: str, speed=None) -> dict:
    """Whether a service can be delivered at an address, and at the speed asked where one is given. One record of the
    inventory, or the words "address not found" with the address as it was given. Never a nearby address."""
    records = d.get("inv_serviceability", {})
    sites = d.get("inv_sites", {})
    named = service_named(service) or service
    asked_mbps = speed_mbps(speed) if named in SPEED_SERVICES else None
    asked_words = speed_words(asked_mbps) if asked_mbps else None
    want = address_key(address)
    record = next((r for r in records.values() if address_key(r["address"]) == want), None) if want else None
    base = {"address_as_given": address, "service": named, "speed_asked": asked_words, "speed_asked_mbps": asked_mbps}
    if record is None:
        return {**base, "found": False, "record_id": None, "address_held": None, "access": None, "top_speed": None,
                "top_speed_mbps": None, "lead_time_working_days": None, "second_path": None, "access_site_id": None,
                "access_site_name": None, "can_be_delivered": None, "speed_within_top_speed": None, "confirmed": False,
                "standing": NOT_FOUND,
                "sentence": (f"Address not found: the inventory holds no serviceability record for \"{address}\". It gives no other "
                             "address in its place, and no access, speed or lead time.")}
    site = sites.get(record["access_site_id"], {})
    within = None if asked_mbps is None else asked_mbps <= record["top_speed_mbps"]
    deliverable = named in record["services_offered"]
    confirmed = deliverable and within is not False
    lead = f"The lead time is {record['lead_time_working_days']} working days."
    second = "The address has a second path." if record["second_path"] else "The address has no second path."
    served = (f"{record['address']} ({record['id']}) is served by {record['access']} from {record['access_site_id']} "
              f"({site.get('name', 'not in the inventory')}), with a top speed of {record['top_speed']}.")
    if not deliverable:
        standing, tail = "not offered at the address", f"{named} is not offered at the address."
    elif within is False:
        standing = SPEED_ABOVE
        tail = (f"The speed asked, {asked_words}, is above the top speed of {record['top_speed']}: {named} at {asked_words} cannot "
                "be confirmed at this address. The inventory names no other speed in its place.")
    elif within is True:
        standing = CONFIRMED
        tail = f"{named} at {asked_words} is within the top speed and is confirmed. A speed exactly at the top speed is within it."
    else:
        standing = CONFIRMED
        tail = f"{named} can be delivered at the address."
    return {**base, "found": True, "record_id": record["id"], "address_held": record["address"], "access": record["access"],
            "top_speed": record["top_speed"], "top_speed_mbps": record["top_speed_mbps"],
            "lead_time_working_days": record["lead_time_working_days"], "second_path": record["second_path"],
            "access_site_id": record["access_site_id"], "access_site_name": site.get("name"), "can_be_delivered": deliverable,
            "speed_within_top_speed": within, "confirmed": confirmed, "standing": standing,
            "sentence": f"{served} {tail} {lead} {second}"}
