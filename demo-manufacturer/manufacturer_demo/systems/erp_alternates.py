"""ERP, the alternate component proposals (Alternate Component Substitution Check), against the rules AS-1 to AS-5.
Registered on the ERP app by erp.build.

For a proposed alternate the system works out, from the alternate's approvals and the ERP's own bills of materials,
production orders, purchase orders and stock, one row for each approval, each assembly that uses the original, each open
order that needs it and the stock, each with a standing in the words of the marks, and the proposal the rules give.
Nothing here changes a bill of materials or an order.
"""

from __future__ import annotations

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import item_of, who
from .checks import draft_models, figure, measure, plural, register_check
from .erp_reservations import reserved_for

AS_MARKS = ("approved", "not approved", "touched", "recorded", "none", "cannot tell")
AS_MISSING = "for the engineering change board, approvals missing before substitution"
AS_UNTOLD = "for the engineering change board, cannot tell: records missing"
AS_READY = "for the engineering change board, ready to decide, with what the substitution touches"
AS_PROPOSALS = (AS_MISSING, AS_UNTOLD, AS_READY)
OPEN_ORDER = ("planned", "released", "in progress")


def substitution_of(d: dict, p: dict) -> dict:
    rows: list[dict] = []
    orig, alt = p["original_id"], p["alternate_id"]
    held = item_of(d, alt) is not None
    appr = next((x for x in d.get("erp_item_approvals", {}).values() if x["item_id"] == alt), {})
    if not held:
        for point in ("engineering approval", "part approval"):
            rows.append(measure(point, "AS-1", "cannot tell",
                                f"The item master holds no item {alt}, so its {point} cannot be told.", p["id"],
                                held=False, status=None))
    else:
        eng, pa = appr.get("engineering", "none"), appr.get("part_approval", "none")
        rows.append(measure("engineering approval", "AS-1", "approved" if eng == "approved" else "not approved",
                            f"{who(d, alt)}: engineering {eng}"
                            + (f" on {long_date(appr['approved_on'])}." if eng == "approved" and appr.get("approved_on")
                               else "."), alt, held=True, status=eng))
        rows.append(measure("part approval", "AS-1", "approved" if pa == "approved" else "not approved",
                            f"{who(d, alt)}: part approval {pa}.", alt, held=True, status=pa))
    boms = sorted(((k, b) for k, b in d.get("erp_boms", {}).items() if b.get("status") == "released"
                   and any(ln["component_id"] == orig for ln in b["lines"])), key=lambda kb: kb[0])
    per = {}
    for k, b in boms:
        q = next(ln["quantity_per"] for ln in b["lines"] if ln["component_id"] == orig)
        per[k] = q
        rows.append(measure(f"assembly {k}", "AS-2", "touched",
                            f"{who(d, b['item_id'])} revision {b['revision']} uses {figure(q)} of {who(d, orig)} each.", k,
                            quantity_per=q))
    if not boms:
        rows.append(measure("assemblies", "AS-2", "none", f"No released bill of materials uses {who(d, orig)}.", orig,
                            count=0))
    orders = sorted((o for o in d.get("erp_production_orders", {}).values() if o["status"] in OPEN_ORDER
                     and f"{o['item_id']}/{o['bom_revision']}" in per), key=lambda o: (o["start_day"], o["id"]))
    for o in orders:
        need = per[f"{o['item_id']}/{o['bom_revision']}"] * o["quantity"]
        rows.append(measure(f"production order {o['id']}", "AS-3", "touched",
                            f"{o['id']}, {o['status']}, {o['quantity']} of {who(d, o['item_id'])} starting "
                            f"{long_date(o['start_day'])}: needs {figure(need)} of {orig}.", o["id"], status=o["status"],
                            needed=need))
    pos = sorted((x for x in d.get("erp_purchase_orders", {}).values() if x["item_id"] == orig and x["status"] == "open"),
                 key=lambda x: (x["due"], x["id"]))
    for x in pos:
        rows.append(measure(f"purchase order {x['id']}", "AS-3", "touched",
                            f"{x['id']}, open, {figure(x['quantity'])} of {orig} due {long_date(x['due'])}.", x["id"],
                            status="open", quantity=x["quantity"]))
    stock = {s["item_id"]: s for s in d.get("erp_stock", {}).values()}

    def held_words(i):
        s = stock.get(i)
        reserved = reserved_for(d, i)[1]
        return f"{who(d, i)} {s['on_hand']} on hand, {s['allocated']} allocated{reserved}" if s else f"{who(d, i)} none held"
    rows.append(measure("stock", "AS-4", "recorded", f"{held_words(orig)}; {held_words(alt)}.",
                        orig, original_on_hand=(stock.get(orig) or {}).get("on_hand", 0),
                        alternate_on_hand=(stock.get(alt) or {}).get("on_hand", 0)))
    marks = [x["standing"] for x in rows]
    proposal = AS_MISSING if "not approved" in marks else AS_UNTOLD if "cannot tell" in marks else AS_READY
    return {
        "headline": (f"{p['id']}: {who(d, alt)} proposed for {who(d, orig)} by {who(d, p['proposed_by'])} on "
                     f"{long_date(p['proposed_on'])}; touches {len(boms)} {'assembly' if len(boms) == 1 else 'assemblies'} and "
                     f"{plural(len(orders) + len(pos), 'open order')}."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The engineering change board, chaired by {who(d, 'EMP-416')}, decides the substitution.",
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/as-rules", "get_substitution_rules", "Get the alternate component rules AS-1 to AS-5",
         "Read the rules of an alternate component check, AS-1 to AS-5, each with its id, title and words: the alternate's "
         "approvals, where the original is used, open orders, stock and the proposal. It judges no proposal.")
    def get_substitution_rules():
        return listing(list(d().get("erp_as_rules", {}).values()), sentence="The substitution rules are AS-1 to AS-5.")

    @reg(app, "get", "/item-approvals", "list_item_approvals", "List the engineering and part approvals of items",
         "List the approvals as held: id, item_id, engineering (approved, pending), part_approval (approved, submitted, none) "
         "and approved_on. It reads only.")
    def list_item_approvals():
        items = list(d().get("erp_item_approvals", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'item approval')}.")

    models = draft_models(
        "Substitution", AS_MARKS, AS_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: engineering approval; assembly ITM-0000/A; "
                   "production order PRO-0000; stock.",
        rule_example="AS-2", source_help="The record the fact comes from, by id: the item, bill of materials or order.",
        proposal_help="The first that applies: " + "; ".join(AS_PROPOSALS) + ".",
        summary_help="The few lines of summary for the engineering change board. May be left empty.")
    register_check(
        app, ctx, path="alternate-proposals/{id}", param="proposal_id",
        param_help="The alternate component proposal's id, for example ALT-8101.",
        kind="alternate component proposal", holder="ERP", lookup=lambda x: d().get("erp_alternate_proposals", {}).get(x),
        whole=lambda p: substitution_of(d(), p), draft_field="substitution_drafts", draft_label="substitution_checks",
        draft_path="substitution-checks", models=models,
        get_op=("get_alternate_proposal", "Get one alternate component proposal as held",
                "Read one alternate component proposal as held: id, original_id, alternate_id, proposed_by, proposed_on, "
                "reason and status. Nothing is worked out here. Saved checks are not part of this read: drafts_on_file "
                "only counts them. An id the ERP does not hold answers 404 with the id written out."),
        case_op=("get_substitution_check", "Get one alternate component proposal with what it touches worked out",
                 "Read one alternate component proposal whole, in one call. First the proposal as held. Then, under "
                 "added_by_the_company: the headline sentence; check_rows: the alternate's engineering and part approvals "
                 "(AS-1), each released bill of materials that uses the original (AS-2), each open production and "
                 "purchase order that needs it (AS-3) and the stock of both (AS-4), each with the rule, a standing, a "
                 "sentence, a source and the facts; standing_by_row; proposal_the_rules_give; and the sentence on who "
                 "decides. It changes nothing. An id the ERP does not hold answers 404 with the id written out."),
        list_op=("list_substitution_checks", "List the checks saved on an alternate component proposal",
                 "Read every check saved on one proposal, oldest first, each with its version number, who wrote it and "
                 "when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_substitution_check", "Save an alternate component check for the engineering change board (draft)",
                 "Save the check of one alternate component proposal: one row for each row the system gives, each with "
                 "what the records show, the rule, the source and a mark (" + ", ".join(AS_MARKS) + "), then the proposal "
                 "and an optional summary. This is a draft: stored with who wrote it, a time and a version number, "
                 "earlier versions kept. It changes nothing else: no bill of materials or order is changed. Refused with "
                 "422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="No bill of materials or order is changed.")
