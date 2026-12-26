"""Terminal, the release requests and the release rules CR-1 to CR-7 (Container Release Check), registered on the terminal app
by terminal.build.

For a request to release an import container the system reads the line's delivery order, each hold placed on the container
and each charge due on it, and measures each against the rules: a delivery order held, naming the container and the
consignee, valid on the day of the planned collection (that day included); each customs, terminal and line hold released;
each charge paid in full (exactly in full meets the rule). A charge with no amount recorded cannot be told, and a hold of
another kind is a case the rules do not cover. The check is saved as a draft.

Three changes are made in the name of a member of staff, each held to the decision rules: the release desk records that a hold
was lifted (DA-5), the cashier records a payment on a charge (DA-6), and the release desk officer or the terminal duty manager
releases the container or refuses its release (DA-1 to DA-4). The gate of the decision is the check itself: the same measures,
read when the decision is made. Nothing here waives a charge or tells the haulier anything.
"""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from fastapi import Path
from pydantic import AfterValidator, BeforeValidator, Field

from ..common import Ctx, not_found, reg
from ..seed_authority import RELEASE_DESK_OFFICER, TERMINAL_CASHIER, TERMINAL_DUTY_MANAGER
from ..seed_common import long_date, long_time, usd
from ..seed_registry import named
from ..seed_terminal_release import HOLD_KINDS, RELEASE_DESK
from . import decisions as dc
from .checks_shared import CheckSpec, register_check, whole_of
from .terminal_shared import flat, join, measure

BLOCKED = "for the release desk officer, release blocked: items to clear first"
COMPLETE = "for the release desk officer, records to complete first"
CLEAR = "for the release desk officer, nothing blocks release"


def worked(d: dict, r: dict) -> dict:
    box = r["container"]
    rows = []
    do = r.get("delivery_order")
    planned = r["collection_planned_on"]
    if not do:
        rows.append(measure("CR-1", "blocks release", f"No delivery order is held for {box}.", "the delivery orders",
                            item="Delivery order"))
    else:
        item = f"Delivery order {do['number']}"
        issued = f"issued by {named(d, do['issued_by_id'])} to {named(d, do['issued_to_id'])} for {do['container']}"
        if do["container"] != box or do["issued_to_id"] != r["consignee_id"]:
            rows.append(measure("CR-2", "blocks release", f"{do['number']} is {issued}; the request is for {box} and the "
                                f"consignee {named(d, r['consignee_id'])}.", "the delivery order", item=item))
        elif do["valid_until"] < planned:
            rows.append(measure("CR-3", "blocks release", f"{do['number']} is {issued}, valid until "
                                f"{long_date(do['valid_until'])}; the collection is planned for {long_date(planned)}, after "
                                "it.", "the delivery order", item=item))
        else:
            on_day = (", the day of the planned collection, which is included" if do["valid_until"] == planned else
                      f"; the collection is planned for {long_date(planned)}")
            rows.append(measure("CR-1; CR-2; CR-3", "clear", f"{do['number']} is {issued}, valid until "
                                f"{long_date(do['valid_until'])}{on_day}.", "the delivery order", item=item))
    for h in r.get("holds", []):
        item = f"{h['kind'].capitalize()} hold {h['hold']}"
        placed = f"Placed {long_time(h['placed_at'])} for {h['reason']}"
        if h["kind"] not in HOLD_KINDS:
            state = f"released {long_time(h['released_at'])}" if h.get("released_at") else "still in place"
            rows.append(measure("CR-7", "rules silent", f"{placed}; {state}. A {h['kind']} hold is not a kind the release "
                                "rules name.", "the holds", item=item))
        elif h.get("released_at"):
            rows.append(measure("CR-4", "clear", f"{placed}; released {long_time(h['released_at'])}.", "the holds", item=item))
        else:
            rows.append(measure("CR-4", "blocks release", f"{placed}; still in place.", "the holds", item=item))
    due = paid = 0.0
    unknown = []
    for c in r.get("charges", []):
        item = f"{c['charge'].capitalize()} charge"
        if c.get("amount") is None:
            unknown.append(c["charge"])
            rows.append(measure("CR-6", "cannot tell", f"No amount is recorded for the {c['charge']} charge, so whether it "
                                "is paid cannot be told.", "the charges", item=item))
            continue
        due += c["amount"]
        paid += c["paid"]
        left = round(c["amount"] - c["paid"], 2)
        paid_on = f" on {long_date(c['paid_on'])}" if c.get("paid_on") else ""
        if left > 0:
            rows.append(measure("CR-5", "blocks release", f"{usd(c['amount'])} due, {usd(c['paid'])} paid{paid_on}, "
                                f"{usd(left)} outstanding.", "the charges", item=item))
        else:
            rows.append(measure("CR-5", "clear", f"{usd(c['amount'])} due, {usd(c['paid'])} paid{paid_on}: paid in full.",
                                "the charges", item=item))
    totals = (f"Charges due {usd(due)}, paid {usd(paid)}, outstanding {usd(round(due - paid, 2))}"
              + (f"; no amount recorded for the {', '.join(unknown)} charge." if unknown else "."))
    headline = (f"{r['id']}: release of {box} to {named(d, r['requested_by_id'])} for {named(d, r['consignee_id'])}, "
                f"collection planned {long_date(planned)}; asked {long_time(r['requested_at'])}.")
    return {"headline": headline, "container": box, "consignee": named(d, r["consignee_id"]),
            "haulier": named(d, r["requested_by_id"]), "collection_planned_on_written_out": long_date(planned),
            "totals_sentence": totals, "rule_measures": rows}


SPEC = CheckSpec(
    model="ReleaseCheck", system_words="terminal system", table="tm_release_requests", rules_table="tm_release_rules",
    kind="release request", kinds="release requests", example="RRQ-5401", base="/release-requests", rules_path="/release-rules", param="request_id",
    check_path="check", saves_path="release-checks",
    ops={"rules": "get_release_rules", "list": "list_release_requests", "get": "get_release_request",
         "check": "get_container_release_check", "drafts": "list_container_release_checks",
         "save": "save_container_release_check"},
    rule_ids="CR-1 to CR-7", draft_words="container release check",
    marks=("clear", "blocks release", "cannot tell", "rules silent"),
    order=((BLOCKED, ("blocks release",)), (COMPLETE, ("cannot tell", "rules silent"))), default=CLEAR,
    decides=f"{RELEASE_DESK[0].upper()}{RELEASE_DESK[1:]} decides whether the container is released.",
    nothing_done="Nothing was released, lifted, waived or charged.",
    worked=worked,
    held_words=("the container, the consignee, the haulier asking, when it asked, the day the collection is planned, the "
                "line's delivery order (number, issued by, issued to, container, valid until), each hold (kind, placed, "
                "reason, released or not) and each charge (amount, paid, paid on); and, where a member of staff has written "
                "them, the lift of a hold, the receipts of a charge and the decision"),
    worked_words=("a headline sentence naming the request, the container, the haulier, the consignee and the planned "
                  "collection; the consignee and the haulier by name; totals_sentence, the charges due, paid and "
                  "outstanding"),
)


# ------------------------------------------------------------------ the bodies of the changes
def _a_time(value: str) -> str:
    text = value.strip().replace(" ", "T")
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(:[0-9]{2})?", text):
            raise ValueError
        return datetime.fromisoformat(text).isoformat(timespec="minutes")
    except ValueError:
        raise ValueError("a time on a day that exists is needed, written as 2026-11-30T09:15, with no zone") from None


def _a_number(value: Any) -> Any:
    if isinstance(value, bool):
        raise ValueError("an amount in USD is needed")
    return value


def _to_the_cent(value: float) -> float:
    if Decimal(str(value)).as_tuple().exponent < -2:
        raise ValueError("an amount in USD has at most two decimals")
    return value


Time = Annotated[str, AfterValidator(_a_time)]
Amount = Annotated[float, BeforeValidator(_a_number), AfterValidator(_to_the_cent)]


class ReleaseDecision(dc.DecisionModel):
    decision: Literal["release", "refuse"] = Field(..., description="release: the container is released to the haulier who asked. "
                                                                    "refuse: its release is refused.")
    decided_by: str = dc.staff_field("release desk officer, or terminal duty manager")
    draft_version: int | None = dc.version_field()
    reasons: str = Field("", description="The reasons of a refusal. Needed to refuse.")
    grounds: str = Field("", description="The grounds of a release where the release rules are silent. Needed there.")
    note: str = dc.note_field()


class HoldLift(dc.DecisionModel):
    lifted_at: Time = Field(..., description="When whoever placed the hold lifted it, as 2026-11-30T09:15, with no zone. Seconds "
                                             "are left out. Not before the hold was placed and not after the operator date.")
    reference: str = Field(..., min_length=1, description="The reference of the lift, given by whoever placed the hold: customs, "
                                                          "the line, port health, or the terminal's own check record.")
    lifted_by: str = dc.staff_field("release desk officer")
    note: str = dc.note_field()


class ChargePayment(dc.DecisionModel):
    charge: str = Field(..., min_length=1, description="The charge paid, in the words of the request, for example storage.")
    amount_usd: Amount = Field(..., gt=0, allow_inf_nan=False, description="The amount received in USD, above zero, with at most "
                                                                          "two decimals.")
    received_on: dc.Day = Field(..., description="The day the payment was received, as 2026-11-30. Not before the first day "
                                                "the request's records give and not after the operator date.")
    reference: str = Field(..., min_length=1, description="The reference of the payment. One reference is recorded once.")
    received_by: str = dc.staff_field("terminal cashier")
    note: str = dc.note_field()


# ------------------------------------------------------------------ what the changes ask of the records
NOT_DECIDED, NOT_LIFTED, NOT_RECORDED = "Nothing was decided or released.", "Nothing was lifted.", "No payment was recorded."
PLACED_BY = {"customs": "customs", "line": "the line", "terminal": "the terminal's own check record", "port health": "port health"}


def outstanding(charge: dict) -> Decimal:
    return Decimal(str(charge["amount"])) - Decimal(str(charge["paid"]))


def first_day(x: dict) -> str:
    """The first day the records of a request give: the day it was asked, a hold placed or a charge paid."""
    return min([x["requested_at"][:10], *(h["placed_at"][:10] for h in x.get("holds", [])),
                *(c["paid_on"] for c in x.get("charges", []) if c.get("paid_on"))])


def charge_name(text: str) -> str:
    return flat(text).removesuffix(" charge")


def reference_key(text: str) -> str:
    """A reference without its spaces, signs and capitals, so that one payment is known however it is typed."""
    return "".join(c for c in text.casefold() if c.isalnum()) or text


def said_of(rows: list[dict]) -> str:
    return " ".join(f"{r['item']}: {r['standing']} ({r['rule']}). {r['sentence']}" for r in rows)


def register_changes(app, ctx: Ctx) -> None:
    st = ctx.store
    request_p = Path(..., description="The release request's id, for example RRQ-5401.")

    def today() -> str:
        return st.settings.port_today.isoformat()

    def request_or_404(raw: str, nothing: str) -> dict:
        key = raw.strip().upper()
        x = st.data.get(SPEC.table, {}).get(key)
        if x is None:
            raise not_found("release request", key, f"The terminal system holds no release request with that id. {nothing}")
        return x

    @reg(app, "post", "/release-requests/{request_id}/decision", "decide_release_request",
         "Release a container or refuse its release (change)",
         "Record the decision on one release request: the container is released, or its release is refused. The entry keeps the "
         "decision, who made it, the role, the date, the version of the saved container release check it rests on and the reasons "
         "or grounds, and the request's state becomes released or refused. The release desk officer decides where the release "
         "rules give an answer; the terminal duty manager may decide every request, and alone decides where the rules are silent "
         "and nothing else stands in the way. A decision is made once. It tells the haulier nothing and moves no container. "
         "Refused with 404 when the release request or the member of staff is not held. Refused with 409, and nothing written, "
         "when the person has another role (DA-1); the request is already decided (DA-2); no container release check is saved, "
         "the version given is not held, or its proposal is not the one the rules give at that moment (DA-3); a release is asked "
         "while a row blocks release (CR-1 to CR-5), or while a charge has no amount recorded (CR-6), whoever asks; or only the "
         "rules' silence stands in the way (CR-7) and the person is not the terminal duty manager (DA-4). Refused with 422 when "
         "a refusal has no reasons, a release where the rules are silent has no grounds, decided_by is blank, the decision is "
         "neither release nor refuse, or a field is unknown.")
    def decide_release_request(body: ReleaseDecision, request_id: str = request_p):
        with st.lock:
            x = request_or_404(request_id, NOT_DECIDED)
            person = dc.holder(st.data, body.decided_by, (RELEASE_DESK_OFFICER, TERMINAL_DUTY_MANAGER), NOT_DECIDED)
            dc.once(x["id"], x.get("decision"), "decided", NOT_DECIDED)
            check = whole_of(SPEC, st.data, x)["added_by_the_operator"]
            draft = dc.standing_draft(x["id"], x.get(SPEC.drafts_field, []), body.draft_version,
                                      check["proposal_the_rules_give"], SPEC.draft_words, NOT_DECIDED)
            rows = {mark: [r for r in check["rule_measures"] if r["standing"] == mark] for mark in SPEC.marks}
            in_the_way = rows["blocks release"] + rows["cannot tell"]
            silent = rows["rules silent"]
            if body.decision == "release" and in_the_way:
                raise dc.refused(f"{x['id']} cannot be released (DA-4). {said_of(in_the_way)}", NOT_DECIDED)
            if silent and not in_the_way and person["role"] != TERMINAL_DUTY_MANAGER:
                raise dc.refused(f"{said_of(silent)} Where the release rules are silent, this belongs to the terminal duty manager "
                                 f"(DA-4); {dc.person_text(person)} is the {person['role']}.", NOT_DECIDED)
            if body.decision == "refuse":
                dc.needed(body.reasons, f"The refusal of {x['id']} needs its reasons.", NOT_DECIDED)
            elif silent:
                dc.needed(body.grounds, f"{said_of(silent)} A release where the rules are silent needs its grounds (DA-4).",
                          NOT_DECIDED)
            x["decision"] = dc.signed(person, "decided", today(), decision=body.decision, draft_version=draft["version"],
                                      reasons=body.reasons, grounds=body.grounds, note=body.note)
            x["state"] = "released" if body.decision == "release" else "refused"
            st.save()
            what = (f"{x['container']} is released to {named(st.data, x['requested_by_id'])}" if body.decision == "release" else
                    f"the release of {x['container']} to {named(st.data, x['requested_by_id'])} is refused")
            return {"applied": True, "kind": "change", "request_id": x["id"], "state": x["state"], "decision": x["decision"],
                    "message": f"{x['id']}: {what}, by {dc.person_text(person)}, on version {draft['version']} of the container "
                               "release check. The haulier was told nothing: the operator is simulated."}

    @reg(app, "post", "/release-requests/{request_id}/holds/{hold_id}/lift", "lift_container_hold",
         "Record that a hold on a container is lifted (change)",
         "Record that a hold on the container of one release request was lifted by whoever placed it, on their reference (DA-5): "
         "customs, the line, port health, or the terminal's own check record. The hold keeps when it was released, the "
         "reference, who recorded it, the role and the date, and the container release check reads it as released. A hold of a "
         "kind the release rules do not name stays rules silent when it is lifted (CR-7). It decides nothing on the release: a "
         "decision needs a saved check that fits the records. Refused with 404 when the release request, the hold on that request "
         "or the member of staff is not held. Refused with 409, and nothing written, when the person is not the release desk "
         "officer (DA-1); the request is already decided (DA-2); the hold is already lifted; or the time is before the hold was "
         "placed or after the operator date (DA-5). Refused with 422 when the reference or lifted_by is blank, the time is missing, has a "
         "zone or is on a day that does not exist, or a field is unknown.")
    def lift_container_hold(body: HoldLift, request_id: str = request_p,
                            hold_id: str = Path(..., description="The hold's id on that request, for example HLD-5403.")):
        with st.lock:
            x = request_or_404(request_id, NOT_LIFTED)
            key = hold_id.strip().upper()
            hold = next((h for h in x.get("holds", []) if h["hold"] == key), None)
            if hold is None:
                held = join([h["hold"] for h in x.get("holds", [])])
                raise not_found("hold", key, f"The holds on {x['id']}: {held}. {NOT_LIFTED}")
            person = dc.holder(st.data, body.lifted_by, RELEASE_DESK_OFFICER, NOT_LIFTED)
            dc.once(x["id"], x.get("decision"), "decided", NOT_LIFTED)
            name = f"{hold['kind'].capitalize()} hold {key} on {x['id']}"
            if hold.get("released_at"):
                raise dc.refused(f"{name} is already lifted: released {long_time(hold['released_at'])}.", NOT_LIFTED)
            if body.lifted_at < hold["placed_at"]:
                raise dc.refused(f"{name} was placed {long_time(hold['placed_at'])}; {long_time(body.lifted_at)} is before it (DA-5).",
                                 NOT_LIFTED)
            if body.lifted_at[:10] > today():
                raise dc.refused(f"{long_time(body.lifted_at)} is after the operator date, {long_date(today())} (DA-5).", NOT_LIFTED)
            hold["released_at"] = body.lifted_at
            hold["lift"] = dc.signed(person, "recorded", today(), reference=body.reference, note=body.note)
            st.save()
            whose = PLACED_BY.get(hold["kind"], "whoever placed it")
            return {"applied": True, "kind": "change", "request_id": x["id"], "hold": hold,
                    "message": f"{name} is recorded as lifted {long_time(body.lifted_at)}, on the reference {body.reference} of "
                               f"{whose}, by {dc.person_text(person)}. The container is not released by it."}

    @reg(app, "post", "/release-requests/{request_id}/charge-payments", "record_container_charge_payment",
         "Record a payment on a container's charge (change)",
         "Record a payment received on one charge of a release request. The amount is added to what is paid on the charge, paid on "
         "becomes the day of the latest payment, and the receipt is kept on the charge with the amount, the day, the reference, "
         "who recorded it, the role and the date. The charges paid and outstanding and the container release check follow. A part "
         "payment is taken; the charge blocks release until it is paid in full (CR-5). No money moves: the operator is simulated. "
         "It decides nothing on the release. Refused with 404 when the release request, the charge on that request or the member "
         "of staff is not held. Refused with 409, and nothing written, when the person is not the terminal cashier (DA-1); the "
         "request is already decided (DA-2); no amount is recorded for the charge (CR-6); a payment with the same reference is "
         "already recorded on any release request, spaces, signs and capitals aside; the day is after the operator date, or before "
         "the first day the request's records give (the day it was asked, a hold placed or a charge paid); or the "
         "amount is more than is outstanding on the charge (DA-6). Refused with 422 when the amount is zero, negative, not a "
         "number or has more than two decimals, the day does not exist, the charge, the reference or received_by is blank, or a "
         "field is unknown.")
    def record_container_charge_payment(body: ChargePayment, request_id: str = request_p):
        with st.lock:
            x = request_or_404(request_id, NOT_RECORDED)
            charge = next((c for c in x.get("charges", []) if charge_name(c["charge"]) == charge_name(body.charge)), None)
            if charge is None:
                raise not_found("charge", body.charge, f"The charges on {x['id']}: {join([c['charge'] for c in x['charges']])}. "
                                                       f"{NOT_RECORDED}")
            person = dc.holder(st.data, body.received_by, TERMINAL_CASHIER, NOT_RECORDED)
            dc.once(x["id"], x.get("decision"), "decided", NOT_RECORDED)
            name = f"{charge['charge']} charge of {x['id']}"
            if charge.get("amount") is None:
                raise dc.refused(f"No amount is recorded for the {name}, so what is outstanding cannot be told (CR-6).", NOT_RECORDED)
            for other in st.data[SPEC.table].values():
                for c in other.get("charges", []):
                    for r in c.get("receipts", []):
                        if reference_key(r["reference"]) == reference_key(body.reference):
                            raise dc.refused(f"The reference {r['reference']} is already recorded: {usd(r['amount_usd'])} on the "
                                             f"{c['charge']} charge of {other['id']}, received {long_date(r['received_on'])} (DA-6).",
                                             NOT_RECORDED)
            if body.received_on > today():
                raise dc.refused(f"{long_date(body.received_on)} is after the operator date, {long_date(today())} (DA-6).",
                                 NOT_RECORDED)
            first = first_day(x)
            if body.received_on < first:
                raise dc.refused(f"{long_date(body.received_on)} is before {long_date(first)}, the first day the records of "
                                 f"{x['id']} give for its request, its holds and its payments (DA-6).", NOT_RECORDED)
            left, amount = outstanding(charge), Decimal(str(body.amount_usd))
            if amount > left:
                raise dc.refused(f"{usd(body.amount_usd)} is more than is outstanding on the {name}: {usd(charge['amount'])} due, "
                                 f"{usd(charge['paid'])} paid, {usd(left)} outstanding (DA-6).", NOT_RECORDED)
            receipt = dc.signed(person, "recorded", today(), amount_usd=body.amount_usd, received_on=body.received_on,
                                reference=body.reference, note=body.note)
            charge["paid"] = float(Decimal(str(charge["paid"])) + amount)
            charge["paid_on"] = max(body.received_on, charge.get("paid_on") or "")
            charge.setdefault("receipts", []).append(receipt)
            st.save()
            return {"applied": True, "kind": "change", "request_id": x["id"], "charge": charge, "receipt": receipt,
                    "message": f"{usd(body.amount_usd)} is recorded on the {name}, reference {body.reference}, by "
                               f"{dc.person_text(person)}: {usd(charge['amount'])} due, {usd(charge['paid'])} paid, "
                               f"{usd(outstanding(charge))} outstanding. No money moved: the operator is simulated."}


def register(app, ctx: Ctx) -> None:
    register_check(app, ctx, SPEC)
    register_changes(app, ctx)
