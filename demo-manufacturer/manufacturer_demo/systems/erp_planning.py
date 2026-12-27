"""ERP, the planning groups: a planner's share of the plan at one plant, with the outlook of component shortages over the
next ten working days (Component Shortage Outlook), against the rules KS-1 to KS-5. Registered on the ERP app by
erp.build.

For a planning group the system works out, from its open production orders, their bills of materials, the stock and the
open purchase orders, one row for each component the orders in the outlook need, each with a standing in the words of
the marks (covered, covered by a purchase order, short, cannot tell), and the proposal the rules give. The
components reserved for a released order in the outlook are part of what it needs; those reserved for any other order are
not available. Nothing here reschedules an order or expedites a purchase.
"""

from __future__ import annotations

from ..common import Ctx, listing, reg
from ..seed_common import add_working_days, long_date
from ..seed_erp import name_of, who
from .checks import draft_models, figure, join, measure, plural, register_check
from .erp_reservations import reserved_for

WINDOW_DAYS = 10
OPEN = ("planned", "released")
KS_MARKS = ("covered", "covered by a purchase order", "short", "cannot tell")
KS_SHORT = "for the production planner, shortages to act on"
KS_MISSING = "for the production planner, cannot tell: records missing"
KS_NONE = "for the production planner, no shortage in the ten working days"
KS_PROPOSALS = (KS_SHORT, KS_MISSING, KS_NONE)


def group_orders(d: dict, g: dict, first: str, last: str, statuses=OPEN) -> list[dict]:
    """The group's production orders of the given statuses that start from first to last, in start order."""
    return sorted((o for o in d.get("erp_production_orders", {}).values()
                   if o["item_id"] in g["item_ids"] and o["plant_id"] == g["plant_id"] and o["status"] in statuses
                   and first <= o["start_day"] <= last), key=lambda o: (o["start_day"], o["id"]))


def unit_of(d: dict, item_id: str, quantity) -> str:
    unit = (d.get("erp_items", {}).get(item_id) or {}).get("unit", "each")
    return "sets" if unit == "set" and quantity != 1 else unit


def outlook_of(d: dict, g: dict, today: str) -> dict:
    """Every row of the shortage outlook of one planning group, and what the rules give."""
    last = add_working_days(today, WINDOW_DAYS)
    orders = group_orders(d, g, today, last)
    stock = {s["item_id"]: s for s in d.get("erp_stock", {}).values()}
    needs: dict = {}
    for o in orders:
        bom = d.get("erp_boms", {}).get(f"{o['item_id']}/{o['bom_revision']}") or {}
        for line in bom.get("lines", []):
            needs.setdefault(line["component_id"], []).append((o, o["quantity"] * line["quantity_per"]))
    rows: list[dict] = []
    for cid, wanted in needs.items():
        label = f"{cid} {name_of(d, cid)}"
        total = sum(q for _, q in wanted)
        unit = unit_of(d, cid, total)
        by_order = join(f"{o['id']} {figure(q)} on {long_date(o['start_day'])}" for o, q in wanted)
        s = stock.get(cid)
        if s is None:
            rows.append(measure(f"component {cid}", "KS-4", "cannot tell",
                                f"{label}: {figure(total)} {unit} needed ({by_order}); the ERP holds no stock record for it, so "
                                "whether it is covered cannot be told.", cid, needed=total, available=None, held_up=[]))
            continue
        reserved, reserved_words = reserved_for(d, cid, {o["id"] for o in orders})  # these orders count as need above
        available = s["on_hand"] - s["allocated"] - reserved
        pos = sorted((p for p in d.get("erp_purchase_orders", {}).values() if p["item_id"] == cid and p["status"] == "open"),
                     key=lambda p: (p["due"], p["id"]))
        head = (f"{label}: {figure(total)} {unit} needed ({by_order}); {figure(s['on_hand'])} on hand, "
                f"{figure(s['allocated'])} allocated{reserved_words}, {figure(available)} available")
        cumulative, held, used_po = 0, [], False
        for o, q in wanted:
            cumulative += q
            supply = available + sum(p["quantity"] for p in pos if p["due"] <= o["start_day"])
            if available < cumulative <= supply:
                used_po = True
            if cumulative > supply:
                held.append((o, cumulative - supply))
        if held:
            first_start = held[0][0]["start_day"]
            later = [p for p in pos if p["due"] > first_start]
            supply_words = (f"the earliest supply is {later[0]['id']}, {figure(later[0]['quantity'])} {unit} due "
                            f"{long_date(later[0]['due'])}" if later else "no purchase order is open for it")
            short = join(f"{o['id']} short by {figure(q)}" for o, q in held)
            rows.append(measure(f"component {cid}", "KS-4", "short",
                                f"{head}; holds up {short}; {supply_words}.", s["id"], needed=total, available=available,
                                held_up=[o["id"] for o, _ in held],
                                earliest_supply=later[0]["id"] if later else None))
        elif used_po:
            due = [p for p in pos if p["due"] <= wanted[-1][0]["start_day"]]
            rows.append(measure(f"component {cid}", "KS-4", "covered by a purchase order",
                                f"{head}; covered with {join(p['id'] + ', ' + figure(p['quantity']) + ' due ' + long_date(p['due']) for p in due)}.",
                                s["id"], needed=total, available=available, held_up=[], purchase_orders=[p["id"] for p in due]))
        else:
            rows.append(measure(f"component {cid}", "KS-4", "covered", f"{head}; stock alone covers every order.", s["id"],
                                needed=total, available=available, held_up=[]))
    marks = [r["standing"] for r in rows]
    proposal = KS_SHORT if "short" in marks else (KS_MISSING if "cannot tell" in marks else KS_NONE)
    planner = who(d, g["planner_id"])
    return {
        "headline": (f"{g['id']} {g['name']}, at {g['plant_id']} {name_of(d, g['plant_id'])}, planner {planner}: "
                     f"{plural(len(orders), 'open production order')} starting from {long_date(today)} to {long_date(last)} "
                     f"({join(o['id'] for o in orders)}), needing {plural(len(rows), 'component')}."),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The production planner {planner} decides what to reschedule and what to ask the buyer to expedite.",
        "window_starts": long_date(today),
        "window_ends": long_date(last),
        "orders_in_the_outlook": [o["id"] for o in orders],
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.plant_today.isoformat()

    @reg(app, "get", "/ks-rules", "get_shortage_rules", "Get the shortage outlook rules KS-1 to KS-5",
         "Read the rules of the component shortage outlook of a planning group, KS-1 to KS-5, each with its id, title and "
         "words: the orders in the outlook, what each needs, what can be had, the standing of a component and the proposal. "
         "It judges no group: the outlook read of a group does that.")
    def get_shortage_rules():
        return listing(list(d().get("erp_ks_rules", {}).values()), sentence="The shortage outlook rules are KS-1 to KS-5.")

    models = draft_models(
        "ShortageOutlook", KS_MARKS, KS_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: component ITM-2451.",
        rule_example="KS-4", source_help="The record the fact comes from, by id: a stock record or the component.",
        proposal_help="The first that applies: " + "; ".join(KS_PROPOSALS) + ".",
        summary_help="The few lines of summary for the production planner. May be left empty.")
    register_check(
        app, ctx, path="planning-groups/{id}", param="group_id", param_help="The planning group's id, for example PLG-6101.",
        kind="planning group", holder="ERP", lookup=lambda x: d().get("erp_planning_groups", {}).get(x),
        whole=lambda g: outlook_of(d(), g, today()), draft_field="outlook_drafts", draft_label="shortage_outlooks",
        draft_path="shortage-outlooks", models=models, hide=("late_drafts",),
        get_op=("get_planning_group", "Get one planning group as held",
                "Read one planning group as held: id, name, plant_id, planner_id and item_ids, the made items it plans. "
                "Nothing is worked out here: the outlook read does that. Saved outlooks are not part of this read: "
                "drafts_on_file only counts them. An id the ERP does not hold answers 404 with the id written out."),
        case_op=("get_shortage_outlook", "Get one planning group with its component shortage outlook worked out",
                 "Read one planning group whole, in one call. First the group as held. Then, under added_by_the_company: "
                 "the headline sentence; check_rows, one for each component the group's open production orders starting in "
                 "the next ten working days need (KS-1, KS-2), each held to the stock available and the open purchase "
                 "orders due by each order's start (KS-3, KS-4), with the rule, a standing (covered, covered by a purchase "
                 "order, short, cannot tell), a sentence that names the orders it holds up and the earliest supply, a source "
                 "and the facts; standing_by_row; proposal_the_rules_give; and the sentence on who decides. It reschedules "
                 "nothing. An id the ERP does not hold answers 404 with the id written out."),
        list_op=("list_shortage_outlooks", "List the shortage outlooks saved on a planning group",
                 "Read every shortage outlook saved on one planning group, oldest first, each with its version number, who "
                 "wrote it and when, its rows (point, what the records show, rule, source, mark), its proposal and its "
                 "summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_shortage_outlook", "Save a component shortage outlook for the production planner (draft)",
                 "Save the shortage outlook of one planning group: one row for each row the system gives, each with what the "
                 "records show, the rule, the source and a mark (" + ", ".join(KS_MARKS) + "), then the proposal ("
                 + "; ".join(KS_PROPOSALS) + ") and an optional summary. This is a draft: stored with who wrote it, a time "
                 "and a version number, earlier versions kept. It changes nothing else: no order is rescheduled and no "
                 "purchase is expedited. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
                 "words above or no row is sent."),
        saved_sentence="No order was rescheduled and no purchase was expedited.")
