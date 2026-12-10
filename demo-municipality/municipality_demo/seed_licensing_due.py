"""Seed of the licensing system, part 8: the food premises' risk categories and the intervention frequencies.

Each food business at premises has a risk category, A to E, set by the environmental health manager, and each category an
intervention frequency, the months between food inspections (IF-1 to IF-5). The next inspection falls due that many months
after the last food inspection, which is the latest food inspection report held at the premises or, where none is held,
the date the category records. The months the system plans are the authority's month and the three after it. Nothing here
sets a category, books a visit or records an inspection. The papers a planner of the programme reads, the programme
policy and the inspectors' weekly capacity are in seed_licensing_programme.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago
from .seed_licensing_programme import build_programme

FREQUENCIES = {
    "IF-1": {"id": "IF-1", "category": "A", "months": 6, "rule": "Category A premises are inspected every 6 months."},
    "IF-2": {"id": "IF-2", "category": "B", "months": 12, "rule": "Category B premises are inspected every 12 months."},
    "IF-3": {"id": "IF-3", "category": "C", "months": 18, "rule": "Category C premises are inspected every 18 months."},
    "IF-4": {"id": "IF-4", "category": "D", "months": 24, "rule": "Category D premises are inspected every 24 months."},
    "IF-5": {"id": "IF-5", "category": "E", "months": 36, "rule": "Category E premises are inspected every 36 months."},
}


def _rating(today, rid, *, premises, business, category, set_days, last_days=None) -> dict:
    return {"id": rid, "premises_id": premises, "business_id": business, "category": category,
            "set_on": d_ago(today, set_days), "set_by": "STF-404",
            "last_inspected_on": d_ago(today, last_days) if last_days is not None else None}


def rating_records(today: date) -> list[dict]:
    r = lambda rid, **kw: _rating(today, rid, **kw)  # noqa: E731
    return [
        r("FRC-5801", premises="PRM-1104", business="BUS-2101", category="B", set_days=19),
        r("FRC-5802", premises="PRM-1118", business="BUS-2115", category="A", set_days=3),
        r("FRC-5803", premises="PRM-1121", business="BUS-2121", category="C", set_days=58),
        r("FRC-5804", premises="PRM-1135", business="BUS-2135", category="B", set_days=362),
        r("FRC-5805", premises="PRM-1139", business="BUS-2139", category="A", set_days=292),
        # No food inspection report is held at these three: the category records the last inspection.
        r("FRC-5806", premises="PRM-1151", business="BUS-2151", category="E", set_days=1064, last_days=1065),
        r("FRC-5807", premises="PRM-1150", business="BUS-2150", category="E", set_days=1063, last_days=1064),
        r("FRC-5808", premises="PRM-1111", business="BUS-2122", category="B", set_days=349, last_days=350),
    ]


def _month(today: date, ahead: int) -> dict:
    total = today.year * 12 + today.month - 1 + ahead
    year, month = divmod(total, 12)
    first = date(year, month + 1, 1)
    nxt = date(year + (month + 1) // 12, (month + 1) % 12 + 1, 1)
    return {"id": first.strftime("%Y-%m"), "first_day": first.isoformat(),
            "last_day": date.fromordinal(nxt.toordinal() - 1).isoformat(), "authority_month": ahead == 0}


def build_due(today: date) -> dict:
    return {"lc_food_ratings": {r["id"]: r for r in rating_records(today)},
            "lc_intervention_frequencies": dict(FREQUENCIES),
            "lc_due_months": {m["id"]: m for m in (_month(today, n) for n in range(4))},
            **build_programme(today)}


def counts(d: dict) -> dict:
    return {"food risk categories": len(d.get("lc_food_ratings", {}))}
