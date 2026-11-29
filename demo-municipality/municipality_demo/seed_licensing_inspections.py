"""Seed of the licensing system, part 3: inspection reports with their findings, the inspection standard IS-1 to IS-12 and
the follow-up table FU-1 to FU-6.

A report gives the premises, the business, the inspector, the kind (food or building), the inspection date, the filing date
and the outcome (passed, or findings). Each finding gives the inspector's note, any reading, the probe log or photo record
attached, and the standard item it is filed under (none when no item covers it). The licence applications and the licence
renewals read the reports too. Nothing here serves a notice, sends a letter or books a visit.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

STANDARD = [  # id, kind, what the item asks, severity, reading limit
    ("IS-1", "food", "No evidence of pests in a food room (droppings, gnawing, live or dead pests).", "critical", None),
    ("IS-2", "food", "Raw and ready-to-eat foods kept apart in storage and display.", "major", None),
    ("IS-3", "food", "Chilled food held at 8 °C or below.", "major", {"most_c": 8.0}),
    ("IS-4", "food", "Hot food on display held at 63 °C or above.", "major", {"least_c": 63.0}),
    ("IS-5", "food", "A hand wash basin with hot and cold water and soap in each food room.", "major", None),
    ("IS-6", "food", "Food handlers trained in food hygiene, with a record of the training.", "minor", None),
    ("IS-7", "food", "Doors, windows and walls proofed against pests.", "minor", None),
    ("IS-8", "food", "Opened and prepared food carries a date label.", "minor", None),
    ("IS-9", "building", "Fire exits and escape routes kept clear, and exit doors open without a key.", "major", None),
    ("IS-10", "building", "Fire extinguishers in place and serviced in the last 12 months.", "major", None),
    ("IS-11", "building", "Emergency lighting works on the escape route.", "minor", None),
    ("IS-12", "building", "Stairs, handrails and balustrades sound and secure.", "minor", None),
]

FOLLOW_UP_RULES = [
    ("FU-1", "A reading that meets its item, or a minor finding put right during the inspection that is not a repeat: no action."),
    ("FU-2", "A minor finding that is not a repeat: advice letter."),
    ("FU-3", "A minor finding that is a repeat: re-inspection within 15 working days of the inspection."),
    ("FU-4", "A major finding that is not a repeat: re-inspection within 10 working days of the inspection."),
    ("FU-5", "A major finding that is a repeat, or any critical finding: for the manager to consider a notice (the "
             "environmental health manager for a food report, the building control officer for a building report)."),
    ("FU-6", "A repeat is a finding of the same item at the same premises at an inspection on or after the same date 24 "
             "months before this inspection."),
]


def _finding(fid, note, item, reading=None, attachment=None, put_right=False) -> dict:
    return {"id": fid, "note": note, "standard_item": item, "reading_c": reading, "attachment": attachment,
            "put_right_during_inspection": put_right}


def _probe(reference, at_time, reading) -> dict:
    return {"kind": "probe log", "reference": reference, "time": at_time, "reading_c": reading}


def _photo(reference, shows) -> dict:
    return {"kind": "photo record", "reference": reference, "shows": shows}


def _report(today, rid, *, premises, business, kind, inspector, inspected, filed, purpose, findings=()) -> dict:
    return {"id": rid, "premises_id": premises, "business_id": business, "kind": kind, "inspector_id": inspector,
            "inspected_on": d_ago(today, inspected), "filed_on": d_ago(today, filed), "purpose": purpose,
            "outcome": "findings" if findings else "passed", "findings": list(findings)}


def inspection_report_records(today: date) -> list[dict]:
    r = lambda rid, **kw: _report(today, rid, **kw)  # noqa: E731
    return [
        r("INR-5401", premises="PRM-1118", business="BUS-2115", kind="food", inspector="STF-405", inspected=4, filed=3,
          purpose="routine food inspection", findings=[
              _finding("FND-5501", "Deli counter cabinet at 11.2 °C.", "IS-3", 11.2, _probe("PL-5401-1", "10:20", 11.2)),
              _finding("FND-5502", "A gap under the rear door to the yard.", "IS-7", None,
                       _photo("PH-5401-2", "daylight under the rear door to the yard")),
              _finding("FND-5503", "Hot display chicken at 58 °C.", "IS-4", 58.0, _probe("PL-5401-3", "10:35", 66.0)),
              _finding("FND-5504", "Jars of chilli oil made off the premises, on sale at the counter with no label naming "
                                   "the maker.", None, None, _photo("PH-5401-4", "six jars of chilli oil on the counter")),
              _finding("FND-5505", "An opened carton of milk with no date label, thrown away during the inspection.", "IS-8",
                       put_right=True),
          ]),
        r("INR-5402", premises="PRM-1107", business="BUS-2104", kind="building", inspector="STF-406", inspected=3, filed=3,
          purpose="routine fire safety inspection", findings=[
              _finding("FND-5511", "Pallets block the rear fire exit.", "IS-9", None,
                       _photo("PH-5402-1", "pallets stacked against the rear fire exit door")),
              _finding("FND-5512", "Emergency lighting out on the stair.", "IS-11"),
              _finding("FND-5513", "A loose handrail on the mezzanine stair.", "IS-12"),
          ]),
        r("INR-5403", premises="PRM-1130", business="BUS-2130", kind="food", inspector="STF-405", inspected=4, filed=3,
          purpose="routine food inspection", findings=[
              _finding("FND-5521", "Mouse droppings in the dry store.", "IS-1", None,
                       _photo("PH-5403-1", "droppings along the skirting of the dry store")),
              _finding("FND-5522", "Raw chicken stored above ready-to-eat desserts in the walk-in chiller.", "IS-2"),
              _finding("FND-5523", "Walk-in chiller reading 8.0 °C.", "IS-3", 8.0, _probe("PL-5403-3", "11:05", 8.0)),
          ]),
        # plain passed inspections, filed on day 4, not in day 0's clock run
        r("INR-5404", premises="PRM-1136", business="BUS-2136", kind="building", inspector="STF-406", inspected=4, filed=4,
          purpose="routine fire safety inspection"),
        r("INR-5405", premises="PRM-1143", business="BUS-2143", kind="building", inspector="STF-406", inspected=4, filed=4,
          purpose="routine fire safety inspection"),
        r("INR-5406", premises="PRM-1125", business="BUS-2125", kind="building", inspector="STF-406", inspected=4, filed=4,
          purpose="routine fire safety inspection"),
        # plain passed food inspections the licence applications and renewals read
        r("INR-5421", premises="PRM-1104", business="BUS-2101", kind="food", inspector="STF-405", inspected=20, filed=19,
          purpose="pre-opening food inspection"),
        r("INR-5422", premises="PRM-1121", business="BUS-2121", kind="food", inspector="STF-405", inspected=59, filed=58,
          purpose="pre-opening food inspection"),
        r("INR-5460", premises="PRM-1135", business="BUS-2135", kind="food", inspector="STF-405", inspected=363, filed=362,
          purpose="routine food inspection"),
        r("INR-5461", premises="PRM-1139", business="BUS-2139", kind="food", inspector="STF-405", inspected=293, filed=292,
          purpose="routine food inspection"),
        # earlier reports with the findings the repeats are measured against
        r("INR-5470", premises="PRM-1118", business="BUS-2115", kind="food", inspector="STF-405", inspected=637, filed=636,
          purpose="routine food inspection", findings=[
              _finding("FND-5580", "Display chiller at 10.4 °C.", "IS-3", 10.4, _probe("PL-5470-1", "09:50", 10.4))]),
        r("INR-5481", premises="PRM-1107", business="BUS-2104", kind="building", inspector="STF-406", inspected=685, filed=684,
          purpose="routine fire safety inspection", findings=[
              _finding("FND-5591", "Emergency light at the foot of the stair not working.", "IS-11")]),
        r("INR-5482", premises="PRM-1107", business="BUS-2104", kind="building", inspector="STF-406", inspected=734, filed=733,
          purpose="routine fire safety inspection", findings=[
              _finding("FND-5592", "Handrail loose on the mezzanine stair.", "IS-12")]),
    ]


def build_inspections(today: date) -> dict:
    return {"lc_inspection_reports": {r["id"]: r for r in inspection_report_records(today)},
            "lc_inspection_standard": {i: {"id": i, "kind": k, "item": t, "severity": s, "reading_limit": lim}
                                       for i, k, t, s, lim in STANDARD},
            "lc_follow_up_rules": {i: {"id": i, "rule": t} for i, t in FOLLOW_UP_RULES}}


def counts(d: dict) -> dict:
    return {"inspection reports": len(d.get("lc_inspection_reports", {}))}


def reports_at(d: dict, premises_id: str | None, kind: str | None = None) -> list[dict]:
    """Every inspection report of the premises (of one kind when named), latest inspection first."""
    out = [r for r in d.get("lc_inspection_reports", {}).values()
           if premises_id and r.get("premises_id") == premises_id and (kind is None or r.get("kind") == kind)]
    return sorted(out, key=lambda r: r.get("inspected_on", ""), reverse=True)


def finding_of(d: dict, finding_id: str) -> tuple[dict, dict] | tuple[None, None]:
    """A finding and the report that holds it."""
    for r in d.get("lc_inspection_reports", {}).values():
        for f in r.get("findings", []):
            if f.get("id") == finding_id:
                return f, r
    return None, None
