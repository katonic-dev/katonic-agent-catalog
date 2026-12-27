"""Seed of the QMS for First Article Inspection Check: the first article reports FAI-8001 to FAI-8006 of new and changed
made parts (FAI-8099 is not held), the drawings DRW-8311 to DRW-8315 they are measured against, and the gauges GAU-331 to
GAU-334 they are measured with. The arrival first-article-submitted adds a report from FAI-8070.

The first article rules FA-1 to FA-5 are kept here as text; the QMS works them out in systems/qms_first_article.py. Every
date is built from the company date.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, first_free, long_date

FA_RULES = [
    ("FA-1", "The drawing revision",
     "The first article is measured against the drawing it names, at the drawing's current revision. A report measured to "
     "another revision is to the wrong revision. Where the drawing is not held, nothing can be checked against it."),
    ("FA-2", "Each characteristic",
     "Every ballooned characteristic of the drawing is measured on the first article. A value inside its tolerance is in "
     "tolerance; a value exactly on a limit is in tolerance. A value outside is out of tolerance. A characteristic with no "
     "value is not measured."),
    ("FA-3", "The gauges",
     "A value counts only when the gauge it was taken with was in calibration on the day of the inspection: its calibration "
     "due on or after that day. A value taken with a gauge out of calibration, or one the QMS does not hold, cannot be "
     "told."),
    ("FA-4", "Who inspected",
     "The report names the inspector and the day of the inspection, as recorded."),
    ("FA-5", "The proposal",
     "Measured to the wrong revision: first article inspected to the wrong revision. Otherwise any characteristic out of "
     "tolerance: characteristics out of tolerance. Otherwise any not measured: characteristics not measured. Otherwise "
     "anything that cannot be told: records missing. Otherwise every characteristic in tolerance, ready to accept. The "
     "quality engineer accepts the first article; the check accepts nothing."),
]

# id, item, revision, [(balloon, characteristic, nominal, minus, plus)]
DRAWINGS = [
    ("DRW-8311", "ITM-2211", "B", [(1, "bore diameter", "85.000", "0.020", "0.020"),
                                   (2, "face to face length", "180.0", "0.2", "0.2"),
                                   (3, "flange thickness", "20.00", "0.10", "0.10")]),
    ("DRW-8312", "ITM-2203", "E", [(1, "seal journal diameter", "32.000", "0.008", "0.008"),
                                   (2, "bearing journal diameter", "30.000", "0.000", "0.013"),
                                   (3, "overall length", "412.0", "0.5", "0.5")]),
    ("DRW-8313", "ITM-2213", "C", [(1, "seal journal diameter", "45.000", "0.008", "0.008"),
                                   (2, "keyway width", "12.000", "0.000", "0.043"),
                                   (3, "overall length", "486.0", "0.5", "0.5")]),
    ("DRW-8314", "ITM-2201", "D", [(1, "bore diameter", "62.000", "0.015", "0.015"),
                                   (2, "flange thickness", "18.00", "0.10", "0.10")]),
    ("DRW-8315", "ITM-2223", "B", [(1, "inside diameter", "28.00", "0.15", "0.15"),
                                   (2, "ring cross section", "3.53", "0.05", "0.05")]),
]

GAUGES = [
    # id, name, calibration due (days ahead of the company date; negative is before it)
    ("GAU-331", "Bore gauge, 75 to 100 mm", 60),
    ("GAU-332", "Outside micrometer, 25 to 50 mm, first article bench", 45),
    ("GAU-333", "Height gauge, 600 mm, first article bench", 90),
    ("GAU-334", "Inside micrometer, 25 to 50 mm", -10),
]

# id, item, drawing, revision measured to, reason, days ago inspected, inspector, quality engineer, [(balloon, value, gauge)]
REPORTS = [
    ("FAI-8001", "ITM-2211", "DRW-8311", "B", "new part", 3, "EMP-422", "EMP-406",
     [(1, "85.020", "GAU-331"), (2, "180.1", "GAU-333"), (3, "19.96", "GAU-332")]),
    ("FAI-8002", "ITM-2203", "DRW-8312", "E", "changed part", 4, "EMP-421", "EMP-406",
     [(1, "31.990", "GAU-332"), (2, "30.006", "GAU-332"), (3, "412.2", "GAU-333")]),
    ("FAI-8003", "ITM-2213", "DRW-8313", "C", "changed part", 5, "EMP-421", "EMP-406",
     [(1, "45.003", "GAU-332"), (3, "485.8", "GAU-333")]),
    ("FAI-8004", "ITM-2201", "DRW-8314", "C", "changed part", 6, "EMP-422", "EMP-406",
     [(1, "62.004", "GAU-331"), (2, "18.02", "GAU-332")]),
    ("FAI-8005", "ITM-2223", "DRW-8315", "B", "new part", 3, "EMP-429", "EMP-407",
     [(1, "28.05", "GAU-334"), (2, "3.55", "GAU-332")]),
    ("FAI-8006", "ITM-2209", "DRW-8399", "A", "new part", 0, "EMP-422", "EMP-406",
     [(1, "35.010", "GAU-332")]),
]


def _report(fid, item, drw, rev, reason, ago, by, qe, values, today):
    return {"id": fid, "item_id": item, "drawing_id": drw, "drawing_revision": rev, "reason": reason,
            "inspected_on": d_ago(today, ago), "inspector_id": by, "quality_engineer_id": qe, "status": "submitted",
            "measurements": [{"balloon": b, "value": v, "gauge_id": g} for b, v, g in values]}


def build_first_article(today: date) -> dict:
    return {
        "qms_fa_rules": {rid: {"id": rid, "title": t, "text": x} for rid, t, x in FA_RULES},
        "qms_drawings": {i: {"id": i, "item_id": item, "revision": rev,
                             "characteristics": [{"balloon": b, "characteristic": c, "nominal": n, "minus": mi, "plus": pl,
                                                  "key": False} for b, c, n, mi, pl in chars]}
                         for i, item, rev, chars in DRAWINGS},
        "qms_gauges": {g: {"id": g, "name": n, "calibration_due": d_ago(today, -ahead)} for g, n, ahead in GAUGES},
        "qms_first_articles": {r[0]: _report(*r, today) for r in REPORTS},
    }


FIRST_ARTICLE_TEMPLATES = [
    ("ITM-2211", "DRW-8311", "B", [(1, "85.004", "GAU-331"), (2, "180.0", "GAU-333"), (3, "20.02", "GAU-332")]),
    ("ITM-2201", "DRW-8314", "D", [(1, "62.006", "GAU-331"), (2, "17.98", "GAU-332")]),
]


def first_article_submitted(store, n: int):
    """A first article report is submitted: FAI-8070 onward, from the two templates in turn, every value in tolerance."""
    today = store.settings.plant_today
    item, drw, rev, values = FIRST_ARTICLE_TEMPLATES[n % len(FIRST_ARTICLE_TEMPLATES)]
    fid = f"FAI-{first_free(store.data['qms_first_articles'], 'FAI-', 8070, passed_over=(8099,))}"
    store.data["qms_first_articles"][fid] = _report(fid, item, drw, rev, "changed part", 0, "EMP-422", "EMP-406", values,
                                                    today)
    return fid, f"First article report {fid} for {item} is submitted on {long_date(d_ago(today, 0))}."
