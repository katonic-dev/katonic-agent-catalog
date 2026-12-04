"""Seed of the engineering system, the part of Technical Log Completeness Check: the technical log entries line
maintenance wrote on the four days before the company date.

An entry names the aircraft, the system chapter, the defect as described, the action taken (rectified or deferred, or
not stated), the rectification, whether a part was replaced and its part number, the deferral reference for a deferred
defect, and the certifying signature (the certifying engineer's authorisation number). A field not written is left
empty. Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago


def _tlg(today: date, tid: str, days_ago: int, aircraft: str, chapter: str, defect: str | None, action: str | None,
         rectification: str | None = None, part_replaced: bool = False, part_number: str | None = None,
         deferral: str | None = None, signature: str | None = "CE-0417") -> dict:
    return {"id": tid, "day": d_ago(today, days_ago), "aircraft_id": aircraft, "chapter": chapter, "defect": defect,
            "action": action, "rectification": rectification, "part_replaced": part_replaced, "part_number": part_number,
            "deferral_reference": deferral, "certifying_signature": signature}


def tech_log(today: date) -> list[dict]:
    t = today
    return [
        # The day before the company date: every entry complete, one deferred against a deferral held
        _tlg(t, "TLG-9101", 1, "ACF-301", "33 lights", "Logo light on the left side inoperative.", "rectified",
             "Lamp replaced and tested.", True, "33-4180"),
        _tlg(t, "TLG-9102", 1, "ACF-306", "23 communications", "Cabin interphone handset at the rear crackles.",
             "deferred", deferral="DFR-3151"),
        _tlg(t, "TLG-9103", 1, "ACF-303", "25 equipment", "Galley drain at the front slow.", "rectified",
             "Drain line flushed and tested."),
        # Two days before: a signature missing, a part number missing
        _tlg(t, "TLG-9111", 2, "ACF-302", "32 landing gear", "Nose wheel steering slow to centre.", "rectified",
             "Steering actuator adjusted and tested.", signature=None),
        _tlg(t, "TLG-9112", 2, "ACF-305", "30 ice and rain protection", "Windshield wiper on the right side streaks.",
             "rectified", "Wiper blade replaced.", True, None),
        _tlg(t, "TLG-9113", 2, "ACF-301", "38 water", "Lavatory tap at the rear drips.", "rectified", "Tap washer replaced.",
             True, "38-1102"),
        # Three days before: a deferral reference the system does not hold, a rectification not written
        _tlg(t, "TLG-9121", 3, "ACF-304", "25 equipment", "Overhead bin latch at row 11 worn.", "deferred",
             deferral="DFR-3199"),
        _tlg(t, "TLG-9122", 3, "ACF-302", "21 air conditioning", "Cabin temperature at the rear too warm.", "rectified",
             None),
        # Four days before: the action not stated
        _tlg(t, "TLG-9131", 4, "ACF-303", "34 navigation", "Standby compass light dim.", None),
        _tlg(t, "TLG-9132", 4, "ACF-306", "33 lights", "Reading light at row 4 inoperative.", "rectified",
             "Lamp replaced and tested.", True, "33-1140"),
    ]


def build_techlog(today: date) -> dict:
    entries = tech_log(today)
    return {"en_tech_log": {x["id"]: x for x in entries},
            "en_tech_log_days": [{"id": day} for day in sorted({x["day"] for x in entries})]}
