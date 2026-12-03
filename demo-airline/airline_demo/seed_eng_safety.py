"""Seed of the engineering system, the part of Safety Report Triage: the safety reports ASR-8101 to ASR-8106 and the
triage criteria SRT-1 to SRT-3 of the airline's safety management manual. ASR-8199 is not held.

A report holds what the reporter entered in fixed fields (the event category, the injury to any person, the damage to
the aircraft, the aircraft and the flight, when it happened) and a narrative in the reporter's own words. The triage reads
the fixed fields only. An injury not recorded is empty. Each function takes the company date, so every date is built from
it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

# The triage criteria: id, title, the rule in words.
CRITERIA = [
    ("SRT-1", "Accident", "A person seriously or fatally injured, or the aircraft substantially damaged or destroyed."),
    ("SRT-2", "Serious incident", "An event of a category the manual lists as a serious incident: runway excursion, loss "
                                  "of separation, fire or smoke on board, or engine failure in flight."),
    ("SRT-3", "Mandatory occurrence", "An accident, a serious incident, or an event of a category the manual lists as a "
                                      "mandatory occurrence: bird strike, tail strike, rejected take-off at high speed or "
                                      "unruly passenger. It is reported to the authority by the third day after it happened."),
]
SERIOUS = ("runway excursion", "loss of separation", "fire or smoke on board", "engine failure in flight")
MANDATORY = ("bird strike", "tail strike", "rejected take-off at high speed", "unruly passenger")
SERIOUS_INJURY = ("serious", "fatal")
ACCIDENT_DAMAGE = ("substantial", "destroyed")
FILE_WITHIN_DAYS = 3


def _asr(today, rid, days_ago, clock, aircraft, flight, category, injury, damage, role, narrative) -> dict:
    return {"id": rid, "occurred": at(today, days_ago, clock), "filed": at(today, max(days_ago - 1, 0), "09:00"),
            "aircraft_id": aircraft, "flight_number": flight, "event_category": category, "injury": injury,
            "aircraft_damage": damage, "reporter_role": role, "narrative": narrative}


def safety_reports(today: date) -> list[dict]:
    t = today
    return [
        _asr(t, "ASR-8101", 6, "14:20", "ACF-302", "Wrenmoor 301", "cabin equipment defect", "none", "none", "cabin crew",
             "A reading light over row 14 stayed on and could not be switched off for the whole flight."),
        _asr(t, "ASR-8102", 3, "07:35", "ACF-301", "Wrenmoor 101", "bird strike", "none", "none", "captain",
             "Bird strike on the climb out of Marlow Reach at about 800 feet. Engine readings normal; the flight continued."),
        _asr(t, "ASR-8103", 2, "21:05", "ACF-304", "Wrenmoor 316", "runway excursion", "none", "minor", "first officer",
             "On the landing roll in heavy rain the left main gear left the paved surface briefly before the turn-off."),
        _asr(t, "ASR-8104", 1, "16:50", "ACF-303", "Wrenmoor 611", "tail strike", "none", "substantial", "captain",
             "Tail contact on rotation. The tail skid and the skin behind it were damaged; the aircraft returned to stand."),
        _asr(t, "ASR-8105", 1, "11:40", "ACF-305", "Wrenmoor 121", "turbulence encounter", None, "none", "cabin crew",
             "Sudden turbulence during the drinks service. A cabin crew member fell against a seat."),
        _asr(t, "ASR-8106", 0, "08:10", "ACF-306", "Wrenmoor 133", "cabin equipment defect", "none", "none", "passenger",
             "It was terrifying. A trolley broke loose and came flying down the aisle, it could have killed someone and "
             "nobody seemed to care."),
    ]


def new_safety_report(today: date, rid: str) -> dict:
    """The safety report an arrival adds: a bird strike on the day of the company date."""
    return _asr(today, rid, 0, "06:45", "ACF-302", "Wrenmoor 303", "bird strike", "none", "none", "first officer",
                "A single bird strike on the approach into Marlow Reach. No damage found on the walk-round.")
