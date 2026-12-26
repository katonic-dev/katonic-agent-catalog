"""Freight, the reefer shipments with their temperature logs and the cold chain rules CC-1 to CC-6 (Cold Chain Excursion
Review), registered on the freight app by freight.build.

For a reefer shipment the system reads the reefer unit's log against the product sheet's limit (a reading exactly on a limit
within it), finds each run of readings outside the limit and times it from the first reading outside to the first reading back
within, marks a run of 30 minutes or less a brief excursion and a longer one an excursion, and marks each gap of more than 30
minutes between readings cannot tell. A product with no limit is a case the rules do not cover. The review is saved as a
draft. The quality manager's decision on the goods, release, hold or reject, is recorded on the shipment, gated on the same
measures. Nothing here moves or destroys goods, or tells the customer anything.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, not_found, reg
from ..seed_authority import QUALITY_MANAGER as QUALITY_MANAGER_ROLE
from ..seed_common import minutes_between
from ..seed_freight_coldchain import ALLOWANCE_MINUTES, GAP_MINUTES, QUALITY_MANAGER
from ..seed_registry import named
from . import decisions as dc
from .checks_shared import CheckSpec, register_check, whole_of
from .freight_shared import when
from .terminal_shared import measure

ASSESS = "for the quality manager, excursions to assess"
COMPLETE = "for the quality manager, a log or a limit to complete first"
NONE = "for the quality manager, no excursion beyond the allowance"
NOT_DECIDED = "No goods were released, held or rejected."
DONE = {"release": "released", "hold": "held", "reject": "rejected"}


def deg(x) -> str:
    return f"{x:.1f} °C"


def runs(readings, low, high):
    """Each run of readings outside the limit: its side, its first and last reading, the first reading back, the extreme."""
    out, cur = [], None
    for i, (at_, temp) in enumerate(readings):
        side = "above" if temp > high else "below" if temp < low else None
        if side and cur and cur["side"] == side:
            cur["temps"].append(temp)
            continue
        if cur:
            cur["back"] = at_
            out.append(cur)
            cur = None
        if side:
            cur = {"side": side, "first": at_, "temps": [temp], "back": None}
    if cur:
        cur["last"] = readings[-1][0]
        out.append(cur)
    return out


def worked(d: dict, s: dict) -> dict:
    rows = []
    rd = s.get("readings", [])
    lim = s.get("limit")
    temps = [x[1] for x in rd]
    span = (f"{len(rd)} readings by {s['logged_by']} from {when(rd[0][0])} to {when(rd[-1][0])}; lowest {deg(min(temps))}, "
            f"highest {deg(max(temps))}")
    item = "Temperature log"
    gaps = [(a[0], b[0], minutes_between(a[0], b[0])) for a, b in zip(rd, rd[1:]) if minutes_between(a[0], b[0]) > GAP_MINUTES]
    if lim is None:
        rows.append(measure("CC-6", "rules silent", f"{span}. The product sheet for {s['product']} holds no limit.",
                            "the product sheet and the log", item=item))
    else:
        low, high = lim["low"], lim["high"]
        found = runs(rd, low, high)
        on = [x for x in rd if x[1] in (low, high)]
        on_words = ("; " + "; ".join(f"{deg(x[1])} at {when(x[0])}, exactly on the limit, within it" for x in on)) if on else ""
        limit_words = f"limit {deg(low)} to {deg(high)}"
        if found:
            rows.append(measure("CC-1", "recorded", f"{span}; {limit_words}{on_words}; {len(found)} "
                                f"run{'s' if len(found) > 1 else ''} outside the limit, each in a row below.",
                                "the product sheet and the log", item=item))
        else:
            rows.append(measure("CC-1", "within the limit", f"{span}; {limit_words}{on_words}; every reading within the limit.",
                                "the product sheet and the log", item=item))
        for r in found:
            end = r["back"] or r["last"]
            mins = minutes_between(r["first"], end)
            extreme = max(r["temps"]) if r["side"] == "above" else min(r["temps"])
            until = (f"to {when(end)}, back within the limit" if r["back"] else f"to the last reading at {when(end)}, still "
                     "outside")
            text = (f"{r['side'].capitalize()} the limit from {when(r['first'])} {until}: {mins} minutes; "
                    f"{'highest' if r['side'] == 'above' else 'lowest'} {deg(extreme)}")
            ritem = f"Excursion {r['side']} the limit from {when(r['first'])}"
            if mins <= ALLOWANCE_MINUTES:
                on_allow = ", exactly the allowance" if mins == ALLOWANCE_MINUTES else ""
                rows.append(measure("CC-2; CC-3", "brief excursion", f"{text}; within the allowance of {ALLOWANCE_MINUTES} "
                                    f"minutes{on_allow}.", "the log", item=ritem))
            else:
                rows.append(measure("CC-2; CC-4", "excursion", f"{text}; beyond the allowance of {ALLOWANCE_MINUTES} minutes.",
                                    "the log", item=ritem))
    for a, b, mins in gaps:
        rows.append(measure("CC-5", "cannot tell", f"No reading from {when(a)} to {when(b)}, {mins} minutes: the temperature "
                            "in the gap cannot be told.", "the log", item=f"Gap in the log from {when(a)}"))
    limit_text = "no limit on the product sheet" if lim is None else f"limit {deg(lim['low'])} to {deg(lim['high'])}"
    headline = (f"{s['id']}: {s['product']} for {named(d, s['customer_id'])} in {s['container']}; {limit_text}; log from "
                f"{when(rd[0][0])} to {when(rd[-1][0])}.")
    outside = sum(1 for x in rd if lim and not lim["low"] <= x[1] <= lim["high"])
    totals = (f"{len(rd)} readings; {outside} outside the limit; {len(gaps)} gap{'s' if len(gaps) != 1 else ''} of more than "
              f"{GAP_MINUTES} minutes." if lim else f"{len(rd)} readings; none can be held to a limit.")
    return {"headline": headline, "customer": named(d, s["customer_id"]), "allowance_minutes": ALLOWANCE_MINUTES,
            "totals_sentence": totals, "rule_measures": rows}


SPEC = CheckSpec(
    model="ColdChainReview", system_words="freight system", table="fr_reefer_shipments", rules_table="fr_cold_chain_rules",
    kind="reefer shipment", kinds="reefer shipments", example="RFS-7701", base="/reefer-shipments",
    rules_path="/cold-chain-rules", param="shipment_id", check_path="excursion-review", saves_path="excursion-reviews",
    ops={"rules": "get_cold_chain_rules", "list": "list_reefer_shipments", "get": "get_reefer_shipment",
         "check": "get_cold_chain_excursion_review", "drafts": "list_cold_chain_excursion_reviews",
         "save": "save_cold_chain_excursion_review"},
    rule_ids="CC-1 to CC-6", draft_words="cold chain excursion review",
    marks=("within the limit", "recorded", "brief excursion", "excursion", "cannot tell", "rules silent"),
    order=((ASSESS, ("excursion",)), (COMPLETE, ("cannot tell", "rules silent"))), default=NONE,
    decides=f"{QUALITY_MANAGER[0].upper()}{QUALITY_MANAGER[1:]} decides whether the goods are released, held or rejected.",
    nothing_done="No goods were released, held, rejected or destroyed, and the customer was told nothing.",
    worked=worked,
    held_words=("the customer, the container, the product, the product sheet's limit (low and high, or none), who logged "
                "the temperature, each reading with its time and temperature and, once the quality manager has decided, the "
                "decision"),
    worked_words=("a headline sentence naming the shipment, the product, the customer, the container, the limit and the "
                  "log's span; the customer by name; the allowance in minutes; totals_sentence, the readings, those outside "
                  "the limit and the gaps"),
)


class GoodsDecision(dc.DecisionModel):
    decision: Literal["release", "hold", "reject"] = Field(..., description=(
        "release: the goods go to the customer. hold: they wait for a later decision. reject: they are refused."))
    reasons: str = Field("", description="Why the goods are held or rejected. Needed to hold and to reject.")
    grounds: str = Field("", description=(
        "What the decision rests on where the product sheet holds no limit (CC-6). Needed there to release and to reject."))
    draft_version: int | None = dc.version_field()
    note: str = dc.note_field()
    decided_by: str = dc.staff_field("quality manager")


def register(app, ctx: Ctx) -> None:
    register_check(app, ctx, SPEC)
    st = ctx.store

    @reg(app, "post", "/reefer-shipments/{shipment_id}/decision", "decide_reefer_goods",
         "Release, hold or reject a reefer shipment's goods (change)",
         "Record the quality manager's decision on the goods of one reefer shipment: release, hold with reasons, or reject with "
         "reasons. This is a change made in the name of the quality manager. It rests on a saved cold chain excursion review, the "
         "latest or the version named, whose proposal must be the one the rules give at that moment. A hold may be followed by a "
         "release or a rejection, and is then kept under earlier_decisions; a release and a rejection are final. It moves no goods "
         "and tells the customer nothing. Answers 404 when the reefer shipment or the member of staff is not held. Refused with 409 "
         "when the person is not the quality manager (DA-1); when the goods are already released or rejected, or are held and a hold "
         "is asked for again (DA-2); when no review is saved, none has the version named or the rules give another proposal (DA-3); "
         "for a release, when the log has an excursion of more than 30 minutes (CC-4) or a gap of more than 30 minutes (CC-5), each "
         "named (DA-13); for a rejection, when the product has a limit and the log has no excursion beyond the allowance. A brief "
         "excursion of 30 minutes or less stops no release and supports no rejection (CC-3). Refused with 422 when a hold or a "
         "rejection has no reasons, when the product sheet holds no limit (CC-6) and a release or a rejection has no grounds, or "
         "when a field is missing, blank, unknown or not one of its words. After a refusal nothing is changed.")
    def decide_reefer_goods(body: GoodsDecision,
                            shipment_id: str = Path(..., description="The reefer shipment's id, for example RFS-7701.")):
        with st.lock:
            d = st.data
            x = d.get(SPEC.table, {}).get(shipment_id.strip().upper())
            if x is None:
                raise not_found(SPEC.kind, shipment_id.strip().upper(), f"The freight system holds no reefer shipment with that "
                                                                        f"id. {NOT_DECIDED}")
            person = dc.holder(d, body.decided_by, QUALITY_MANAGER_ROLE, NOT_DECIDED)
            earlier = x.get("decision")
            if earlier and (earlier["decision"] != "hold" or body.decision == "hold"):
                dc.once(x["id"], earlier, "decided", NOT_DECIDED)
            worked_out = whole_of(SPEC, d, x)["added_by_the_operator"]
            draft = dc.standing_draft(x["id"], x.get(SPEC.drafts_field, []), body.draft_version,
                                      worked_out["proposal_the_rules_give"], SPEC.draft_words, NOT_DECIDED)

            def found(*standings) -> list[str]:
                return [f"{m['item']} ({m['rule']}): {m['sentence']}" for m in worked_out["rule_measures"]
                        if m["standing"] in standings]

            silent = found("rules silent")
            if body.decision == "release" and found("excursion", "cannot tell"):
                raise dc.refused(f"The goods of {x['id']} cannot be released (DA-13). {' '.join(found('excursion', 'cannot tell'))}",
                                 NOT_DECIDED)
            if body.decision == "reject" and not silent and not found("excursion"):
                raise dc.refused(f"The goods of {x['id']} cannot be rejected: the log shows no excursion of more than "
                                 f"{ALLOWANCE_MINUTES} minutes (CC-4).", NOT_DECIDED)
            if body.decision != "release":
                dc.needed(body.reasons, f"Reasons are needed to {body.decision} the goods of {x['id']}.", NOT_DECIDED)
            if silent and body.decision != "hold":
                dc.needed(body.grounds, f"{' '.join(silent)} Grounds are needed to {body.decision} the goods (DA-13).", NOT_DECIDED)
            if earlier:
                x.setdefault("earlier_decisions", []).append(earlier)
            x["decision"] = dc.signed(person, "decided", st.settings.port_today.isoformat(), decision=body.decision,
                                      draft_version=draft["version"], reasons=body.reasons, grounds=body.grounds, note=body.note)
            st.save()
            return {"applied": True, "kind": "change", "shipment_id": x["id"], "decision": x["decision"],
                    "message": f"The goods of {x['id']} ({x['product']}) are recorded as {DONE[body.decision]} by "
                               f"{dc.person_text(person)}. No goods were moved and the customer was told nothing."}
