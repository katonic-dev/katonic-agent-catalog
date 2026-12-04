"""The HSE system's produced water discharge records: for each closed month of the Tolland Alpha installation, the
discharge permit, the volume of produced water discharged in each sampling week and the oil-in-water sample taken in it,
with the analysis method; with the produced water rules PWD-1 to PWD-4.

Every date is built from the company date. The right answers in scenarios/hse.*.md are written for 2026-11-30, when the
last closed month is October 2026.
"""

from __future__ import annotations

from datetime import date, timedelta

from .seed_hydrocarbons_deferment import month

SPOT_LIMIT_MG_L = 100
AVERAGE_LIMIT_MG_L = 30
REFERENCE_METHOD = "solvent extraction and gas chromatography"
PERMIT = "WDP-0412"

WATER_RULES = [
    ("PWD-1", "Each sample", "No oil-in-water sample is over 100 mg/l."),
    ("PWD-2", "Monthly average", "The month's average oil in water, each sample weighted by its week's discharge volume, is "
                                 "at or under 30 mg/l. Exactly 30 mg/l is within the limit."),
    ("PWD-3", "Sampling", "A sample is taken in each sampling week of the month in which produced water is discharged "
                          "(days 1 to 7, 8 to 14, 15 to 21, and 22 to the end of the month)."),
    ("PWD-4", "Method", "A sample counts only when analysed by the reference method, solvent extraction and gas "
                        "chromatography. The limits do not judge a sample analysed any other way."),
]


def months(today: date) -> dict:
    out = {}

    def add(back, weeks):
        pid, words, first, days = month(today, back)
        bounds = [(1, 7), (8, 14), (15, 21), (22, days)]
        rows = []
        for n, ((a, b), (wid, volume, oil, method)) in enumerate(zip(bounds, weeks)):
            sample = None if oil is None else {"taken_on": (first + timedelta(days=a + 1)).isoformat(), "oil_mg_l": oil,
                                               "method": method or REFERENCE_METHOD}
            rows.append({"week": wid, "from": (first + timedelta(days=a - 1)).isoformat(),
                         "to": (first + timedelta(days=b - 1)).isoformat(), "volume_m3": volume, "sample": sample})
        out[pid] = {"id": pid, "period": words, "installation": "Tolland Alpha", "permit": PERMIT, "weeks": rows}

    add(1, [("PWS-2401", 10500, 18, None), ("PWS-2402", 9800, 24, None), ("PWS-2403", 10200, 21, None),
            ("PWS-2404", 11000, 25, None)])
    add(2, [("PWS-2411", 10000, 28, None), ("PWS-2412", 10000, 32, None), ("PWS-2413", 10000, 30, None),
            ("PWS-2414", 10000, 30, None)])
    add(3, [("PWS-2421", 10000, 26, None), ("PWS-2422", 10000, 140, None), ("PWS-2423", 10000, 35, None),
            ("PWS-2424", 10000, 22, None)])
    add(4, [("PWS-2431", 10000, 20, None), ("PWS-2432", 9600, None, None),
            ("PWS-2433", 9900, 18, "a handheld fluorescence reader"), ("PWS-2434", 10400, 24, None)])
    return out


def build(today: date) -> dict:
    return {
        "hs_water_months": months(today),
        "hs_water_rules": {r: {"id": r, "title": t, "text": x} for r, t, x in WATER_RULES},
    }
