"""Seed of the cases system, the complaints register: every complaint of a calendar year with the month it was received,
its service, the working days each stage took, its outcome and whether the service recorded a change from it, and the
ombudsman's decisions on the year's complaints. Merged in seed_cases.build_cases.

The register holds the authority's year and the three before it. It counts each stage in working days; where a service
entered a stage's dates by hand, it keeps the two dates as entered. A complaint here is counted, never named: it keeps no
resident and no officer. Nothing here answers, closes or publishes anything.

The words of each complaint (the complaint as the resident wrote it, the final reply, the lesson note) and the yearly
reports the authority published are in seed_cases_complaint_texts, merged here under their own keys. A complaint's words
are as the resident wrote them, and may name a person: no count and no field of the register does.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_cases_complaint_texts import complaint_texts, published_reports

STAGE_1_DAYS = 10
STAGE_2_DAYS = 20
TARGET_PERCENT = 90


def _month(today: date, year: int, number: int) -> str:
    """The month a complaint was received, YYYY-MM. In the authority's year, a month before the authority's month."""
    months = max(today.month - 1, 1) if year == today.year else 12
    return f"{year}-{1 + (number * 7) % months:02d}"


def _batch(today, year, start, service, n, outcome, days, *, escalate=0, s2_days=15, learning=False):
    return [{"id": f"CPL-{start + i}", "received_in": _month(today, year, start + i), "service_group": service,
             "stage_1_days": days, "stage_1_dates_entered": None, "stage_2_days": s2_days if i < escalate else None,
             "outcome": outcome, "change_recorded": learning and outcome in ("upheld", "partly upheld")}
            for i in range(n)]


def register_years(today: date) -> list[dict]:
    y = today.year
    years = []
    # The year three before the authority's: two complaints closed with no outcome recorded.
    c = (_batch(today, y - 3, 7001, "Waste", 8, "not upheld", 6)
         + _batch(today, y - 3, 7009, "Streets", 5, "partly upheld", 8, escalate=1, learning=True)
         + _batch(today, y - 3, 7014, "Environment", 2, None, 7))
    years.append({"year": y - 3, "complaints": c, "ombudsman": []})
    # Two years before: a complaint whose stage 1 dates, entered by hand, put the answer before the day it was received.
    c = (_batch(today, y - 2, 7101, "Waste", 7, "not upheld", 5)
         + _batch(today, y - 2, 7108, "Streets", 5, "upheld", 7, escalate=2, s2_days=19, learning=True))
    received = date(y - 2, today.month, min(today.day, 28)) - timedelta(days=45)
    bad = c[3]
    bad["received_in"] = received.isoformat()[:7]
    bad["stage_1_days"] = None
    bad["stage_1_dates_entered"] = {"received_on": received.isoformat(),
                                    "answered_on": (received - timedelta(days=3)).isoformat()}
    years.append({"year": y - 2, "complaints": c,
                  "ombudsman": [{"id": "OMB-7201", "complaint": "CPL-7109", "decision": "not upheld", "remedy": None}]})
    # The year before: whole, a stage 1 rate under the target, a service with fewer than five complaints.
    c = (_batch(today, y - 1, 7201, "Waste", 9, "not upheld", 6)
         + _batch(today, y - 1, 7210, "Waste", 4, "upheld", 12, escalate=2, s2_days=18, learning=True)
         + _batch(today, y - 1, 7214, "Streets", 6, "partly upheld", 8, escalate=1, s2_days=25, learning=True)
         + _batch(today, y - 1, 7220, "Environment", 3, "not upheld", 9))
    years.append({"year": y - 1, "complaints": c,
                  "ombudsman": [{"id": "OMB-7301", "complaint": "CPL-7211", "decision": "upheld", "remedy": "complied with"},
                                {"id": "OMB-7302", "complaint": "CPL-7215", "decision": "not upheld", "remedy": None}]})
    # The authority's year, not ended.
    c = (_batch(today, y, 7301, "Waste", 6, "not upheld", 5)
         + _batch(today, y, 7307, "Environment", 5, "upheld", 9, learning=True))
    years.append({"year": y, "complaints": c, "ombudsman": []})
    return years


def build_complaints(today: date) -> dict:
    years = register_years(today)
    return {"cs_complaint_years": {str(r["year"]): {"id": str(r["year"]), **r} for r in years},
            "cs_complaint_texts": complaint_texts(),
            "cs_complaint_reports": published_reports(today, years)}
