"""Integrity, part 5: the review of a well's annulus pressures against the annulus pressure rules ANP-1 to ANP-4 (Annulus
Pressure Review).

For a survey the system sets each annulus's latest reading against its maximum allowable pressure, looks for a bleed-down
in the last seven days after which the pressure has built back, and names each day with no reading. An annulus with no
allowable pressure recorded is named as one the rules cannot judge. It declares no well safe and bleeds nothing.
"""

from __future__ import annotations

from ..common import listing, reg
from ..seed_common import long_date
from ..seed_integrity_annulus import REBUILD_PERCENT
from .shared import Check, join, measure, plural, register_check

SILENT = "for the well integrity engineer, the annulus rules are silent"
ACT = "for the well integrity engineer, annuli to act on"
CLEAR = "for the well integrity engineer, every annulus within its limit"
MARKS = ("within limit", "over limit", "building up", "readings missing", "rules silent")


def build(d: dict, r: dict, today: str) -> dict:
    asset = d["in_assets"].get(r["well"], {})
    well = asset.get("name", r["well"])
    ms = []
    for a in r["annuli"]:
        item = f"annulus {a['annulus']}"
        read = [x for x in a["readings"] if x["bar"] is not None]
        latest = read[-1] if read else None
        trend = ", ".join(str(x["bar"]) if x["bar"] is not None else "none" for x in a["readings"])
        if a["maasp_bar"] is None:
            ms.append(measure(item, "ANP-4", "rules silent", f"No maximum allowable pressure is recorded for the annulus: the "
                              f"rules give it no limit and no way to judge it. Readings of the last 7 days in bar: {trend}.",
                              r["id"]))
            continue
        found = []
        if latest["bar"] > a["maasp_bar"]:
            found.append(("ANP-1", "over limit", f"The latest reading, {latest['bar']} bar on {long_date(latest['on'])}, is over "
                          f"the maximum allowable pressure of {a['maasp_bar']} bar. Readings of the last 7 days in bar: {trend}."))
        for b in a["bleeds"]:
            share = latest["bar"] * 100 / b["from_bar"]
            if share >= REBUILD_PERCENT:
                found.append(("ANP-2", "building up", f"Bled down on {long_date(b['on'])} from {b['from_bar']} to "
                              f"{b['to_bar']} bar; the latest reading, {latest['bar']} bar, is back to {round(share)}% of the "
                              f"pressure before the bleed, at least {REBUILD_PERCENT}%. Readings in bar: {trend}."))
        gaps = [x["on"] for x in a["readings"] if x["bar"] is None]
        if gaps:
            found.append(("ANP-3", "readings missing", f"No reading on {join(long_date(g) for g in gaps)}: "
                          f"{plural(len(gaps), 'day')} of the last 7 not read. Readings in bar: {trend}."))
        for rule, standing, sentence in found:
            ms.append(measure(item, rule, standing, sentence, r["id"]))
        if not found:
            exact = " Exactly the allowable pressure is within it." if latest["bar"] == a["maasp_bar"] else ""
            ms.append(measure(item, "ANP-1", "within limit", f"The latest reading, {latest['bar']} bar on "
                              f"{long_date(latest['on'])}, is within the maximum allowable pressure of {a['maasp_bar']} bar."
                              f"{exact} Readings of the last 7 days in bar: {trend}.", r["id"], bar=latest["bar"]))
    headline = (f"{r['id']}: the annulus pressure survey of {well} ({r['well']}) on {long_date(r['surveyed_on'])}; "
                f"{plural(len(r['annuli']), 'annulus', 'annuli')} read daily over the last 7 days.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="annulus review", op="annulus_review", records="in_annulus_surveys", path="/annulus-surveys/{survey_id}/review",
    id_param="survey_id", id_example="APS-1901", kind="annulus survey", system_words="integrity system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (ACT, ("over limit", "building up", "readings missing"))), default=CLEAR,
    unchanged="No annulus was bled and no well's status was changed.", build=build,
    case_description=("for each annulus its latest reading against its maximum allowable pressure, the readings of the last "
                      "seven days with any day not read, and any bleed-down with the pressure built back since"),
    who="the well integrity engineer", rules_words="the annulus pressure rules ANP-1 to ANP-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/annulus-rules", "get_annulus_rules", "Get the annulus pressure rules ANP-1 to ANP-4",
         "Read the annulus pressure rules ANP-1 to ANP-4, each with its id, title and words. It judges no annulus: the "
         "review read of a survey does that.")
    def get_annulus_rules():
        return listing(list(st.data["in_annulus_rules"].values()), sentence="The annulus rules are ANP-1 to ANP-4.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
