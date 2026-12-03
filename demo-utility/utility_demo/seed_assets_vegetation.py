"""Assets, part 3: vegetation patrols of the overhead lines, the span inspections they hold, the tree faults recorded on
each span, and the vegetation rules VG-1 to VG-6.

A patrol walks the spans of one 11 kV feeder and measures, for each span, the clearance between the nearest vegetation
and the conductor in metres. A tree fault is a fault the control room put down to vegetation on that span. The system
ranks the spans for cutting under the rules: the band each span falls in, then the tree faults of the last 24 months,
then the clearance. Nothing here raises a work order or books a cutting crew.

People named here are simulated and appear only where a record needs a name (the patroller).
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [  # id, title, the standing it gives, what is checked
    ("VG-1", "Vegetation touching or within 0.5 m of the conductor", "priority 1",
     "A clearance of 0.5 m or less, whatever the fault history."),
    ("VG-2", "Under 1.5 m, with a tree fault in the last 24 months", "priority 1",
     "A clearance over 0.5 m and under 1.5 m, and at least one tree fault on the span in the 24 months to the utility date."),
    ("VG-3", "Under 1.5 m, with no tree fault in the last 24 months", "priority 2",
     "A clearance over 0.5 m and under 1.5 m, and no tree fault on the span in the 24 months to the utility date. A fault "
     "before the 24 months is listed and does not count."),
    ("VG-4", "From 1.5 m to under 3.0 m", "priority 3",
     "A clearance of 1.5 m or more and under 3.0 m. A tree fault does not lift a span of this band."),
    ("VG-5", "3.0 m or more", "no cut needed", "A clearance of 3.0 m or more."),
    ("VG-6", "Clearance not measured", "cannot be told",
     "The patrol holds no clearance for the span, so its band cannot be told. The span is measured before it is ranked."),
]

PATROLLER = "Ivo Brannock, vegetation patroller"


def _span(sid, place, clearance, species, customers, reason=""):
    return {"span_id": sid, "place": place, "voltage_kv": 11, "clearance_m": clearance, "species": species,
            "customers_behind": customers, "not_measured_reason": reason}


# patrol id, feeder, feeder name, region, patrolled days ago, spans
PATROLS = [
    ("VGP-2101", "FDR-131", "Orchard Gate feeder", "Tallowby", 6, [
        _span("SPN-1311", "Orchard Gate, poles 3 to 4", 3.4, "ash", 63),
        _span("SPN-1312", "Orchard Gate, poles 4 to 5", 1.5, "willow", 63),
        _span("SPN-1313", "Tallowby Down lane, poles 1 to 2", 2.2, "hawthorn hedge", 49),
        _span("SPN-1314", "Tallowby Down lane, poles 2 to 3", 4.0, "field maple", 49)]),
    ("VGP-2102", "FDR-111", "Quayside feeder", "Port Ilvane", 4, [
        _span("SPN-1111", "Quay Terrace, poles 7 to 8", 0.3, "sycamore", 98),
        _span("SPN-1112", "Quay Terrace, poles 8 to 9", 0.5, "sycamore", 98),
        _span("SPN-1113", "Beacon Hill, poles 2 to 3", 1.2, "birch", 77),
        _span("SPN-1114", "Beacon Hill, poles 3 to 4", 3.0, "holly", 77)]),
    ("VGP-2103", "FDR-121", "Mill Cross feeder", "Marlow Reach", 5, [
        _span("SPN-1211", "Kiln Street, poles 5 to 6", 1.3, "poplar", 146),
        _span("SPN-1212", "Kiln Street, poles 6 to 7", 1.1, "poplar", 146),
        _span("SPN-1213", "Cooper's Yard, poles 1 to 2", 1.4, "elder", 146),
        _span("SPN-1214", "Cooper's Yard, poles 2 to 3", 2.8, "oak", 146)]),
    ("VGP-2104", "FDR-122", "Tanner Row feeder", "Marlow Reach", 3, [
        _span("SPN-1221", "Tanner Row, poles 2 to 3", 0.9, "lime", 74),
        _span("SPN-1222", "Weir Lane, poles 4 to 5", None, "leylandii hedge", 61,
              "the span crosses a private garden and the owner refused access on the day"),
        _span("SPN-1223", "Lockgate, poles 1 to 2", 3.6, "beech", 52)]),
]

# fault id, span, days ago, what the control room recorded
FAULTS = [
    ("VFT-3101", "SPN-1211", 108, "a poplar branch across the conductors tripped the recloser REC-1211"),
    ("VFT-3102", "SPN-1211", 273, "a poplar limb in contact with the conductor in high wind"),
    ("VFT-3103", "SPN-1213", 913, "an elder branch on the line after a storm"),
    ("VFT-3104", "SPN-1214", 150, "a falling oak limb from outside the corridor brought a conductor down"),
]


def build_assets_vegetation(today: date) -> dict:
    patrols = {}
    for pid, feeder, name, region, days, spans in PATROLS:
        patrols[pid] = {"id": pid, "feeder_id": feeder, "feeder_name": name, "region": region, "status": "closed",
                        "patrolled_by": PATROLLER, "patrolled_on": d_ago(today, days), "spans": [dict(s) for s in spans]}
    faults = {fid: {"id": fid, "span_id": span, "on": d_ago(today, days), "cause": "vegetation", "what_was_recorded": text}
              for fid, span, days, text in FAULTS}
    rules = {i: {"id": i, "title": t, "gives": g, "what_is_checked": w} for i, t, g, w in RULES}
    return {"am_vegetation_patrols": patrols, "am_vegetation_faults": faults, "am_vegetation_rules": rules}


def counts(d: dict) -> dict:
    return {"vegetation patrols closed": sum(1 for p in d.get("am_vegetation_patrols", {}).values() if p.get("status") == "closed")}
