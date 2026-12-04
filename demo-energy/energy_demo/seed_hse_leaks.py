"""The HSE system's methane leak detection and repair records: for each leak detection survey of the Tolland Alpha
installation, the leaks found with the component, the day found, the emission rate measured, the first repair attempt,
the repair and the re-survey; with the leak repair rules MLR-1 to MLR-4.

Every date is built from the company date. The right answers in scenarios/hse.*.md are written for 2026-11-30.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

FIRST_ATTEMPT_DAYS = 5
REPAIR_DAYS = 30
RESURVEY_DAYS = 15

LEAK_RULES = [
    ("MLR-1", "First attempt", "A first repair attempt is made within 5 days of the leak being found. Exactly 5 days is in "
                               "time."),
    ("MLR-2", "Repair", "A leak is repaired within 30 days of being found."),
    ("MLR-3", "Re-survey", "A repaired leak is re-surveyed within 15 days of the repair, and the re-survey finds no leak."),
    ("MLR-4", "Emission rate", "The deadlines apply to leaks with an emission rate measured. A leak with none measured is "
                               "not judged by them."),
]


def surveys(today: date) -> dict:
    def ago(n):
        return d_ago(today, n) if n is not None else None

    def leak(lid, component, found, rate, attempt=None, repaired=None, resurveyed=None, clear=None):
        return {"leak": lid, "component": component, "found_on": ago(found), "rate_g_per_h": rate,
                "first_attempt_on": ago(attempt), "repaired_on": ago(repaired), "resurveyed_on": ago(resurveyed),
                "resurvey_found_no_leak": clear}

    def survey(sid, days_ago, area, leaks):
        return {"id": sid, "installation": "Tolland Alpha", "area": area, "surveyed_on": d_ago(today, days_ago),
                "reviewed_on": today.isoformat(), "leaks": leaks}

    return {s["id"]: s for s in [
        survey("LDS-2301", 40, "gas compression module", [
            leak("MLK-2311", "compressor K-201 suction flange", 40, 120, attempt=38, repaired=36, resurveyed=30, clear=True),
            leak("MLK-2312", "fuel gas filter drain valve stem", 40, 45, attempt=35, repaired=28, resurveyed=20, clear=True),
        ]),
        survey("LDS-2302", 34, "separation module", [
            leak("MLK-2321", "separator V-110 level bridle connector", 34, 80, attempt=26, repaired=20, resurveyed=12,
                 clear=True),
            leak("MLK-2322", "gas outlet valve packing", 34, 210, attempt=31),
        ]),
        survey("LDS-2303", 20, "export metering skid", [
            leak("MLK-2331", "meter run block valve stem", 20, 60, attempt=18, repaired=17),
        ]),
        survey("LDS-2304", 3, "flare knock-out drum area", [
            leak("MLK-2341", "knock-out drum pump seal", 3, None, attempt=2),
            leak("MLK-2342", "sample point needle valve", 3, 15),
        ]),
    ]}


def build(today: date) -> dict:
    return {
        "hs_leak_surveys": surveys(today),
        "hs_leak_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in LEAK_RULES},
    }
