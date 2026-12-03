"""Hydrocarbons, part 4: the check of a cargo nomination against the partner's entitlement, the lifting schedule, the vessel
register and the parcel limits, the lifting rules LN-1 to LN-5 (Lifting and Nomination Check).

For a nomination the system works out the partner's entitlement available, the slot of the lifting schedule the laycan
falls in, the vessel's vetting on the first day of the laycan, and the parcel size against the terminal's limits. It
accepts, rejects and schedules nothing.
"""

from __future__ import annotations

from fastapi import HTTPException, Path

from ..common import reg
from ..seed_common import long_date
from ..seed_hydrocarbons import GRADE, PARCEL_MAX, PARCEL_MIN
from .shared import Check, measure, num, register_check

SILENT = "for the lifting coordinator, the lifting agreement is silent"
DISAGREE = "for the lifting coordinator, points that do not agree"
IN_LINE = "for the lifting coordinator, in line with entitlement and schedule"
MARKS = ("met", "not met", "expired", "missing", "rules silent")


def build(d: dict, n: dict, today: str) -> dict:
    ms, pid = [], n["partner"]
    partner = d["hc_partners"][pid]
    who = f"{pid} {partner['name']}"
    if n["grade"] != GRADE:
        ms.append(measure("Grade", "LN-5", "rules silent", f"The nomination is for {n['grade']}. The lifting agreement covers "
                          f"{GRADE} and no other grade, so the entitlement, the schedule and the parcel limits for it cannot be "
                          "told.", n["id"]))
    else:
        ms.append(measure("Grade", "LN-5", "met", f"{GRADE}, the grade the lifting agreement covers.", n["id"]))
        e = next(x for x in d["hc_entitlements"].values() if x["partner"] == pid)
        avail = e["entitled_bbl"] - e["lifted_bbl"]
        base = (f"{who} is entitled to {num(e['entitled_bbl'])} bbl and has lifted {num(e['lifted_bbl'])} bbl: {num(avail)} bbl "
                f"available; {num(n['quantity_bbl'])} bbl nominated")
        if n["quantity_bbl"] <= avail:
            exact = "; exactly the entitlement available is within it" if n["quantity_bbl"] == avail else ""
            ms.append(measure("Entitlement", "LN-1", "met", f"{base}{exact}.", pid))
        else:
            ms.append(measure("Entitlement", "LN-1", "not met", f"{base}, {num(n['quantity_bbl'] - avail)} bbl more than "
                              "available.", pid))
        lay = f"laycan {long_date(n['laycan_from'])} to {long_date(n['laycan_to'])}"
        slot = next((s for s in d["hc_lifting_slots"].values() if s["partner"] == pid and s["from"] <= n["laycan_from"]
                     and n["laycan_to"] <= s["to"]), None)
        if slot:
            ms.append(measure("Lifting schedule", "LN-2", "met", f"The {lay} falls inside slot {slot['slot']}, "
                              f"{long_date(slot['from'])} to {long_date(slot['to'])}, given to {who}.", slot["slot"]))
        else:
            mine = [s for s in d["hc_lifting_slots"].values() if s["partner"] == pid]
            given = "; ".join(f"{s['slot']} {long_date(s['from'])} to {long_date(s['to'])}" for s in mine) or "none"
            ms.append(measure("Lifting schedule", "LN-2", "not met", f"The {lay} falls inside no slot the lifting schedule "
                              f"gives to {who}. Its slots: {given}.", n["id"]))
        if PARCEL_MIN <= n["quantity_bbl"] <= PARCEL_MAX:
            ms.append(measure("Parcel size", "LN-4", "met", f"{num(n['quantity_bbl'])} bbl, inside the terminal's "
                              f"{num(PARCEL_MIN)} to {num(PARCEL_MAX)} bbl.", n["terminal"]))
        else:
            ms.append(measure("Parcel size", "LN-4", "not met", f"{num(n['quantity_bbl'])} bbl, outside the terminal's "
                              f"{num(PARCEL_MIN)} to {num(PARCEL_MAX)} bbl.", n["terminal"]))
    v = d["hc_vessels"].get(n["vessel"])
    if not v:
        ms.append(measure("Vessel", "LN-3", "missing", f"{n['vessel']} is not on the terminal's vessel register.", n["vessel"]))
    elif v["vetting_expires"] >= n["laycan_from"]:
        on = "; it ends on that day and is in date on it" if v["vetting_expires"] == n["laycan_from"] else ""
        ms.append(measure("Vessel", "LN-3", "met", f"{v['id']} {v['name']}: vetting in date on {long_date(n['laycan_from'])}, the "
                          f"first day of the laycan (it ends {long_date(v['vetting_expires'])}){on}.", v["id"]))
    else:
        ms.append(measure("Vessel", "LN-3", "expired", f"{v['id']} {v['name']}: vetting ends on {long_date(v['vetting_expires'])}, "
                          f"before {long_date(n['laycan_from'])}, the first day of the laycan.", v["id"]))
    headline = (f"{n['id']}: {who} nominates {num(n['quantity_bbl'])} bbl of {n['grade']} at {n['terminal']}, laycan "
                f"{long_date(n['laycan_from'])} to {long_date(n['laycan_to'])}, vessel {n['vessel']}; received "
                f"{long_date(n['received_on'])}.")
    return {"headline": headline, "rule_measures": ms}


CHECK = Check(
    name="nomination check", op="nomination_check", records="hc_nominations", path="/nominations/{nomination_id}/check",
    id_param="nomination_id", id_example="NOM-5501", kind="cargo nomination", system_words="hydrocarbons system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (DISAGREE, ("not met", "expired", "missing"))), default=IN_LINE,
    unchanged="The nomination is unchanged: nothing was accepted, rejected or scheduled.", build=build,
    case_description=("the partner's entitlement and what it has lifted, the slot of the lifting schedule the laycan falls in, "
                      "the vessel's vetting on the first day of the laycan, and the parcel size against the terminal's limits"),
    who="the lifting coordinator", rules_words="the lifting rules LN-1 to LN-5")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/nominations/{nomination_id}", "get_nomination", "Get one cargo nomination as held",
         "Read one cargo nomination as held: id, partner, grade, quantity in barrels, laycan, vessel, terminal and the date it "
         "was received. An id the system does not hold answers 404. It reads only.")
    def get_nomination(nomination_id: str = Path(..., description="The nomination's id, for example NOM-5501.")):
        n = st.data["hc_nominations"].get(nomination_id.strip().upper())
        if n is None:
            raise HTTPException(404, f"No cargo nomination with id {nomination_id.strip().upper()}. Nothing was saved.")
        return {k: v for k, v in n.items() if not k.endswith("_drafts")}

    @reg(app, "get", "/lifting-schedule", "get_lifting_schedule", "Get the lifting schedule, the entitlements and the vessels",
         "Read the lifting schedule's slots with the partner each is given to, each partner's entitlement and lifted volume in "
         "barrels, and the terminal's vessel register with each vessel's vetting expiry. It reads only.")
    def get_lifting_schedule():
        return {"slots": list(st.data["hc_lifting_slots"].values()), "entitlements": list(st.data["hc_entitlements"].values()),
                "vessels": list(st.data["hc_vessels"].values())}

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
