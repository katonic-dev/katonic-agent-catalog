"""ERP, the review of an engineering change to a bill of materials (Bill of Materials Change Review), against the
change rules BC-1 to BC-6. Registered on the ERP app by erp.build.

For a change the system works out one row for each change line, each open production order of the parent item against
the effectivity date, the stock of each component that goes out and each open purchase order for it, each with a
standing in the words of the marks, and the proposal the rules give. The review approves no change, changes no bill of
materials and touches no order, stock or purchase order. The change board's decision is in systems/erp_decisions.py.
"""

from __future__ import annotations

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import name_of, who
from .checks import draft_models, figure, measure, plural, register_check

MARKS = ("recorded", "affected", "not affected", "in progress", "stock left", "no stock", "cannot tell")
UNCLEAR = "for the change board, cannot tell: effectivity missing"
AFFECTED = "for the change board, orders and stock affected to decide"
CLEAR = "for the change board, no open order or stock affected"
PROPOSALS = (UNCLEAR, AFFECTED, CLEAR)
OPEN = ("planned", "released", "in progress")


def line_sentence(d: dict, ln: dict) -> str:
    c = f"{ln['component_id']} {name_of(d, ln['component_id'])}"
    if ln["action"] == "replace":
        return f"Replace {c} with {ln['new_component_id']} {name_of(d, ln['new_component_id'])}, {figure(ln['quantity_to'])} per."
    if ln["action"] == "add":
        return f"Add {c}, {figure(ln['quantity_to'])} per."
    if ln["action"] == "remove":
        return f"Remove {c}, {figure(ln['quantity_from'])} per until now."
    return f"Change the quantity per of {c} from {figure(ln['quantity_from'])} to {figure(ln['quantity_to'])}."


def review_of(d: dict, e: dict) -> dict:
    rows: list[dict] = []
    eid, parent, eff = e["id"], e["parent_item_id"], e["effective_from"]
    for n, ln in enumerate(e["lines"], start=1):
        rows.append(measure(f"change line {n}", "BC-1", "recorded", line_sentence(d, ln), eid, action=ln["action"]))

    orders = sorted((o for o in d.get("erp_production_orders", {}).values() if o["item_id"] == parent and o["status"] in OPEN),
                    key=lambda o: (o["start_day"], o["id"]))
    for o in orders:
        head = f"{o['id']}: {o['quantity']} of {parent}, revision {o['bom_revision']}, {o['status']}, starting {long_date(o['start_day'])}"
        facts = {"status": o["status"], "start_day": o["start_day"], "effective_from": eff}
        if eff is None:
            rows.append(measure(f"order {o['id']}", "BC-5", "cannot tell",
                                f"{head}; the change has no effectivity date recorded, so whether the order is affected cannot "
                                "be told.", o["id"], **facts))
        elif o["status"] == "in progress":
            rows.append(measure(f"order {o['id']}", "BC-2", "in progress",
                                f"{head}; already in progress, so what it builds to is for the change board.", o["id"], **facts))
        elif o["start_day"] >= eff:
            rows.append(measure(f"order {o['id']}", "BC-2", "affected",
                                f"{head}, on or after the effectivity date {long_date(eff)}: it would build to revision "
                                f"{e['to_revision']}.", o["id"], **facts))
        else:
            rows.append(measure(f"order {o['id']}", "BC-2", "not affected",
                                f"{head}, before the effectivity date {long_date(eff)}: it builds to revision "
                                f"{o['bom_revision']}.", o["id"], **facts))
    if not orders:
        rows.append(measure("open orders", "BC-2", "not affected", f"No open production order of {parent}.", parent,
                            status=None, start_day=None, effective_from=eff))

    going = [ln["component_id"] for ln in e["lines"] if ln["action"] in ("replace", "remove")]
    stock = {s["item_id"]: s for s in d.get("erp_stock", {}).values()}
    for cid in going:
        on_hand = (stock.get(cid) or {}).get("on_hand", 0)
        unit = (d["erp_items"].get(cid) or {}).get("unit", "each")
        if on_hand > 0:
            rows.append(measure(f"stock {cid}", "BC-3", "stock left",
                                f"{cid} {name_of(d, cid)}: {figure(on_hand)} {unit} on hand, which the change would leave unused.",
                                (stock.get(cid) or {}).get("id", cid), on_hand=on_hand))
        else:
            rows.append(measure(f"stock {cid}", "BC-3", "no stock", f"{cid} {name_of(d, cid)}: none on hand.", cid, on_hand=0))
        for p in sorted((p for p in d.get("erp_purchase_orders", {}).values() if p["item_id"] == cid and p["status"] == "open"),
                        key=lambda p: p["id"]):
            rows.append(measure(f"purchase order {p['id']}", "BC-4", "affected",
                                f"{p['id']}: {p['quantity']} of {cid} from {who(d, p['supplier_id'])}, due {long_date(p['due'])}, "
                                "open.", p["id"], quantity=p["quantity"]))

    marks = [r["standing"] for r in rows]
    if "cannot tell" in marks:
        proposal = UNCLEAR
    elif {"affected", "in progress", "stock left"} & set(marks):
        proposal = AFFECTED
    else:
        proposal = CLEAR
    decision = e.get("board_decision")
    return {
        "headline": (f"{eid}: bill of materials of {parent} {name_of(d, parent)} from revision {e['from_revision']} to "
                     f"{e['to_revision']}, " + (f"effective from {long_date(eff)}" if eff else "no effectivity date recorded")
                     + f"; raised by {who(d, e['raised_by'])} on {long_date(e['raised_on'])}; reason: \"{e['reason']}\"; "
                     f"status {e['status']}."),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The decision of the change board is recorded: the change is {e['status']}, by {who(d, decision['by'])} "
                    f"on {long_date(decision['on'])}." if decision else
                    f"The change board, chaired by {who(d, 'EMP-416')}, decides whether and when the change takes effect and "
                    "what happens to the orders and stock it reaches."),
        "open_orders": [o["id"] for o in orders],
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/bc-rules", "get_bc_rules", "Get the change rules BC-1 to BC-6",
         "Read the rules of a review of an engineering change to a bill of materials, BC-1 to BC-6, each with its id, title "
         "and words. It judges no change: the review read of a change does that.")
    def get_bc_rules():
        return listing(list(d().get("erp_bc_rules", {}).values()), sentence="The change rules are BC-1 to BC-6.")

    @reg(app, "get", "/purchase-orders", "list_purchase_orders", "List the open purchase orders",
         "List the purchase orders as held: id, item_id, supplier_id, quantity, due and status. It reads only.")
    def list_purchase_orders():
        items = list(d().get("erp_purchase_orders", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'purchase order')}.")

    models = draft_models(
        "ChangeReview", MARKS, PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: change line 1; order PRO-7101; open orders; "
                   "stock ITM-2207; purchase order POR-6201.",
        rule_example="BC-2", source_help="The record the fact comes from, by id: the change, an order, a stock record, a purchase order.",
        proposal_help="The first that applies: " + "; ".join(PROPOSALS) + ".",
        summary_help="The few lines of summary for the change board. May be left empty.")
    register_check(
        app, ctx, path="engineering-changes/{id}", param="change_id", param_help="The engineering change's id, for example ECN-6101.",
        kind="engineering change", holder="ERP", lookup=lambda x: d().get("erp_changes", {}).get(x),
        whole=lambda e: review_of(d(), e), draft_field="review_drafts", draft_label="change_reviews",
        draft_path="reviews", models=models,
        get_op=("get_engineering_change", "Get one engineering change as held",
                "Read one engineering change as held: id, parent_item_id, from_revision, to_revision, effective_from (empty "
                "when none is recorded), lines (each an action of replace, add, remove or quantity, with the component, any new "
                "component and the quantities per), reason, raised_by, raised_on and status (awaiting the change board, approved, "
                "rejected), and board_decision (the decision, the answers, by whom and when) once one is recorded. Nothing is "
                "worked out here. An id the ERP does not hold answers 404 with the id written out."),
        case_op=("get_change_review", "Get one engineering change with its review worked out",
                 "Read one engineering change whole, in one call. First the change as held. Then, under added_by_the_company: "
                 "the headline sentence; check_rows: each change line (BC-1), each open production order of the parent item "
                 "against the effectivity date (BC-2: an order not started that starts on or after it is affected, before it "
                 "not affected, an order in progress is in progress; BC-5: no effectivity date, cannot tell), the stock of "
                 "each component that goes out (BC-3) and each open purchase order for it (BC-4), each with the rule, a "
                 "standing, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; and the sentence on "
                 "who decides. It approves nothing. An id the ERP does not hold answers 404 with the id written out."),
        list_op=("list_change_reviews", "List the reviews saved on an engineering change",
                 "Read every review saved on one engineering change, oldest first, each with its version number, who wrote it "
                 "and when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_change_review", "Save a change review for the change board (draft)",
                 "Save the review of one engineering change: one row for each row the system gives, each with what the records "
                 "show, the rule, the source and a mark (" + ", ".join(MARKS) + "), then the proposal and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It "
                 "changes nothing else: the change is not approved and no bill of materials, order, stock or purchase order "
                 "is touched. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above "
                 "or no row is sent."),
        saved_sentence="The change is not approved and no order, stock or purchase order was touched.")
