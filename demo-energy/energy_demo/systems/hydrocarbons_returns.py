"""Hydrocarbons, part 10: the monthly production return of the Tolland Deep field to the licensing authority, drafted
against the production return rules FPR-1 to FPR-4 (Field Production Return Preparation).

For a closed month the system takes each well's line from the closed allocation, sets the wells' total against the
fiscal export meter, takes the flared gas from the flare meter's readings as the emissions records hold them, and names
the licence the return is made under and the day it is due. It files nothing and changes no figure.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from ..common import listing, reg
from ..seed_common import long_date
from ..seed_hydrocarbons_returns import METER_TOLERANCE_PERCENT
from . import hydrocarbons_emissions
from .shared import Check, measure, num, register_check

SILENT = "for the hydrocarbon accountant, the return rules are silent"
SETTLE = "for the hydrocarbon accountant, figures to settle before filing"
READY = "for the hydrocarbon accountant, return ready to review"
MARKS = ("drafted", "agrees", "does not agree", "gap", "rules silent")
WELLS = {"AST-2201": "TA-03", "AST-2208": "TA-05", "AST-2202": "TA-07", "AST-2209": "TA-09"}


def build(d: dict, r: dict, today: str) -> dict:
    lic = d["hc_licences"][r["licence"]]
    first = r["id"] + "-01"
    ms = []
    if first < lic["granted_from"]:
        ms.append(measure("licence", "FPR-4", "rules silent", f"Licence {lic['id']} was granted from "
                          f"{long_date(lic['granted_from'])}, after {r['period']}: the month is not returned in its "
                          f"format, and the rules give no format for it.", lic["id"], granted_from=lic["granted_from"]))
        headline = f"{r['id']}: the production return of the {r['field']} field for {r['period']}, under no licence's format."
        return {"headline": headline, "rule_measures": ms}
    a = d["hc_allocations"][r["id"]]
    for asset, bbl in a["statement"]["wells"].items():
        days = a["well_tests"].get(asset, {}).get("producing_days")
        ms.append(measure(f"well {WELLS.get(asset, asset)}", "FPR-1", "drafted", f"{num(bbl)} barrels of oil allocated over "
                          f"{days} producing days, from the closed allocation {a['id']} of {long_date(a['closed_on'])}.",
                          f"{a['id']}; {asset}", oil_bbl=bbl, producing_days=days))
    wells = sum(a["statement"]["wells"].values())
    meter = a["fiscal_total_bbl"]
    diff = wells - meter
    share = (Decimal(abs(diff) * 100) / Decimal(meter)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    said = (f"{a['fiscal_meter']}: {num(meter)} barrels for the month; the well lines add up to {num(wells)}, a difference "
            f"of {num(diff)} barrels, {share}%")
    if share > Decimal(str(METER_TOLERANCE_PERCENT)):
        ms.append(measure("field total", "FPR-2", "does not agree", f"{said}, more than {METER_TOLERANCE_PERCENT}%.",
                          a["fiscal_meter"].split()[0], difference_bbl=diff))
    else:
        ms.append(measure("field total", "FPR-2", "agrees", f"{said}, within {METER_TOLERANCE_PERCENT}%.",
                          a["fiscal_meter"].split()[0], difference_bbl=diff))
    e = d["hc_emissions"].get(r["id"])
    flare = hydrocarbons_emissions.build(d, e, today)["rule_measures"][0]
    ms.append(measure("flared gas", "FPR-3", "drafted" if flare["standing"] == "complete" else "gap", flare["sentence"],
                      flare["source"], **flare["facts"]))
    headline = (f"{r['id']}: the production return of the {r['field']} field for {r['period']}, under licence {lic['id']} "
                f"({lic['format']}), due on {long_date(r['due_on'])}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="production return", op="production_return", records="hc_returns", path="/returns/{period}/draft",
    id_param="period", id_example="2026-10", kind="month's production return", system_words="hydrocarbons system",
    marks=MARKS, proposals=((SILENT, ("rules silent",)), (SETTLE, ("does not agree", "gap"))), default=READY,
    unchanged="Nothing was filed with the licensing authority and no figure was changed.", build=build,
    not_found_words="No production return for the period {id}.",
    case_description=("one line for each well with its allocated oil and producing days from the closed allocation, the "
                      "wells' total against the fiscal export meter, the month's flared gas from the flare meter, and the "
                      "licence the return is made under and the day it is due"),
    who="the hydrocarbon accountant", rules_words="the production return rules FPR-1 to FPR-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/licences", "list_licences", "List the field licences",
         "List the licences of the company's fields, each with its id, field, the day it was granted from, its expiry date "
         "and the format of its monthly production return. It reads only and works nothing out.")
    def list_licences():
        return listing(list(st.data["hc_licences"].values()))

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
