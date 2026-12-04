"""Hydrocarbons, part 9: the well intervention candidate screen of a month against the candidate rules WIR-1 to WIR-4 (Well
Intervention Candidate List).

For a screen the system works out each well's decline over six months against its expected decline, and for each well
over it looks for an intervention in the 180 days before and an accepted well test in the 90 days up to the screen. Each
past intervention is named with its cost and the oil it added. It proposes no intervention and spends nothing.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from ..common import listing, reg
from ..seed_common import days_between, long_date
from ..seed_hydrocarbons_interventions import EXCESS_POINTS, RECENT_DAYS, TEST_DAYS
from ..seed_hydrocarbons_production import PRODUCING_WELLS
from .shared import Check, measure, num, register_check

SILENT = "for the production engineer, the candidate rules are silent"
CANDIDATES = "for the production engineer, candidate wells to choose from"
NONE = "for the production engineer, no candidate well this month"
MARKS = ("candidate", "not a candidate", "intervened recently", "test needed", "rules silent")


def usd(n: int) -> str:
    return f"USD {num(n)}"


def past(w: dict, cut: str) -> str:
    return (f"{w['id']}, {w['kind']} on {long_date(w['done_on'])}, {days_between(w['done_on'], cut)} days before the screen, "
            f"cost {usd(w['cost_usd'])} and added {num(w['gain_bbl_per_day'])} bbl a day")


def build(d: dict, r: dict, today: str) -> dict:
    cut = r["screen_on"]
    since = (date.fromisoformat(cut) - timedelta(days=TEST_DAYS)).isoformat()
    ms = []
    for w in r["wells"]:
        name = PRODUCING_WELLS.get(w["well"], w["well"])
        item = f"well {name}"
        before = w["oil_bbl_per_day_six_months_before"]
        if before is None:
            ms.append(measure(item, "WIR-4", "rules silent", f"No oil rate is recorded 6 months before the screen, so the well "
                              f"has no decline and the rules give no way to screen it. {w['note'] or ''}".strip(), r["id"]))
            continue
        decline = (Decimal((before - w["oil_bbl_per_day"]) * 100) / Decimal(before)).quantize(Decimal("0.1"), ROUND_HALF_UP)
        excess = decline - Decimal(w["expected_decline_percent"])
        said = (f"Oil {num(w['oil_bbl_per_day'])} bbl a day against {num(before)} six months before: a decline of {decline}% "
                f"against {w['expected_decline_percent']}% expected, "
                + (f"{excess} points over" if excess >= 0 else f"{-excess} points under"))
        jobs = sorted((x for x in d["hc_interventions"].values() if x["well"] == w["well"] and x["done_on"] <= cut),
                      key=lambda x: x["done_on"])
        last = jobs[-1] if jobs else None
        if excess <= EXCESS_POINTS:
            exact = f" Exactly {EXCESS_POINTS} points is not more." if excess == EXCESS_POINTS else ""
            ms.append(measure(item, "WIR-1", "not a candidate", f"{said}, not more than {EXCESS_POINTS} over.{exact}", r["id"],
                              decline_percent=float(decline)))
            continue
        if last and days_between(last["done_on"], cut) <= RECENT_DAYS:
            ms.append(measure(item, "WIR-2", "intervened recently", f"{said}. The well was intervened on within "
                              f"{RECENT_DAYS} days: {past(last, cut)}.", last["id"], decline_percent=float(decline)))
            continue
        tests = sorted((t for t in d["hc_well_tests"].values() if t["well"] == w["well"] and t["decision"] == "accepted"
                        and since <= t["tested_on"] <= cut), key=lambda t: t["tested_on"])
        history = f" The last intervention: {past(last, cut)}." if last else " The well has no intervention on record."
        if not tests:
            ms.append(measure(item, "WIR-3", "test needed", f"{said}. No accepted well test was taken in the {TEST_DAYS} days up "
                              f"to the screen, so the rate is not confirmed.{history}", r["id"], decline_percent=float(decline)))
            continue
        t = tests[-1]
        ms.append(measure(item, "WIR-1 to WIR-3", "candidate", f"{said}. Rate confirmed by {t['id']} of "
                          f"{long_date(t['tested_on'])}.{history}", "; ".join([t["id"]] + ([last["id"]] if last else [])),
                          decline_percent=float(decline)))
    headline = (f"{r['id']}: the intervention candidate screen of the {r['field']} field on {long_date(cut)}; "
                f"{len(r['wells'])} wells screened.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="candidate list", op="candidate_list", records="hc_intervention_screens", path="/intervention-screens/{screen_id}/candidates",
    id_param="screen_id", id_example="WIS-1601", kind="intervention screen", system_words="hydrocarbons system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (CANDIDATES, ("candidate", "test needed"))), default=NONE,
    unchanged="No intervention was proposed or approved and nothing was spent.", build=build,
    case_description=("for each well its decline over six months against its expected decline, any intervention in the 180 "
                      "days before the screen with its cost and the oil it added, and the accepted well test that confirms "
                      "the rate"),
    who="the production engineer", rules_words="the intervention candidate rules WIR-1 to WIR-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/interventions", "list_interventions", "List the past well interventions",
         "List the past interventions on the Tolland Alpha wells, each with its well, kind, day, cost in USD and the oil it "
         "added in bbl a day. It reads only and works nothing out.")
    def list_interventions():
        return listing(list(st.data["hc_interventions"].values()))

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
