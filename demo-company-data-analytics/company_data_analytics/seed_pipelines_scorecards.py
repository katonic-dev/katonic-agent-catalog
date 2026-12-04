"""Seed of the scorecards part of the pipelines and data quality system: the scorecard rules DT-QS-1 to DT-QS-4, the
monthly tallies of the quality checks of each domain by quality dimension (DTCT-*: how many check runs there were and
how many passed), and the scorecard requests DTSC-801 to DTSC-803, one for each of three domains.

Data Quality Scorecard reads one request with each quality dimension of the month measured against its target and
against the quarter before it, and each quality incident of the domain still open, with its age.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at, period_of

RULES = [
    ("DT-QS-1", "Pass rate", "The pass rate of a quality dimension is the check runs that passed over the check runs of "
     "the month, to one decimal place. The target is 98.0 percent; a pass rate exactly on the target meets it."),
    ("DT-QS-2", "Trend", "The trend sets the month's pass rate against the pass rate of the three months before it "
     "taken together. A move of 1.0 point or more either way is up or down, exactly 1.0 included; less is steady."),
    ("DT-QS-3", "No checks", "A quality dimension with no check run in the month has no pass rate and is named as "
     "having no checks."),
    ("DT-QS-4", "Open incidents", "Every quality incident of the domain still open is listed with its age in days, from "
     "the day it was opened to the day of the scorecard."),
]
DIMENSIONS = ("completeness", "validity", "uniqueness", "timeliness")
TARGET = 98.0
# scorecard, domain, the month as (runs, passed) for each dimension, the quarter before as (runs, passed) for each
SCORECARDS = [
    ("DTSC-801", "DTD-1",
     {"completeness": (1200, 1188), "validity": (1200, 1150), "uniqueness": (600, 600), "timeliness": (1200, 1176)},
     {"completeness": (3600, 3540), "validity": (3600, 3560), "uniqueness": (1800, 1800), "timeliness": (3600, 3492)}),
    ("DTSC-802", "DTD-3",
     {"completeness": (1000, 940), "validity": (1000, 995), "uniqueness": (500, 500), "timeliness": (0, 0)},
     {"completeness": (3000, 2955), "validity": (3000, 2985), "uniqueness": (1500, 1500), "timeliness": (0, 0)}),
    ("DTSC-803", "DTD-4",
     {"completeness": (800, 790), "validity": (800, 798), "uniqueness": (400, 400), "timeliness": (800, 785)},
     {"completeness": (2400, 2370), "validity": (2400, 2388), "uniqueness": (1200, 1200), "timeliness": (2400, 2340)}),
]
STATUS = "open, awaiting the domain owner and the chief data officer"


def _split(total: int) -> list:
    """A quarter's count over its three months, the remainder in the latest."""
    each = total // 3
    return [each, each, total - 2 * each]


def build(today: date) -> dict:
    tallies, n = {}, 0
    for _, domain, month, quarter in SCORECARDS:
        for dim in DIMENSIONS:
            rows = [(period_of(today, 1), *month[dim])]
            runs3, passed3 = _split(quarter[dim][0]), _split(quarter[dim][1])
            rows += [(period_of(today, 4 - k), runs3[k], passed3[k]) for k in range(3)]
            for period, runs, passed in rows:
                n += 1
                tallies[f"DTCT-{n}"] = {"id": f"DTCT-{n}", "domain_id": domain, "dimension": dim, "period": period,
                                        "runs": runs, "passed": passed}
    return {
        "pi_scorecard_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "pi_check_tallies": tallies,
        "pi_scorecards": {s: {"id": s, "domain_id": domain, "period": period_of(today, 1),
                              "opened_at": at(today, 0, "06:30"), "status": STATUS}
                          for s, domain, _, _ in SCORECARDS},
    }


def counts(d: dict) -> dict:
    return {"quality scorecards": len(d.get("pi_scorecards", {}))}


def _arrive(store, n: int):
    """A new monthly scorecard of the sales domain, a copy of DTSC-801."""
    sid = f"DTSC-{901 + n}"
    source = store.data["pi_scorecards"]["DTSC-801"]
    store.data["pi_scorecards"][sid] = {**{k: v for k, v in source.items() if not k.endswith("_drafts")},
                                        "id": sid, "opened_at": at(store.settings.company_today, 0, "06:45")}
    return sid, f"A data quality scorecard, {sid}, was opened for the sales domain. It awaits the domain owner."


EVENTS = {"quality-scorecard": _arrive}
