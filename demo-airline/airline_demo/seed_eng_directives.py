"""Seed of the engineering system, the part of Airworthiness Directive Applicability Pack: the new directives received
and not yet assessed, each with its text as the airworthiness authority wrote it, and the parts installed on the fleet
that a directive may name, each with its part number, its serial number and the modifications embodied on it.

DIR-0603 names part 32-3110 with serials 2100 through 2199 and leaves out an actuator with MOD-32-77 embodied. DIR-0604
names part 21-3140 with serials 500 to 549, below every unit the fleet carries. A serial or a modification record that
is not held is left empty. Each function takes the company date, so every date is built from it.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago


def new_directives(today: date) -> list[dict]:
    return [
        {"id": "DIR-0603", "title": "Main landing gear side brace actuator", "received_on": d_ago(today, 2),
         "effective_on": d_ago(today, 10), "comply_within_days": 90,
         "text": ("Airworthiness directive DIR-0603. Main landing gear side brace actuator. This directive applies to "
                  "main landing gear side brace actuators with part number 32-3110 and serial numbers 2100 through 2199 "
                  "inclusive, installed on any aircraft. It does not apply to an actuator on which modification "
                  "MOD-32-77 has been embodied. Reports have been received of cracking at the lower attachment lug of "
                  "the actuator. Inspect the lower attachment lug for cracks by eddy current within 90 days of the "
                  "effective date, and replace any cracked actuator before further flight. An actuator held as a spare "
                  "must be inspected before it is installed.")},
        {"id": "DIR-0604", "title": "Air cycle machine turbine bearing", "received_on": d_ago(today, 1),
         "effective_on": d_ago(today, 5), "comply_within_days": 180,
         "text": ("Airworthiness directive DIR-0604. Air cycle machine turbine bearing. This directive applies to air "
                  "cycle machines with part number 21-3140 and serial numbers 500 to 549, both included. Wear of the "
                  "turbine bearing has been found on several units. Replace the turbine bearing within 180 days of the "
                  "effective date.")},
    ]


def _part(aid: str, position: str, pn: str, title: str, serial: str | None, mods: list[str] | None) -> dict:
    return {"aircraft_id": aid, "position": position, "part_number": pn, "description": title,
            "serial_number": serial, "modifications": mods}


ACTUATOR, ACM = "main landing gear side brace actuator", "air cycle machine"

# The parts installed on the fleet, as the engineering system's component records hold them on the company date.
INSTALLED = [
    # ACF-301: one below the range, one exactly at its first serial
    _part("ACF-301", "left", "32-3110", ACTUATOR, "2098", []),
    _part("ACF-301", "right", "32-3110", ACTUATOR, "2100", []),
    # ACF-302: one within the range, one within it with the modification embodied
    _part("ACF-302", "left", "32-3110", ACTUATOR, "2150", []),
    _part("ACF-302", "right", "32-3110", ACTUATOR, "2160", ["MOD-32-77"]),
    # ACF-303: one exactly at the last serial, one with no serial recorded
    _part("ACF-303", "left", "32-3110", ACTUATOR, "2199", ["MOD-32-12"]),
    _part("ACF-303", "right", "32-3110", ACTUATOR, None, []),
    # ACF-304: one above the range, one within it with its modifications not recorded
    _part("ACF-304", "left", "32-3110", ACTUATOR, "2205", []),
    _part("ACF-304", "right", "32-3110", ACTUATOR, "2180", None),
    # The turboprops' air cycle machines, every one above DIR-0604's range
    _part("ACF-305", "pack 1", "21-3140", ACM, "610", []),
    _part("ACF-305", "pack 2", "21-3140", ACM, "611", []),
    _part("ACF-306", "pack 1", "21-3140", ACM, "612", []),
    _part("ACF-306", "pack 2", "21-3140", ACM, "640", []),
]


def build_directives(today: date) -> dict:
    # Lists, so the directive ids stay the record set of the directives already assessed.
    return {"en_new_directives": new_directives(today),
            "en_installed_parts": [dict(x) for x in INSTALLED]}
