"""Seed of the engineering system, the part of Repetitive Defect Report: the defects recorded on each aircraft over the
60 days before the company date, each with its system chapter and its rectification, as the reliability office keeps them.

A chapter is a system of the aircraft by number and name (21 air conditioning, 33 lights and so on). A chapter left empty
was not recorded. Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

# Three or more defects on one chapter within this many days, first to last, are repetitive. Exactly this many is within.
REPEAT_COUNT = 3
REPEAT_DAYS = 15
LOOK_BACK_DAYS = 60


def _rdf(today: date, rid: str, aircraft: str, days_ago: int, chapter: str | None, defect: str, rectification: str) -> dict:
    return {"id": rid, "aircraft_id": aircraft, "day": d_ago(today, days_ago), "chapter": chapter, "defect": defect,
            "rectification": rectification}


def defect_history(today: date) -> list[dict]:
    t = today
    return [
        # ACF-301: two cabin lights a month apart, nothing repetitive
        _rdf(t, "RDF-1101", "ACF-301", 40, "33 lights", "Reading light at row 12 inoperative.", "Lamp replaced."),
        _rdf(t, "RDF-1102", "ACF-301", 8, "33 lights", "Logo light on the left side inoperative.", "Lamp replaced."),
        _rdf(t, "RDF-1103", "ACF-301", 20, "38 water", "Lavatory tap at the front drips.", "Washer replaced."),
        # ACF-302: three air conditioning defects within 10 days
        _rdf(t, "RDF-1111", "ACF-302", 12, "21 air conditioning", "Cabin temperature at the rear too warm.", "Sensor reset."),
        _rdf(t, "RDF-1112", "ACF-302", 7, "21 air conditioning", "Cabin temperature at the rear too warm.", "Valve adjusted."),
        _rdf(t, "RDF-1113", "ACF-302", 2, "21 air conditioning", "Rear cabin too warm on the climb.", "Sensor replaced."),
        _rdf(t, "RDF-1114", "ACF-302", 30, "32 landing gear", "Nose wheel steering slow to centre.", "Actuator adjusted."),
        # ACF-303: three lights exactly 15 days first to last; three equipment defects over 16 days
        _rdf(t, "RDF-1121", "ACF-303", 25, "33 lights", "Forward cargo hold light inoperative.", "Lamp replaced."),
        _rdf(t, "RDF-1122", "ACF-303", 18, "33 lights", "Forward cargo hold light flickers.", "Connector cleaned."),
        _rdf(t, "RDF-1123", "ACF-303", 10, "33 lights", "Forward cargo hold light inoperative.", "Light assembly replaced."),
        _rdf(t, "RDF-1124", "ACF-303", 36, "25 equipment", "Galley drain at the front slow.", "Drain flushed."),
        _rdf(t, "RDF-1125", "ACF-303", 28, "25 equipment", "Galley oven 1 slow to heat.", "Element replaced."),
        _rdf(t, "RDF-1126", "ACF-303", 20, "25 equipment", "Galley drain at the front slow.", "Drain flushed."),
        # ACF-304: a defect with no chapter recorded
        _rdf(t, "RDF-1131", "ACF-304", 9, None, "Intermittent caution light on the overhead panel.", "Reset on the ground."),
        _rdf(t, "RDF-1132", "ACF-304", 15, "25 equipment", "Overhead bin latch at row 9 worn.", "Deferred."),
        # ACF-305 and ACF-306: one each
        _rdf(t, "RDF-1141", "ACF-305", 11, "30 ice and rain protection", "Windshield wiper on the right side streaks.",
             "Blade replaced."),
        _rdf(t, "RDF-1151", "ACF-306", 6, "23 communications", "Cabin interphone handset at the rear crackles.",
             "Deferred."),
    ]


def build_repeats(today: date) -> dict:
    return {"en_defect_history": defect_history(today)}
