"""CMMS, the maintenance requests (Maintenance Request Review), against the rules MX-1 to MX-6. Registered on the CMMS app
by cmms.build.

For a new maintenance request the system works out, from the request, the asset, the open requests and work orders on
the same asset and the asset's history, one row for the asset, each detail, the possible duplicates, the history and the
proposed priority, each with a standing in the words of the marks, and the proposal the rules give. Nothing in this module
accepts a request or raises a work order: the planner's decision is in cmms_decisions.py.
"""

from __future__ import annotations

from datetime import date, timedelta

from ..common import Ctx, listing, reg
from ..seed_cmms_requests import HISTORY_DAYS, IMPACTS
from ..seed_common import long_date
from ..seed_erp import name_of, who
from .checks import draft_models, join, measure, plural, register_check

MX_MARKS = ("recorded", "missing", "cannot tell", "possible duplicate", "no duplicate", "priority 1", "priority 2",
            "priority 3")
MX_DUPLICATE = "for the maintenance planner, check the possible duplicate first"
MX_MISSING = "for the maintenance planner, details missing: ask the requester"
MX_READY = "for the maintenance planner, ready to accept at the proposed priority"
MX_PROPOSALS = (MX_DUPLICATE, MX_MISSING, MX_READY)


def priority_of(criticality, impact, safety) -> str:
    """MX-5: the proposed priority from the safety concern, the production impact and the asset's criticality."""
    if safety is True:
        return "priority 1"
    if impact not in IMPACTS or criticality is None:
        return "cannot tell"
    if impact == "line stopped":
        return "priority 1" if criticality == "A" else "priority 2"
    if impact == "running reduced" and criticality == "A":
        return "priority 2"
    return "priority 3"


def request_review_of(d: dict, r: dict) -> dict:
    rows: list[dict] = []
    rid = r["id"]
    a = d.get("cmms_assets", {}).get(r["asset_id"] or "")
    if a:
        rows.append(measure("asset", "MX-1", "recorded",
                            f"{a['id']} {a['name']} at {a['work_centre_id']} {name_of(d, a['work_centre_id'])}: criticality "
                            f"{a['criticality']}, {'safety-critical' if a['safety_critical'] else 'not safety-critical'}.",
                            a["id"], criticality=a["criticality"]))
    else:
        named = f"names {r['asset_id']}, which the CMMS does not hold" if r["asset_id"] else "names no asset"
        rows.append(measure("asset", "MX-1", "cannot tell", f"The request {named}, so the asset cannot be told.", rid,
                            criticality=None))

    symptom = (r.get("symptom") or "").strip()
    rows.append(measure("detail symptom", "MX-2", "recorded" if symptom else "missing",
                        f"Symptom as the requester wrote it: \"{symptom}\"" if symptom else "No symptom is recorded.", rid,
                        recorded=bool(symptom)))
    impact = r.get("production_impact")
    rows.append(measure("detail production impact", "MX-2", "recorded" if impact in IMPACTS else "missing",
                        f"Production impact recorded: {impact}." if impact in IMPACTS else "No production impact is recorded.",
                        rid, recorded=impact in IMPACTS))
    safety = r.get("safety_concern")
    rows.append(measure("detail safety concern", "MX-2", "recorded" if safety in (True, False) else "missing",
                        ("Safety concern recorded: yes." if safety is True else "Safety concern recorded: no.")
                        if safety in (True, False) else "Whether there is a safety concern is not recorded.", rid,
                        recorded=safety in (True, False)))

    if a:
        mine = [w for w in d.get("cmms_work_orders", {}).values()  # the work order this request led to is not one of its own
                if w["asset_id"] == a["id"] and w.get("request_id") != rid]  # duplicates, and not its history
        wos = sorted((w for w in mine if w["status"] == "open"), key=lambda w: w["id"])
        rqs = sorted((x for x in d.get("cmms_requests", {}).values()
                      if x["id"] != rid and x["asset_id"] == a["id"] and x["status"] == "new"), key=lambda x: x["id"])
        found = [f"open work order {w['id']} raised {long_date(w['raised_on'])}, \"{w['title']}\"" for w in wos] + \
                [f"request {x['id']} raised {long_date(x['raised_on'])}, \"{x['symptom'].rstrip('.')}\"" for x in rqs]
        if found:
            rows.append(measure("duplicates", "MX-3", "possible duplicate",
                                f"{plural(len(found), 'possible duplicate')} on {a['id']}: {'; '.join(found)}.", a["id"],
                                ids=[w["id"] for w in wos] + [x["id"] for x in rqs]))
        else:
            rows.append(measure("duplicates", "MX-3", "no duplicate",
                                f"No open work order and no other open request on {a['id']}.", a["id"], ids=[]))
        start = (date.fromisoformat(r["raised_on"]) - timedelta(days=HISTORY_DAYS)).isoformat()
        past = sorted((w for w in mine if start <= w["raised_on"] <= r["raised_on"]), key=lambda w: w["raised_on"])
        words = join(f"{w['id']} {long_date(w['raised_on'])} {w['failure_code']}" for w in past)
        rows.append(measure("history", "MX-4", "recorded",
                            (f"{plural(len(past), 'maintenance work order')} on {a['id']} raised from {long_date(start)}: {words}." if past
                             else f"No maintenance work order on {a['id']} raised from {long_date(start)}."), a["id"], count=len(past)))
    else:
        rows.append(measure("duplicates", "MX-3", "cannot tell", "Without an asset, duplicates cannot be told.", rid, ids=None))
        rows.append(measure("history", "MX-4", "cannot tell", "Without an asset, the history cannot be told.", rid, count=None))

    criticality = a["criticality"] if a else None
    pr = priority_of(criticality, impact, safety)
    if pr == "cannot tell":
        s = "The priority cannot be told: " + ("the production impact is not recorded." if impact not in IMPACTS
                                               else "the asset's criticality is not known.")
    elif safety is True:
        s = f"{pr.capitalize()}: a safety concern is recorded."
    else:
        s = f"{pr.capitalize()}: production impact {impact} on an asset of criticality {criticality}."
    rows.append(measure("priority", "MX-5", pr, s, a["id"] if a else rid, criticality=criticality, impact=impact,
                        safety=safety))

    marks = [x["standing"] for x in rows]
    proposal = (MX_DUPLICATE if "possible duplicate" in marks else
                MX_MISSING if ("missing" in marks or "cannot tell" in marks) else MX_READY)
    decided = r.get("decision")
    outcome = "" if not decided else (
        f", as work order {decided['work_order_id']}" if decided["decision"] == "accept" else
        f", as a duplicate of {decided['duplicate_of']}" if decided["duplicate_of"] else f": \"{decided['reason']}\"")
    at = f" at priority {decided['priority']}" if decided and decided["decision"] == "accept" else ""
    asset_words = f"{a['id']} {a['name']}" if a else "no asset held"
    return {
        "headline": (f"{rid}: raised by {who(d, r['raised_by'])} on {long_date(r['raised_on'])} on {asset_words}; status "
                     f"{r['status']}{outcome}."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The request is {r['status']}{at}, by {who(d, decided['by'])} on {long_date(decided['on'])}." if decided else
                    f"The maintenance planner {who(d, 'EMP-409')} accepts or declines the request and sets its priority."),
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/mx-rules", "get_request_rules", "Get the maintenance request rules MX-1 to MX-6",
         "Read the rules of a review of a maintenance request, MX-1 to MX-6, each with its id, title and words: the asset, "
         "the details, possible duplicates, history, the proposed priority and the proposal. It judges no request.")
    def get_request_rules():
        return listing(list(d().get("cmms_mx_rules", {}).values()), sentence="The request rules are MX-1 to MX-6.")

    @reg(app, "get", "/requests", "list_maintenance_requests", "List the maintenance requests",
         "List the maintenance requests as held: id, asset_id, raised_on, raised_by, symptom, production_impact, "
         "safety_concern and status (new, accepted, declined); a decided request gives its decision as well. Saved reviews are "
         "not listed. It reads only.")
    def list_maintenance_requests():
        items = [{k: v for k, v in x.items() if k != "review_drafts"} for x in d().get("cmms_requests", {}).values()]
        return listing(items, sentence=f"{plural(len(items), 'maintenance request')}.")

    models = draft_models(
        "RequestReview", MX_MARKS, MX_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: asset; detail symptom; duplicates; history; "
                   "priority.",
        rule_example="MX-3", source_help="The record the fact comes from, by id: the asset or the request.",
        proposal_help="The first that applies: " + "; ".join(MX_PROPOSALS) + ".",
        summary_help="The few lines of summary for the maintenance planner. May be left empty.")
    register_check(
        app, ctx, path="requests/{id}", param="request_id", param_help="The maintenance request's id, for example MNR-5401.",
        kind="maintenance request", holder="CMMS", lookup=lambda x: d().get("cmms_requests", {}).get(x),
        whole=lambda r: request_review_of(d(), r), draft_field="review_drafts", draft_label="request_reviews",
        draft_path="request-reviews", models=models,
        get_op=("get_maintenance_request", "Get one maintenance request as held",
                "Read one maintenance request as held: id, asset_id, raised_on, raised_by, symptom, production_impact (line "
                "stopped, running reduced, none), safety_concern and status, and the planner's decision once there is one. "
                "Nothing is worked out here. Saved reviews are not part of this read: drafts_on_file only counts them. An id "
                "the CMMS does not hold answers 404 with the id written out."),
        case_op=("get_request_review", "Get one maintenance request with its review worked out",
                 "Read one maintenance request whole, in one call. First the request as held. Then, under "
                 "added_by_the_company: the headline sentence; check_rows: the asset with its criticality (MX-1), each of "
                 "the three details (MX-2), the open work orders and requests on the same asset as possible duplicates "
                 "(MX-3), the maintenance work orders on the asset in the 365 days before (MX-4; the MWH records of "
                 "list_work_order_history are not read here) and the proposed priority (MX-5), each "
                 "with the rule, a standing, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; "
                 "and the sentence on who decides. It accepts nothing. An id the CMMS does not hold answers 404 with the id "
                 "written out."),
        list_op=("list_request_reviews", "List the reviews saved on a maintenance request",
                 "Read every review saved on one maintenance request, oldest first, each with its version number, who wrote "
                 "it and when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says "
                 "so."),
        save_op=("save_request_review", "Save a maintenance request review for the maintenance planner (draft)",
                 "Save the review of one maintenance request: one row for each row the system gives, each with what the "
                 "records show, the rule, the source and a mark (" + ", ".join(MX_MARKS) + "), then the proposal and an "
                 "optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions "
                 "kept. It changes nothing else: the request is not accepted and no work order is raised. Refused with 422, "
                 "and nothing saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="The request is not accepted and no work order was raised.")
