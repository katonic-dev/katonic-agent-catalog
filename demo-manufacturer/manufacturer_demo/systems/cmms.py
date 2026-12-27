"""CMMS: the company's maintenance management system. Assets with their criticality and isolation points, spare parts,
permits to work and maintenance work orders, with the job pack of a work order worked out against the rules MW-1 to
MW-6 (Maintenance Work Order Enrichment). Nothing in this module schedules a job, issues a permit or reserves a part: the
changes named staff make are in cmms_decisions.py.
"""

from __future__ import annotations

from datetime import date, timedelta

from ..common import Ctx, listing, make_subapp, reg
from ..seed_cmms import PERMIT_KINDS
from ..seed_common import days_between, long_date
from ..seed_erp import name_of, who
from . import cmms_debriefs, cmms_decisions, cmms_failures, cmms_pm, cmms_requests
from .checks import draft_models, join, measure, plural, register_check

KEY = "cmms"
TITLE = "CMMS"
LINE = "Maintenance management: assets, isolation points, spare parts, permits to work and maintenance work orders."

MARKS = ("recorded", "repeat", "no repeat", "in stock", "short", "issued", "not issued", "cannot tell")
NOT_READY = "for the maintenance planner, not ready to schedule"
ISOLATION = "for the maintenance planner, cannot tell: isolation points missing"
REPEAT = "for the maintenance planner, ready, with a repeat failure to look at"
READY = "for the maintenance planner, ready to schedule"
NOT_READY_MARKS = ("short", "not issued", "cannot tell")  # a row with one of these keeps a job from being scheduled
PROPOSALS = (NOT_READY, ISOLATION, REPEAT, READY)
HISTORY_DAYS = 90

# The modules that register the operations of another agent's records on this app, each with register(app, ctx).
PARTS: list = [cmms_requests, cmms_pm, cmms_failures, cmms_debriefs, cmms_decisions]


def job_pack_of(d: dict, w: dict) -> dict:
    rows: list[dict] = []
    wid = w["id"]
    a = d["cmms_assets"][w["asset_id"]]
    safety = "safety-critical" if a["safety_critical"] else "not safety-critical"
    rows.append(measure("asset", "MW-1", "recorded",
                        f"{a['id']} {a['name']} at {a['work_centre_id']} {name_of(d, a['work_centre_id'])}: criticality "
                        f"{a['criticality']}, {safety}.", a["id"], criticality=a["criticality"],
                        safety_critical=a["safety_critical"]))

    start = (date.fromisoformat(w["raised_on"]) - timedelta(days=HISTORY_DAYS)).isoformat()
    earlier = sorted((x for x in d["cmms_work_orders"].values() if x["id"] != wid and x["asset_id"] == a["id"]
                      and x["failure_code"] == w["failure_code"] and x["raised_on"] < w["raised_on"]),
                     key=lambda x: x["raised_on"])
    inside = [x for x in earlier if x["raised_on"] >= start]
    parts = [f"{x['id']} raised {long_date(x['raised_on'])}, {plural(days_between(x['raised_on'], w['raised_on']), 'day')} "
             f"before ({'inside' if x in inside else 'outside'} the window): \"{x['fault_words']}\"" for x in earlier]
    if inside:
        s = (f"{plural(len(inside), 'earlier maintenance work order')} on {a['id']} with failure code "
             f"{w['failure_code']} in the {HISTORY_DAYS} days from {long_date(start)}: a repeat failure. " + "; ".join(parts) + ".")
    elif earlier:
        s = (f"No earlier maintenance work order on {a['id']} with failure code {w['failure_code']} in the "
             f"{HISTORY_DAYS} days from {long_date(start)}. " + "; ".join(parts) + ".")
    else:
        s = f"No earlier maintenance work order on {a['id']} with failure code {w['failure_code']}."
    rows.append(measure("history", "MW-2", "repeat" if inside else "no repeat", s, a["id"], count=len(inside),
                        ids=[x["id"] for x in earlier]))

    for p in w["parts"]:
        sp = d["cmms_spares"][p["spare_id"]]
        head = f"{sp['id']} {sp['name']}: {p['quantity']} needed, {sp['on_hand']} on hand"
        if sp["on_hand"] >= p["quantity"]:
            rows.append(measure(f"part {sp['id']}", "MW-3", "in stock", head + ".", sp["id"], needed=p["quantity"],
                                on_hand=sp["on_hand"]))
        else:
            rows.append(measure(f"part {sp['id']}", "MW-3", "short", f"{head}; short by {p['quantity'] - sp['on_hand']}.",
                                sp["id"], needed=p["quantity"], on_hand=sp["on_hand"]))

    day = w["planned_day"]
    for hazard in w["hazards"]:
        kind = PERMIT_KINDS[hazard]
        needs = f"{hazard.capitalize()} needs a {kind}"
        found = [p for p in d["cmms_permits"].values() if p["work_order_id"] == wid and p["kind"] == kind]
        good = [p for p in found if day and p["status"] == "issued" and p["valid_from"] <= day <= p["valid_to"]]
        if good:
            p = good[0]
            rows.append(measure(f"permit {kind}", "MW-4", "issued",
                                f"{needs}: {p['id']} issued by {who(d, p['issued_by'])}, valid {long_date(p['valid_from'])} to "
                                f"{long_date(p['valid_to'])}, which holds the planned day {long_date(day)}.", p["id"],
                                issued=True))
        elif found:
            p = found[0]
            why = (f"{p['id']} is {p['status']}, not issued" if p["status"] != "issued" else
                   "no planned day is recorded for a permit to hold" if not day else
                   f"{p['id']} begins on {long_date(p['valid_from'])}, after the planned day {long_date(day)}"
                   if p["valid_from"] > day else
                   f"{p['id']} runs to {long_date(p['valid_to'])}, before the planned day {long_date(day)}")
            rows.append(measure(f"permit {kind}", "MW-4", "not issued", f"{needs}: {why}.", p["id"], issued=False))
        else:
            rows.append(measure(f"permit {kind}", "MW-4", "not issued", f"{needs}: none is held for {wid}.", wid,
                                issued=False))

    if a["isolation_points"]:
        rows.append(measure("isolation", "MW-5", "recorded", f"Isolation points of {a['id']}: {join(a['isolation_points'])}.",
                            a["id"], points=len(a["isolation_points"])))
    else:
        rows.append(measure("isolation", "MW-5", "cannot tell",
                            f"The CMMS records no isolation point for {a['id']}, so the isolation cannot be told.", a["id"],
                            points=0))

    marks = [r["standing"] for r in rows]
    if "short" in marks or "not issued" in marks:
        proposal = NOT_READY
    elif "cannot tell" in marks:
        proposal = ISOLATION
    elif "repeat" in marks:
        proposal = REPEAT
    else:
        proposal = READY
    set_for = w.get("scheduled")
    return {
        "headline": (f"{wid}: {w['title']} on {a['id']} {a['name']}, failure code {w['failure_code']}, raised by "
                     f"{who(d, w['raised_by'])} on {long_date(w['raised_on'])}, "
                     f"{f'planned for {long_date(day)}' if day else 'no planned day recorded'}; the fault as "
                     f"recorded: \"{w['fault_words']}\"; status {w['status']}"
                     f"{f', scheduled, technician ' + who(d, set_for['technician']) if set_for else ''}."),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The job is scheduled for {long_date(day)}, technician {who(d, set_for['technician'])}, by "
                    f"{who(d, set_for['by'])} on {long_date(set_for['on'])}." if set_for else
                    f"The maintenance planner {who(d, 'EMP-409')} decides when the job is scheduled and who does it."),
        "history_window_starts": long_date(start),
    }


def build(ctx: Ctx):
    app = make_subapp(ctx, key=KEY, title=TITLE, summary_line=LINE, description=(
        "The maintenance management system of the simulated manufacturer. It holds the assets with their work centre, "
        "criticality, safety-critical mark and isolation points; the spare parts with the quantity on hand; the permits to "
        "work with their kind, status and validity; and the maintenance work orders with their failure code, hazards, parts "
        "and planned day. For a work order one read gives its job pack with every rule worked out under "
        "added_by_the_company. The save is a draft. Three operations change a record in the name of a member of staff: a "
        "permit is issued, a work order is scheduled, a maintenance request is accepted or declined. Nothing here reserves a "
        "part."))
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/mw-rules", "get_mw_rules", "Get the job pack rules MW-1 to MW-6",
         "Read the rules of a maintenance job pack, MW-1 to MW-6, each with its id, title and words. It judges no work order.")
    def get_mw_rules():
        return listing(list(d().get("cmms_mw_rules", {}).values()), sentence="The job pack rules are MW-1 to MW-6.")

    @reg(app, "get", "/assets", "list_assets", "List the assets",
         "List the assets: id, name, work_centre_id, criticality (A, B, C), safety_critical (yes or no) and isolation_points. "
         "It reads only.")
    def list_assets():
        items = list(d().get("cmms_assets", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'asset')}.")

    @reg(app, "get", "/work-orders", "list_maintenance_work_orders", "List the maintenance work orders",
         "List the maintenance work orders as held: id, asset_id, title, failure_code, raised_on, planned_day, hazards, "
         "parts, status (open, closed), raised_by and fault_words. A work order raised from a maintenance request gives its "
         "priority and request_id as well, and a scheduled one gives, under scheduled, the technician, the planner's note, who "
         "scheduled it and the day. Saved job packs are not listed. It reads only.")
    def list_maintenance_work_orders():
        items = [{k: v for k, v in w.items() if k != "pack_drafts"} for w in d().get("cmms_work_orders", {}).values()]
        return listing(items, sentence=f"{plural(len(items), 'work order')}.")

    models = draft_models(
        "JobPack", MARKS, PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: asset; history; part SPR-5201; permit "
                   "isolation permit; isolation.",
        rule_example="MW-3", source_help="The record the fact comes from, by id: the asset, a spare part, a permit, the work order.",
        proposal_help="The first that applies: " + "; ".join(PROPOSALS) + ".",
        summary_help="The few lines of summary for the maintenance planner. May be left empty.")
    register_check(
        app, ctx, path="work-orders/{id}", param="work_order_id", param_help="The work order's id, for example MWO-5101.",
        kind="maintenance work order", holder="CMMS", lookup=lambda x: d().get("cmms_work_orders", {}).get(x),
        whole=lambda w: job_pack_of(d(), w), draft_field="pack_drafts", draft_label="job_packs", draft_path="job-packs",
        models=models,
        get_op=("get_maintenance_work_order", "Get one maintenance work order as held",
                "Read one maintenance work order as held: id, asset_id, title, failure_code, raised_on, planned_day, hazards "
                "(electrical isolation, hot work, work at height, confined space), parts (each a spare part and a quantity), "
                "status, raised_by and fault_words; priority and request_id when it was raised from a maintenance request; and, "
                "once it is scheduled, the technician and who scheduled it, under scheduled. Nothing is worked out here. Saved "
                "job packs are not part of this read: drafts_on_file only counts them. An id the CMMS does not hold answers 404 with the id written out."),
        case_op=("get_job_pack", "Get one maintenance work order with its job pack worked out",
                 "Read one maintenance work order whole, in one call. First the work order as held. Then, under "
                 "added_by_the_company: the headline sentence; check_rows: the asset (MW-1), the earlier maintenance work "
                 "orders with the same failure code on the asset in the 90 days before (MW-2; the MWH records of "
                 "list_work_order_history are not read here), each spare part against the quantity on hand (MW-3; exactly "
                 "the quantity needed is in stock), a permit for each hazard, issued and valid on the planned day (MW-4), and "
                 "the isolation points (MW-5), each with the rule, a standing, a sentence, a source and the facts; "
                 "standing_by_row; proposal_the_rules_give; and the sentence on who decides. It schedules nothing. An id the "
                 "CMMS does not hold answers 404 with the id written out."),
        list_op=("list_job_packs", "List the job packs saved on a work order",
                 "Read every job pack saved on one maintenance work order, oldest first, each with its version number, who "
                 "wrote it and when, its rows, its proposal and its summary. With none saved the list is empty and a sentence "
                 "says so."),
        save_op=("save_job_pack", "Save a job pack for the maintenance planner (draft)",
                 "Save the job pack of one maintenance work order: one row for each row the system gives, each with what the "
                 "records show, the rule, the source and a mark (" + ", ".join(MARKS) + "), then the proposal and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It "
                 "changes nothing else: the job is not scheduled, no permit is issued and no part is reserved. Refused with "
                 "422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="The job is not scheduled, no permit was issued and no part was reserved.")
    for part in PARTS:
        part.register(app, ctx)
    return app
