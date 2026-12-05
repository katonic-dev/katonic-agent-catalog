"""Seed of the QMS for Repeat Non-Conformance Pattern List: the quality review areas QRA-7801 to QRA-7804, each with its work
centres (QRA-7899 is not held), the specifications SPC-8221 to SPC-8225, and the non-conformance reports
NCR-7811 to NCR-7841 the pattern list counts beside the reports of Quality Non-Conformance Review. Some name the supplier
of the material; NCR-7831 names a specification the QMS does not hold.

The pattern rules RN-1 to RN-5 are kept here as text; the QMS works them out in systems/qms_patterns.py. Every date is
built from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_qms_ncr import _ncr

RN_RULES = [
    ("RN-1", "The window",
     "The non-conformance reports counted are those raised at the area's work centres in the 90 days up to and including the "
     "company date; the day 90 days before counts. Earlier reports are named as not counted."),
    ("RN-2", "By characteristic",
     "Reports are grouped by the specification they name: one part and one characteristic. Three or more reports on one "
     "specification are a pattern. A report naming a specification the QMS does not hold cannot be told."),
    ("RN-3", "By work centre",
     "Reports are grouped by the work centre where they were found. Four or more reports at one work centre are a pattern."),
    ("RN-4", "By supplier",
     "Reports that record the supplier of the material are grouped by supplier. Three or more reports on one supplier are "
     "a pattern. Reports with no supplier recorded are not counted here."),
    ("RN-5", "The proposal",
     "Any pattern: corrective actions to propose, one for each pattern, with its reports. Otherwise anything that cannot be "
     "told: records missing. Otherwise no pattern over the counts. The quality manager opens any corrective action; the "
     "list opens none and names no cause."),
]

AREAS = [
    # id, name, plant, work centres, quality manager
    ("QRA-7801", "Ostler Lane Works quality review", "PLT-1", ["WC-111", "WC-112", "WC-121", "WC-122", "WC-131"], "EMP-415"),
    ("QRA-7802", "Fenmarch Works quality review", "PLT-2", ["WC-211", "WC-212", "WC-221"], "EMP-415"),
    ("QRA-7803", "Ostler Lane test and paint review", "PLT-1", ["WC-122", "WC-131"], "EMP-415"),
    ("QRA-7804", "Fenmarch compound mixing review", "PLT-2", ["WC-211"], "EMP-415"),
]

SPECIFICATIONS = [
    # id, item, characteristic, nominal, minus, plus, unit, class
    ("SPC-8221", "ITM-2213", "shaft runout", "0.000", "0.000", "0.020", "mm", "major"),
    ("SPC-8222", "ITM-2212", "vane thickness", "4.00", "0.10", "0.10", "mm", "major"),
    ("SPC-8223", "ITM-2202", "vane thickness", "3.50", "0.10", "0.10", "mm", "major"),
    ("SPC-8224", "ITM-2223", "ring cross section", "3.53", "0.05", "0.05", "mm", "minor"),
    ("SPC-8225", "ITM-2205", "bore diameter", "30.000", "0.010", "0.000", "mm", "major"),
]

# id, item, spec, days ago, work centre, status, supplier, measured value, gauge, words
REPORTS = [
    ("NCR-7811", "ITM-2213", "SPC-8221", 10, "WC-111", "open", None, "0.031", "GAU-301",
     "Shaft runout over the limit at the first-off check."),
    ("NCR-7812", "ITM-2213", "SPC-8221", 31, "WC-111", "closed", None, "0.027", "GAU-301",
     "Shaft runout over the limit on two shafts of the lot."),
    ("NCR-7813", "ITM-2213", "SPC-8221", 90, "WC-111", "closed", None, "0.024", "GAU-301",
     "Shaft runout over the limit after a collet change."),
    ("NCR-7814", "ITM-2213", "SPC-8221", 91, "WC-111", "closed", None, "0.025", "GAU-301",
     "Shaft runout over the limit on one shaft."),
    ("NCR-7821", "ITM-2212", "SPC-8222", 5, "WC-121", "open", "SUP-3105", "3.86", "GAU-305",
     "Impeller vanes thin on receipt at the assembly bench."),
    ("NCR-7822", "ITM-2212", "SPC-8222", 18, "WC-121", "closed", "SUP-3105", "3.88", "GAU-305",
     "Impeller vane thin on one impeller of the delivery."),
    ("NCR-7823", "ITM-2202", "SPC-8223", 46, "WC-121", "closed", "SUP-3105", "3.37", "GAU-305",
     "Impeller vanes thin on two impellers at the assembly bench."),
    ("NCR-7824", "ITM-2205", "SPC-8225", 25, "WC-122", "closed", "SUP-3102", "30.004", "GAU-302",
     "Bearing bore oversize found at the test rig."),
    ("NCR-7831", "ITM-2213", "SPC-8299", 12, "WC-122", "open", None, "high", "GAU-304",
     "Vibration high on test; the report names a specification number not on file."),
    ("NCR-7841", "ITM-2223", "SPC-8224", 40, "WC-212", "closed", None, "3.46", "GAU-303",
     "Seal ring cross section undersize at the moulding press."),
]


def pattern_reports(today: date) -> dict:
    out = {}
    for nid, item, spec, ago, wc, status, sup, value, gauge, words in REPORTS:
        by = "EMP-407" if wc.startswith("WC-2") else "EMP-406"
        r = _ncr(nid, item, spec, f"LOT-{nid[4:]}0", 1, 20, ago, by, wc, status,
                 [("sample 1", value, gauge, 0, by)], {"action": "lot held in the quarantine cage", "by": by}, words, today)
        r["supplier_id"] = sup
        out[nid] = r
    return out


def build_patterns(today: date) -> dict:
    return {
        "qms_rn_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in RN_RULES},
        "qms_review_areas": {i: {"id": i, "name": n, "plant_id": p, "work_centre_ids": list(w), "quality_manager_id": m}
                             for i, n, p, w, m in AREAS},
        "qms_specifications": {sid: {"id": sid, "item_id": i, "characteristic": c, "nominal": n, "minus": mi, "plus": pl,
                                     "unit": u, "class": k} for sid, i, c, n, mi, pl, u, k in SPECIFICATIONS},
        "qms_ncrs": pattern_reports(today),
    }
