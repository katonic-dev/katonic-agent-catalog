"""Inventory, part: serviceability by address, which the business customers area adds."""

from __future__ import annotations

from fastapi import HTTPException, Query

from ..common import Ctx, reg
from ..seed_inventory_serviceability import SERVICES, SPEED_SERVICES, serviceability, service_named, speed_mbps


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/serviceability", "check_serviceability", "Check whether a business service can be delivered at an address",
         "Check one address for one service of the business price list (Business Internet, Site Connect or Voice Lines), and "
         "optionally for a speed. The inventory matches the address on its number, its street and its town: capital letters, "
         "commas and spacing do not matter, and the country's name at the end may be left out. Where the inventory holds the "
         "address, the answer gives: found true; record_id (an ADR- id) and the address as held; access (fibre or fixed "
         "wireless); top_speed in words and top_speed_mbps; lead_time_working_days; second_path (yes or no); the access site "
         "that serves it by id and name (SIT-160 to SIT-164); whether the service can be delivered there; and, where a speed "
         "was given, speed_within_top_speed. A speed exactly at the top speed is within it. standing is confirmed, or speed "
         "above what the address takes when the speed asked is above the top speed. Where the inventory does not hold the "
         "address, the answer is 200 with found false, standing address not found, the address exactly as it was given, and "
         "every other field empty. The inventory never gives a nearby address, another speed or a lead time in place of the "
         "one asked for. A sentence gives the answer in words. Reads only: it changes nothing.")
    def check_serviceability(
            address: str = Query(..., description="The address as the customer gave it, for example 12 Creamery Lane, Port Ilvane."),
            service: str = Query(..., description="Business Internet, Site Connect or Voice Lines."),
            speed: str = Query("", description="The speed asked, for example 500 Mbps or 1 Gbps. Leave empty to ask about the "
                                               "service alone. Voice Lines have no speed.")):
        if not address.strip():
            raise HTTPException(422, "An address is needed. Nothing was looked up.")
        named = service_named(service)
        if named is None:
            raise HTTPException(422, f"The price list has no service named {service.strip() or 'with no name'}. The services are "
                                     f"{', '.join(SERVICES)}. Nothing was looked up.")
        if speed.strip() and named in SPEED_SERVICES and speed_mbps(speed) is None:
            raise HTTPException(422, f"'{speed.strip()}' is not a speed in Mbps or Gbps. Nothing was looked up.")
        return {"operator_date": ctx.settings.operator_today.isoformat(),
                **serviceability(st.data, address.strip(), named, speed.strip() or None)}
