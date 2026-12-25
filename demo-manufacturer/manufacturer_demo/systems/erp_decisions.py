"""ERP, the changes named staff make, and the rules they are held to: a production order released with its components
reserved (DR-12), an exception message acted on (DR-13) and the change board's decision on an engineering change (DR-16).
Registered on the ERP app by erp.build.

Each change reads the facts again through the check of the same record (readiness_of, message_standing, review_of), makes
every check before the first write, and is refused with the reason and the rule when a rule forbids it.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_common import long_date
from ..seed_erp import item_of, name_of, who
from . import erp_reservations
from .checks import figure, flat, join, plural
from .decisions import (Day, DraftVersion, OptionalText, StaffId, WrittenText, applied, changing, once, person_for,
                        record_of, refuse, register_rules, saved_draft, signed, still_true)
from .erp_bom import review_of
from .erp_exceptions import message_standing
from .erp_readiness import RELEASE, readiness_of
from .erp_reservations import reserved_for

NOT_RELEASED = "Nothing was released."
ACT_MARKS = {"pull in": "pull in", "push out": "push out", "cancel": "cancel", "past due": "new due day"}
TO_ANSWER = ("affected", "in progress", "stock left")


class ReleaseBody(ForgivingModel):
    released_by: StaffId = Field(..., description="The employee id of the production planner who releases the order, for "
                                                  "example EMP-401.")
    draft_version: DraftVersion = Field(..., description="The version of the readiness check the release rests on.")


class MessageActionBody(ForgivingModel):
    action: Literal["pull in", "push out", "cancel", "new due day"] = Field(..., description=(
        "What the message asks: pull in for a reschedule in, push out for a reschedule out, cancel for a cancel, new due day "
        "for a past due order."))
    acted_by: StaffId = Field(..., description="The employee id of the planner of the run, for example EMP-401.")
    new_due: Day | None = Field(None, description="For a past due order only: its new due day, YYYY-MM-DD, on or after the "
                                                  "company date. A reschedule message gives its own day.")


class RowAnswer(ForgivingModel):
    item: WrittenText = Field(..., description="The row it answers, as the change review names it, for example: order "
                                               "PRO-7110; stock ITM-2207; purchase order POR-6201. The id alone is read too.")
    answer: WrittenText = Field(..., description="What happens to the order, the stock or the purchase order.")


class ChangeDecisionBody(ForgivingModel):
    decision: Literal["approve", "reject"] = Field(..., description="approve or reject.")
    decided_by: StaffId = Field(..., description="The employee id of the chair of the change board, for example EMP-416.")
    draft_version: DraftVersion = Field(..., description="The version of the change review the decision rests on.")
    row_answers: list[RowAnswer] = Field(default_factory=list, max_length=200, description=(
        "To approve: one answer for each row of the change review that is affected, in progress or stock left. Leave it out "
        "to reject."))
    reason: OptionalText = Field("", description="Why. Needed to reject; may be left out to approve.")


# ---------------------------------------------------------------- the pieces

def components_of(d: dict, o: dict) -> dict:
    """What an order needs of each component of its bill of materials: item id -> quantity."""
    bom = d.get("erp_boms", {}).get(f"{o['item_id']}/{o['bom_revision']}") or {}
    needs: dict = {}
    for line in bom.get("lines", []):
        needs[line["component_id"]] = needs.get(line["component_id"], 0) + o["quantity"] * line["quantity_per"]
    return needs


def left_short(d: dict, released: dict) -> list[dict]:
    """Every other planned order that a component reserved for the released order leaves short, in start order: by how
    much, and the open purchase order for the component that is due first."""
    stock = {s["item_id"]: s for s in d.get("erp_stock", {}).values()}
    taken = components_of(d, released)
    out = []
    for o in sorted((x for x in d.get("erp_production_orders", {}).values()
                     if x["status"] == "planned" and x["id"] != released["id"]), key=lambda x: (x["start_day"], x["id"])):
        for cid, need in components_of(d, o).items():
            if cid not in taken or cid not in stock:
                continue
            s = stock[cid]
            available = s["on_hand"] - s["allocated"] - reserved_for(d, cid, (o["id"],))[0]
            if available >= need:
                continue
            due = sorted((p for p in d.get("erp_purchase_orders", {}).values()
                          if p["item_id"] == cid and p["status"] == "open"), key=lambda p: (p["due"], p["id"]))
            supply = (f"the next purchase order is {due[0]['id']}, {figure(due[0]['quantity'])} due "
                      f"{long_date(due[0]['due'])}" if due else "no purchase order is open for it")
            out.append({"order_id": o["id"], "item_id": cid, "needed": need, "available": available,
                        "short_by": need - available, "next_purchase_order": due[0]["id"] if due else None,
                        "next_due": due[0]["due"] if due else None,
                        "sentence": f"{o['id']}, starting {long_date(o['start_day'])}, needs {figure(need)} of {cid} "
                                    f"{name_of(d, cid)} and {figure(available)} can be had: short by "
                                    f"{figure(need - available)}; {supply}."})
    return out


def coming_in(e: dict) -> list[str]:
    """The components an engineering change brings in: each new one, and each one added."""
    ids = [ln["new_component_id"] or (ln["component_id"] if ln["action"] == "add" else None) for ln in e["lines"]]
    return list(dict.fromkeys(i for i in ids if i))


def not_approved(d: dict, item_id: str) -> str | None:
    """AS-1: why a component may not be used yet, or None when engineering and part approval are both approved."""
    if item_of(d, item_id) is None:
        return f"the item master holds no item {item_id}, so its approvals cannot be told"
    held = next((x for x in d.get("erp_item_approvals", {}).values() if x["item_id"] == item_id), {})
    engineering, part = held.get("engineering", "none"), held.get("part_approval", "none")
    if engineering == part == "approved":
        return None
    return f"{who(d, item_id)}: engineering {engineering}, part approval {part}"


def answers_to(rows: list[dict], given: list) -> list[dict]:
    """One answer for each row to answer, in the order of the review. Refused when a row is left without one, answered
    twice, or named although it needs none."""
    asked = [r["item"] for r in rows if r["standing"] in TO_ANSWER]
    by_name = {flat(name): item for item in asked for name in (item, item.split()[-1])}
    found: dict = {}
    for a in given:
        item = by_name.get(flat(a.item))
        if item is None:
            raise refuse(f"\"{a.item[:80]}\" is not a row that needs an answer. "
                         + (f"The rows to answer are {join(asked)}" if asked else "The review has no row to answer"), "DR-16")
        if item in found:
            raise refuse(f"The row {item} is answered twice", "DR-16")
        found[item] = a.answer
    missing = [item for item in asked if item not in found]
    if missing:
        raise refuse(f"{plural(len(missing), 'row is', 'rows are')} left without an answer: {join(missing)}", "DR-16")
    return [{"item": item, "answer": found[item]} for item in asked]


# ---------------------------------------------------------------- the operations

def register(app, ctx: Ctx) -> None:
    register_rules(app, ctx, "erp", "ERP")
    erp_reservations.register(app, ctx)
    st = ctx.store

    @reg(app, "post", "/production-orders/{order_id}/release", "release_production_order",
         "Release a planned production order and reserve its components (change)",
         "Release one planned production order in the name of its planner: its status becomes released, and each component of "
         "its bill of materials is reserved for it, so that no other order can count on it. The answer gives the release, the "
         "reservations and orders_left_short: every other planned order a reserved component leaves short, by how much, and "
         "the next purchase order. The readiness is worked out again at the moment of the release. Refused with 409, and "
         "nothing released, when the person is not held, is not a production planner or is not the order's own (DR-1); the "
         "order is released already or is not planned (DR-2, DR-12); no readiness check with that version is saved (DR-3); any "
         "row of the check is short, not ready or cannot be told (DR-12); or the saved check gives another proposal than the "
         "rules give (DR-3). An id the ERP does not hold answers 404. A body that cannot be read answers 422.")
    def release_production_order(body: ReleaseBody,
                                 order_id: str = Path(..., description="The production order's id, for example PRO-7101.")):
        with changing(ctx) as d:
            o = record_of(d["erp_production_orders"], order_id, "production order", "ERP", NOT_RELEASED)
            person = person_for(d, body.released_by, "production planner", o["plant_id"], end=NOT_RELEASED)
            if person["id"] != o["planner_id"]:
                raise refuse(f"{o['id']} is planned by {who(d, o['planner_id'])}, not by {who(d, person['id'])}", "DR-1",
                             NOT_RELEASED)
            once(d, o, "release", "a release", end=NOT_RELEASED)
            if o["status"] != "planned":
                raise refuse(f"{o['id']} is {o['status']}, and only a planned order is released", "DR-12", NOT_RELEASED)
            draft = saved_draft(o, "readiness_drafts", body.draft_version, "readiness check", end=NOT_RELEASED)
            check = readiness_of(d, o)
            stops = [r for r in check["check_rows"] if r["standing"] != "ready"]
            if stops:
                raise refuse(f"{o['id']} has {plural(len(stops), 'row')} not ready. "
                             + " ".join(f"{r['item']} {r['standing']}: {r['sentence']}" for r in stops), "DR-12", NOT_RELEASED)
            still_true(o["id"], draft, check["proposal_the_rules_give"], "readiness check", end=NOT_RELEASED)
            held = d.setdefault("erp_reservations", {})
            made = []
            for cid, need in components_of(d, o).items():
                rid = st.next_free("reservation", 9401, held, lambda n: f"RSV-{n}")
                held[rid] = signed(ctx, person, id=rid, order_id=o["id"], item_id=cid, quantity=need)
                made.append(held[rid])
            o["status"] = "released"
            o["release"] = signed(ctx, person, draft_version=draft["version"])
            short = left_short(d, o)
            orders = list(dict.fromkeys(x["order_id"] for x in short))
            return applied("order_id", o["id"], "release", o["release"],
                           f"{o['id']} is released by {who(d, person['id'])} and {plural(len(made), 'component')} reserved for "
                           "it. " + (f"It leaves {plural(len(orders), 'planned order')} short: {join(orders)}." if orders
                                     else "It leaves no other planned order short."),
                           status=o["status"], reservations=made, orders_left_short=short)

    @reg(app, "post", "/exception-messages/{message_id}/action", "act_on_exception_message",
         "Move or cancel the order an exception message names (change)",
         "Do what one exception message of a planning run asks, in the name of the planner of the run: pull in or push out "
         "moves the purchase order to the day the message gives, cancel cancels it, and new due day gives a past due order the "
         "day in new_due. The action is recorded on the message, which then reads settled in the review of the run. Refused "
         "with 409, and nothing changed, when the person is not held, is not a production planner or is not the planner of "
         "the run (DR-1); an action is recorded on the message already (DR-2); the message is settled or cannot be told "
         "(DR-13); the action is another than the message asks (DR-13); new_due is missing for a past due order, is before the "
         "company date, or is given for any other message (DR-13). An id the ERP does not hold answers 404. A body that cannot "
         "be read answers 422.")
    def act_on_exception_message(body: MessageActionBody, message_id: str = Path(..., description=(
            "The exception message's id, for example PEX-7711."))):
        today = ctx.settings.plant_today.isoformat()
        with changing(ctx) as d:
            m = record_of(d["erp_exception_messages"], message_id, "exception message", "ERP")
            run = record_of(d["erp_planning_runs"], m["run_id"], "planning run", "ERP")
            person = person_for(d, body.acted_by, "production planner", run["plant_id"])
            if person["id"] != run["planner_id"]:
                raise refuse(f"{m['id']} is of {run['id']}, the run of {who(d, run['planner_id'])}, not of "
                             f"{who(d, person['id'])}", "DR-1")
            once(d, m, "action_taken", "an action")
            order = d.get("erp_purchase_orders", {}).get(m["order_id"])
            stock_held = any(s["item_id"] == m["item_id"] for s in d.get("erp_stock", {}).values())
            standing = message_standing(m["kind"], order, today, m["from_day"], stock_held)
            if standing == "cannot tell":
                missing = f"order {m['order_id']}" if order is None else f"stock record for {m['item_id']}"
                raise refuse(f"Whether {m['id']} stands cannot be told: the ERP holds no {missing}", "DR-13")
            if standing == "settled":
                state = f"due {long_date(order['due'])}" if order["status"] == "open" else order["status"]
                raise refuse(f"{m['id']} does not stand: {order['id']} is {state}", "DR-13")
            if body.action != ACT_MARKS[standing]:
                raise refuse(f"{m['id']} is {m['kind']} and asks for {ACT_MARKS[standing]}, not {body.action}", "DR-13")
            if standing != "past due" and body.new_due:
                raise refuse(f"A new day is given only to a past due order; {m['id']} is {m['kind']}", "DR-13")
            if standing == "past due" and not body.new_due:
                raise refuse(f"{order['id']} is past due, and no new due day is given for it", "DR-13")
            if standing == "past due" and body.new_due < today:
                raise refuse(f"The new due day {long_date(body.new_due)} is before the company date {long_date(today)}", "DR-13")
            was = {"status": order["status"], "due": order["due"]}
            if standing == "cancel":
                order["status"] = "cancelled"
                said = f"{order['id']} is cancelled"
            else:
                order["due"] = body.new_due or m["to_day"]
                said = f"{order['id']} is moved from {long_date(was['due'])} to {long_date(order['due'])}"
            m["action_taken"] = signed(ctx, person, action=body.action, order_id=order["id"], order_was=was,
                                       order_is={"status": order["status"], "due": order["due"]})
            return applied("message_id", m["id"], "action_taken", m["action_taken"],
                           f"{said} by {who(d, person['id'])}, as {m['id']} asks.", purchase_order=order)

    @reg(app, "post", "/engineering-changes/{change_id}/decision", "decide_engineering_change",
         "Record the change board's decision on an engineering change (change)",
         "Record the decision of the change board on one engineering change, approve or reject, in the name of its chair. To "
         "approve, row_answers says what happens to each order in progress or affected, each stock left and each purchase order "
         "affected in the change review. The change's status becomes approved or rejected. No bill of materials is written, and "
         "no order, stock or purchase order is changed. The review is worked out again at the moment of the decision. Refused "
         "with 409, and nothing changed, when the person is not held or is not the change board chair (DR-1); a decision is "
         "recorded already (DR-2); no change review with that version is saved, or it gives another proposal than the rules "
         "give (DR-3); the change is approved with no effectivity date, or with a component coming in without both engineering "
         "and part approval (DR-16, AS-1); a row to answer has no answer or two, or an answer names a row that needs none "
         "(DR-16); or the change is rejected with no reason or with row answers (DR-16). An id the ERP does not hold answers "
         "404. A body that cannot be read answers 422.")
    def decide_engineering_change(body: ChangeDecisionBody, change_id: str = Path(..., description=(
            "The engineering change's id, for example ECN-6101."))):
        with changing(ctx) as d:
            e = record_of(d["erp_changes"], change_id, "engineering change", "ERP")
            person = person_for(d, body.decided_by, "change board chair")
            once(d, e, "board_decision", "a decision")
            draft = saved_draft(e, "review_drafts", body.draft_version, "change review")
            review = review_of(d, e)
            still_true(e["id"], draft, review["proposal_the_rules_give"], "change review")
            answers: list[dict] = []
            if body.decision == "approve":
                if not e["effective_from"]:
                    raise refuse(f"{e['id']} has no effectivity date recorded, so it cannot be approved", "DR-16")
                missing = [x for x in (not_approved(d, i) for i in coming_in(e)) if x]
                if missing:
                    raise refuse(f"{e['id']} brings in a component without both approvals. {'; '.join(missing)}", "DR-16, AS-1")
                answers = answers_to(review["check_rows"], body.row_answers)
            else:
                if not body.reason:
                    raise refuse(f"No reason is given for rejecting {e['id']}", "DR-16")
                if body.row_answers:
                    raise refuse(f"{e['id']} is rejected, so no order or stock is touched and no row is answered", "DR-16")
            status = {"approve": "approved", "reject": "rejected"}[body.decision]
            e["status"] = status
            e["board_decision"] = signed(ctx, person, decision=body.decision, draft_version=draft["version"],
                                         row_answers=answers, reason=body.reason)
            when = f" from {long_date(e['effective_from'])}" if status == "approved" else ""
            return applied("change_id", e["id"], "board_decision", e["board_decision"],
                           f"{e['id']} is {status}{when} by {who(d, person['id'])}, with {plural(len(answers), 'row')} answered. "
                           "No bill of materials is written, and no order, stock or purchase order is changed.", status=status)
