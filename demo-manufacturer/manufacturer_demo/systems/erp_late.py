"""ERP, the late order list (Late Production Order List), against the rules PJ-1 to PJ-5. Registered on the ERP app by
erp.build.

For a planning group the system works out, from its released orders that have started, their routings, the operations
confirmed, their due days and the customer orders they serve, one row for each order not complete with the operation
behind, the hours left and a standing in the words of the marks, and the proposal the rules give. Nothing here changes a
date or a priority.
"""

from __future__ import annotations

import math

from ..common import Ctx, listing, reg
from ..seed_common import is_working_day, long_date, working_days_after
from ..seed_erp import who
from .checks import draft_models, figure, measure, plural, register_check

PJ_MARKS = ("late", "likely late", "on time", "cannot tell", "none")
PJ_LATE = "for the production planner, late orders to act on"
PJ_MISSING = "for the production planner, cannot tell: records missing"
PJ_NONE = "for the production planner, no order late or likely late"
PJ_PROPOSALS = (PJ_LATE, PJ_MISSING, PJ_NONE)
SHIFT_HOURS = 8


def days_to(today: str, due: str) -> int:
    """PJ-4: the working days from the company date to the due day, both counted."""
    from datetime import date
    return (1 if is_working_day(date.fromisoformat(today)) else 0) + working_days_after(today, due)


def order_standing(today: str, due, needed, held: bool) -> str:
    """PJ-4: late, likely late, on time or cannot tell."""
    if due is None or not held:
        return "cannot tell"
    if due < today:
        return "late"
    return "likely late" if days_to(today, due) < needed else "on time"


def late_list_of(d: dict, g: dict, today: str) -> dict:
    confirmed: dict = {}
    for c in d.get("erp_confirmations", {}).values():
        key = (c["order_id"], c["operation"])
        confirmed[key] = confirmed.get(key, 0) + c["quantity"]
    orders = sorted((o for o in d.get("erp_production_orders", {}).values()
                     if o["item_id"] in g["item_ids"] and o["plant_id"] == g["plant_id"] and o["status"] == "released"
                     and o["start_day"] <= today), key=lambda o: (o["start_day"], o["id"]))
    rows: list[dict] = []
    for o in orders:
        routing = d.get("erp_routings", {}).get(f"{o['item_id']}/{o['routing_revision']}")
        due = o.get("due_day")
        co = d.get("erp_customer_orders", {}).get(o.get("customer_order_id") or "")
        serves = (f" for {co['id']} of {who(d, co['customer_id'])}, promised {long_date(co['promised_on'])}" if co
                  else " for stock")
        label = f"{o['id']}, {o['quantity']} of {who(d, o['item_id'])}{serves}"
        if routing is None:
            rows.append(measure(f"order {o['id']}", "PJ-4", "cannot tell",
                                f"{label}: the routing {o['item_id']}/{o['routing_revision']} is not held, so the work left "
                                f"cannot be told.", o["id"], due=due, needed=None, held=False, behind=None))
            continue
        hours, behind = 0.0, None
        for op in routing["operations"]:
            done = confirmed.get((o["id"], op["operation"]), 0)
            if done >= o["quantity"]:
                continue
            if behind is None:
                behind = (op, done)
            hours += (op["setup_hours"] if done == 0 else 0) + op["run_hours_per_unit"] * (o["quantity"] - done)
        if behind is None:
            continue  # complete: not in the list (PJ-1)
        needed = math.ceil(round(hours, 6) / SHIFT_HOURS)
        standing = order_standing(today, due, needed, True)
        op, done = behind
        work = (f"{op['operation']} {op['name']} behind, {done} of {o['quantity']} confirmed; {figure(round(hours, 2))} "
                f"hours left, {plural(needed, 'working day')} needed")
        if due is None:
            s = f"{label}: {work}; no due day is recorded, so whether it is late cannot be told."
        elif standing == "late":
            s = f"{label}: due {long_date(due)}, before the company date; {work}."
        else:
            s = f"{label}: due {long_date(due)}, {plural(days_to(today, due), 'working day')} to it; {work}."
        rows.append(measure(f"order {o['id']}", "PJ-4", standing, s, o["id"], due=due, needed=needed, held=True,
                            behind=op["operation"], hours=round(hours, 2), available=days_to(today, due) if due else None))
    if not rows:
        rows.append(measure("orders", "PJ-1", "none",
                            f"No released order of {g['id']} has started and is still open on {long_date(today)}.", g["id"],
                            count=0))
    marks = [x["standing"] for x in rows]
    proposal = (PJ_LATE if ("late" in marks or "likely late" in marks) else
                PJ_MISSING if "cannot tell" in marks else PJ_NONE)
    late = [x for x in rows if x["standing"] in ("late", "likely late")]
    return {
        "company_date": today,
        "headline": (f"{g['id']} {g['name']} on {long_date(today)}: {plural(len(orders), 'released order')} started, "
                     f"{len(late)} late or likely late."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The production planner {who(d, g['planner_id'])} decides; the list changes no date and no priority.",
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.plant_today.isoformat()

    @reg(app, "get", "/pj-rules", "get_late_order_rules", "Get the late order rules PJ-1 to PJ-5",
         "Read the rules of the late order list, PJ-1 to PJ-5, each with its id, title and words: the orders in the list, "
         "the operation behind, the work left, the standing of an order and the proposal. It judges no order.")
    def get_late_order_rules():
        return listing(list(d().get("erp_pj_rules", {}).values()), sentence="The late order rules are PJ-1 to PJ-5.")

    @reg(app, "get", "/customer-orders", "list_customer_orders", "List the customer orders",
         "List the customer orders as held: id, customer_id, item_id, quantity and promised_on. It reads only.")
    def list_customer_orders():
        items = list(d().get("erp_customer_orders", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'customer order')}.")

    @reg(app, "get", "/confirmations", "list_confirmations", "List the operations confirmed",
         "List the operation confirmations as held: id, order_id, operation, quantity and confirmed_on. It reads only.")
    def list_confirmations():
        items = list(d().get("erp_confirmations", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'confirmation')}.")

    models = draft_models(
        "LateOrderList", PJ_MARKS, PJ_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: order PRO-0000.",
        rule_example="PJ-4", source_help="The record the fact comes from, by id: the production order.",
        proposal_help="The first that applies: " + "; ".join(PJ_PROPOSALS) + ".",
        summary_help="The few lines of summary for the production planner. May be left empty.")
    register_check(
        app, ctx, path="planning-groups/{id}/late", param="group_id",
        param_help="The planning group's id, for example PLG-6101.",
        kind="planning group", holder="ERP", lookup=lambda x: d().get("erp_planning_groups", {}).get(x),
        whole=lambda g: late_list_of(d(), g, today()), draft_field="late_drafts", draft_label="late_order_lists",
        draft_path="late-order-lists", models=models, hide=("outlook_drafts",),
        get_op=("get_late_order_group", "Get one planning group as held, for its late order list",
                "Read one planning group as held: id, name, plant_id, planner_id and item_ids, the made items it plans. "
                "Nothing is worked out here: the late order list read does that. Saved late order lists are not part of "
                "this read: drafts_on_file only counts them. An id the ERP does not hold answers 404 with the id written "
                "out."),
        case_op=("get_late_order_list", "Get one planning group's late order list worked out",
                 "Read one planning group's late order list whole, in one call, for the company date. First the group as "
                 "held. Then, under added_by_the_company: the headline sentence; check_rows: each released order of the "
                 "group that has started and is not complete, with the customer order it serves, the operation behind, "
                 "the hours left, the working days needed and to the due day, and a standing (PJ-1 to PJ-4), each with the "
                 "rule, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; and the sentence on "
                 "who decides. It changes nothing. An id the ERP does not hold answers 404 with the id written out."),
        list_op=("list_late_order_lists", "List the late order lists saved on a planning group",
                 "Read every late order list saved on one planning group, oldest first, each with its version number, who "
                 "wrote it and when, its rows, its proposal and its summary. With none saved the list is empty and a "
                 "sentence says so."),
        save_op=("save_late_order_list", "Save a late order list for the production planner (draft)",
                 "Save the late order list of one planning group: one row for each row the system gives, each with what "
                 "the records show, the rule, the source and a mark (" + ", ".join(PJ_MARKS) + "), then the proposal and "
                 "an optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier "
                 "versions kept. It changes nothing else: no date and no priority is changed. Refused with 422, and "
                 "nothing saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="No date and no priority is changed.")
