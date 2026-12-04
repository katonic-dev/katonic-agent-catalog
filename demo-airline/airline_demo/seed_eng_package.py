"""Seed of the engineering system, the part of Maintenance Work Package Draft: the planned checks (CHK-9101 to CHK-9104),
the airworthiness directives with their compliance on each aircraft, the job cards that give each task, deferred defect
and directive its zone, estimated hours, tools and parts, and the parts held in stores at the home base.

A check's work package is drawn from three sources: the programme tasks overdue, due or cannot tell on the aircraft's
due list, its open deferred defects, and the directives still open on it. A line with no job card cannot be planned.
Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

ZONES = {
    "100": "Zone 100, lower fuselage and cargo holds",
    "200": "Zone 200, cabin and flight deck",
    "400": "Zone 400, power plant",
    "700": "Zone 700, landing gear",
}


def planned_checks(today: date) -> list[dict]:
    def chk(cid, aid, kind, days_ahead):
        return {"id": cid, "aircraft_id": aid, "check": kind, "planned_on": d_ago(today, -days_ahead),
                "station_id": "STN-11", "planned_by": "maintenance planning"}
    return [chk("CHK-9101", "ACF-302", "weekly check", 5), chk("CHK-9102", "ACF-303", "weekly check", 6),
            chk("CHK-9103", "ACF-304", "weekly check", 7), chk("CHK-9104", "ACF-305", "weekly check", 8)]


def directives(today: date) -> list[dict]:
    return [
        {"id": "DIR-0601", "title": "Inspection of the forward cargo door hinge fittings", "applies_to": "narrowbody jet",
         "issued_on": d_ago(today, 40), "comply_within_days": 120,
         "compliance": {"ACF-301": d_ago(today, 12), "ACF-302": None, "ACF-303": d_ago(today, 20), "ACF-304": None}},
        {"id": "DIR-0602", "title": "Inspection of the propeller de-ice brush blocks", "applies_to": "regional turboprop",
         "issued_on": d_ago(today, 90), "comply_within_days": 60,
         "compliance": {"ACF-305": d_ago(today, 35), "ACF-306": d_ago(today, 33)}},
    ]


def _card(source, zone, hours, tools, parts=()):
    return {"source": source, "zone": zone, "estimated_hours": hours, "tools": list(tools),
            "parts": [{"part_number": p, "quantity": q} for p, q in parts]}


# The job cards: one for each programme task, deferred defect and directive that maintenance planning has written up.
# DFR-3131 has none yet.
JOB_CARDS = [
    _card("MPT-101", "400", 6.0, ["borescope kit"]),
    _card("MPT-102", "700", 2.5, ["grease gun"], [("33-0102", 2)]),
    _card("MPT-103", "200", 3.0, ["battery tester"], [("33-5120", 6)]),
    _card("MPT-104", "700", 4.0, ["brake wear gauge", "wheel jack"]),
    _card("MPT-201", "400", 3.0, ["borescope kit"]),
    _card("MPT-202", "200", 2.0, [], [("25-6031", 1)]),
    _card("MPT-203", "700", 2.0, ["grease gun"], [("33-0102", 1)]),
    _card("DFR-3101", "200", 0.5, [], [("33-1140", 1)]),
    _card("DFR-3102", "200", 1.0, [], [("38-2210", 1)]),
    _card("DFR-3111", "200", 2.0, ["avionics test set"], [("34-4410", 1)]),
    _card("DFR-3112", "200", 1.0, [], [("25-1180", 1)]),
    _card("DFR-3121", "100", 0.5, [], [("33-2215", 1)]),
    _card("DFR-3132", "200", 0.5, [], [("25-3340", 1)]),
    _card("DFR-3141", "400", 3.0, ["de-ice test set"], [("30-6120", 1)]),
    _card("DFR-3151", "200", 0.5, [], [("23-4410", 1)]),
    _card("DIR-0601", "100", 5.0, ["eddy current kit"]),
    _card("DIR-0602", "400", 2.0, ["de-ice test set"]),
]

# The parts in stores at the home base, as the stores system holds them on the company date.
STORES = [
    ("33-0102", "landing gear grease, 1 kg", 10), ("33-5120", "emergency light battery", 6),
    ("25-6031", "first aid kit refill", 2), ("34-4410", "weather radar display unit", 0),
    ("25-1180", "passenger seat recline actuator", 3), ("33-2215", "cargo hold light assembly", 1),
    ("25-3340", "overhead bin latch", 4), ("30-6120", "propeller de-ice brush block", 2),
    ("33-1140", "cabin reading light", 5), ("38-2210", "lavatory hand dryer", 1), ("23-4410", "interphone handset", 2),
]


def build_package(today: date) -> dict:
    return {"en_planned_checks": {x["id"]: x for x in planned_checks(today)},
            "en_directives": {x["id"]: x for x in directives(today)},
            "en_job_cards": list(JOB_CARDS),
            "en_stores": [{"part_number": p, "description": t, "on_hand": n} for p, t, n in STORES]}
