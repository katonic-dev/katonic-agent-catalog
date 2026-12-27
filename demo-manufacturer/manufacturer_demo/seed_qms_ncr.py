"""Seed of the QMS for Quality Non-Conformance Review: the specifications of the inspected characteristics, the gauges
with their calibration dates, the rework instructions, the non-conformance reports NCR-8101 to NCR-8105 with their
inspection measurements (NCR-8199 is not held), and the earlier reports NCR-8111 to NCR-8113 the review counts.

The non-conformance rules NC-1 to NC-8 are kept here as text; the QMS works them out in systems/qms_ncr.py.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, first_free

NC_RULES = [
    ("NC-1", "Measurements",
     "Each measurement of the reported characteristic is held to its specification: the nominal value less the lower "
     "tolerance to the nominal value plus the upper tolerance. A value exactly on a limit is within the specification. Where "
     "the QMS does not hold the specification the report names, nothing that rests on it can be told."),
    ("NC-2", "Gauges",
     "A measurement counts only when the gauge it was taken with was in calibration on the day of the measurement: its "
     "calibration due on or after that day. A measurement taken with a gauge out of calibration cannot be told either way."),
    ("NC-3", "The class of the characteristic",
     "The class of the characteristic is the one the specification gives: critical, major or minor. A non-conformance on a "
     "critical characteristic goes to the material review board."),
    ("NC-4", "The quantity",
     "The quantity affected and the lot it comes from are given as the report records them."),
    ("NC-5", "Containment",
     "A report on a characteristic found outside the specification records its containment: what was held, where and by "
     "whom. A report with none recorded is missing its containment."),
    ("NC-6", "Rework instructions",
     "A rework instruction is on file when the QMS holds a released instruction for the part and the characteristic. Rework "
     "is open to the quality engineer only under such an instruction."),
    ("NC-7", "Earlier non-conformances",
     "Earlier reports on the same part and characteristic raised in the 90 days before this report are counted; the day 90 "
     "days before counts. Earlier ones are listed as not counted."),
    ("NC-8", "The proposal",
     "Any measurement that cannot be told: cannot tell from the records. Otherwise no measurement outside the specification: "
     "say so. Otherwise containment missing: containment to record first. Otherwise a critical characteristic: the review "
     "board decides. Otherwise a rework instruction on file: disposition to decide, rework instruction on file. Otherwise "
     "disposition to decide, no rework instruction on file. The quality engineer decides the disposition; the review dispositions nothing."),
]

SPECIFICATIONS = [
    # id, item, characteristic, nominal, minus, plus, unit, class
    ("SPC-8201", "ITM-2201", "bore diameter", "62.000", "0.015", "0.015", "mm", "major"),
    ("SPC-8202", "ITM-2203", "seal journal diameter", "32.000", "0.008", "0.008", "mm", "critical"),
    ("SPC-8203", "ITM-2223", "hardness", "70", "5", "5", "Shore A", "minor"),
    ("SPC-8204", "ITM-2211", "face to face length", "180.0", "0.2", "0.2", "mm", "major"),
    ("SPC-8205", "ITM-2201", "flange thickness", "18.00", "0.10", "0.10", "mm", "major"),
]


def gauge_records(today: date) -> list[dict]:
    def g(gid, name, due_ago):
        return {"id": gid, "name": name, "calibration_due": d_ago(today, due_ago)}
    return [
        g("GAU-301", "Bore gauge, 50 to 75 mm", -90),
        g("GAU-302", "Outside micrometer, 25 to 50 mm", -60),
        g("GAU-303", "Durometer, Shore A", -120),
        g("GAU-304", "Height gauge, 300 mm", -45),
        g("GAU-305", "Outside micrometer, 0 to 25 mm", 9),
        g("GAU-306", "Outside micrometer, 0 to 25 mm, second", -30),
    ]


REWORK_INSTRUCTIONS = [
    # id, item, characteristic, status
    ("RWI-8401", "ITM-2201", "bore diameter", "released"),
    ("RWI-8402", "ITM-2211", "face to face length", "released"),
    ("RWI-8403", "ITM-2203", "seal journal diameter", "draft"),
]


def _ncr(nid, item, spec, lot, qty_affected, lot_qty, raised_ago, by, wc, status, measurements, containment, words,
         today):
    return {"id": nid, "item_id": item, "specification_id": spec, "lot": lot, "quantity_affected": qty_affected,
            "lot_quantity": lot_qty, "raised_on": d_ago(today, raised_ago), "raised_by": by, "work_centre_id": wc,
            "status": status, "description": words, "containment": containment,
            "measurements": [{"id": f"{nid.replace('NCR', 'INS')}-{n}", "sample": sample, "value": value, "gauge_id": gauge,
                              "measured_on": d_ago(today, raised_ago + extra), "by": mby}
                             for n, (sample, value, gauge, extra, mby) in enumerate(measurements, start=1)]}


def ncr_records(today: date) -> list[dict]:
    hold = lambda where, who: {"action": f"lot held {where}", "by": who}  # noqa: E731
    return [
        _ncr("NCR-8101", "ITM-2201", "SPC-8201", "LOT-24811", 6, 40, 3, "EMP-406", "WC-111", "open",
             [("housing 07", "62.021", "GAU-301", 0, "EMP-421"), ("housing 12", "62.019", "GAU-301", 0, "EMP-421"),
              ("housing 18", "62.012", "GAU-301", 0, "EMP-421")],
             hold("in the quarantine cage at Ostler Lane Works", "EMP-406"),
             "Bore found oversize at the first-off check after a tool change on the CNC lathe cell.", today),
        _ncr("NCR-8102", "ITM-2203", "SPC-8202", "LOT-24790", 3, 52, 2, "EMP-406", "WC-111", "open",
             [("shaft 03", "31.989", "GAU-302", 0, "EMP-420"), ("shaft 04", "31.995", "GAU-302", 0, "EMP-420")],
             hold("in the quarantine cage at Ostler Lane Works", "EMP-406"),
             "Seal journal undersize on one shaft at final inspection.", today),
        _ncr("NCR-8103", "ITM-2223", "SPC-8203", "LOT-24702", 120, 400, 4, "EMP-407", "WC-212", "open",
             [("ring sample 1", "77", "GAU-303", 0, "EMP-429"), ("ring sample 2", "76", "GAU-303", 0, "EMP-429")],
             None, "Stem seal rings harder than the specification at the moulding press.", today),
        _ncr("NCR-8104", "ITM-2211", "SPC-8204", "LOT-24760", 4, 20, 5, "EMP-406", "WC-112", "open",
             [("housing 02", "180.2", "GAU-304", 1, "EMP-422"), ("housing 05", "180.1", "GAU-304", 1, "EMP-422")],
             hold("at the inspection bench at Ostler Lane Works", "EMP-406"),
             "Face to face length reported long by the assembly bench; re-measured at inspection.", today),
        _ncr("NCR-8105", "ITM-2201", "SPC-8205", "LOT-24815", 2, 40, 1, "EMP-406", "WC-112", "open",
             [("housing 21", "18.14", "GAU-305", 0, "EMP-422"), ("housing 22", "18.05", "GAU-306", 0, "EMP-422")],
             hold("in the quarantine cage at Ostler Lane Works", "EMP-406"),
             "Flange thickness reported thick at the machining centre.", today),
        # the earlier reports the review counts
        _ncr("NCR-8111", "ITM-2201", "SPC-8201", "LOT-24502", 2, 40, 43, "EMP-406", "WC-111", "closed",
             [("housing 03", "62.017", "GAU-301", 0, "EMP-421")], hold("in the quarantine cage", "EMP-406"),
             "Bore oversize after an insert change.", today),
        _ncr("NCR-8112", "ITM-2201", "SPC-8201", "LOT-24110", 1, 40, 124, "EMP-406", "WC-111", "closed",
             [("housing 11", "62.016", "GAU-301", 0, "EMP-421")], hold("in the quarantine cage", "EMP-406"),
             "Bore oversize on one housing.", today),
        _ncr("NCR-8113", "ITM-2223", "SPC-8203", "LOT-24655", 80, 400, 24, "EMP-407", "WC-212", "closed",
             [("ring sample 1", "76", "GAU-303", 0, "EMP-429")], hold("in the compound store", "EMP-407"),
             "Stem seal rings hard after a compound change.", today),
    ]


def _keyed(records: list[dict]) -> dict:
    return {r["id"]: r for r in records}


def build_ncr(today: date) -> dict:
    return {
        "qms_nc_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in NC_RULES},
        "qms_specifications": {sid: {"id": sid, "item_id": i, "characteristic": c, "nominal": n, "minus": mi, "plus": pl,
                                     "unit": u, "class": k} for sid, i, c, n, mi, pl, u, k in SPECIFICATIONS},
        "qms_gauges": _keyed(gauge_records(today)),
        "qms_rework_instructions": {rid: {"id": rid, "item_id": i, "characteristic": c, "status": s}
                                    for rid, i, c, s in REWORK_INSTRUCTIONS},
        "qms_ncrs": _keyed(ncr_records(today)),
    }



NCR_TEMPLATES = [
    # item, specification, quantity affected, lot quantity, work centre, sample, value, gauge, words
    ("ITM-2201", "SPC-8201", 3, 40, "WC-111", "housing 04", "62.018", "GAU-301", "Bore found oversize at the first-off check."),
    ("ITM-2211", "SPC-8204", 2, 20, "WC-112", "housing 09", "180.3", "GAU-304", "Face to face length long at inspection."),
]


def non_conformance_raised(store, n: int):
    """A non-conformance report is raised: NCR-8170 onward, from the two templates in turn, with its containment."""
    today = store.settings.plant_today
    item, spec, qty, lot_qty, wc, sample, value, gauge, words = NCR_TEMPLATES[n % len(NCR_TEMPLATES)]
    number = first_free(store.data["qms_ncrs"], "NCR-", 8170, passed_over=(8199,))
    nid, lot = f"NCR-{number}", f"LOT-{25000 + number - 8170}"
    store.data["qms_ncrs"][nid] = _ncr(nid, item, spec, lot, qty, lot_qty, 0, "EMP-406", wc, "open",
                                       [(sample, value, gauge, 0, "EMP-422")],
                                       {"action": "lot held in the quarantine cage at Ostler Lane Works", "by": "EMP-406"},
                                       words, today)
    return nid, f"Non-conformance report {nid} is raised on {item}, lot {lot}: {words}"
