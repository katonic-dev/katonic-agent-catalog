"""Hydrocarbons, part 7: the production deferment report of a closed month against the deferment rules PDR-1 to PDR-4
(Production Deferment Report).

For a month the system counts the production loss records by cause code, planned against unplanned, sets their sum
against the planned production less the actual, works out the facility uptime, and names each loss with no cause code
the library knows. Every figure names the loss records it comes from. It accepts no figure and changes no record.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from ..common import listing, reg
from ..seed_common import long_time
from ..seed_hydrocarbons_deferment import TOLERANCE_PERCENT
from .shared import Check, measure, num, plural, register_check

SILENT = "for the production manager, the deferment rules are silent"
GAP = "for the production manager, deferment the loss records do not explain"
READY = "for the production manager, figures ready to accept"
MARKS = ("planned loss", "unplanned loss", "reconciled", "unexplained gap", "rules silent")


def pct(part: int, whole: int) -> Decimal:
    return (Decimal(part * 100) / Decimal(whole)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def one(loss: dict) -> str:
    where = f"well {loss['well']}" if loss["well"] else "the whole installation"
    return (f"{loss['loss']} {where} from {long_time(loss['started_at'])}, {plural(loss['hours'], 'hour')}, "
            f"{num(loss['oil_bbl'])} barrels ({loss['note']})")


def build(d: dict, r: dict, today: str) -> dict:
    codes = d["hc_cause_codes"]
    ms = []
    by_class = {"planned": 0, "unplanned": 0}
    for code, c in codes.items():
        losses = [x for x in r["losses"] if x["cause_code"] == code]
        if not losses:
            continue
        bbl = sum(x["oil_bbl"] for x in losses)
        by_class[c["class"]] += bbl
        ms.append(measure(f"{c['title']} ({code})", "PDR-1", f"{c['class']} loss", f"{num(bbl)} barrels over "
                          f"{plural(sum(x['hours'] for x in losses), 'hour')}, {c['class']}: " + "; ".join(one(x) for x in losses)
                          + ".", "; ".join(x["loss"] for x in losses), oil_bbl=bbl))
    silent = [x for x in r["losses"] if x["cause_code"] not in codes]
    for x in silent:
        said = "no cause code" if not x["cause_code"] else f"cause code {x['cause_code']}, which the library does not hold"
        ms.append(measure(f"loss {x['loss']}", "PDR-4", "rules silent", f"{one(x)} has {said}: whether it is planned or "
                          "unplanned cannot be told.", x["loss"], oil_bbl=x["oil_bbl"]))
    deferred = r["planned_oil_bbl"] - r["actual_oil_bbl"]
    counted = sum(x["oil_bbl"] for x in r["losses"])
    gap = deferred - counted
    share = pct(abs(gap), r["planned_oil_bbl"])
    said = (f"Planned {num(r['planned_oil_bbl'])} barrels less actual {num(r['actual_oil_bbl'])}: deferment "
            f"{num(deferred)} barrels. The loss records sum to {num(counted)} barrels (planned {num(by_class['planned'])}, "
            f"unplanned {num(by_class['unplanned'])}" + (f", no class {num(sum(x['oil_bbl'] for x in silent))}" if silent else "")
            + f"); the difference is {num(gap)} barrels, {share}% of the planned production")
    if share > TOLERANCE_PERCENT:
        ms.append(measure("deferment against the loss records", "PDR-2", "unexplained gap", f"{said}, more than the "
                          f"{TOLERANCE_PERCENT}% tolerance.", r["id"], gap_bbl=gap, gap_percent=float(share)))
    else:
        exact = f" Exactly {TOLERANCE_PERCENT}% is within the tolerance." if share == TOLERANCE_PERCENT else ""
        ms.append(measure("deferment against the loss records", "PDR-2", "reconciled", f"{said}, within the "
                          f"{TOLERANCE_PERCENT}% tolerance.{exact}", r["id"], gap_bbl=gap, gap_percent=float(share)))
    hours = r["days_in_month"] * 24
    down = sum(x["hours"] for x in r["losses"] if not x["well"])
    uptime = pct(hours - down, hours)
    headline = (f"{r['id']}: the production deferment of the {r['field']} field for {r['period']}; "
                f"{plural(len(r['losses']), 'loss record')}, facility uptime {uptime}% ({num(hours - down)} of "
                f"{num(hours)} hours, PDR-3).")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="deferment report", op="deferment_report", records="hc_deferments", path="/deferments/{period}/report",
    id_param="period", id_example="2026-10", kind="month of production deferment records", system_words="hydrocarbons system",
    marks=MARKS, proposals=((SILENT, ("rules silent",)), (GAP, ("unexplained gap",))), default=READY,
    unchanged="No figure was accepted and no loss record was changed.", build=build,
    not_found_words="No production deferment records for the period {id}.",
    case_description=("the production loss records counted by cause code, planned against unplanned, with each loss named, "
                      "their sum against the planned production less the actual, the facility uptime, and any loss with no "
                      "cause code the library holds"),
    who="the production manager", rules_words="the deferment rules PDR-1 to PDR-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/cause-codes", "list_cause_codes", "List the production loss cause codes",
         "List the cause code library of the production loss records, each code with its title and whether the cause is "
         "planned or unplanned. It counts no loss: the report read of a month does that.")
    def list_cause_codes():
        return listing(list(st.data["hc_cause_codes"].values()))

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
