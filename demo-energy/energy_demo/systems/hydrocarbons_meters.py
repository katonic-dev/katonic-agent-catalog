"""Hydrocarbons, part 11: the verification review of a fiscal meter against the meter verification rules FMV-1 to FMV-5
(Fiscal Meter Verification Review).

For a meter the system checks that its latest proving is in date, that the meter factor lies within its limits and has
not drifted from the one before, and that its secondary instruments are calibrated in date. A meter the rules do not
cover is named. It applies no correction and changes no meter factor.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from ..seed_common import days_between, long_date
from ..seed_hydrocarbons_meters import (CALIBRATION_DAYS, COVERED, DRIFT_PERCENT, FACTOR_HIGH, FACTOR_LOW,
                                        PROVING_DAYS)
from .shared import Check, join, measure, plural, register_check

SILENT = "for the measurement engineer, the meter rules are silent"
ACT = "for the measurement engineer, meters to correct or prove"
CLEAR = "for the measurement engineer, the meter in order"
MARKS = ("met", "out of date", "outside limits", "drifting", "rules silent")


def build(d: dict, r: dict, today: str) -> dict:
    cut = r["reviewed_on"]
    ms = []
    if r["meter_kind"] != COVERED:
        ms.append(measure("meter", "FMV-5", "rules silent", f"{r['meter']} is a {r['meter_kind']}, and the rules cover "
                          f"{COVERED}s only: whether it is in order cannot be told from them.", r["meter"].split()[0]))
    else:
        p = r["provings"][-1]
        age = days_between(p["on"], cut)
        said = f"The latest proving, {p['proving']} on {long_date(p['on'])}, was {age} days before the review"
        if age > PROVING_DAYS:
            ms.append(measure("proving", "FMV-1", "out of date", f"{said}, more than {PROVING_DAYS}.", p["proving"], days=age))
        else:
            exact = f" Exactly {PROVING_DAYS} days is in date." if age == PROVING_DAYS else ""
            ms.append(measure("proving", "FMV-1", "met", f"{said}, within {PROVING_DAYS}.{exact}", p["proving"], days=age))
        f = Decimal(p["meter_factor"])
        if Decimal(FACTOR_LOW) <= f <= Decimal(FACTOR_HIGH):
            ms.append(measure("meter factor", "FMV-2", "met", f"Meter factor {p['meter_factor']}, between {FACTOR_LOW} and "
                              f"{FACTOR_HIGH}.", p["proving"], meter_factor=p["meter_factor"]))
        else:
            ms.append(measure("meter factor", "FMV-2", "outside limits", f"Meter factor {p['meter_factor']}, outside "
                              f"{FACTOR_LOW} to {FACTOR_HIGH}.", p["proving"], meter_factor=p["meter_factor"]))
        if len(r["provings"]) > 1:
            q = r["provings"][-2]
            was = Decimal(q["meter_factor"])
            drift = (abs(f - was) * 100 / was).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            said = f"Meter factor {p['meter_factor']} against {q['meter_factor']} at {q['proving']}: a change of {drift}%"
            if drift > Decimal(DRIFT_PERCENT):
                ms.append(measure("drift", "FMV-3", "drifting", f"{said}, more than {DRIFT_PERCENT}%.",
                                  f"{q['proving']}; {p['proving']}", drift_percent=float(drift)))
            else:
                ms.append(measure("drift", "FMV-3", "met", f"{said}, within {DRIFT_PERCENT}%.",
                                  f"{q['proving']}; {p['proving']}", drift_percent=float(drift)))
        late = [c for c in r["calibrations"] if days_between(c["calibrated_on"], cut) > CALIBRATION_DAYS]
        listed = "; ".join(f"{c['instrument']} on {long_date(c['calibrated_on'])}" for c in r["calibrations"])
        if late:
            ms.append(measure("secondary instruments", "FMV-4", "out of date", f"Calibrated: {listed}. "
                              f"{join(c['instrument'] for c in late)} {'was' if len(late) == 1 else 'were'} calibrated more than "
                              f"{CALIBRATION_DAYS} days before the review.",
                              r["meter"].split()[0]))
        else:
            ms.append(measure("secondary instruments", "FMV-4", "met", f"Calibrated: {listed}, each within "
                              f"{CALIBRATION_DAYS} days.", r["meter"].split()[0]))
    headline = (f"{r['id']}: the verification review on {long_date(cut)} of {r['meter']}; "
                f"{plural(len(r['provings']), 'proving')} and {plural(len(r['calibrations']), 'instrument calibration')} on "
                "record.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="meter review", op="meter_review", records="hc_meter_reviews", path="/meter-reviews/{review_id}/verification",
    id_param="review_id", id_example="FMR-2101", kind="meter review", system_words="hydrocarbons system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (ACT, ("out of date", "outside limits", "drifting"))), default=CLEAR,
    unchanged="No correction was applied and no meter factor was changed.", build=build,
    case_description=("the meter's latest proving and its age, the meter factor against its limits and against the one "
                      "before it, and the calibration of its secondary instruments"),
    who="the measurement engineer", rules_words="the meter verification rules FMV-1 to FMV-5")


def register(app, ctx) -> None:
    register_check(app, ctx.store, CHECK, lambda: ctx.store.settings.energy_today.isoformat())
