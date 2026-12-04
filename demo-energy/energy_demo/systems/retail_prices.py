"""Retail, part 3: the check of an approved price file against the prices each station's pumps and price sign show, by
the price rules PPR-1 to PPR-4 (Pump Price Change Check).

For a price check the system sets each grade's pump price and sign price at each station against the file's price, and
names every station and grade that differs and since when. A grade the file does not price is named. It changes no
price.
"""

from __future__ import annotations

from decimal import Decimal

from ..common import listing, reg
from ..seed_common import long_time
from .shared import Check, measure, plural, register_check

SILENT = "for the pricing analyst, the price rules are silent"
ACT = "for the pricing analyst, station prices that differ from the file"
CLEAR = "for the pricing analyst, every station on the file's prices"
MARKS = ("matches", "differs", "rules silent")


def since(set_at: str, eff: str) -> str:
    return long_time(set_at) if set_at > eff else f"{long_time(eff)}, when the file took effect"


def build(d: dict, r: dict, today: str) -> dict:
    sites = d["rt_sites"]
    cur = r["currency"]
    eff = r["effective_at"]
    ms = []
    for s in r["stations"]:
        name = sites.get(s["site_id"], {}).get("name", s["site_id"])
        found, silent, judged = [], [], 0
        for g in s["grades"]:
            item = f"{s['site_id']} {g['grade']}"
            want = r["prices"].get(g["grade"])
            if want is None:
                silent.append(measure(item, "PPR-4", "rules silent", f"{name} sells {g['grade']} at {cur} {g['pump_price']} a "
                                     f"litre, a grade price file {r['price_file']} does not price: whether its price is "
                                     "right cannot be told from it.", s["site_id"]))
                continue
            judged += 1
            for rule, where, verb, shown, set_at in (("PPR-1", "pumps", "show", g["pump_price"], g["pump_set_at"]),
                                               ("PPR-2", "price sign", "shows", g["sign_price"], g["sign_set_at"])):
                if Decimal(shown) != Decimal(want):
                    gap = Decimal(shown) - Decimal(want)
                    word = "over" if gap > 0 else "under"
                    found.append(measure(item, rule, "differs", f"{name}: the {g['grade']} {where} {verb} {cur} {shown} a "
                                         f"litre against {cur} {want} on the file, {cur} {abs(gap)} {word}, since "
                                         f"{since(set_at, eff)}.", s["site_id"], shown=shown, approved=want))
        if found:
            ms.extend(found)
        elif judged:
            ms.append(measure(s["site_id"], "PPR-1 and PPR-2", "matches", f"{name}: the pumps and price sign show the "
                              f"file's price for each of its {plural(judged, 'grade')} on the file.", s["site_id"]))
        ms.extend(silent)
    headline = (f"{r['id']}: price file {r['price_file']}, in effect from {long_time(eff)}, against the prices at "
                f"{plural(len(r['stations']), 'station')} as read at {long_time(r['checked_at'])}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="price check", op="price_check", records="rt_price_checks", path="/price-checks/{check_id}/differences",
    id_param="check_id", id_example="PCK-2501", kind="price check", system_words="retail system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (ACT, ("differs",))), default=CLEAR,
    unchanged="No price was changed at any station.", build=build,
    case_description=("each grade's pump price and price sign price at each station against the approved price file, with "
                      "every station and grade that differs and since when"),
    who="the pricing analyst", rules_words="the price rules PPR-1 to PPR-4")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/price-rules", "get_price_rules", "Get the price rules PPR-1 to PPR-4",
         "Read the pump price rules PPR-1 to PPR-4, each with its id, title and words. It judges no price: the differences "
         "read of a price check does that.")
    def get_price_rules():
        return listing(list(st.data["rt_price_rules"].values()), sentence="The price rules are PPR-1 to PPR-4.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
