"""Seed of the terminal, part 3: the berth and yard plans PLAN-<date>, each the snapshot built at 05:30 on its date and
covering 06:00 that day to 06:00 two days later; the engineering records of reefer plugs out of service; the plan rules
PL-1 to PL-5.

A plan holds the calls that stood in it with their windows and the cranes it assigned, the TEU held in each yard block at
05:30, the reefer containers on plug and those due with the call that brings them, and the dangerous goods containers in the
yard at 05:30 with their slots. A later change to a call or a block is not in it.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from .seed_common import at

PLAN_RULES = [
    ("PL-1", "A berth holds one call at a time. Two calls on the same berth overlap when one starts before the other ends; a call "
             "that starts at the hour another ends does not overlap. The system gives the overlap in hours."),
    ("PL-2", "In no hour do the cranes assigned across all calls exceed the terminal's 10 quay cranes. Exactly 10 meets the rule."),
    ("PL-3", "A yard block whose occupancy (TEU held over capacity, in percent to one decimal) is 85.0% or more is named. A block "
             "at exactly 85.0% is named."),
    ("PL-4", "The reefer containers on plug plus those due in the 48 hours are at most the plugs in service in the reefer blocks. "
             "Equal meets the rule."),
    ("PL-5", "In the dangerous goods blocks, each container stands at least the class table's distance from every container of "
             "a class the table names for it, by the system's distance. Exactly the distance meets the rule. A class the table "
             "does not hold: the rules hold nothing for it."),
]
THRESHOLD = 85.0

# days before the operator date -> the calls in the plan with the cranes it assigned, TEU held per block, reefers
PLANS = {
    0: dict(calls=[("VC-5120", 3), ("VC-5121", 4), ("VC-5122", 3), ("VC-5110", 2), ("VC-5102", 2), ("VC-5123", 2),
                   ("VC-5124", 3), ("VC-5125", 2), ("VC-5126", 1), ("VC-5127", 1)],
            teu={"BLK-A1": 352, "BLK-A2": 340, "BLK-B1": 338, "BLK-B2": 250, "BLK-C1": 200, "BLK-C2": 90, "BLK-D1": 48,
                 "BLK-D2": 66, "BLK-E1": 480, "BLK-F1": 20},
            on_plug=150, due=[("VC-5121", 14), ("VC-5124", 8)]),
    1: dict(calls=[("VC-5133", 4), ("VC-5132", 3), ("VC-5120", 2), ("VC-5126", 1), ("VC-5123", 2), ("VC-5110", 2),
                   ("VC-5125", 2), ("VC-5121", 2)],
            teu={"BLK-A1": 330, "BLK-A2": 300, "BLK-B1": 310, "BLK-B2": 260, "BLK-C1": 190, "BLK-C2": 85, "BLK-D1": 50,
                 "BLK-D2": 40, "BLK-E1": 549, "BLK-F1": 18},
            on_plug=150, due=[("VC-5120", 15), ("VC-5121", 10)]),
    2: dict(calls=[("VC-5131", 3), ("VC-5133", 4), ("VC-5132", 3), ("VC-5120", 3)],
            teu={"BLK-A1": 320, "BLK-A2": 296, "BLK-B1": 300, "BLK-B2": 240, "BLK-C1": 185, "BLK-C2": 80, "BLK-D1": 45,
                 "BLK-D2": 40, "BLK-E1": 504, "BLK-F1": 16},
            on_plug=148, due=[("VC-5132", 9), ("VC-5120", 7)]),
    3: dict(calls=[("VC-5130", 4), ("VC-5131", 3), ("VC-5133", 1)],
            teu={"BLK-A1": 320, "BLK-A2": 310, "BLK-B1": 290, "BLK-B2": 230, "BLK-C1": 180, "BLK-C2": 78, "BLK-D1": 44,
                 "BLK-D2": 38, "BLK-E1": 540, "BLK-F1": 15},
            on_plug=145, due=[("VC-5131", 12), ("VC-5133", 8)]),
    4: dict(calls=[("VC-5130", 4), ("VC-5131", 3), ("VC-5133", 2)],
            teu={"BLK-A1": 330, "BLK-A2": 336, "BLK-B1": 300, "BLK-B2": 220, "BLK-C1": 175, "BLK-C2": 75, "BLK-D1": 40,
                 "BLK-D2": 36, "BLK-E1": 480, "BLK-F1": 14},
            on_plug=140, due=[("VC-5130", 10), ("VC-5131", 8)]),
}


def plan_id(day_iso: str) -> str:
    return f"PLAN-{day_iso[:10]}"


def in_yard_at(container: dict, when: str) -> bool:
    """A container is in the yard at a time when it was discharged or gated in by then and had not gone out by then."""
    events = container.get("events", [])
    came = [e["at"] for e in events if e.get("event") in ("discharged", "gated in")]
    went = [e["at"] for e in events if e.get("event") in ("gate out", "loaded")]
    return bool(came) and min(came) <= when and not any(w <= when for w in went)


def build_plans(today: date, data: dict) -> dict:
    calls = data.get("tm_vessel_calls", {})
    containers = data.get("tm_containers", {})
    plans = {}
    for n, p in PLANS.items():
        day = at(today, n, "06:00")
        built = at(today, n, "05:30")
        until = (datetime.fromisoformat(day) + timedelta(days=2)).isoformat(timespec="minutes")
        pid = plan_id(day)
        plans[pid] = {
            "id": pid, "plan_date": day[:10], "built_at": built, "covers_from": day, "covers_to": until,
            "calls": [{"call_id": cid, "vessel_id": calls[cid]["vessel_id"], "berth_id": calls[cid]["berth_id"],
                       "start": calls[cid]["estimated_arrival"], "end": calls[cid]["estimated_departure"], "cranes": cranes}
                      for cid, cranes in p["calls"]],
            "blocks": [{"block_id": bid, "teu_held": teu} for bid, teu in p["teu"].items()],
            "reefers": {"on_plug": p["on_plug"], "due": [{"call_id": cid, "count": k} for cid, k in p["due"]]},
            "dangerous_goods_in_yard": [
                {"container": c["id"], "class": c["dangerous_goods"]["class"], "declaration_id": c["dangerous_goods"]["declaration_id"],
                 "block_id": c["yard"]["block_id"], "slot": c["yard"]["slot"], "position_m": c["yard"]["position_m"]}
                for c in containers.values() if c.get("dangerous_goods") and c.get("yard") and in_yard_at(c, built)],
        }
    return {
        "tm_plans": plans,
        "tm_engineering_records": {"ENG-3001": {
            "id": "ENG-3001", "at": at(today, 0, "05:40"), "block_id": "BLK-C2", "plugs_out_of_service": 12,
            "words": "12 reefer plugs of BLK-C2 out of service after a fault on the block's power supply; the electrician's "
                     "repair is booked."}},
        "tm_plan_rules": {rid: {"id": rid, "text": text} for rid, text in PLAN_RULES},
    }
