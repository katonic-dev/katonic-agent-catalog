"""CMMS, the repeat failures of a reliability review scope (Repeat Failure Asset Review), against the rules RF-1 to RF-5.
Registered on the CMMS app by cmms.build.

For a review scope the system works out, from the corrective work orders of the 12 months up to the company date on the
assets of its lines, one row for each asset and failure code with its failures, the average days between them, the
downtime and the cost, and one row for each asset with work orders that carry no failure code, each with a standing in the
words of the marks, and the proposal the rules give. Nothing here proposes a fix or raises a work order.
"""

from __future__ import annotations

from datetime import date
from fractions import Fraction

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, figure, measure, plural, register_check
from .cmms_pm import line_of_asset

RF_MARKS = ("repeat", "below the count", "cannot tell", "none")
RF_REPEAT = "for the maintenance planner, assets with repeat failures to review"
RF_UNTOLD = "for the maintenance planner, cannot tell: records missing"
RF_NONE = "for the maintenance planner, no repeat failure in the 12 months"
RF_PROPOSALS = (RF_REPEAT, RF_UNTOLD, RF_NONE)
REPEAT_COUNT = 3


def year_before(today: str) -> str:
    t = date.fromisoformat(today)
    try:
        return t.replace(year=t.year - 1).isoformat()
    except ValueError:  # 29 February
        return t.replace(year=t.year - 1, day=28).isoformat()


def failures_of(d: dict, scope: dict, today: str) -> dict:
    start = year_before(today)
    assets = d.get("cmms_assets", {})
    mine = [w for w in d.get("cmms_wo_history", {}).values() if w["asset_id"] in assets
            and line_of_asset(d, assets[w["asset_id"]]) in scope["line_ids"] and w["failed_on"] <= today]
    counted = sorted((w for w in mine if w["failed_on"] >= start), key=lambda w: (w["failed_on"], w["id"]))
    earlier = sorted((w for w in mine if w["failed_on"] < start), key=lambda w: (w["failed_on"], w["id"]))
    rows: list[dict] = []
    groups: dict = {}
    for w in counted:
        groups.setdefault((w["asset_id"], w.get("failure_code")), []).append(w)
    for (aid, code), ws in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1] or "")):
        a = assets[aid]
        listed = ", ".join(f"{w['id']} {long_date(w['failed_on'])}" for w in ws)
        if not code:
            rows.append(measure(f"asset {aid} uncoded", "RF-4", "cannot tell",
                                f"{aid} {a['name']}: {listed} {'carries' if len(ws) == 1 else 'carry'} no failure code, so "
                                f"its repeats cannot be told from {'it' if len(ws) == 1 else 'them'}.", ws[-1]["id"],
                                count=len(ws), coded=False, work_orders=[w["id"] for w in ws]))
            continue
        n = len(ws)
        days = [(date.fromisoformat(b["failed_on"]) - date.fromisoformat(a_["failed_on"])).days for a_, b in zip(ws, ws[1:])]
        mean = round(sum(days) / len(days), 1) if days else None
        downtime = sum(Fraction(w["downtime_hours"]) for w in ws)
        cost = sum(Fraction(w["cost"]) for w in ws)
        standing = "repeat" if n >= REPEAT_COUNT else "below the count"
        apart = f", on average {figure(mean)} days apart" if mean is not None else ""
        s = (f"{aid} {a['name']}, {code}: {plural(n, 'failure')} in the 12 months ({listed}){apart}; downtime "
             f"{figure(float(downtime))} hours; cost {ws[0]['currency']} {float(cost):.2f}"
             + ("." if standing == "repeat" else f"; under the count of {REPEAT_COUNT}."))
        rows.append(measure(f"asset {aid} {code}", "RF-2", standing, s, ws[-1]["id"], count=n, coded=True,
                            count_set=REPEAT_COUNT, mean_days_between=mean, downtime_hours=float(downtime),
                            cost=f"{float(cost):.2f}", work_orders=[w["id"] for w in ws]))
    if not counted:
        rows.append(measure("work orders", "RF-1", "none",
                            f"No corrective work order on the scope's assets failed from {long_date(start)} to "
                            f"{long_date(today)}.", scope["id"], count=0))
    marks = [x["standing"] for x in rows]
    proposal = RF_REPEAT if "repeat" in marks else RF_UNTOLD if "cannot tell" in marks else RF_NONE
    not_counted = (f"; not counted, before {long_date(start)}: " + ", ".join(w["id"] for w in earlier)) if earlier else ""
    return {
        "company_date": today,
        "window_from": start,
        "headline": (f"{scope['id']} {scope['name']}: {plural(len(counted), 'corrective work order')} from "
                     f"{long_date(start)} to {long_date(today)}{not_counted}; {plural(marks.count('repeat'), 'repeat failure')}."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The maintenance planner {who(d, scope['planner_id'])} reviews the repeat failures; the list proposes no "
                    f"fix."),
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.plant_today.isoformat()

    @reg(app, "get", "/rf-rules", "get_repeat_failure_rules", "Get the repeat failure rules RF-1 to RF-5",
         "Read the rules of a repeat failure review, RF-1 to RF-5, each with its id, title and words: the 12 months, repeat "
         "failures, time between failures and cost, work orders with no failure code and the proposal. It judges no asset.")
    def get_repeat_failure_rules():
        return listing(list(d().get("cmms_rf_rules", {}).values()), sentence="The repeat failure rules are RF-1 to RF-5.")

    @reg(app, "get", "/work-order-history", "list_work_order_history", "List the history of corrective work orders",
         "List the closed corrective work orders of the history as held: id, asset_id, failure_code, failed_on, "
         "downtime_hours, cost, currency, words and status. It reads only.")
    def list_work_order_history():
        items = list(d().get("cmms_wo_history", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'work order')} in the history.")

    models = draft_models(
        "RepeatFailures", RF_MARKS, RF_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: asset AST-0000 BELT-WORN; asset AST-0000 "
                   "uncoded.",
        rule_example="RF-2", source_help="The record the fact comes from, by id: the latest work order of the group.",
        proposal_help="The first that applies: " + "; ".join(RF_PROPOSALS) + ".",
        summary_help="The few lines of summary for the maintenance planner. May be left empty.")
    register_check(
        app, ctx, path="reliability-scopes/{id}", param="scope_id",
        param_help="The reliability review scope's id, for example RFR-8601.",
        kind="reliability review scope", holder="CMMS", lookup=lambda x: d().get("cmms_rf_scopes", {}).get(x),
        whole=lambda s: failures_of(d(), s, today()), draft_field="review_drafts", draft_label="repeat_failure_reviews",
        draft_path="repeat-failure-reviews", models=models,
        get_op=("get_reliability_scope", "Get one reliability review scope as held",
                "Read one reliability review scope as held: id, name, plant_id, line_ids and planner_id. Nothing is worked "
                "out here. Saved reviews are not part of this read: drafts_on_file only counts them. An id the CMMS does "
                "not hold answers 404 with the id written out."),
        case_op=("get_repeat_failure_review", "Get one reliability review scope with its repeat failures worked out",
                 "Read one reliability review scope whole, in one call. First the scope as held. Then, under "
                 "added_by_the_company: the company date and the first day of the 12 months; the headline sentence, which "
                 "names the work orders before the 12 months as not counted; check_rows: each asset and failure code with "
                 "its failures, the average days between them, the downtime and the cost (RF-2, RF-3), and each asset with "
                 "work orders that carry no failure code (RF-4), each with the rule, a standing, a sentence, a source and "
                 "the facts; standing_by_row; proposal_the_rules_give; and the sentence on who decides. It proposes no "
                 "fix. An id the CMMS does not hold answers 404 with the id written out."),
        list_op=("list_repeat_failure_reviews", "List the reviews saved on a reliability review scope",
                 "Read every review saved on one scope, oldest first, each with its version number, who wrote it and when, "
                 "its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_repeat_failure_review", "Save a repeat failure review for the maintenance planner (draft)",
                 "Save the review of one scope: one row for each row the system gives, each with what the records show, "
                 "the rule, the source and a mark (" + ", ".join(RF_MARKS) + "), then the proposal and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. "
                 "It changes nothing else: no fix is proposed and no work order is raised. Refused with 422, and nothing "
                 "saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="No fix is proposed and no work order is raised.")
