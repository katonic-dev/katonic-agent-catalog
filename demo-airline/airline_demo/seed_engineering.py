"""Seed of the engineering system: the deferred defects of each aircraft with the deferral categories of the airline's
deferral scheme, and what each agent of the engineering and safety desk adds.

A deferred defect names its aircraft, what was found, the deferral category the certifying engineer gave it (or none,
when it was not recorded), the day it was deferred, its status and any extension the maintenance controller recorded. One
closed by the change that closes it also holds its closure.
The last day it may stay deferred is the day it was deferred plus the category's interval, plus any extension. Each
function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago
from .seed_eng_control import build_control
from .seed_eng_due import build_due
from .seed_eng_package import build_package
from .seed_eng_repeats import build_repeats
from .seed_eng_trend import build_trend
from .seed_eng_damage import build_damage
from .seed_eng_directives import build_directives
from .seed_eng_techlog import build_techlog
from .seed_eng_safety import new_safety_report, safety_reports
from .seed_operations import aircraft_records

# The deferral categories of the airline's deferral scheme: the interval in calendar days from the day of deferral.
DEFERRAL_CATEGORIES = {
    "B": {"category": "B", "interval_days": 3, "text": "Rectify within 3 calendar days of the day of deferral."},
    "C": {"category": "C", "interval_days": 10, "text": "Rectify within 10 calendar days of the day of deferral."},
    "D": {"category": "D", "interval_days": 120, "text": "Rectify within 120 calendar days of the day of deferral."},
}


def _dfr(today: date, did: str, aircraft: str, title: str, category: str | None, days_ago: int, status: str = "open",
         extension: dict | None = None) -> dict:
    return {"id": did, "aircraft_id": aircraft, "title": title, "category": category, "deferred_on": d_ago(today, days_ago),
            "status": status, "extension": extension, "deferred_by": "certifying engineer, line maintenance"}


def deferred_defects(today: date) -> list[dict]:
    t = today
    return [
        # ACF-301: every deferral within its limit; a closed one, long past its limit, that must not count
        _dfr(t, "DFR-3101", "ACF-301", "Cabin reading light at row 14 inoperative", "C", 4),
        _dfr(t, "DFR-3102", "ACF-301", "Lavatory hand dryer at the rear inoperative", "D", 30),
        _dfr(t, "DFR-3103", "ACF-301", "Galley oven 2 door latch stiff", "B", 20, status="closed"),
        # ACF-302: one overdue
        _dfr(t, "DFR-3111", "ACF-302", "Weather radar display flickers on the first officer's side", "B", 5),
        _dfr(t, "DFR-3112", "ACF-302", "Passenger seat 22F recline inoperative", "C", 2),
        # ACF-303: one due on the company date
        _dfr(t, "DFR-3121", "ACF-303", "Cargo hold light in the forward hold inoperative", "C", 10),
        # ACF-304: one with no category recorded
        _dfr(t, "DFR-3131", "ACF-304", "Cockpit door camera image intermittent", None, 1),
        _dfr(t, "DFR-3132", "ACF-304", "Overhead bin latch at row 9 worn", "D", 12),
        # ACF-305: past its first limit, within it after an extension
        _dfr(t, "DFR-3141", "ACF-305", "Propeller de-ice indication on the left side intermittent", "C", 12,
             extension={"granted_on": d_ago(t, 3), "days": 5, "by": "maintenance controller",
                        "reference": "EXT-3141-1"}),
        # ACF-306: one within its limit
        _dfr(t, "DFR-3151", "ACF-306", "Cabin interphone handset at the rear crackles", "C", 1),
    ]


def build_engineering(today: date) -> dict:
    return {"en_deferral_categories": dict(DEFERRAL_CATEGORIES),
            "en_defects": {r["id"]: r for r in deferred_defects(today)},
            # The engineering file of each aircraft, which holds its review drafts. A list, so the aircraft ids stay
            # the operations system's record set alone.
            "en_review_files": [{"id": a["id"]} for a in aircraft_records(today)],
            "en_safety_reports": {r["id"]: r for r in safety_reports(today)},
            **build_due(today), **build_package(today), **build_techlog(today),
            **build_repeats(today),
            **build_trend(today),
            **build_damage(today),
            **build_directives(today),
            **build_control(DEFERRAL_CATEGORIES)}


def counts(d: dict) -> dict:
    return {"open deferred defects": sum(1 for x in d.get("en_defects", {}).values() if x["status"] == "open"),
            "safety reports": len(d.get("en_safety_reports", {}))}


def _new_safety_report(store, n: int):
    reports = store.data.setdefault("en_safety_reports", {})
    rid = store.next_free("safety-report", 8170, reports, lambda k: f"ASR-{k}")
    reports[rid] = new_safety_report(store.settings.airline_today, rid)
    r = reports[rid]
    return rid, (f"A safety report was received: {rid}, a {r['event_category']} on {r['flight_number']} reported by the "
                 f"{r['reporter_role']}. Triage it.")


EVENTS: dict = {"safety-report": _new_safety_report}
