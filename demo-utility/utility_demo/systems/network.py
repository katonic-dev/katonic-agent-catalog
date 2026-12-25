"""Network: the network model. Substations, feeders, the devices on them, the transformers with the customers behind
each, the named usage points, the water supply zones and mains, and the gas pressure areas."""

from __future__ import annotations

from fastapi import Path

from ..common import Ctx, listing, make_subapp, not_found, reg
from ..seed_network import customers_behind, transformers_behind, upstream_path, usage_points_behind
from . import decisions
from . import network_connections
from . import network_water_balance

KEY = "network"
TITLE = "Network"
LINE = ("The network model: substations, 11 kV feeders and the devices on them, distribution transformers with the customers "
        "behind each, the named usage points, the water supply zones and mains, and the gas pressure areas.")

WORDS_NOTE = ("The names of things follow the common information model of IEC 61968 and 61970: substation, feeder, circuit "
              "breaker, recloser, fuse, switch, distribution transformer, usage point. The utility is not an implementation of "
              "that standard.")


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The network model of the simulated utility. It holds the electricity network from each zone substation down to the "
        "distribution transformers, with the number of customers behind each transformer; the usage points a case needs by name; "
        "the water supply zones with their mains; and the gas pressure areas with their governors. For a device it works out "
        "the path up to the substation, every transformer fed through it and the customers behind it, so that nobody has to "
        "count. The system saves two drafts, the check of a connection application (save_connection_check) and the loss review "
        "of a month's water balance (save_loss_review). It makes one change, the decision of a named connections engineer on an "
        "application (decide_connection_application). None of them changes the network model. " + WORDS_NOTE))
    st = ctx.store

    def d() -> dict:
        return st.data

    dev_p = Path(..., description="The device's id, for example TX-699 or REC-1999.")
    up_p = Path(..., description="The usage point's id, for example UP-4199.")

    def device_whole(dev: dict) -> dict:
        devices = d()["nw_devices"]
        behind = transformers_behind(d(), dev["id"])
        named = usage_points_behind(d(), dev["id"])
        return {**dev,
                "added_by_the_utility": {
                    "path_to_the_substation": upstream_path(d(), dev["id"]),
                    "transformers_fed_through_it": behind,
                    "customers_behind_it": customers_behind(d(), dev["id"]),
                    "life_support_usage_points_behind_it": [u["id"] for u in named if u["life_support_registered"]],
                    "named_usage_points_behind_it": [u["id"] for u in named],
                    "sentence": (f"{dev['id']} feeds {len(behind)} distribution transformer"
                                 f"{'' if len(behind) == 1 else 's'} with {customers_behind(d(), dev['id']):,} customers behind "
                                 f"{'it' if len(behind) == 1 else 'them'}." if not dev.get("normally_open") else
                                 f"{dev['id']} is a normally open switch and feeds nothing while it is open."),
                    "feeder": d()["nw_feeders"][dev["feeder_id"]],
                    "devices_directly_below": [i for i, x in devices.items() if x["upstream_device_id"] == dev["id"]],
                }}

    @reg(app, "get", "/feeders", "list_feeders", "List the feeders",
         "List every 11 kV feeder: its id, its name, its zone substation and its region, with the breaker at its head and the "
         "customers behind it as the system counts them. It reads only.")
    def list_feeders():
        out = []
        for f in d()["nw_feeders"].values():
            head = next(i for i, x in d()["nw_devices"].items() if x["feeder_id"] == f["id"] and x["upstream_device_id"] is None)
            out.append({**f, "breaker_id": head, "customers_behind_it": customers_behind(d(), head)})
        return listing(out, sentence=f"Feeders listed: {len(out)}.")

    @reg(app, "get", "/devices/{device_id}", "get_network_device", "Get one network device with what it feeds",
         "Read one device of the electricity network in one call: its id, its kind (circuit breaker, recloser, fuse, sectionalising "
         "switch, tie switch, distribution transformer), its feeder, its place and region, whether it is normally open, and for a "
         "transformer its rating and peak load in kVA and the customers behind it. Under added_by_the_utility: the path from the "
         "device up to the breaker at the substation, nearest first; every transformer fed through it; the customers behind it, "
         "the sum of the customers behind each of those transformers; the named usage points behind it and those registered for "
         "life support; and a sentence. A normally open switch feeds nothing. An id the system does not hold answers 404 with "
         "the id written out. It reads only.")
    def get_network_device(device_id: str = dev_p):
        dev = d()["nw_devices"].get(device_id.strip().upper())
        if dev is None:
            raise not_found("network device", device_id, "The network model holds no device with that id. Nothing else was looked up.")
        return device_whole(dev)

    @reg(app, "get", "/usage-points/{usage_point_id}", "get_usage_point", "Get one usage point",
         "Read one usage point: the premises, the service (electricity, water or gas), what it is connected to (a transformer, a "
         "water supply zone or a gas pressure area), whether the customer class is residential or business, the meter, whether "
         "it is registered for life support, and how the customer asked to be contacted. An id the system does not hold answers "
         "404 with the id written out. It reads only.")
    def get_usage_point(usage_point_id: str = up_p):
        u = d()["nw_usage_points"].get(usage_point_id.strip().upper())
        if u is None:
            raise not_found("usage point", usage_point_id, "The network model holds no usage point with that id. Nothing else was looked up.")
        return u

    @reg(app, "get", "/water-zones", "list_water_zones", "List the water supply zones and their mains",
         "List every water supply zone with its region and the number of properties in it, each with its mains: place, material, "
         "diameter in millimetres and the year laid. It reads only.")
    def list_water_zones():
        out = [{**z, "mains": [m for m in d()["nw_water_mains"].values() if m["zone_id"] == z["id"]]}
               for z in d()["nw_water_zones"].values()]
        return listing(out, sentence=f"Water supply zones listed: {len(out)}.")

    @reg(app, "get", "/gas-areas", "list_gas_areas", "List the gas pressure areas and their governors",
         "List every gas pressure area with its region, the number of properties in it and its governors. It reads only.")
    def list_gas_areas():
        out = [{**a, "governors": [g for g in d()["nw_gas_governors"].values() if g["area_id"] == a["id"]]}
               for a in d()["nw_gas_areas"].values()]
        return listing(out, sentence=f"Gas pressure areas listed: {len(out)}.")

    decisions.rules_read(app, ctx, KEY)
    network_connections.register(app, ctx)
    network_water_balance.register(app, ctx)
    return app
