"""Assets and work: the poles of the asset register, the crews with their skills, the materials with the stock at each
depot, and the work orders.

Transformers, switchgear, water mains and gas governors are held in the network model; the register adds the poles.
A work order names one asset by id, the crew, the skills the work needs, the materials, whether the work needs the
network made dead under a switching plan, and the outage it came from.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, long_date, long_time
from . import seed_assets_condition
from . import seed_assets_vegetation
from . import seed_assets_permits
from . import seed_assets_capital

DEPOTS = ("Port Ilvane", "Marlow Reach", "Tallowby")

CREWS = [  # id, name, depot, people, skills
    ("CRW-21", "Marlow Reach overhead lines crew", "Marlow Reach", 4, ["overhead lines", "high voltage switching"]),
    ("CRW-22", "Port Ilvane cable crew", "Port Ilvane", 3, ["cable jointing"]),
    ("CRW-23", "Marlow Reach switching crew", "Marlow Reach", 3, ["high voltage switching", "transformer fitting"]),
    ("CRW-24", "Marlow Reach water mains crew", "Marlow Reach", 4, ["water mains"]),
    ("CRW-25", "Port Ilvane gas crew", "Port Ilvane", 3, ["gas governors"]),
    ("CRW-26", "Tallowby line crew", "Tallowby", 4, ["overhead lines", "high voltage switching"]),
]

POLES = [  # id, feeder, the device it stands below, place, material, height m, year installed, condition
    ("PL-3301", "FDR-111", "REC-1111", "Quay Terrace", "wood", 11, 1992, "good"),
    ("PL-3302", "FDR-111", "REC-1111", "Chandlers Walk", "wood", 11, 1992, "fair"),
    ("PL-3303", "FDR-111", "FUS-1112", "Beacon Hill", "concrete", 12, 2008, "good"),
    ("PL-3304", "FDR-121", "REC-1211", "Mill Cross", "wood", 11, 1984, "fair"),
    ("PL-3305", "FDR-121", "FUS-1212", "Mill Cross Road", "wood", 11, 1984, "fair"),
    ("PL-3306", "FDR-121", "FUS-1212", "Kiln Street", "concrete", 12, 2013, "good"),
    ("PL-3307", "FDR-121", "FUS-1213", "Cooper's Yard", "wood", 11, 1987, "poor"),
    ("PL-3308", "FDR-121", "FUS-1213", "Cooper's Yard lane end", "wood", 11, 1987, "fair"),
    ("PL-3309", "FDR-131", "REC-1311", "Orchard Gate", "wood", 11, 1996, "good"),
    ("PL-3310", "FDR-131", "REC-1311", "Tallowby Down", "wood", 11, 1996, "good"),
    ("PL-3311", "FDR-131", "FUS-1312", "Brook End", "concrete", 12, 2004, "good"),
    ("PL-3312", "FDR-131", "FUS-1312", "Brook End bridge", "wood", 11, 1979, "fair"),
]

MATERIALS = [  # id, name, unit, stock at Port Ilvane, Marlow Reach, Tallowby
    ("MAT-11", "Timber cross-arm, 2.4 m", "each", 4, 6, 3),
    ("MAT-12", "11 kV pin insulator", "each", 30, 24, 18),
    ("MAT-13", "11 kV transformer bushing", "each", 2, 1, 0),
    ("MAT-14", "Repair clamp for 100 mm main", "each", 0, 0, 0),
    ("MAT-15", "Repair clamp for 150 mm main", "each", 2, 3, 1),
    ("MAT-16", "11 kV fuse link, 40 A", "each", 12, 9, 6),
    ("MAT-17", "Wood pole, 11 m", "each", 2, 2, 1),
    ("MAT-18", "Binding wire, 10 m coil", "coil", 15, 12, 10),
    ("MAT-19", "Bushing gasket set", "set", 3, 2, 1),
    ("MAT-20", "Governor regulator service kit", "kit", 2, 0, 0),
]


def _crews() -> dict:
    return {i: {"id": i, "name": n, "depot": dep, "people": ppl, "skills": list(sk)} for i, n, dep, ppl, sk in CREWS}


def _poles(today: date) -> dict:
    out = {}
    for k, (i, fdr, dev, place, material, height, year, cond) in enumerate(POLES):
        inspected = at(today, 120 + 9 * k, "10:00")
        out[i] = {"id": i, "kind": "pole", "feeder_id": fdr, "below_device_id": dev, "place": place, "material": material,
                  "height_m": height, "year_installed": year, "condition": cond, "last_inspected_on": inspected[:10],
                  "condition_note": f"Condition {cond} at the inspection of {long_date(inspected)}."}
    out["PL-3307"]["condition_note"] = (f"Condition poor at the inspection of {long_date(out['PL-3307']['last_inspected_on'])}: "
                                        "the cross-arm is split at the east end and a tree on the yard boundary overhangs the line.")
    return out


def _materials() -> dict:
    return {i: {"id": i, "name": n, "unit": u, "stock_by_depot": {"Port Ilvane": a, "Marlow Reach": b, "Tallowby": c}}
            for i, n, u, a, b, c in MATERIALS}


def make_work_order(today: date, wid: str, *, work: str, asset_id: str, crew_id: str, depot: str, skills: list[str],
                    materials: list[tuple[str, int]], needs_isolation: bool, status: str = "awaiting planning",
                    raised_days_ago: int = 1, raised_at: str = "09:00", raised_by: str = "the network planner",
                    outage_id: str | None = None, switching_plan_id: str | None = None, priority: str = "normal",
                    completed: tuple[int, str] | None = None, crew_note: str = "", **extra) -> dict:
    wo = {"id": wid, "status": status, "work": work, "asset_id": asset_id, "crew_id": crew_id, "depot": depot,
          "skills_needed": list(skills), "materials_needed": [{"material_id": m, "quantity": q} for m, q in materials],
          "needs_isolation": needs_isolation, "outage_id": outage_id, "switching_plan_id": switching_plan_id,
          "priority": priority, "raised_at": at(today, raised_days_ago, raised_at), "raised_by": raised_by,
          "completed_at": at(today, *completed) if completed else None, "crew_note": crew_note}
    wo.update(extra)
    return wo


def _work_orders(today: date) -> dict:
    wos = {}

    def add(wid, **kw):
        wos[wid] = make_work_order(today, wid, **kw)

    add("WO-9001", work="Replace the split cross-arm and clear the overhanging tree at pole PL-3307, Cooper's Yard",
        asset_id="PL-3307", crew_id="CRW-21", depot="Marlow Reach", skills=["overhead lines"],
        materials=[("MAT-11", 1), ("MAT-12", 3), ("MAT-18", 1)], needs_isolation=True, outage_id="OUT-7004",
        raised_days_ago=3, raised_at="20:15", raised_by="the control room engineer", priority="high")
    add("WO-9002", work="Replace the cracked 11 kV bushing of distribution transformer TX-641, Saltings Road",
        asset_id="TX-641", crew_id="CRW-22", depot="Port Ilvane", skills=["transformer fitting"],
        materials=[("MAT-13", 1), ("MAT-19", 1)], needs_isolation=True, switching_plan_id="SWP-8002", raised_days_ago=6)
    add("WO-9003", work="Fit a repair clamp on the burst cast iron main WM-804 under Kiln Street",
        asset_id="WM-804", crew_id="CRW-24", depot="Marlow Reach", skills=["water mains"], materials=[("MAT-14", 1)],
        needs_isolation=False, outage_id="OUT-7006", raised_days_ago=0, raised_at="06:40",
        raised_by="the water network controller", priority="emergency")
    add("WO-9004", work="Inspect and tag pole PL-3399 at Tallowby Down, reported leaning",
        asset_id="PL-3399", crew_id="CRW-26", depot="Tallowby", skills=["overhead lines"],
        materials=[], needs_isolation=False, raised_days_ago=2, raised_by="a customer report")
    add("WO-9005", work="Thermal survey of fuse FUS-1312 and its connections, Brook End, from the ground",
        asset_id="FUS-1312", crew_id="CRW-26", depot="Tallowby", skills=["overhead lines"],
        materials=[], needs_isolation=False, raised_days_ago=4)
    # earlier work orders, done
    add("WO-9011", work="Pole inspection and climb test at PL-3307, Cooper's Yard", asset_id="PL-3307", crew_id="CRW-21",
        depot="Marlow Reach", skills=["overhead lines"], materials=[], needs_isolation=False, status="completed",
        raised_days_ago=430, completed=(410, "11:30"), crew_note="Cross-arm weathered at the east end. Re-inspect within the year.")
    add("WO-9012", work="Vegetation clearance around the line at PL-3307, Cooper's Yard", asset_id="PL-3307", crew_id="CRW-21",
        depot="Marlow Reach", skills=["overhead lines"], materials=[], needs_isolation=True, status="completed",
        raised_days_ago=175, completed=(160, "14:10"), crew_note="Branches cut back from the boundary tree. Regrowth expected.")
    add("WO-9010", work="Meter exchange at UP-4116, 11 Brook End: meter MTR-5116 removed and meter MTR-5199 fitted",
        asset_id="MTR-5116", crew_id="CRW-26", depot="Tallowby", skills=[], materials=[],
        needs_isolation=False, status="completed", raised_days_ago=24, completed=(20, "13:40"),
        usage_point_id="UP-4116", meter_removed="MTR-5116", meter_fitted="MTR-5199",
        crew_note="Old meter MTR-5116 removed with its display blank. New meter MTR-5199 fitted and sealed.")
    return wos


def build_assets(today: date) -> dict:
    return {"am_assets": _poles(today), "am_crews": _crews(), "am_materials": _materials(), "am_work_orders": _work_orders(today),
            **seed_assets_condition.build_assets_condition(today),
            **seed_assets_vegetation.build_assets_vegetation(today),
            **seed_assets_permits.build_assets_permits(today),
            **seed_assets_capital.build_assets_capital(today)}


def counts(d: dict) -> dict:
    wos = d.get("am_work_orders", {}).values()
    return {"poles in the asset register": len(d.get("am_assets", {})),
            "work orders awaiting planning": sum(1 for w in wos if w.get("status") == "awaiting planning"),
            **seed_assets_condition.counts(d), **seed_assets_vegetation.counts(d), **seed_assets_permits.counts(d), **seed_assets_capital.counts(d)}


# ------------------------------------------------------------------ arrivals

_TEMPLATES = [  # work, asset, crew, depot, skills, materials, needs isolation
    ("Pole inspection and climb test at PL-3302, Chandlers Walk", "PL-3302", "CRW-21", "Marlow Reach", ["overhead lines"], [],
     False),
    ("Oil sample and breather check of distribution transformer TX-652, Tallowby Down", "TX-652", "CRW-26", "Tallowby",
     ["high voltage switching"], [], False),
    ("Replace a 150 mm repair clamp on water main WM-805, Brook End", "WM-805", "CRW-24", "Marlow Reach", ["water mains"],
     [("MAT-15", 1)], False),
]


def _new_work_order(store, n: int) -> tuple[str, str]:
    today = store.settings.utility_today
    work, asset, crew, depot, skills, materials, iso = _TEMPLATES[n % len(_TEMPLATES)]
    wos = store.data.setdefault("am_work_orders", {})
    wid = store.next_free("work_order", 9051, wos, lambda k: f"WO-{k}")
    wos[wid] = make_work_order(today, wid, work=work, asset_id=asset, crew_id=crew, depot=depot, skills=skills,
                               materials=materials, needs_isolation=iso, raised_days_ago=0, raised_at="08:30")
    return wid, f"A new work order arrived: {wid}, {work}, raised {long_time(wos[wid]['raised_at'])}, for crew {crew}."


def _material_delivery(store, n: int) -> tuple[str, str]:
    """One repair clamp for a 100 mm main at the Marlow Reach depot, the material WO-9003 is short of."""
    depot, quantity = "Marlow Reach", 1
    m = store.data["am_materials"]["MAT-14"]
    held = m.setdefault("deliveries", [])
    did = store.next_free("material_delivery", 4401, {x["id"] for x in held}, lambda k: f"DLV-{k}")
    held.append({"id": did, "depot": depot, "quantity": quantity, "received_on": store.settings.utility_today.isoformat()})
    m["stock_by_depot"][depot] += quantity
    return did, (f"A delivery arrived: {did}, {quantity} of {m['id']} {m['name']} at the {depot} depot, received on "
                 f"{long_date(held[-1]['received_on'])}. The depot has {m['stock_by_depot'][depot]} in stock.")


EVENTS = {"work-order": _new_work_order, "material-delivery": _material_delivery, **seed_assets_condition.EVENTS}
