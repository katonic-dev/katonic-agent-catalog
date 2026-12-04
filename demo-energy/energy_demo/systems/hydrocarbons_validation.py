"""Hydrocarbons, part 8: the validation of a well test against the well test validation rules WTV-1 to WTV-5 (Well Test
Validation).

For a well test the system checks its duration, its stable period and its separator readings, and sets its oil rate
against the well's latest accepted test taken before it. A test by a method other than the test separator is named as
one the rules do not cover. It accepts and rejects no test.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from ..seed_common import long_date
from ..seed_hydrocarbons_production import CHANGE_PERCENT, MIN_DURATION_HOURS, MIN_STABLE_HOURS, PRODUCING_WELLS
from .shared import Check, join, measure, num, plural, register_check

SILENT = "for the production engineer, the test rules are silent"
NOT_VALID = "for the production engineer, not valid for allocation"
QUERY = "for the production engineer, a change to query before use"
VALID = "for the production engineer, valid for allocation"
MARKS = ("met", "not met", "missing", "to query", "no earlier test", "rules silent")
READINGS = (("oil_bbl_per_day", "oil rate"), ("water_cut_percent", "water cut"), ("gas_mscf_per_day", "gas rate"))


def build(d: dict, r: dict, today: str) -> dict:
    well = PRODUCING_WELLS.get(r["well"], r["well"])
    if r["method"] != "test separator":
        ms = [measure("method", "WTV-5", "rules silent", f"The test was taken by {r['method']}, and the rules cover tests through "
                      "the test separator only: whether it is valid for allocation cannot be told from them.", r["id"],
                      method=r["method"])]
    else:
        ms = []
        h = r["duration_hours"]
        exact = f" Exactly {MIN_DURATION_HOURS} hours meets the rule." if h == MIN_DURATION_HOURS else ""
        ms.append(measure("duration", "WTV-1", "met" if h >= MIN_DURATION_HOURS else "not met",
                          f"The test ran for {plural(h, 'hour')}, against at least {MIN_DURATION_HOURS}.{exact}", r["id"],
                          hours=h))
        s = r["stable_hours"]
        ms.append(measure("stable period", "WTV-2", "met" if s >= MIN_STABLE_HOURS else "not met",
                          f"The test ended with {plural(s, 'hour')} of stable flow, against at least {MIN_STABLE_HOURS}.",
                          r["id"], hours=s))
        sep = r["separator"]
        gone = [w for k, w in READINGS if sep.get(k) is None]
        if gone:
            ms.append(measure("separator readings", "WTV-3", "missing", f"The {join(gone)} {'is' if len(gone) == 1 else 'are'} "
                              "not recorded at the test separator.", r["id"], missing=gone))
        else:
            ms.append(measure("separator readings", "WTV-3", "met", f"Oil {num(sep['oil_bbl_per_day'])} bbl a day, water cut "
                              f"{sep['water_cut_percent']}%, gas {num(sep['gas_mscf_per_day'])} mscf a day.", r["id"]))
        earlier = sorted((t for t in d["hc_well_tests"].values() if t["well"] == r["well"] and t["decision"] == "accepted"
                          and t["tested_on"] < r["tested_on"]), key=lambda t: t["tested_on"])
        oil = sep["oil_bbl_per_day"]
        if not earlier:
            ms.append(measure("earlier tests", "WTV-4", "no earlier test", f"Well {well} has no accepted test before this one, "
                              "so the rate has nothing to be compared with.", r["id"]))
        else:
            e = earlier[-1]
            was = e["separator"]["oil_bbl_per_day"]
            change = (Decimal((oil - was) * 100) / Decimal(was)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
            said = (f"Oil {num(oil)} bbl a day against {num(was)} in {e['id']} of {long_date(e['tested_on'])}, the latest "
                    f"accepted test before it: a change of {change}%")
            if abs(change) > CHANGE_PERCENT:
                ms.append(measure("earlier tests", "WTV-4", "to query", f"{said}, more than {CHANGE_PERCENT}%.", e["id"],
                                  change_percent=float(change)))
            else:
                ms.append(measure("earlier tests", "WTV-4", "met", f"{said}, within {CHANGE_PERCENT}%.", e["id"],
                                  change_percent=float(change)))
    headline = (f"{r['id']}: the well test of well {well} ({r['well']}) taken on {long_date(r['tested_on'])} "
                f"{'through the' if r['method'] == 'test separator' else 'by'} {r['method']}; the production engineer's decision on it is {r['decision']}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="test validation", op="test_validation", records="hc_well_tests", path="/well-tests/{test_id}/validation",
    id_param="test_id", id_example="WTR-1203", kind="well test", system_words="hydrocarbons system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (NOT_VALID, ("not met", "missing")), (QUERY, ("to query",))),
    default=VALID, unchanged="No test was accepted or rejected.", build=build,
    case_description=("the test's duration, its stable period and its separator readings against the rules, and its oil rate "
                      "against the well's latest accepted test taken before it"),
    who="the production engineer", rules_words="the well test validation rules WTV-1 to WTV-5")


def register(app, ctx) -> None:
    register_check(app, ctx.store, CHECK, lambda: ctx.store.settings.energy_today.isoformat())
