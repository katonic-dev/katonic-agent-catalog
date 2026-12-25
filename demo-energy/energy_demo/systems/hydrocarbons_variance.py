"""Hydrocarbons, part 5: the daily production variance of the Tolland Alpha wells against the variance rules DPV-1 to DPV-4
(Daily Production Variance Report).

For a daily production report the system finds each well's expected rate in its latest accepted well test of the 90 days up
to the report's day, works out the well's difference in barrels and percent, and gives the downtime and cause the
operators recorded for a well off target. A well with no accepted well test in the 90 days has no expected rate. It changes
no well setting and no forecast.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import Path

from ..common import listing, reg
from ..seed_common import days_between, long_date
from ..seed_hydrocarbons_production import PRODUCING_WELLS, TEST_DAYS, VARIANCE_TOLERANCE_PERCENT
from .shared import Check, join, measure, num, register_check, who

SILENT = "for the production engineer, the variance rules are silent"
OFF = "for the production engineer, wells off target to look into"
ON = "for the production engineer, every well on target"
MARKS = ("on target", "off target", "no cause recorded", "rules silent")


def well_name(asset: str) -> str:
    return f"well {PRODUCING_WELLS.get(asset, asset)} ({asset})"


def expected_test(d: dict, asset: str, day: str):
    """The latest accepted well test of the well taken in the 90 days up to the day, and every test of the well."""
    tests = sorted((t for t in d["hc_well_tests"].values() if t["well"] == asset and t["tested_on"] <= day),
                   key=lambda t: t["tested_on"])
    usable = [t for t in tests if t["decision"] == "accepted" and days_between(t["tested_on"], day) <= TEST_DAYS]
    return (usable[-1] if usable else None), tests


def pct(part, whole) -> Decimal:
    return (Decimal(part) * 100 / Decimal(whole)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def signed(n) -> str:
    return ("+" if n > 0 else "") + num(n)


def build(d: dict, r: dict, today: str) -> dict:
    ms = []
    for w in r["wells"]:
        item = well_name(w["well"])
        test, tests = expected_test(d, w["well"], r["day"])
        if test is None:
            held = "; ".join(f"{t['id']} of {long_date(t['tested_on'])}, {t['decision']}" for t in tests) or "none"
            ms.append(measure(item, "DPV-4", "rules silent",
                              f"No accepted well test of {item} in the {TEST_DAYS} days up to {long_date(r['day'])} (tests held: "
                              f"{held}). The rules give no expected rate, so whether the well is off target cannot be told. "
                              f"It produced {num(w['oil_bbl'])} bbl of oil.", "; ".join([r["id"]] + [t["id"] for t in tests]),
                              oil_bbl=w["oil_bbl"]))
            continue
        rate = test["separator"]["oil_bbl_per_day"]
        diff = w["oil_bbl"] - rate
        p = pct(abs(diff), rate)
        base = (f"{num(w['oil_bbl'])} bbl of oil against an expected {num(rate)} bbl a day from accepted well test "
                f"{test['id']} of {long_date(test['tested_on'])}: {signed(diff)} bbl, {'-' if diff < 0 else ''}{p}%")
        source = f"{r['id']}; {test['id']}"
        if p <= VARIANCE_TOLERANCE_PERCENT:
            tail = " Exactly 10% is within the tolerance." if p == VARIANCE_TOLERANCE_PERCENT else ""
            ms.append(measure(item, "DPV-2", "on target", f"{base}, within the tolerance of {VARIANCE_TOLERANCE_PERCENT}%.{tail}",
                              source, expected_bbl=rate, oil_bbl=w["oil_bbl"], percent=str(p)))
        elif w["downtime"]:
            said = "; ".join(f"{x['hours']} hours, {x['cause']}, recorded by {who(d, x['recorded_by'])}" for x in w["downtime"])
            ms.append(measure(item, "DPV-3", "off target", f"{base}, more than the tolerance of {VARIANCE_TOLERANCE_PERCENT}%. "
                              f"Downtime recorded: {said}.", source, expected_bbl=rate, oil_bbl=w["oil_bbl"], percent=str(p)))
        else:
            ms.append(measure(item, "DPV-3", "no cause recorded", f"{base}, more than the tolerance of "
                              f"{VARIANCE_TOLERANCE_PERCENT}%. No downtime and no cause are recorded for the well on the day.",
                              source, expected_bbl=rate, oil_bbl=w["oil_bbl"], percent=str(p)))
    total = sum(w["oil_bbl"] for w in r["wells"])
    headline = (f"{r['id']}: the daily production report of {long_date(r['day'])} for the {r['installation']} installation; "
                f"{len(r['wells'])} wells, {num(total)} bbl of oil in all.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="variance report", op="variance_report", records="hc_daily_reports", path="/daily-reports/{report_id}/variance",
    id_param="report_id", id_example="DPR-1101", kind="daily production report", system_words="hydrocarbons system",
    marks=MARKS, proposals=((SILENT, ("rules silent",)), (OFF, ("off target", "no cause recorded"))), default=ON,
    unchanged="The report is unchanged: no well setting, target or forecast was changed.", build=build,
    case_description=("for each well its oil for the day, its expected rate from its latest accepted well test of the 90 days, "
                      "the difference in barrels and percent against the tolerance of 10%, and the downtime and cause the "
                      "operators recorded"),
    who="the production engineer", rules_words="the daily production variance rules DPV-1 to DPV-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/well-tests", "list_well_tests", "List the well tests of the Tolland Alpha wells",
         "List every well test as held: its id, the well by its asset id, the day it was taken, its duration and stable "
         "period in hours, the separator readings (oil in bbl a day, water cut in percent, gas in mscf a day) and the "
         "production engineer's decision on it: accepted, rejected or pending; a test decided through decide_well_test also gives "
         "who decided it and when, under decided. It reads only and works nothing out.")
    def list_well_tests():
        return listing([{k: v for k, v in t.items() if not k.endswith("_drafts")} for t in st.data["hc_well_tests"].values()])

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
