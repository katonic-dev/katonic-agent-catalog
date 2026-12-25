"""ERP, the readiness of a production order before release (Production Order Readiness Check), against the readiness
rules RD-1 to RD-5. Registered on the ERP app by erp.build.

For an order the system works out, from the bill of materials, the stock, the routing, the tool register and the shift
roster, one row for each component, each tool, the routing and each operation's labour, each with a standing in the
words of the marks (ready, short, not ready, cannot tell), and the proposal the rules give. The components reserved for
other released orders are not available to this one. The check releases, reschedules and changes no order: the release is
in systems/erp_decisions.py.
"""

from __future__ import annotations

from fastapi import Query

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import item_of, name_of, who
from .checks import draft_models, figure, flat, join, measure, plural, register_check
from .erp_reservations import reserved_for

MARKS = ("ready", "short", "not ready", "cannot tell")
HOLD = "for the production planner, hold: not ready"
MISSING = "for the production planner, cannot tell: records missing"
RELEASE = "for the production planner, ready to release"
PROPOSALS = (HOLD, MISSING, RELEASE)


def readiness_of(d: dict, o: dict) -> dict:
    """Every row of the check of one production order, and what the rules give."""
    rows: list[dict] = []
    oid, start = o["id"], o["start_day"]
    bom = d.get("erp_boms", {}).get(f"{o['item_id']}/{o['bom_revision']}")
    routing = d.get("erp_routings", {}).get(f"{o['item_id']}/{o['routing_revision']}")
    stock = {s["item_id"]: s for s in d.get("erp_stock", {}).values()}

    # RD-1 materials
    for line in (bom or {}).get("lines", []):
        cid = line["component_id"]
        need = o["quantity"] * line["quantity_per"]
        unit = (item_of(d, cid) or {}).get("unit", "each")
        unit = "sets" if unit == "set" and need != 1 else unit
        s = stock.get(cid)
        label = f"{cid} {name_of(d, cid)}"
        if s is None:
            rows.append(measure(f"material {cid}", "RD-1", "cannot tell",
                                f"{label}: {figure(need)} {unit} needed; the ERP holds no stock record for it, so whether it "
                                "is available cannot be told.", cid, needed=need, available=None))
            continue
        reserved, reserved_words = reserved_for(d, cid, (oid,))
        available = s["on_hand"] - s["allocated"] - reserved
        head = (f"{label}: {figure(need)} {unit} needed ({o['quantity']} times {figure(line['quantity_per'])}); "
                f"{figure(s['on_hand'])} on hand, {figure(s['allocated'])} allocated to other orders"
                f"{reserved_words}, {figure(available)} available")
        facts = {"reserved": reserved} if reserved else {}
        if available >= need:
            tail = "; exactly the quantity needed, which is enough." if available == need else "."
            rows.append(measure(f"material {cid}", "RD-1", "ready", head + tail, s["id"], needed=need, available=available,
                                **facts))
        else:
            rows.append(measure(f"material {cid}", "RD-1", "short", f"{head}; short by {figure(need - available)}.",
                                s["id"], needed=need, available=available, short_by=need - available, **facts))

    # RD-2 tooling
    for op in (routing or {}).get("operations", []):
        for tid in op["tools"]:
            t = d.get("erp_tools", {}).get(tid)
            if t is None:
                rows.append(measure(f"tooling {tid}", "RD-2", "cannot tell",
                                    f"{tid}, named on {op['operation']}: the tool register holds no such tool.", tid,
                                    status=None, calibration_due=None, start_day=start))
                continue
            due = t["calibration_due"]
            ok = t["status"] == "available" and due >= start
            why = ("available, calibration due " + long_date(due) + (", on or after the start." if ok else
                                                                      ", before the start on " + long_date(start) + "."))
            if t["status"] != "available":
                why = f"{t['status']}, so not available for the start on {long_date(start)}."
            rows.append(measure(f"tooling {tid}", "RD-2", "ready" if ok else "not ready",
                                f"{tid} {t['name']}, for {op['operation']}: {why}", tid, status=t["status"],
                                calibration_due=due, start_day=start))

    # RD-3 routing
    if routing is None:
        rows.append(measure("routing", "RD-3", "not ready",
                            f"Routing revision {o['routing_revision']} of {o['item_id']} is not held.", oid, status=None))
    else:
        ops = join(f"{x['operation']} {x['name']} at {x['work_centre_id']}" for x in routing["operations"])
        if routing["status"] == "released":
            s = f"Routing revision {routing['revision']} of {o['item_id']} is released: {ops}."
        else:
            s = f"Routing revision {routing['revision']} of {o['item_id']} is in {routing['status']}, not released: {ops}."
        rows.append(measure("routing", "RD-3", "ready" if routing["status"] == "released" else "not ready", s,
                            f"{o['item_id']}/{routing['revision']}", status=routing["status"]))

    # RD-4 labour
    roster = next((r for r in d.get("erp_rosters", {}).values()
                   if r["plant_id"] == o["plant_id"] and r["day"] == start and r["shift"] == o["shift"]), None)
    for op in (routing or {}).get("operations", []):
        if roster is None:
            rows.append(measure(f"labour {op['operation']}", "RD-4", "cannot tell",
                                f"{op['operation']} {op['name']} needs {op['skill']}: no roster is published for the "
                                f"{o['shift']} shift of {long_date(start)} at {o['plant_id']}, so it cannot be told.",
                                o["plant_id"], qualified=None))
            continue
        qualified = [p for p in roster["people"] if flat(op["skill"]) in
                     [flat(x) for x in (d["erp_people"].get(p) or {}).get("skills", [])]]
        if qualified:
            s = (f"{op['operation']} {op['name']} needs {op['skill']}: {plural(len(qualified), 'person', 'people')} on "
                 f"roster {roster['id']} qualified ({join(who(d, p) for p in qualified)}).")
        else:
            s = (f"{op['operation']} {op['name']} needs {op['skill']}: nobody on roster {roster['id']} for the "
                 f"{o['shift']} shift of {long_date(start)} is qualified for it.")
        rows.append(measure(f"labour {op['operation']}", "RD-4", "ready" if qualified else "not ready", s, roster["id"],
                            qualified=qualified))

    marks = [r["standing"] for r in rows]
    if "short" in marks or "not ready" in marks:
        proposal = HOLD
    elif "cannot tell" in marks:
        proposal = MISSING
    else:
        proposal = RELEASE
    planner, release = who(d, o["planner_id"]), o.get("release")
    return {
        "headline": (f"{oid}: {o['quantity']} of {o['item_id']} {name_of(d, o['item_id'])}, bill of materials revision "
                     f"{o['bom_revision']}, routing revision {o['routing_revision']}, at {o['plant_id']} "
                     f"{name_of(d, o['plant_id'])} on the {o['shift']} shift of {long_date(start)}; status {o['status']}; "
                     f"planner {planner}."),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The order is released, by {who(d, release['by'])} on {long_date(release['on'])}, and its components are "
                    "reserved for it." if release else
                    f"The production planner {planner} decides whether to release the order."),
        "start_day_written_out": long_date(start),
        "roster_id": roster["id"] if roster else None,
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/readiness-rules", "get_readiness_rules", "Get the readiness rules RD-1 to RD-5",
         "Read the readiness rules RD-1 to RD-5 of a production order before release, each with its id, title and words: "
         "materials, tooling, routing, labour and the proposal. It judges no order: the check read of an order does that.")
    def get_readiness_rules():
        return listing(list(d().get("erp_readiness_rules", {}).values()), sentence="The readiness rules are RD-1 to RD-5.")

    @reg(app, "get", "/production-orders", "list_production_orders", "List the production orders",
         "List the production orders as held: id, item_id, quantity, bom_revision, routing_revision, plant_id, start_day, "
         "shift, status (planned, released, in progress, completed), planner_id and customer_id, and release (who released it "
         "and when) on an order released through release_production_order. Filters, both optional: a plant and a status. Saved checks are not listed: drafts_on_file counts them. It reads only.")
    def list_production_orders(plant_id: str | None = Query(None, description="Only this plant, for example PLT-1."),
                               status: str | None = Query(None, description="Only this status, for example planned.")):
        items = [{k: v for k, v in o.items() if k not in ("readiness_drafts", "variance_drafts")}
                 for o in d().get("erp_production_orders", {}).values()
                 if (not plant_id or o["plant_id"] == plant_id.strip().upper()) and (not status or flat(o["status"]) == flat(status))]
        return listing(items, sentence=f"Found {plural(len(items), 'production order')}.")

    models = draft_models(
        "Readiness", MARKS, PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: material ITM-2204; tooling TL-601; routing; "
                   "labour OP-20.",
        rule_example="RD-1", source_help="The record the fact comes from, by id: a stock record, a tool, a routing, a roster.",
        proposal_help="The first that applies: for the production planner, hold: not ready; for the production planner, cannot "
                      "tell: records missing; for the production planner, ready to release.",
        summary_help="The few lines of summary for the production planner. May be left empty.")
    register_check(
        app, ctx, path="production-orders/{id}", param="order_id", param_help="The production order's id, for example PRO-7101.",
        kind="production order", holder="ERP", lookup=lambda x: d().get("erp_production_orders", {}).get(x),
        whole=lambda o: readiness_of(d(), o), draft_field="readiness_drafts", draft_label="readiness_checks",
        draft_path="readiness-checks", models=models, hide=("variance_drafts",),
        get_op=("get_production_order", "Get one production order as held",
                "Read one production order as held: id, item_id, quantity, bom_revision, routing_revision, plant_id, "
                "start_day, shift, status, planner_id, customer_id and created_on, and release (by, on, draft_version) once "
                "the order is released through release_production_order. Nothing is worked out here: the check read does that. Saved checks are not part of this read: drafts_on_file only counts them. An id the ERP does not "
                "hold answers 404 with the id written out."),
        case_op=("get_order_readiness", "Get one production order with its readiness worked out",
                 "Read one production order whole, in one call. First the order as held. Then, under added_by_the_company: "
                 "the headline sentence; check_rows, one for each component of the bill of materials (RD-1), each tool of "
                 "the routing (RD-2), the routing (RD-3) and each operation's labour on the roster of the start day and shift "
                 "(RD-4), each with the rule, a standing (ready, short, not ready, cannot tell), a sentence, a source and the "
                 "facts; standing_by_row; proposal_the_rules_give; and the sentence on who decides. Stock reserved for "
                 "other released orders is not available. Exactly the quantity needed is ready; a calibration due on the start "
                 "day is ready. It releases nothing. An id the ERP does not hold answers 404 with the id written out."),
        list_op=("list_readiness_checks", "List the readiness checks saved on an order",
                 "Read every readiness check saved on one production order, oldest first, each with its version number, who "
                 "wrote it and when, its rows (point, what the records show, rule, source, mark), its proposal and its "
                 "summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_readiness_check", "Save a readiness check for the production planner (draft)",
                 "Save the readiness check of one production order: one row for each row the system gives, each with what the "
                 "records show, the rule, the source and a mark (ready, short, not ready, cannot tell), then the proposal (for "
                 "the production planner, hold: not ready; cannot tell: records missing; ready to release) and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It "
                 "changes nothing else: the order is not released and its status stays as it was. Refused with 422, and "
                 "nothing saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="The order is unchanged and nothing was released.")
