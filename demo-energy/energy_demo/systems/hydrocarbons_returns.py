"""Hydrocarbons, part 10: the monthly production return of the Tolland Deep field to the licensing authority, drafted
against the production return rules FPR-1 to FPR-4 (Field Production Return Preparation).

For a closed month the system takes each well's line from the closed allocation, sets the wells' total against the
fiscal export meter, takes the flared gas from the flare meter's readings as the emissions records hold them, and names
the licence the return is made under and the day it is due. The draft files nothing and changes no figure.
file_production_return records the hydrocarbon accountant's filing, with the figures as filed.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import Path
from pydantic import Field

from ..common import ForgivingModel, listing, reg
from ..seed_common import days_between, long_date
from ..seed_hydrocarbons_returns import METER_TOLERANCE_PERCENT
from . import hydrocarbons_emissions
from .decisions import (OptionalText, PersonId, Whole, applied, held_or_404, holder_for, once, refusal, refuse_open_rows,
                        saved_draft, signed, still_true)
from .shared import Check, measure, num, plural, register_check, who

SILENT = "for the hydrocarbon accountant, the return rules are silent"
SETTLE = "for the hydrocarbon accountant, figures to settle before filing"
READY = "for the hydrocarbon accountant, return ready to review"
MARKS = ("drafted", "agrees", "does not agree", "gap", "rules silent")
NOTHING = "Nothing was filed."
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
    if r.get("filing"):
        headline += f" It was filed by {who(d, r['filing']['by'])} on {long_date(r['filing']['on'])}."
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


def figures(d: dict, r: dict, measures: list[dict]) -> dict:
    """The figures of the return as the check gives them: the well lines, the field total and the flared gas."""
    lines = [{"well": m["item"], "oil_bbl": m["facts"]["oil_bbl"], "producing_days": m["facts"]["producing_days"]}
             for m in measures if m["rule"] == "FPR-1"]
    return {"well_lines": lines, "field_total_bbl": d["hc_allocations"][r["id"]]["fiscal_total_bbl"],
            "flared_gas_ksm3": next(m["facts"]["ksm3"] for m in measures if m["rule"] == "FPR-3")}


class ReturnFiling(ForgivingModel):
    filed_by: PersonId = Field(..., description="The id of the hydrocarbon accountant who files, for example PER-3104.")
    draft_version: Whole = Field(..., ge=1, description="The version of the saved production return the filing rests on. Its "
                                                        "proposal must be the one the rules give; the figures filed are read "
                                                        "again from the closed records.")
    late_reason: OptionalText = Field(None, description="Why the return is filed after its due day. Needed when it is late, and not "
                                                        "kept when it is not.")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/licences", "list_licences", "List the field licences",
         "List the licences of the company's fields, each with its id, field, the day it was granted from, its expiry date "
         "and the format of its monthly production return. It reads only and works nothing out.")
    def list_licences():
        return listing(list(st.data["hc_licences"].values()))

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())

    @reg(app, "post", "/returns/{period}/filing", "file_production_return",
         "File a month's production return with the licensing authority (change)",
         "Record one month's production return as filed, on the company date, by the hydrocarbon accountant, with the figures as "
         "filed: the well lines, the field total and the flared gas, read again from the closed records. The rows of the saved "
         "return are not compared with them. The rules are FPR-1 to FPR-4, AR-1 to AR-3 and AR-14. A "
         "return filed on its due day is in time. Refused with 409, and nothing changed, when the return is already filed; the "
         "person is not held or does not hold the authority of the hydrocarbon accountant; no production return is saved with that "
         "version; the saved return proposes something else than the rules give when read again; any row is a gap, does not agree or "
         "is rules silent, which is a month before the licence was granted; or it is filed after its due day with no late_reason. A "
         "month the system does not hold answers 404. A blank name, or a version that is not a whole number from 1, answers 422.")
    def file_production_return(body: ReturnFiling, period: str = Path(..., description="The month, for example 2026-10.")):
        d, today = st.data, st.settings.energy_today.isoformat()
        with st.lock:
            r = held_or_404(d, "hc_returns", period, "month's production return", "hydrocarbons system")
            once(d, r, "filing", NOTHING)
            holder_for(d, body.filed_by, "hydrocarbon accountant", NOTHING)
            draft = saved_draft(r, CHECK, body.draft_version, NOTHING)
            measures = still_true(d, CHECK, r, draft, today, NOTHING)
            refuse_open_rows(r["id"], measures, ("drafted", "agrees"), NOTHING, also="AR-14")
            late = max(0, days_between(r["due_on"], today))
            if late and not body.late_reason:
                raise refusal(f"The return for {r['period']} was due on {long_date(r['due_on'])}, {plural(late, 'day')} before "
                              f"{long_date(today)}, and no late_reason is given.", ("FPR-4", "AR-14"), NOTHING)
            r["filing"] = signed("filed", body.filed_by, today, draft_version=draft["version"], days_late=late,
                                 **({"late_reason": body.late_reason} if late else {}), figures=figures(d, r, measures))
            st.save()
            when = f"{plural(late, 'day')} after its due day" if late else "in time"
            return applied("period", r["id"], "production_return", r, f"The production return for {r['period']} is filed on "
                           f"{long_date(today)}, {when}, with the figures the closed records give.")
