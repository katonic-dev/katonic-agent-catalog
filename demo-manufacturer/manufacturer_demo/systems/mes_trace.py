"""MES, the lot genealogy (Lot Trace and Recall Scope), against the rules RY-1 to RY-5. Registered on the MES app by
mes.build.

For a suspect lot the system works out, from the lots, what each was used in and the serial numbers built, one row for the
lot, one for each lot made from it, one for each location still holding stock, one for the units in each plant not yet
shipped and one for each customer units were shipped to, each with a standing in the words of the marks, and the proposal
the rules give. Nothing here contains a lot, recalls a unit or contacts a customer.
"""

from __future__ import annotations

from fastapi import Query

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, join, measure, plural, register_check

RY_MARKS = ("recorded", "made from it", "in stock", "in plant", "shipped", "cannot tell", "none")
RY_SHIPPED = "for the quality manager, containment and recall scope: units with customers"
RY_MISSING = "for the quality manager, cannot tell: records missing"
RY_INSIDE = "for the quality manager, containment scope: inside the plants"
RY_NOTHING = "for the quality manager, nothing to contain"
RY_PROPOSALS = (RY_SHIPPED, RY_MISSING, RY_INSIDE, RY_NOTHING)


def lot_trace_of(d: dict, lot: dict) -> dict:
    lots = d.get("mes_trace_lots", {})
    serials = d.get("mes_serials", {})
    uses = sorted(d.get("mes_lot_uses", {}).values(), key=lambda u: (u["used_on"], u["id"]))
    lid = lot["id"]
    held = f"received {long_date(lot['received_on'])} from {who(d, lot['supplier_id'])}" if lot["supplier_id"] else \
        f"made {long_date(lot['received_on'])} in the plant"
    status = f"held as suspect: {lot['reason_held']}" if lot["status"] == "suspect" else f"status {lot['status']}."
    rows: list[dict] = [measure("lot", "RY-1", "recorded",
                                f"{lid}, {lot['quantity']} of {who(d, lot['item_id'])}, {held}; {status}", lid,
                                status=lot["status"])]

    # the genealogy: the lot, then each lot made from it, in turn
    chain, missing, unit_uses = [lid], [], []
    i = 0
    while i < len(chain):
        for u in (u for u in uses if u["lot_id"] == chain[i]):
            into = u["used_in"]
            if into.startswith("LOT-"):
                child = lots.get(into)
                if child is None:
                    missing.append((u, into))
                elif into not in chain:
                    chain.append(into)
                    rows.append(measure(f"made lot {into}", "RY-3", "made from it",
                                        f"{into}, {child['quantity']} of {who(d, child['item_id'])}, made "
                                        f"{long_date(u['used_on'])} with {u['quantity']} of {chain[i]}.", u["id"],
                                        from_lot=chain[i]))
            else:
                unit_uses.append(u)
        i += 1

    for x in chain:
        for s in lots[x]["stock"]:
            if s["quantity"] > 0:
                rows.append(measure(f"stock {x} at {s['location_id']}", "RY-2", "in stock",
                                    f"{s['quantity']} of {x} at {who(d, s['location_id'])}.", x, quantity=s["quantity"]))

    in_plant: dict[str, list[str]] = {}
    shipped: dict[str, list[dict]] = {}
    for u in unit_uses:
        sn = serials.get(u["used_in"])
        if sn is None:
            missing.append((u, u["used_in"]))
        elif sn["customer_id"] is None:
            in_plant.setdefault(sn["plant_id"], [])
            if sn["id"] not in in_plant[sn["plant_id"]]:
                in_plant[sn["plant_id"]].append(sn["id"])
        else:
            shipped.setdefault(sn["customer_id"], [])
            if sn not in shipped[sn["customer_id"]]:
                shipped[sn["customer_id"]].append(sn)
    for plant, sns in sorted(in_plant.items()):
        rows.append(measure(f"in plant {plant}", "RY-4", "in plant",
                            f"{plural(len(sns), 'unit')} built with {lid} or a lot made from it, not shipped, at "
                            f"{who(d, plant)}: {join(sns)}.", plant, serials=sns, count=len(sns)))
    for cus, sns in sorted(shipped.items()):
        rows.append(measure(f"customer {cus}", "RY-4", "shipped",
                            f"{plural(len(sns), 'unit')} shipped to {who(d, cus)}: "
                            f"{join(s['id'] + ' on ' + long_date(s['shipped_on']) for s in sns)}.", cus,
                            serials=[s["id"] for s in sns], count=len(sns)))
    for u, ref in missing:
        kind = "lot" if ref.startswith("LOT-") else "serial number"
        rows.append(measure(f"use {u['id']}", "RY-4", "cannot tell",
                            f"{u['id']} names the {kind} {ref}, which the MES does not hold, so where it went cannot be "
                            f"told.", u["id"], held=False))
    if len(rows) == 1:
        rows.append(measure("use", "RY-3", "none", f"No stock of {lid} is held and nothing was made with it.", lid, count=0))

    marks = [x["standing"] for x in rows]
    proposal = (RY_SHIPPED if "shipped" in marks else RY_MISSING if "cannot tell" in marks else
                RY_INSIDE if any(m in marks for m in ("in stock", "in plant", "made from it")) else RY_NOTHING)
    n_ship = sum(len(v) for v in shipped.values())
    n_plant = sum(len(v) for v in in_plant.values())
    return {
        "headline": (f"{lid}: {plural(len(chain) - 1, 'lot')} made from it; {plural(n_plant + n_ship, 'unit')} built "
                     f"with it, {n_ship} of them shipped" + (f" to {plural(len(shipped), 'customer')}." if shipped else ".")),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The quality manager {who(d, 'EMP-415')} decides on containment and any recall.",
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/ry-rules", "get_trace_rules", "Get the lot trace rules RY-1 to RY-5",
         "Read the rules of a lot trace, RY-1 to RY-5, each with its id, title and words: the suspect lot, stock, lots made "
         "from it, units built and where they are, and the proposal. It judges no lot.")
    def get_trace_rules():
        return listing(list(d().get("mes_ry_rules", {}).values()), sentence="The trace rules are RY-1 to RY-5.")

    @reg(app, "get", "/lot-uses", "list_lot_uses", "List what each lot was used in",
         "List the uses of lots as held: id, lot_id, used_in (a lot or a serial number), quantity and used_on. Give lot_id "
         "to list one lot's. It reads only.")
    def list_lot_uses(lot_id: str | None = Query(None, description="Only this lot, for example LOT-7503.")):
        items = [x for x in d().get("mes_lot_uses", {}).values() if not lot_id or x["lot_id"] == lot_id.strip().upper()]
        return listing(items, sentence=f"{plural(len(items), 'use')}.")

    @reg(app, "get", "/serials", "list_serials", "List the serial numbers built",
         "List the units built as held: id (the serial number), item_id, built_on, plant_id, customer_id and shipped_on "
         "(none while in the plant). It reads only.")
    def list_serials():
        items = list(d().get("mes_serials", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'serial number')}.")

    models = draft_models(
        "LotTrace", RY_MARKS, RY_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: lot; made lot LOT-7512; stock LOT-7501 at "
                   "PLT-1; in plant PLT-1; customer CUS-5101.",
        rule_example="RY-4", source_help="The record the fact comes from, by id: the lot, use, plant or customer.",
        proposal_help="The first that applies: " + "; ".join(RY_PROPOSALS) + ".",
        summary_help="The few lines of summary for the quality manager. May be left empty.")
    register_check(
        app, ctx, path="lots/{id}", param="lot_id", param_help="The lot's id, for example LOT-7501.",
        kind="lot", holder="MES", lookup=lambda x: d().get("mes_trace_lots", {}).get(x),
        whole=lambda x: lot_trace_of(d(), x), draft_field="trace_drafts", draft_label="lot_traces",
        draft_path="lot-traces", models=models,
        get_op=("get_lot", "Get one lot as held",
                "Read one lot as held: id, item_id, supplier_id (none for a lot made in the plant), quantity, received_on, "
                "status (suspect, released), reason_held and stock by location. Nothing is worked out here. Saved traces "
                "are not part of this read: drafts_on_file only counts them. An id the MES does not hold answers 404 with "
                "the id written out."),
        case_op=("get_lot_trace", "Get one lot with its trace worked out",
                 "Read one lot whole, in one call. First the lot as held. Then, under added_by_the_company: the headline "
                 "sentence; check_rows: the lot (RY-1), each lot made from it (RY-3), each location still holding stock "
                 "of it or of a lot made from it (RY-2), the units built with it in each plant and those shipped to each "
                 "customer with the day (RY-4), and any use whose lot or serial number is not held, each with the rule, a "
                 "standing, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; and the "
                 "sentence on who decides. It contains nothing. An id the MES does not hold answers 404 with the id "
                 "written out."),
        list_op=("list_lot_traces", "List the traces saved on a lot",
                 "Read every trace saved on one lot, oldest first, each with its version number, who wrote it and when, "
                 "its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_lot_trace", "Save a lot trace and recall scope for the quality manager (draft)",
                 "Save the trace of one lot: one row for each row the system gives, each with what the records show, the "
                 "rule, the source and a mark (" + ", ".join(RY_MARKS) + "), then the proposal and an optional summary. "
                 "This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It "
                 "changes nothing else: no lot is contained, no unit is recalled and no customer is contacted. Refused "
                 "with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is "
                 "sent."),
        saved_sentence="No lot is contained, no unit is recalled and no customer is contacted.")
