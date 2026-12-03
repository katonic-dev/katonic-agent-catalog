"""Hydrocarbons, part 3: the draft emissions return of a month from its flaring, venting and fuel records, against the return
rules ER-1 to ER-5 (Emissions Return Preparation).

For a month the system adds up the flare meter's daily readings and names any day with no reading, adds up the vent events
and names any with no volume, takes the fuel gas meter's total, turns each stream into tonnes of CO2 equivalent with its
factor, and measures flaring against the consent's monthly limit. Every figure comes with its source. It files nothing.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, Path

from ..common import reg
from ..seed_common import long_date
from ..seed_hydrocarbons import FACTORS, FLARE_LIMIT_KSM3
from .shared import Check, join, measure, plural, register_check

SILENT = "for the environmental adviser, the return rules are silent"
GAP = "for the environmental adviser, records missing before the return"
OVER = "for the environmental adviser, a flaring limit exceeded to report"
READY = "for the environmental adviser, return ready to review"
MARKS = ("complete", "gap", "within limit", "over limit", "rules silent")


def one(x) -> Decimal:
    return Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def t(x: Decimal) -> str:
    return f"{x:,.1f}"


def tonnes(ksm3: Decimal, stream: str) -> Decimal:
    return one(ksm3 * Decimal(str(FACTORS[stream])))


def build(d: dict, e: dict, today: str) -> dict:
    ms = []
    read = [r for r in e["flare_readings"] if r["ksm3"] is not None]
    flared = sum((one(r["ksm3"]) for r in read), Decimal("0"))
    missing = [r["on"] for r in e["flare_readings"] if r["ksm3"] is None]
    if missing:
        ms.append(measure("Flared gas", "ER-1", "gap", f"{e['flare_meter']}: {plural(len(e['flare_readings']) - len(missing), 'day')} "
                          f"read, {t(flared)} ksm3; no reading on {join(long_date(x) for x in missing)}. The month's figure "
                          "cannot be given until those days are read.", e["flare_meter"].split()[0], missing=missing))
    else:
        ms.append(measure("Flared gas", "ER-1", "complete", f"{e['flare_meter']}: every one of the {len(read)} days read, "
                          f"{t(flared)} ksm3, times {FACTORS['flaring']} is {t(tonnes(flared, 'flaring'))} tonnes CO2e.",
                          e["flare_meter"].split()[0], ksm3=float(flared), tonnes=float(tonnes(flared, "flaring"))))
    vents = e["vent_events"]
    held = [v for v in vents if v["ksm3"] is not None]
    vented = sum((one(v["ksm3"]) for v in held), Decimal("0"))
    listed = "; ".join(f"{v['event']} {v['what']} on {long_date(v['on'])}, " + (f"{t(one(v['ksm3']))} ksm3" if v["ksm3"] is not None
                                                                                 else "no volume recorded") for v in vents)
    if len(held) < len(vents):
        ms.append(measure("Vented gas", "ER-2", "gap", f"{plural(len(vents), 'vent event')}: {listed}. The month's figure cannot "
                          "be given until every event has a volume.", join(v["event"] for v in vents if v["ksm3"] is None)))
    else:
        ms.append(measure("Vented gas", "ER-2", "complete", f"{plural(len(vents), 'vent event')}: {listed}; {t(vented)} ksm3, "
                          f"times {FACTORS['venting']} is {t(tonnes(vented, 'venting'))} tonnes CO2e.",
                          join(v["event"] for v in vents), ksm3=float(vented), tonnes=float(tonnes(vented, "venting"))))
    fuel = one(e["fuel_gas_ksm3"])
    ms.append(measure("Fuel gas", "ER-3", "complete", f"Fuel gas meter total {t(fuel)} ksm3, times {FACTORS['fuel gas']} is "
                      f"{t(tonnes(fuel, 'fuel gas'))} tonnes CO2e.", "fuel gas meter", ksm3=float(fuel)))
    limit = one(FLARE_LIMIT_KSM3)
    on_days = " on the days read" if missing else ""
    if flared <= limit:
        exact = "; exactly the limit is within it" if flared == limit else ""
        ms.append(measure("Flaring against the consent", "ER-4", "within limit", f"{t(flared)} ksm3 flared{on_days} against the "
                          f"consent's {t(limit)} ksm3 a month{exact}.", "flaring consent"))
    else:
        ms.append(measure("Flaring against the consent", "ER-4", "over limit", f"{t(flared)} ksm3 flared{on_days} against the "
                          f"consent's {t(limit)} ksm3 a month: {t(flared - limit)} ksm3 over.", "flaring consent"))
    for o in e.get("other_streams", []):
        ms.append(measure(f"Other stream: {o['stream']}", "ER-5", "rules silent", f"{o['record']} records {t(one(o['ksm3']))} "
                          f"ksm3 of {o['stream']}. The return rules give factors for flaring, venting and fuel gas only, so how "
                          "it is reported cannot be told from the rules.", o["record"]))
    headline = (f"{e['id']}: the emissions return of {e['installation']} for {e['period']}, from the flare meter, the vent "
                "events and the fuel gas meter.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="draft emissions return", op="emissions_return", records="hc_emissions", path="/emissions/{period}/return",
    id_param="period", id_example="2026-10", kind="month of emissions records", system_words="hydrocarbons system",
    marks=MARKS, proposals=((SILENT, ("rules silent",)), (GAP, ("gap",)), (OVER, ("over limit",))), default=READY,
    unchanged="The records are unchanged and nothing was filed with the regulator.", build=build,
    not_found_words="No emissions records for the period {id}.",
    case_description=("the flared gas from the daily readings with any day not read, the vented gas from the vent events "
                      "with any event with no volume, the fuel gas, each in thousand standard cubic metres and in tonnes of "
                      "CO2 equivalent, flaring against the consent's monthly limit, and any stream the rules give no factor"),
    who="the environmental adviser", rules_words="the return rules ER-1 to ER-5")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/emissions/{period}", "get_emissions_records", "Get one month's flaring, venting and fuel records",
         "Read one month's records as held: the flare meter's daily readings in thousand standard cubic metres (a day with "
         "no reading is empty), the vent events with their estimated volumes, the fuel gas meter's total and any other "
         "stream recorded. A month the system holds no records for answers 404. It reads only.")
    def get_emissions_records(period: str = Path(..., description="The month, for example 2026-10.")):
        e = st.data["hc_emissions"].get(period.strip())
        if e is None:
            raise HTTPException(404, f"No emissions records for the period {period.strip()}. Nothing was saved.")
        return {k: v for k, v in e.items() if not k.endswith("_drafts")}

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
