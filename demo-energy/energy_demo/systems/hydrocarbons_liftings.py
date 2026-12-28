"""Hydrocarbons, part 4: the check of a cargo nomination against the partner's entitlement, the lifting schedule, the vessel
register and the parcel limits, the lifting rules LN-1 to LN-5 (Lifting and Nomination Check).

For a nomination the system works out the partner's entitlement available, the slot of the lifting schedule the laycan
falls in, the vessel's vetting on the first day of the laycan, and the parcel size against the terminal's limits. The
check accepts, rejects and schedules nothing. decide_nomination records the lifting coordinator's decision: an accepted
nomination is held as a cargo (hc_cargoes), and every other nomination counts its slot, its vessel and its barrels as gone.
"""

from __future__ import annotations

from typing import Literal

from fastapi import HTTPException, Path
from pydantic import Field

from ..common import ForgivingModel, reg
from ..seed_common import long_date
from ..seed_hydrocarbons import GRADE, PARCEL_MAX, PARCEL_MIN
from .decisions import (OptionalText, PersonId, Whole, applied, held_or_404, holder_for, once, refusal, refuse_open_rows,
                        saved_draft, signed, still_true)
from .shared import Check, measure, num, register_check, who as person

SILENT = "for the lifting coordinator, the lifting agreement is silent"
DISAGREE = "for the lifting coordinator, points that do not agree"
IN_LINE = "for the lifting coordinator, in line with entitlement and schedule"
MARKS = ("met", "not met", "expired", "missing", "rules silent")


NOTHING = "Nothing was accepted, rejected or scheduled."


def cargoes_counted(d: dict, n: dict) -> list[dict]:
    """The cargoes the check of a nomination counts as gone: every one, or, for an accepted nomination, those before its own."""
    out = []
    for c in d["hc_cargoes"].values():
        if c["nomination"] == n["id"]:
            break
        out.append(c)
    return out


def build(d: dict, n: dict, today: str) -> dict:
    ms, pid = [], n["partner"]
    cargoes = cargoes_counted(d, n)
    partner = d["hc_partners"][pid]
    who = f"{pid} {partner['name']}"
    if n["grade"] != GRADE:
        ms.append(measure("Grade", "LN-5", "rules silent", f"The nomination is for {n['grade']}. The lifting agreement covers "
                          f"{GRADE} and no other grade, so the entitlement, the schedule and the parcel limits for it cannot be "
                          "told.", n["id"]))
    else:
        ms.append(measure("Grade", "LN-5", "met", f"{GRADE}, the grade the lifting agreement covers.", n["id"]))
        e = next(x for x in d["hc_entitlements"].values() if x["partner"] == pid)
        own = [c for c in cargoes if c["partner"] == pid]
        avail = e["entitled_bbl"] - e["lifted_bbl"] - sum(c["quantity_bbl"] for c in own)
        taken = "".join(f", and {num(c['quantity_bbl'])} bbl are taken by the accepted {c['nomination']} (cargo {c['id']})"
                        for c in own)
        base = (f"{who} is entitled to {num(e['entitled_bbl'])} bbl and has lifted {num(e['lifted_bbl'])} bbl{taken}: "
                f"{num(avail)} bbl available; {num(n['quantity_bbl'])} bbl nominated")
        if n["quantity_bbl"] <= avail:
            exact = "; exactly the entitlement available is within it" if n["quantity_bbl"] == avail else ""
            ms.append(measure("Entitlement", "LN-1", "met", f"{base}{exact}.", pid))
        else:
            ms.append(measure("Entitlement", "LN-1", "not met", f"{base}, {num(n['quantity_bbl'] - avail)} bbl more than "
                              "available.", pid))
        lay = f"laycan {long_date(n['laycan_from'])} to {long_date(n['laycan_to'])}"
        slot = next((s for s in d["hc_lifting_slots"].values() if s["partner"] == pid and s["from"] <= n["laycan_from"]
                     and n["laycan_to"] <= s["to"]), None)
        slot_gone = next((c for c in cargoes if slot and c["slot"] == slot["slot"]), None)
        ship_gone = next((c for c in cargoes if c["vessel"] == n["vessel"] and c["laycan_from"] <= n["laycan_to"]
                          and n["laycan_from"] <= c["laycan_to"]), None)
        if slot_gone or ship_gone:
            if slot_gone:
                state = f"and the slot is taken by the accepted {slot_gone['nomination']} (cargo {slot_gone['id']})"
            else:
                state = "and the slot is free"
            said = [f"The {lay} falls inside slot {slot['slot']}, given to {who}, {state}." if slot else
                    f"The {lay} falls inside no slot the lifting schedule gives to {who}."]
            if ship_gone:
                said.append(f"Vessel {n['vessel']} is taken from {long_date(ship_gone['laycan_from'])} to "
                            f"{long_date(ship_gone['laycan_to'])} by the accepted {ship_gone['nomination']} (cargo {ship_gone['id']}).")
            ms.append(measure("Lifting schedule", "LN-2", "not met", " ".join(said), (slot_gone or ship_gone)["id"]))
        elif slot:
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
                f"{long_date(n['received_on'])}.{decided_words(d, n)}")
    return {"headline": headline, "rule_measures": ms}


def decided_words(d: dict, n: dict) -> str:
    x = n.get("decision")
    if not x:
        return ""
    cargo = f" and is held as cargo {x['cargo']}" if x.get("cargo") else ""
    return f" It was {x['decision']} by {person(d, x['by'])} on {long_date(x['on'])}{cargo}."


CHECK = Check(
    name="nomination check", op="nomination_check", records="hc_nominations", path="/nominations/{nomination_id}/check",
    id_param="nomination_id", id_example="NOM-5501", kind="cargo nomination", system_words="hydrocarbons system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (DISAGREE, ("not met", "expired", "missing"))), default=IN_LINE,
    unchanged="The nomination is unchanged: nothing was accepted, rejected or scheduled.", build=build,
    case_description=("the partner's entitlement and what it has lifted, the slot of the lifting schedule the laycan falls in, "
                      "the vessel's vetting on the first day of the laycan, and the parcel size against the terminal's limits"),
    who="the lifting coordinator", rules_words="the lifting rules LN-1 to LN-5")


class NominationDecision(ForgivingModel):
    decision: Literal["accept", "reject"] = Field(..., description="accept or reject.")
    decided_by: PersonId = Field(..., description="The id of the lifting coordinator who decides, for example PER-3103.")
    draft_version: Whole = Field(..., ge=1, description="The version of the saved nomination check the decision rests on.")
    reason: OptionalText = Field(None, description="Why the nomination is rejected. Needed to reject; kept if given to accept.")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/nominations/{nomination_id}", "get_nomination", "Get one cargo nomination as held",
         "Read one cargo nomination as held: id, partner, grade, quantity in barrels, laycan, vessel, terminal and the date it "
         "was received, and, once it is decided, the decision with who made it and when. An id the system does not hold "
         "answers 404. It reads only.")
    def get_nomination(nomination_id: str = Path(..., description="The nomination's id, for example NOM-5501.")):
        n = st.data["hc_nominations"].get(nomination_id.strip().upper())
        if n is None:
            raise HTTPException(404, f"No cargo nomination with id {nomination_id.strip().upper()}. Nothing was saved.")
        return {k: v for k, v in n.items() if not k.endswith("_drafts")}

    @reg(app, "get", "/lifting-schedule", "get_lifting_schedule", "Get the lifting schedule, the entitlements and the vessels",
         "Read the lifting schedule's slots with the partner each is given to, each partner's entitlement and lifted volume in "
         "barrels, the terminal's vessel register with each vessel's vetting expiry, and the cargoes: the accepted nominations, "
         "each with its slot, vessel, laycan and barrels, which come on top of the lifted volume. It reads only.")
    def get_lifting_schedule():
        return {"slots": list(st.data["hc_lifting_slots"].values()), "entitlements": list(st.data["hc_entitlements"].values()),
                "vessels": list(st.data["hc_vessels"].values()), "cargoes": list(st.data["hc_cargoes"].values())}

    @reg(app, "post", "/nominations/{nomination_id}/decision", "decide_nomination", "Accept or reject a cargo nomination (change)",
         "Record the lifting coordinator's decision on one cargo nomination. Accept opens a cargo (CGO-5901 onward) that takes the "
         "slot, the vessel for the laycan and the barrels: every other nomination counts them as gone. Reject records the reason "
         "and takes nothing. The rules are LN-1 to LN-5 and AR-1 to AR-3 and AR-12. Refused with 409, and nothing changed, when a "
         "decision is already recorded on the nomination; the person is not held or does not hold the authority of the lifting "
         "coordinator; no nomination check is saved with that version; the saved check proposes something else than the rules "
         "give when read again; a rejection gives no reason; or, to accept, any row of the check is not met, expired, missing or "
         "rules silent. An id the system does not hold answers 404. A blank name, a version that is not a whole number from 1, or "
         "another word than accept or reject answers 422.")
    def decide_nomination(body: NominationDecision,
                          nomination_id: str = Path(..., description="The nomination's id, for example NOM-5501.")):
        d, today = st.data, st.settings.energy_today.isoformat()
        with st.lock:
            n = held_or_404(d, "hc_nominations", nomination_id, "cargo nomination", "hydrocarbons system")
            once(d, n, "decision", NOTHING)
            holder_for(d, body.decided_by, "lifting coordinator", NOTHING)
            if body.decision == "reject" and not body.reason:
                raise refusal(f"A rejection says why, and no reason is given for {n['id']}.", "AR-12", NOTHING)
            draft = saved_draft(n, CHECK, body.draft_version, NOTHING)
            measures = still_true(d, CHECK, n, draft, today, NOTHING)
            more = {"draft_version": draft["version"], **({"reason": body.reason} if body.reason else {})}
            if body.decision == "reject":
                n["decision"] = signed("rejected", body.decided_by, today, **more)
                st.save()
                return applied("nomination_id", n["id"], "nomination", n, f"{n['id']} is rejected. No slot, vessel or barrels are "
                               "taken by it.")
            refuse_open_rows(n["id"], measures, ("met",), NOTHING, also="AR-12")
            slot = next(m["source"] for m in measures if m["rule"] == "LN-2")
            cargo_id = st.next_free("CGO", 5901, d["hc_cargoes"], lambda k: f"CGO-{k}")
            d["hc_cargoes"][cargo_id] = {
                "id": cargo_id, "nomination": n["id"], "slot": slot,
                **{k: n[k] for k in ("partner", "grade", "quantity_bbl", "laycan_from", "laycan_to", "vessel", "terminal")},
                "accepted_on": today}
            n["decision"] = signed("accepted", body.decided_by, today, **more, cargo=cargo_id)
            st.save()
            return applied("nomination_id", n["id"], "nomination", n, f"{n['id']} is accepted and held as cargo {cargo_id}: slot "
                           f"{slot}, vessel {n['vessel']} from {long_date(n['laycan_from'])} to {long_date(n['laycan_to'])} and "
                           f"{num(n['quantity_bbl'])} bbl of {n['partner']}'s entitlement are taken.")

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
