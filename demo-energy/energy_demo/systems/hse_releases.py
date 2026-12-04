"""HSE, part 4: the classification of a release as a process safety event against the event rules PST-1 to PST-5 (Process
Safety Event Classification).

For a release record the system works out the quantity released in the worst hour and sets it against the tier 1 and
tier 2 thresholds of the material's category, sets the consequences recorded against the consequence rules, and gives
the tier each figure meets. A material the thresholds do not cover is named. It confirms no tier and reports nothing.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from ..common import listing, reg
from ..seed_common import long_time
from ..seed_hse_releases import FIRE_TIER_1_USD, THRESHOLDS
from .shared import Check, measure, num, register_check

SILENT = "for the process safety lead, the event rules are silent"
TIER_1 = "for the process safety lead, a proposed tier 1 event to confirm"
TIER_2 = "for the process safety lead, a proposed tier 2 event to confirm"
BELOW = "for the process safety lead, below tier 2, to confirm"
MARKS = ("tier 1", "tier 2", "below tier 2", "rules silent")


def kg(x) -> str:
    d = Decimal(str(x))
    return f"{num(int(d))}" if d == d.to_integral() else f"{d.normalize()}"


def build(d: dict, r: dict, today: str) -> dict:
    ms = []
    what = f"{kg(r['quantity_kg'])} kg of {r['material']} over {r['duration_minutes']} minutes"
    if r["category"] not in THRESHOLDS:
        ms.append(measure("quantity", "PST-5", "rules silent", f"{what}: {r['material']} is in the category {r['category']}, which the "
                          "thresholds do not cover, so the tier cannot be told from them.", r["id"], category=r["category"]))
    else:
        t1, t2 = THRESHOLDS[r["category"]]
        hour = (Decimal(str(r["quantity_kg"])) * min(Decimal(1), Decimal(60) / Decimal(r["duration_minutes"]))).quantize(
            Decimal("0.1"), rounding=ROUND_HALF_UP)
        worst = kg(hour)
        said = (f"{what}: {worst} kg in the worst hour, against the {r['category']} thresholds of {kg(t1)} kg for tier 1 "
                f"and {kg(t2)} kg for tier 2")
        if hour >= Decimal(str(t1)):
            exact = " Exactly the threshold meets it." if hour == Decimal(str(t1)) else ""
            ms.append(measure("quantity", "PST-1", "tier 1", f"{said}: at or over tier 1.{exact}", r["id"], kg_hour=float(hour)))
        elif hour >= Decimal(str(t2)):
            exact = " Exactly the threshold meets it." if hour == Decimal(str(t2)) else ""
            ms.append(measure("quantity", "PST-3", "tier 2", f"{said}: at or over tier 2, under tier 1.{exact}", r["id"],
                              kg_hour=float(hour)))
        else:
            ms.append(measure("quantity", "PST-4", "below tier 2", f"{said}: under both.", r["id"], kg_hour=float(hour)))
    c = r["consequences"]
    found = []
    if c["injury"] in ("lost time", "fatality"):
        found.append(("PST-2", "tier 1", f"a {c['injury']} injury"))
    if c["fire_cost_usd"] is not None and c["fire_cost_usd"] >= FIRE_TIER_1_USD:
        found.append(("PST-2", "tier 1", f"a fire costing USD {num(c['fire_cost_usd'])}"))
    if c["evacuation"]:
        found.append(("PST-2", "tier 1", "an evacuation of the installation"))
    if c["injury"] == "recordable":
        found.append(("PST-3", "tier 2", "a recordable injury"))
    if c["fire_cost_usd"] is not None and c["fire_cost_usd"] < FIRE_TIER_1_USD:
        found.append(("PST-3", "tier 2", f"a fire costing USD {num(c['fire_cost_usd'])}"))
    if found:
        top = found[0]
        ms.append(measure("consequences", top[0], top[1], "Recorded: " + "; ".join(f[2] for f in found) + f", which makes it "
                          f"a {top[1]} event by its consequences.", r["id"]))
    else:
        ms.append(measure("consequences", "PST-4", "below tier 2", "No injury, fire or evacuation is recorded.", r["id"]))
    inc = f" under incident report {r['incident']}" if r["incident"] else ", with no incident report named"
    headline = (f"{r['id']}: the release at the {r['location']} on {long_time(r['occurred_at'])}{inc}; {what}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="event classification", op="event_classification", records="hs_releases", path="/releases/{release_id}/classification",
    id_param="release_id", id_example="PSR-2201", kind="release record", system_words="HSE system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (TIER_1, ("tier 1",)), (TIER_2, ("tier 2",))), default=BELOW,
    unchanged="No tier was confirmed and nothing was reported.", build=build,
    case_description=("the quantity released in the worst hour against the tier 1 and tier 2 thresholds of the material's "
                      "category, and the consequences recorded against the consequence rules, each with the tier it meets"),
    who="the process safety lead", rules_words="the process safety event rules PST-1 to PST-5")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/event-rules", "get_event_rules", "Get the process safety event rules PST-1 to PST-5",
         "Read the process safety event rules PST-1 to PST-5 with the tier thresholds of each material category, each rule "
         "with its id, title and words. It classifies no release: the classification read of a release does that.")
    def get_event_rules():
        return listing(list(st.data["hs_event_rules"].values()), sentence="The event rules are PST-1 to PST-5.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
