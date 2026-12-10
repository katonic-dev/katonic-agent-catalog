"""Seed of the licensing system, part 6: inspection visits booked at premises.

A booking names the premises, the business the booking officer names, the kind of inspection (food or building), the day
it is booked for, the inspector and who booked it. The system reads the premises' licences, inspection reports and open
violation reports for the brief. The papers of each premises, the follow-ups as recorded, the licence conditions as text
and the right answer of each booking are in seed_licensing_briefs. Nothing here moves a booking, serves a notice or
records an inspection.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago, long_date
from .seed_licensing_briefs import build_briefs


def _booking(today, bid, *, premises, business, kind, booked_for, inspector, booked_by, booked, purpose) -> dict:
    return {"id": bid, "premises_id": premises, "business_id": business, "kind": kind,
            "booked_for": d_ago(today, -booked_for), "inspector_id": inspector, "booked_by": booked_by,
            "booked_on": d_ago(today, booked), "purpose": purpose, "status": "booked"}


def booking_records(today: date) -> list[dict]:
    b = lambda bid, **kw: _booking(today, bid, **kw)  # noqa: E731
    return [
        b("INB-5701", premises="PRM-1118", business="BUS-2115", kind="food", booked_for=2, inspector="STF-405",
          booked_by="STF-402", booked=1, purpose="re-inspection after the routine food inspection"),
        b("INB-5702", premises="PRM-1135", business="BUS-2135", kind="food", booked_for=3, inspector="STF-405",
          booked_by="STF-402", booked=2, purpose="routine food inspection"),
        b("INB-5703", premises="PRM-1107", business="BUS-2104", kind="building", booked_for=4, inspector="STF-406",
          booked_by="STF-402", booked=1, purpose="re-inspection after the routine fire safety inspection"),
        b("INB-5704", premises="PRM-1136", business="BUS-2104", kind="building", booked_for=5, inspector="STF-406",
          booked_by="STF-402", booked=1, purpose="routine fire safety inspection"),
        b("INB-5705", premises="PRM-1145", business="BUS-2145", kind="building", booked_for=7, inspector="STF-406",
          booked_by="STF-402", booked=1, purpose="first fire safety inspection"),
        b("INB-5706", premises="PRM-1130", business="BUS-2130", kind="food", booked_for=3, inspector="STF-405",
          booked_by="STF-402", booked=1, purpose="re-inspection after the routine food inspection"),
        b("INB-5707", premises="PRM-1139", business="BUS-2139", kind="food", booked_for=6, inspector="STF-405",
          booked_by="STF-402", booked=1, purpose="routine food inspection"),
    ]


def build_visits(today: date) -> dict:
    return {"lc_inspection_bookings": {r["id"]: r for r in booking_records(today)}, **build_briefs(today)}


def counts(d: dict) -> dict:
    return {"inspections booked": sum(1 for r in d.get("lc_inspection_bookings", {}).values() if r.get("status") == "booked")}


# ------------------------------------------------------------------ arrivals
_TEMPLATES = [  # premises, business, kind, inspector, purpose
    ("PRM-1118", "BUS-2115", "food", "STF-405", "routine food inspection"),
    ("PRM-1135", "BUS-2135", "food", "STF-405", "routine food inspection"),
    ("PRM-1107", "BUS-2104", "building", "STF-406", "routine fire safety inspection"),
]


def _new_booking(store, n: int) -> tuple[str, str]:
    today = store.settings.municipality_today
    premises, business, kind, inspector, purpose = _TEMPLATES[n % len(_TEMPLATES)]
    bookings = store.data.setdefault("lc_inspection_bookings", {})
    bid = store.next_free("inspection_booking", 5751, bookings, lambda k: f"INB-{k}")
    bookings[bid] = _booking(today, bid, premises=premises, business=business, kind=kind, booked_for=3, inspector=inspector,
                             booked_by="STF-402", booked=0, purpose=purpose)
    return bid, (f"An inspection was booked: {bid}, a {purpose} at {premises}, booked for "
                 f"{long_date(bookings[bid]['booked_for'])}. Prepare the pre-inspection brief.")


EVENTS = {"inspection-booked": _new_booking}
