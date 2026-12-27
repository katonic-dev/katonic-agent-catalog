"""Seed of the QMS for Production Part Approval Check: the part approval packages PAP-7901 to PAP-7906 suppliers have
submitted (PAP-7999 is not held), the drawings DRW-8301 to DRW-8305 with their ballooned characteristics (DRW-8399 is not
held), and the elements each submission level requires. The arrival part-approval-submitted adds a package from PAP-7970.

The part approval rules PA-1 to PA-5 are kept here as text; the QMS works them out in systems/qms_approvals.py. Every date
is built from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, first_free, long_date

PA_RULES = [
    ("PA-1", "The drawing",
     "The package is held to the drawing it names, at the drawing's current revision. A package made to another revision "
     "fails the drawing. Where the drawing is not held, the drawing and the dimensional results cannot be told."),
    ("PA-2", "The elements of the level",
     "Each element the package's submission level requires is checked: level 1 the warrant; level 2 the warrant, the "
     "dimensional results and the material results; level 3 those and the capability study, the control plan and the "
     "process flow. An element the level requires and the package does not hold is missing."),
    ("PA-3", "Dimensional and material results",
     "Every ballooned characteristic of the drawing has a result inside its tolerance; a value exactly on a limit is "
     "inside. A result outside fails; a characteristic with no result is missing. Material results that record a fail "
     "fail."),
    ("PA-4", "Capability",
     "Every key characteristic of the drawing has a capability index of at least 1.67; exactly 1.67 is enough. An index "
     "below fails; a key characteristic with no index is missing."),
    ("PA-5", "The proposal",
     "Any element failing: elements failing the drawing. Otherwise any element missing: elements missing for the level. "
     "Otherwise anything that cannot be told: records missing. Otherwise complete for the level, ready to decide. The "
     "supplier quality engineer approves or rejects the part; the check approves nothing and writes to no supplier."),
]

LEVELS = {
    1: ["warrant"],
    2: ["warrant", "dimensional results", "material results"],
    3: ["warrant", "dimensional results", "material results", "capability study", "control plan", "process flow"],
}

# id, item, revision, [(balloon, characteristic, nominal, minus, plus, key)]
DRAWINGS = [
    ("DRW-8301", "ITM-2221", "C", [(1, "bore diameter", "50.00", "0.05", "0.05", True),
                                   (2, "flange thickness", "16.0", "0.3", "0.3", False),
                                   (3, "face to face length", "216.0", "0.5", "0.5", True)]),
    ("DRW-8302", "ITM-2212", "B", [(1, "vane thickness", "4.00", "0.10", "0.10", True),
                                   (2, "hub bore", "25.000", "0.000", "0.021", True),
                                   (3, "outside diameter", "180.0", "0.2", "0.2", False)]),
    ("DRW-8303", "ITM-2204", "A", [(1, "shaft bore", "32.000", "0.010", "0.010", True),
                                   (2, "working length", "42.5", "0.2", "0.2", False)]),
    ("DRW-8304", "ITM-2206", "C", [(1, "thread length", "30.0", "0.5", "0.5", False),
                                   (2, "head height", "7.5", "0.2", "0.2", False)]),
    ("DRW-8305", "ITM-2214", "B", [(1, "shaft bore", "45.000", "0.010", "0.010", True),
                                   (2, "working length", "47.0", "0.2", "0.2", False)]),
]


def _package(pid, sup, item, drw, rev, level, ago, docs, dims, material, cpk, today):
    return {"id": pid, "supplier_id": sup, "item_id": item, "drawing_id": drw, "drawing_revision": rev, "level": level,
            "submitted_on": d_ago(today, ago), "status": "submitted",
            "documents": {k: (f"DOC-{pid[4:]}-{n}" if k in docs else None) for n, k in enumerate(LEVELS[3], start=1)},
            "dimensional_results": [{"balloon": b, "value": v} for b, v in dims],
            "material_result": ({"standard": material[0], "result": material[1]} if material else None),
            "capability": [{"balloon": b, "cpk": c} for b, c in cpk]}


ALL = ("warrant", "dimensional results", "material results", "capability study", "control plan", "process flow")


def package_records(today: date) -> list[dict]:
    return [
        _package("PAP-7901", "SUP-3101", "ITM-2221", "DRW-8301", "C", 3, 3, ALL,
                 [(1, "50.05"), (2, "16.1"), (3, "215.8")], ("EN-GJS-400 tensile and hardness", "pass"),
                 [(1, "1.67"), (3, "2.04")], today),
        _package("PAP-7902", "SUP-3105", "ITM-2212", "DRW-8302", "B", 3, 4, ALL,
                 [(1, "3.86"), (2, "25.012"), (3, "180.1")], ("CC480K chemistry", "pass"),
                 [(1, "1.21"), (2, "1.88")], today),
        _package("PAP-7903", "SUP-3103", "ITM-2204", "DRW-8303", "A", 3, 5,
                 ("warrant", "dimensional results", "material results", "capability study"),
                 [(1, "32.004")], ("seal face hardness", "pass"), [(1, "1.92")], today),
        _package("PAP-7904", "SUP-3104", "ITM-2206", "DRW-8304", "B", 2, 6,
                 ("warrant", "dimensional results", "material results"),
                 [(1, "30.2"), (2, "7.6")], ("property class 8.8 proof load", "pass"), [], today),
        _package("PAP-7905", "SUP-3103", "ITM-2214", "DRW-8305", "B", 2, 7, ("warrant", "dimensional results"),
                 [(1, "45.010"), (2, "46.8")], None, [], today),
        _package("PAP-7906", "SUP-3105", "ITM-2202", "DRW-8399", "A", 1, 0, ("warrant",), [], None, [], today),
    ]


def build_approvals(today: date) -> dict:
    return {
        "qms_pa_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in PA_RULES},
        "qms_submission_levels": {str(k): {"level": k, "elements": v} for k, v in LEVELS.items()},
        "qms_drawings": {i: {"id": i, "item_id": item, "revision": rev,
                             "characteristics": [{"balloon": b, "characteristic": c, "nominal": n, "minus": mi, "plus": pl,
                                                  "key": k} for b, c, n, mi, pl, k in chars]}
                         for i, item, rev, chars in DRAWINGS},
        "qms_part_approvals": {p["id"]: p for p in package_records(today)},
    }


APPROVAL_TEMPLATES = [
    ("SUP-3104", "ITM-2206", "DRW-8304", "C", [(1, "29.9"), (2, "7.5")], ("property class 8.8 proof load", "pass")),
    ("SUP-3103", "ITM-2214", "DRW-8305", "B", [(1, "45.002"), (2, "47.1")], ("seal face hardness", "pass")),
]


def approval_submitted(store, n: int):
    """A supplier submits a part approval package: PAP-7970 onward, level 2, from the two templates in turn, complete."""
    today = store.settings.plant_today
    sup, item, drw, rev, dims, material = APPROVAL_TEMPLATES[n % len(APPROVAL_TEMPLATES)]
    pid = f"PAP-{first_free(store.data['qms_part_approvals'], 'PAP-', 7970, passed_over=(7999,))}"
    store.data["qms_part_approvals"][pid] = _package(pid, sup, item, drw, rev, 2, 0,
                                                     ("warrant", "dimensional results", "material results"), dims, material,
                                                     [], today)
    return pid, f"Part approval package {pid} for {item} is submitted by {sup} on {long_date(d_ago(today, 0))}."
