"""HSE, part 6: the produced water discharge check of a closed month against the produced water rules PWD-1 to PWD-4
(Produced Water Discharge Check).

For a month the system sets each oil-in-water sample against the spot limit, works out the month's average weighted by
each week's discharge volume against the average limit, and names each sampling week with water discharged and no
sample. A sample analysed by a method other than the reference method is named and left out of the average. It reports
nothing to any authority.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from ..common import listing, reg
from ..seed_common import long_date
from ..seed_hse_water import AVERAGE_LIMIT_MG_L, REFERENCE_METHOD, SPOT_LIMIT_MG_L
from .shared import Check, join, measure, num, plural, register_check

SILENT = "for the environmental adviser, the produced water rules are silent"
ACT = "for the environmental adviser, limits exceeded or samples missing"
CLEAR = "for the environmental adviser, the month within the permit"
MARKS = ("within limit", "over limit", "missing sample", "rules silent")


def span(w: dict) -> str:
    return f"the week of {long_date(w['from'])} to {long_date(w['to'])}"


def build(d: dict, r: dict, today: str) -> dict:
    ms = []
    counted = []
    for w in r["weeks"]:
        s = w["sample"]
        if s is None:
            ms.append(measure(w["week"], "PWD-3", "missing sample", f"{num(w['volume_m3'])} m3 discharged in {span(w)} "
                              "and no sample taken.", w["week"], volume_m3=w["volume_m3"]))
        elif s["method"] != REFERENCE_METHOD:
            ms.append(measure(w["week"], "PWD-4", "rules silent", f"Sample of {long_date(s['taken_on'])}, {s['oil_mg_l']} mg/l, "
                              f"analysed with {s['method']}, not the reference method: the limits do not judge it, and it "
                              "is left out of the average.", w["week"], oil_mg_l=s["oil_mg_l"]))
        else:
            counted.append(w)
    over = [w for w in counted if w["sample"]["oil_mg_l"] > SPOT_LIMIT_MG_L]
    for w in over:
        s = w["sample"]
        ms.append(measure(w["week"], "PWD-1", "over limit", f"Sample of {long_date(s['taken_on'])}: {s['oil_mg_l']} mg/l, "
                          f"over the {SPOT_LIMIT_MG_L} mg/l limit, with {num(w['volume_m3'])} m3 discharged in {span(w)}.",
                          w["week"], oil_mg_l=s["oil_mg_l"]))
    if counted and not over:
        top = max(counted, key=lambda w: w["sample"]["oil_mg_l"])
        ms.append(measure("samples", "PWD-1", "within limit", f"{plural(len(counted), 'sample')} at or under "
                          f"{SPOT_LIMIT_MG_L} mg/l; the highest {top['sample']['oil_mg_l']} mg/l on "
                          f"{long_date(top['sample']['taken_on'])}.", "; ".join(w["week"] for w in counted)))
    if counted:
        volume = sum(w["volume_m3"] for w in counted)
        avg = (Decimal(sum(w["sample"]["oil_mg_l"] * w["volume_m3"] for w in counted)) / Decimal(volume)).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP)
        said = (f"Average {avg} mg/l, weighted over {num(volume)} m3 in {plural(len(counted), 'week')} with a sample by the "
                f"reference method ({join(w['week'] for w in counted)})")
        if avg > AVERAGE_LIMIT_MG_L:
            ms.append(measure("monthly average", "PWD-2", "over limit", f"{said}: over the {AVERAGE_LIMIT_MG_L} mg/l limit.",
                              r["id"], average_mg_l=float(avg)))
        else:
            exact = f" Exactly {AVERAGE_LIMIT_MG_L} mg/l is within the limit." if avg == AVERAGE_LIMIT_MG_L else ""
            ms.append(measure("monthly average", "PWD-2", "within limit", f"{said}: at or under the {AVERAGE_LIMIT_MG_L} "
                              f"mg/l limit.{exact}", r["id"], average_mg_l=float(avg)))
    total = sum(w["volume_m3"] for w in r["weeks"])
    headline = (f"{r['id']}: the produced water discharge of {r['installation']} for {r['period']} under permit "
                f"{r['permit']}; {num(total)} m3 discharged over {plural(len(r['weeks']), 'sampling week')}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="discharge check", op="discharge_check", records="hs_water_months", path="/produced-water/{period}/check",
    id_param="period", id_example="2026-10", kind="month of produced water records", system_words="HSE system",
    marks=MARKS, proposals=((SILENT, ("rules silent",)), (ACT, ("over limit", "missing sample"))), default=CLEAR,
    unchanged="Nothing was reported to any authority and no discharge record was changed.", build=build,
    not_found_words="No produced water records for the period {id}.",
    case_description=("each oil-in-water sample against the spot limit, the month's average weighted by each week's "
                      "discharge volume against the average limit, and each sampling week with water discharged and no "
                      "sample"),
    who="the environmental adviser", rules_words="the produced water rules PWD-1 to PWD-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/produced-water-rules", "get_produced_water_rules", "Get the produced water rules PWD-1 to PWD-4",
         "Read the produced water discharge rules PWD-1 to PWD-4, each with its id, title and words. It judges no month: "
         "the check read of a month does that.")
    def get_produced_water_rules():
        return listing(list(st.data["hs_water_rules"].values()), sentence="The produced water rules are PWD-1 to PWD-4.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
