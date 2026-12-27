"""Seed of the QMS inspection lots (Inspection Readiness Check): the inspection lots ILT-7601 to ILT-7606 (ILT-7699 is not
held), the inspection plans they follow, the specifications SPC-8211 to SPC-8216 with their revisions, the gauges GAU-321
to GAU-326 and the inspectors' authorisations. The arrival inspection-lot-created adds a lot from ILT-7670.

The readiness rules IK-1 to IK-5 are kept here as text; the QMS works them out in systems/qms_inspection.py.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ahead, first_free, long_date

IK_RULES = [
    ("IK-1", "The inspection plan",
     "The lot names the inspection plan and the revision it follows. Ready when the QMS holds the plan at that revision and "
     "the plan is released; not ready when it is a draft or at another revision; cannot tell when the plan is not held."),
    ("IK-2", "The specification of each characteristic",
     "Each characteristic of the plan names a specification and the revision the plan was written to. Ready when the "
     "specification is held at that revision; not ready when the specification has moved to another revision since; cannot "
     "tell when it is not held."),
    ("IK-3", "The gauges",
     "Each gauge the plan names is ready when its calibration is due on or after the day the lot is due; not ready when it is "
     "due before; cannot tell when the gauge is not held."),
    ("IK-4", "The inspector",
     "The inspector assigned is ready when an authorisation valid on the day the lot is due covers the highest class of the "
     "plan's characteristics (critical above major above minor); not ready when none does or no inspector is assigned."),
    ("IK-5", "The proposal",
     "Anything not ready: items to clear before the inspection. Otherwise anything that cannot be told: records missing. "
     "Otherwise ready to inspect. The quality engineer starts the inspection; the check starts and signs nothing."),
]

SPECIFICATIONS = [
    # id, item, characteristic, nominal, minus, plus, unit, class, revision
    ("SPC-8211", "ITM-2201", "bore diameter", "62.000", "0.015", "0.015", "mm", "major", "C"),
    ("SPC-8212", "ITM-2201", "flange thickness", "18.00", "0.10", "0.10", "mm", "major", "C"),
    ("SPC-8213", "ITM-2211", "face to face length", "180.0", "0.2", "0.2", "mm", "major", "C"),
    ("SPC-8214", "ITM-2203", "seal journal diameter", "32.000", "0.008", "0.008", "mm", "critical", "B"),
    ("SPC-8215", "ITM-2213", "bearing journal diameter", "45.000", "0.010", "0.010", "mm", "major", "B"),
    ("SPC-8216", "ITM-2211", "bore depth", "41.0", "0.1", "0.1", "mm", "minor", "A"),
]

GAUGES = [
    # id, name, calibration due in days
    ("GAU-321", "Bore gauge, 50 to 75 mm, cell 3", 60),
    ("GAU-322", "Outside micrometer, 0 to 25 mm, cell 3", 30),
    ("GAU-323", "Height gauge, 300 mm, cell 4", 3),
    ("GAU-324", "Depth micrometer, 0 to 50 mm, cell 4", 2),
    ("GAU-325", "Outside micrometer, 25 to 50 mm, cell 2", 45),
    ("GAU-326", "Outside micrometer, 25 to 50 mm, cell 5", 91),
]

# id, item, revision, status, characteristics (specification, revision written to, gauge)
PLANS = [
    ("IPL-7601", "ITM-2201", "C", "released", [("SPC-8211", "C", "GAU-321"), ("SPC-8212", "C", "GAU-322")]),
    ("IPL-7602", "ITM-2211", "B", "released", [("SPC-8213", "C", "GAU-323"), ("SPC-8216", "A", "GAU-324")]),
    ("IPL-7603", "ITM-2213", "A", "released", [("SPC-8215", "A", "GAU-326")]),
    ("IPL-7604", "ITM-2203", "B", "released", [("SPC-8214", "B", "GAU-325")]),
    ("IPL-7606", "ITM-2201", "D", "draft", [("SPC-8211", "C", "GAU-321")]),
]

# id, person, highest class covered, valid until (days ahead)
AUTHORISATIONS = [
    ("IAU-7601", "EMP-421", "major", 100),
    ("IAU-7602", "EMP-422", "major", 200),
    ("IAU-7603", "EMP-420", "major", 150),
    ("IAU-7604", "EMP-420", "critical", 1),
]

# id, item, lot, quantity, due in days, plan, plan revision, inspector
LOTS = [
    ("ILT-7601", "ITM-2201", "LOT-7612", 40, 2, "IPL-7601", "C", "EMP-421"),
    ("ILT-7602", "ITM-2211", "LOT-7622", 20, 3, "IPL-7602", "B", "EMP-422"),
    ("ILT-7603", "ITM-2213", "LOT-7632", 30, 4, "IPL-7603", "A", "EMP-422"),
    ("ILT-7604", "ITM-2203", "LOT-7642", 20, 2, "IPL-7604", "B", "EMP-420"),
    ("ILT-7605", "ITM-2211", "LOT-7652", 20, 1, "IPL-7699", "A", "EMP-422"),
    ("ILT-7606", "ITM-2201", "LOT-7662", 40, 1, "IPL-7606", "D", None),
]


def _lot(lid, item, lot, q, due, plan, rev, who, today):
    return {"id": lid, "item_id": item, "lot_id": lot, "quantity": q, "due_on": d_ahead(today, due), "plan_id": plan,
            "plan_revision": rev, "inspector_id": who, "status": "due"}


def build_inspection(today: date) -> dict:
    return {
        "qms_ik_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in IK_RULES},
        "qms_specifications": {s: {"id": s, "item_id": i, "characteristic": c, "nominal": n, "minus": mi, "plus": pl,
                                   "unit": u, "class": k, "revision": rev}
                               for s, i, c, n, mi, pl, u, k, rev in SPECIFICATIONS},
        "qms_gauges": {g: {"id": g, "name": n, "calibration_due": d_ahead(today, due)} for g, n, due in GAUGES},
        "qms_inspection_plans": {p: {"id": p, "item_id": i, "revision": rev, "status": st, "characteristics": [
            {"specification_id": s, "specification_revision": sr, "gauge_id": g} for s, sr, g in chars]}
            for p, i, rev, st, chars in PLANS},
        "qms_inspector_authorisations": {a: {"id": a, "person_id": p, "highest_class": k, "valid_until": d_ahead(today, v)}
                                         for a, p, k, v in AUTHORISATIONS},
        "qms_inspection_lots": {x[0]: _lot(*x, today) for x in LOTS},
    }


LOT_TEMPLATES = [
    ("ITM-2201", 40, "IPL-7601", "C", "EMP-421"),
    ("ITM-2211", 20, "IPL-7602", "B", "EMP-422"),
]


def inspection_lot_created(store, n: int):
    """An inspection lot is created: ILT-7670 onward, due two days later, from the two templates in turn."""
    today = store.settings.plant_today
    item, q, plan, rev, who = LOT_TEMPLATES[n % len(LOT_TEMPLATES)]
    lid = f"ILT-{first_free(store.data['qms_inspection_lots'], 'ILT-', 7670, passed_over=(7699,))}"
    store.data["qms_inspection_lots"][lid] = _lot(lid, item, f"LOT-{7680 + n}", q, 2, plan, rev, who, today)
    return lid, f"Inspection lot {lid} of {q} {item} is created, due {long_date(d_ahead(today, 2))}."
