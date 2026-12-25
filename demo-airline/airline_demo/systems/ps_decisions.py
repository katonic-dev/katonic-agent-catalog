"""Passenger, the decisions on claims: the claims officer's or manager's decision on a compensation claim and on a baggage
claim, each made once on a saved assessment, and the read of the passenger desk's rules PDA-1 to PDA-6.

A decision measures the charter's rules again on the records as they stand, and never on the words of the draft. While a
rule cannot be told the claim is decided neither way. The system works the amount out: by CE-6 for compensation; for
baggage the items that count under PDA-2, up to the limit for the claim and to what PDA-3 leaves on the bag's tag. A
decision pays nothing: ps_payments.py does.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from . import ps_baggage, ps_compensation
from .decisions import (DraftVersion, StaffName, WrittenText, applied, check_authority, refuse, register_rules, saved_draft,
                        stamp, taken_before, tidy)
from .ps_baggage import usd
from .shared import as_received, join, plural

RECEIVED, TO_PAY, DECLINED, PAID = "received, awaiting assessment", "accepted, to be paid", "declined", "paid"


class CompensationDecision(ForgivingModel):
    draft_version: DraftVersion = Field(..., description="The version of the saved compensation assessment the decision stands on.")
    decision: Literal["accepted", "declined"] = Field(..., description="One of: accepted; declined.")
    reason: WrittenText = Field(..., description="The reason for the decision, in the person's words.")
    decided_by: StaffName = Field(..., description="The name of the member of staff who decides.")
    role: Literal["claims officer", "claims manager"] = Field(
        ..., description="The role the person decides in: claims officer or claims manager.")


class BaggageDecision(ForgivingModel):
    draft_version: DraftVersion = Field(..., description="The version of the saved baggage assessment the decision stands on.")
    decision: Literal["accepted", "declined"] = Field(..., description="One of: accepted; declined.")
    reason: WrittenText = Field(..., description="The reason for the decision, in the person's words. For a part of what was "
                                                 "claimed, the items left out.")
    decided_by: StaffName = Field(..., description="The name of the member of staff who decides.")
    role: Literal["baggage claims officer", "baggage claims manager"] = Field(
        ..., description="The role the person decides in: baggage claims officer or baggage claims manager.")


# ------------------------------------------------------------------ what a decision turns on
def accepted_of(c: dict) -> dict | None:
    """The decision on a claim when it was accepted, paid or still to be paid."""
    step = c.get("decision")
    return step if step and step["decision"] == "accepted" else None


def not_decided_before(c: dict) -> None:
    if c.get("decision"):
        raise taken_before(f"A claim is decided once under PDA-1, and {c['id']} was {c['decision']['decision']}", c["decision"])


def rule_ids(rows: list[dict], standing: str) -> list[str]:
    return [r["item"].split(" ")[0] for r in rows if r["standing"] == standing]


def sentences(rows: list[dict], ids: list[str]) -> str:
    return " ".join(r["sentence"] for r in rows if r["item"].split(" ")[0] in ids)


def are(ids: list[str]) -> str:
    return f"{join(ids)} {'is' if len(ids) == 1 else 'are'}"


def told(c: dict, rows: list[dict]) -> None:
    unknown = rule_ids(rows, "cannot tell")
    if unknown:
        raise refuse(f"{c['id']} can be neither accepted nor declined under PDA-1 while {join(unknown)} cannot be told. "
                     f"{sentences(rows, unknown)}")


def other_accepted(d: dict, c: dict) -> dict | None:
    """Another compensation claim accepted for the same flight of the same booking."""
    return next((x for x in d.get("ps_compensation_claims", {}).values()
                 if x["id"] != c["id"] and x["booking_id"] == c["booking_id"] and x["flight_id"] == c["flight_id"]
                 and accepted_of(x)), None)


def accepted_on_tag(d: dict, c: dict) -> list[dict]:
    """The other baggage claims accepted on the same tag, in id order."""
    return sorted((x for x in d.get("ps_baggage_claims", {}).values()
                   if x["id"] != c["id"] and x["tag"] == c["tag"] and accepted_of(x)), key=lambda x: x["id"])


def same_item(a: dict, b: dict) -> bool:
    return a["amount_usd"] == b["amount_usd"] and tidy(a["item"]).casefold() == tidy(b["item"]).casefold()


def supported(d: dict, c: dict) -> dict:
    """The items of a baggage claim, each counted or left out with the reason, and the amount that can be accepted."""
    rules = d["ps_desk_rules"]
    free, limit = rules["PDA-2"]["no_receipt_up_to_usd"], rules["PDA-2"]["claim_limit_usd"]
    others = accepted_on_tag(d, c)
    items = []
    for i in c["items"]:
        before = next((x["id"] for x in others if any(y["counted"] and same_item(i, y) for y in x["decision"]["items"])), None)
        if before:
            counted, why = False, f"counted already on {before}, accepted on the same tag (PDA-3)"
        elif i["receipt"]:
            counted, why = True, "a receipt is held"
        elif i["amount_usd"] <= free:
            edge = "exactly" if i["amount_usd"] == free else "not more than"
            counted, why = True, f"no receipt is needed at {edge} {usd(free)} (PDA-2)"
        else:
            counted, why = False, f"claimed at more than {usd(free)} with no receipt (PDA-2)"
        items.append({"item": i["item"], "amount_usd": i["amount_usd"], "counted": counted, "why": why})
    total = sum(i["amount_usd"] for i in items if i["counted"])
    on_tag = sum(x["decision"]["amount_usd"] for x in others)
    left = max(0, rules["PDA-3"]["tag_limit_usd"] - on_tag)
    return {"items": items, "claimed_usd": sum(i["amount_usd"] for i in items), "counted_usd": total,
            "claim_limit_usd": limit, "accepted_before_on_the_tag_usd": on_tag, "left_on_the_tag_usd": left,
            "claims_accepted_before_on_the_tag": [x["id"] for x in others], "amount_usd": min(total, limit, left)}


def items_sentence(s: dict) -> str:
    out = [f"{i['item']}, {usd(i['amount_usd'])}: {i['why']}" for i in s["items"] if not i["counted"]]
    text = f"Left out: {'; '.join(out)}." if out else "Every item counts."
    if s["amount_usd"] < s["counted_usd"]:
        text += (f" The items that count come to {usd(s['counted_usd'])}; "
                 + (f"one claim is accepted for at most {usd(s['claim_limit_usd'])} (PDA-2)."
                    if s["claim_limit_usd"] <= s["left_on_the_tag_usd"] else
                    f"{usd(s['left_on_the_tag_usd'])} is left for the tag after {join(s['claims_accepted_before_on_the_tag'])} "
                    "(PDA-3)."))
    return text


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    register_rules(app, ctx, path="/desk-rules", op="list_passenger_desk_rules", record_set="ps_desk_rules",
                   title="passenger desk rules",
                   about="PDA-1 to PDA-6, who may accept a claim and up to what amount, what counts on a baggage claim, the "
                         "limit for one bag, and how a claim is paid and a payment voided.")

    @reg(app, "post", "/compensation-claims/{claim_id}/decision", "decide_compensation_claim",
         "Record the claims officer's decision on a compensation claim (change)",
         "Record the decision of a named claims officer or claims manager on one compensation claim, made on a saved "
         "assessment. The rules CE-1 to CE-6 are measured again on the records as they stand, and the amount of an "
         "accepted claim is worked out by CE-6. The status becomes accepted, to be paid, or declined, and the claim "
         "keeps the decision with its amount, reason, person, role, day and draft version. It pays nothing. An id the "
         "system does not hold answers 404. Refused with 409, and nothing changed: a claim decided before (PDA-1); no "
         "saved assessment with that version; accepting or declining while a rule cannot be told (PDA-1); accepting "
         "with a rule not met; accepting when another claim is accepted for the same flight of the same booking "
         "(PDA-6); declining with every rule met and no such other claim (PDA-1); accepting more than the role may "
         "(PDA-1: a claims officer up to USD 750, exactly USD 750 included; above it the claims manager). A blank name "
         "or reason answers 422.")
    def decide_compensation_claim(body: CompensationDecision,
                                  claim_id: str = Path(..., description="The claim's id, for example CMC-5101.")):
        with st.lock:
            c = ps_compensation.claim_or_404(d(), claim_id)
            not_decided_before(c)
            saved_draft(c, "assessment_drafts", body.draft_version, "compensation assessment")
            rows = ps_compensation.rule_rows(d(), c)
            told(c, rows)
            failed, other = rule_ids(rows, "not met"), other_accepted(d(), c)
            same = (f"{other['id']} is accepted for {c['flight_id']} on {c['booking_id']}, and compensation is accepted once "
                    "for one flight of one booking (PDA-6)" if other else "")
            amount, words = 0, ""
            if body.decision == "accepted":
                if failed:
                    raise refuse(f"{c['id']} cannot be accepted: {are(failed)} not met. {sentences(rows, failed)}")
                if other:
                    raise refuse(f"{c['id']} cannot be accepted: {same}")
                amount = next(r["facts"]["amount_usd"] for r in rows if r["item"].startswith("CE-6 "))
                rule = d()["ps_desk_rules"]["PDA-1"]
                words = check_authority(amount, body.role, rule["compensation_levels"], rule, c["id"], may="accept", form=usd)
            elif not failed and not other:
                raise refuse(f"{c['id']} cannot be declined under PDA-1: every rule of the charter is met. "
                             f"{sentences(rows, ['CE-6'])}")
            c["decision"] = stamp(ctx, body.decided_by, body.role, decision=body.decision, amount_usd=amount,
                                  reason=body.reason, draft_version=body.draft_version)
            c["status"] = TO_PAY if body.decision == "accepted" else DECLINED
            st.save()
            why = sentences(rows, ["CE-6"]) if body.decision == "accepted" else (sentences(rows, failed) or f"{same}.")
            said = f"{c['id']} is accepted for {usd(amount)}, to be paid." if amount else f"{c['id']} is declined."
            return applied(c["id"], f"{said} {why}{' ' + words if words else ''} Nothing was paid.",
                           claim=as_received(c, ps_compensation.OWN), amount_usd=amount,
                           standing_by_item={r["item"]: r["standing"] for r in rows})

    @reg(app, "post", "/baggage-claims/{claim_id}/decision", "decide_baggage_claim",
         "Record the baggage claims officer's decision on a baggage claim (change)",
         "Record the decision of a named baggage claims officer or baggage claims manager on one baggage claim, made "
         "on a saved assessment. The rules BG-1 to BG-5 are measured again on the records as they stand, and the "
         "answer lists each item as counted or left out, with the reason. An accepted claim needs BG-1, BG-2 and BG-3 "
         "met. BG-4 or BG-5 not met does not stop an acceptance: PDA-2 lets the claim be accepted for the items that "
         "count (with a receipt, or at USD 100 or less without one), up to USD 1,800, and PDA-3 for what is left of "
         "USD 1,800 on the bag's tag. A part of what was claimed is an acceptance. With BG-4 or BG-5 not met the "
         "claim may also be declined. The status becomes accepted, to be paid, or declined, and the claim keeps the "
         "decision with its amount, items, reason, person, role, day and draft version. It pays nothing. An id the "
         "system does not hold answers 404. Refused with 409, and nothing changed: a claim decided before (PDA-1); no "
         "saved assessment with that version; accepting or declining while a rule cannot be told (PDA-1); accepting "
         "with BG-1, BG-2 or BG-3 not met; accepting when nothing is left for the tag or no item counts; declining "
         "with every rule met and an amount to accept (PDA-1); accepting more than the role may (PDA-1: a baggage "
         "claims officer up to USD 750, exactly USD 750 included; above it the baggage claims manager). A blank name "
         "or reason answers 422.")
    def decide_baggage_claim(body: BaggageDecision,
                             claim_id: str = Path(..., description="The claim's id, for example BGC-5201.")):
        with st.lock:
            c = ps_baggage.claim_or_404(d(), claim_id)
            not_decided_before(c)
            saved_draft(c, "assessment_drafts", body.draft_version, "baggage assessment")
            rows = ps_baggage.rule_rows(d(), c)
            told(c, rows)
            failed, s = rule_ids(rows, "not met"), supported(d(), c)
            stops = [x for x in failed if x in ("BG-1", "BG-2", "BG-3")]
            before = join(s["claims_accepted_before_on_the_tag"])
            if s["left_on_the_tag_usd"] == 0:
                none = (f"the claims accepted on tag {c['tag']} ({before}) come to "
                        f"{usd(s['accepted_before_on_the_tag_usd'])}, and nothing is left of the "
                        f"{usd(d()['ps_desk_rules']['PDA-3']['tag_limit_usd'])} PDA-3 allows for one tag")
            else:
                none = "no item counts. " + items_sentence(s)
            amount, words = 0, ""
            if body.decision == "accepted":
                if stops:
                    raise refuse(f"{c['id']} cannot be accepted: {are(stops)} not met. {sentences(rows, stops)}")
                amount = s["amount_usd"]
                if not amount:
                    raise refuse(f"{c['id']} cannot be accepted: {none}")
                rule = d()["ps_desk_rules"]["PDA-1"]
                words = check_authority(amount, body.role, rule["baggage_levels"], rule, c["id"], may="accept", form=usd)
            elif not failed and s["amount_usd"]:
                raise refuse(f"{c['id']} cannot be declined under PDA-1: no rule of the charter stands against it, and "
                             f"{usd(s['amount_usd'])} can be accepted")
            c["decision"] = stamp(ctx, body.decided_by, body.role, decision=body.decision, amount_usd=amount,
                                  items=s["items"], reason=body.reason, draft_version=body.draft_version)
            c["status"] = TO_PAY if body.decision == "accepted" else DECLINED
            st.save()
            if body.decision == "accepted":
                part = f" of the {usd(s['claimed_usd'])} claimed" if amount < s["claimed_usd"] else ""
                said = f"{c['id']} is accepted for {usd(amount)}{part}, to be paid. {items_sentence(s)} {words}"
            else:
                said = f"{c['id']} is declined. {sentences(rows, failed) or (none[0].upper() + none[1:]).rstrip('.') + '.'}"
            return applied(c["id"], f"{said} Nothing was paid.", claim=as_received(c, ps_baggage.OWN), amount_usd=amount,
                           items=s["items"], accepted_on_the_tag_usd=s["accepted_before_on_the_tag_usd"] + amount,
                           standing_by_item={r["item"]: r["standing"] for r in rows})
