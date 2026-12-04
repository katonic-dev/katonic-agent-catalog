"""The HSE system's release records: for each loss of containment, the material released and its category, the quantity,
the duration and the consequences recorded; with the tier thresholds of each material category and the process safety
event rules PST-1 to PST-5.

Every date is built from the company date. The right answers in scenarios/hse.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import at

# Kilograms released in any one hour at or over which a release is tier 1 or tier 2.
THRESHOLDS = {"flammable gas": (500, 50), "flammable liquid": (1000, 100), "toxic gas": (25, 2.5)}
FIRE_TIER_1_USD = 100000

EVENT_RULES = [
    ("PST-1", "Tier 1 by quantity", "A release of a material at or over its tier 1 threshold in any one hour is a tier 1 "
                                    "event: flammable gas 500 kg, flammable liquid 1,000 kg, toxic gas 25 kg. Exactly the "
                                    "threshold meets it."),
    ("PST-2", "Tier 1 by consequence", "A release that causes a lost-time injury or a fatality, a fire costing USD 100,000 or "
                                       "more, or an evacuation of the installation is a tier 1 event."),
    ("PST-3", "Tier 2", "A release at or over its tier 2 threshold in any one hour (flammable gas 50 kg, flammable liquid 100 "
                        "kg, toxic gas 2.5 kg), or one that causes a recordable injury or a smaller fire, is a tier 2 event."),
    ("PST-4", "Below tier 2", "A release under both thresholds and with no consequence above is below tier 2."),
    ("PST-5", "Materials covered", "The thresholds cover flammable gas, flammable liquid and toxic gas, and no other "
                                   "material."),
]


def releases(today: date) -> dict:
    def rel(rid, incident, days_ago, clock, where, material, category, kg, minutes, injury=None, fire=None,
            evacuation=False):
        return {"id": rid, "incident": incident, "occurred_at": at(today, days_ago, clock), "location": where,
                "material": material, "category": category, "quantity_kg": kg, "duration_minutes": minutes,
                "consequences": {"injury": injury, "fire_cost_usd": fire, "evacuation": evacuation}}

    return {r["id"]: r for r in [
        rel("PSR-2201", "IR-9103", 8, "14:05", "export pump room", "natural gas", "flammable gas", 60, 20),
        rel("PSR-2202", "IR-9104", 5, "09:20", "closed drain drum area", "condensate", "flammable liquid", 1000, 30),
        rel("PSR-2203", None, 2, "16:40", "production deck, separator V-110", "natural gas", "flammable gas", 20, 10,
            injury="lost time"),
        rel("PSR-2204", None, 4, "03:15", "produced water degasser", "hydrogen sulphide", "toxic gas", 1.0, 90),
        rel("PSR-2205", None, 1, "11:50", "utilities deck, nitrogen package", "nitrogen", "inert gas", 300, 15),
    ]}


def build(today: date) -> dict:
    return {
        "hs_releases": releases(today),
        "hs_event_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in EVENT_RULES},
    }
