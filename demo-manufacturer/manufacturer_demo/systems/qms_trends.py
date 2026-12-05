"""QMS, the warranty failure trend of a finished item (Warranty Failure Trend Report), against the rules WT-1 to WT-5.
Registered on the QMS app by qms.build.

For a warranty trend scope the system works out, from the warranty claims of the six months up to the company date on
the scope's finished item, one row for each failed component with its claims and their months in service against the
scope's component threshold, one row for each build lot with its claim rate against the units built, and one row for the
claims with no failed component recorded, each with a standing in the words of the marks, and the proposal the rules
give. Nothing here accepts or rejects a claim.
"""

from __future__ import annotations

from datetime import date
from fractions import Fraction

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, measure, one_place, plural, register_check

WT_MARKS = ("over threshold", "under threshold", "cannot tell", "none")
WT_OVER = "for the quality manager, components or lots over threshold to review"
WT_UNTOLD = "for the quality manager, cannot tell: records missing"
WT_NONE = "for the quality manager, nothing over threshold in the six months"
WT_PROPOSALS = (WT_OVER, WT_UNTOLD, WT_NONE)
LOT_RATE = Fraction(2, 100)


def six_months_before(today: str) -> str:
    t = date.fromisoformat(today)
    month, year = t.month - 6, t.year
    if month < 1:
        month, year = month + 12, year - 1
    for day in (t.day, 30, 29, 28):
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            continue
    raise ValueError(today)


def months_in_service(commissioned: str, failed: str) -> int:
    c, f = date.fromisoformat(commissioned), date.fromisoformat(failed)
    return (f.year - c.year) * 12 + f.month - c.month - (1 if f.day < c.day else 0)


def _span(ws: list) -> str:
    ms = sorted(w["months"] for w in ws)
    return f"{ms[0]} months in service" if ms[0] == ms[-1] else f"{ms[0]} to {ms[-1]} months in service"


def trend_of(d: dict, scope: dict, today: str) -> dict:
    start = six_months_before(today)
    mine = [dict(w, months=months_in_service(w["commissioned_on"], w["failed_on"]))
            for w in d.get("qms_warranty_history", {}).values() if w["item_id"] == scope["item_id"] and w["failed_on"] <= today]
    counted = sorted((w for w in mine if w["failed_on"] >= start), key=lambda w: (w["failed_on"], w["id"]))
    earlier = sorted((w for w in mine if w["failed_on"] < start), key=lambda w: w["id"])
    rows: list[dict] = []
    th = scope["component_threshold"]
    by_component: dict = {}
    for w in counted:
        by_component.setdefault(w["component_id"], []).append(w)
    for comp in sorted(c for c in by_component if c):
        ws = by_component[comp]
        n = len(ws)
        standing = "over threshold" if n >= th else "under threshold"
        listed = ", ".join(f"{w['id']} {long_date(w['failed_on'])}" for w in ws)
        rows.append(measure(f"component {comp}", "WT-2", standing,
                            f"{who(d, comp)}: {plural(n, 'claim')} in the six months ({listed}), at {_span(ws)}; "
                            + (f"at or over the threshold of {th}." if standing == "over threshold" else f"under the threshold of {th}."),
                            ws[-1]["id"], count=n, threshold=th, months=[w["months"] for w in ws], claims=[w["id"] for w in ws],
                            recorded=True))
    if None in by_component:
        ws = by_component[None]
        rows.append(measure("component not recorded", "WT-4", "cannot tell",
                            f"{', '.join(w['id'] for w in ws)} {'has' if len(ws) == 1 else 'have'} no failed component "
                            f"recorded, so {'it cannot' if len(ws) == 1 else 'they cannot'} be counted by component.",
                            ws[-1]["id"], count=len(ws), recorded=False, claims=[w["id"] for w in ws]))
    built = {x["lot"]: x["units_built"] for x in scope["lots"]}
    by_lot: dict = {}
    for w in counted:
        by_lot.setdefault(w["build_lot"], []).append(w)
    for lot in sorted(by_lot):
        ws = by_lot[lot]
        n = len(ws)
        if lot not in built:
            rows.append(measure(f"lot {lot}", "WT-3", "cannot tell",
                                f"{lot}: {plural(n, 'claim')} ({', '.join(w['id'] for w in ws)}), and the scope holds no units "
                                f"built for the lot, so its claim rate cannot be told.", ws[-1]["id"], count=n,
                                units_built=None))
            continue
        rate = Fraction(n, built[lot])
        standing = "over threshold" if rate >= LOT_RATE else "under threshold"
        pct = f"{one_place(float(rate * 100)):.1f}"
        rows.append(measure(f"lot {lot}", "WT-3", standing,
                            f"{lot}: {plural(n, 'claim')} of {built[lot]} units built ({', '.join(w['id'] for w in ws)}), a "
                            f"claim rate of {pct} per cent at {_span(ws)}; "
                            + ("at or over 2 per cent." if standing == "over threshold" else "under 2 per cent."),
                            ws[-1]["id"], count=n, units_built=built[lot], rate_percent=float(pct)))
    if not counted:
        rows.append(measure("claims", "WT-1", "none", f"No warranty claim on {scope['item_id']} failed from "
                                                      f"{long_date(start)} to {long_date(today)}.", scope["id"], count=0))
    marks = [x["standing"] for x in rows]
    proposal = WT_OVER if "over threshold" in marks else WT_UNTOLD if "cannot tell" in marks else WT_NONE
    not_counted = (f"; not counted, before {long_date(start)}: " + ", ".join(w["id"] for w in earlier)) if earlier else ""
    return {
        "company_date": today,
        "window_from": start,
        "headline": (f"{scope['id']} {scope['name']}: {plural(len(counted), 'warranty claim')} from {long_date(start)} to "
                     f"{long_date(today)}{not_counted}; {plural(marks.count('over threshold'), 'row')} over threshold."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The quality manager {who(d, scope['manager_id'])} reviews the trend; the report accepts or rejects no "
                    "claim."),
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.plant_today.isoformat()

    @reg(app, "get", "/wt-rules", "get_warranty_trend_rules", "Get the warranty trend rules WT-1 to WT-5",
         "Read the rules of a warranty failure trend report, WT-1 to WT-5, each with its id, title and words: the six "
         "months, components, build lots, months in service and the proposal. It judges no claim.")
    def get_warranty_trend_rules():
        return listing(list(d().get("qms_wt_rules", {}).values()), sentence="The warranty trend rules are WT-1 to WT-5.")

    @reg(app, "get", "/warranty-history", "list_warranty_history", "List the history of warranty claims",
         "List the warranty claims of the history as held: id, item_id, component_id, build_lot, commissioned_on, "
         "failed_on and status. It reads only.")
    def list_warranty_history():
        items = list(d().get("qms_warranty_history", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'claim')} in the history.")

    models = draft_models(
        "WarrantyTrend", WT_MARKS, WT_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: component ITM-0000; component not "
                   "recorded; lot LOT-00000.",
        rule_example="WT-2", source_help="The record the fact comes from, by id: the latest claim of the row.",
        proposal_help="The first that applies: " + "; ".join(WT_PROPOSALS) + ".",
        summary_help="The few lines of summary for the quality manager. May be left empty.")
    register_check(
        app, ctx, path="warranty-scopes/{id}", param="scope_id",
        param_help="The warranty trend scope's id, for example WFT-8801.",
        kind="warranty trend scope", holder="QMS", lookup=lambda x: d().get("qms_wt_scopes", {}).get(x),
        whole=lambda s: trend_of(d(), s, today()), draft_field="trend_drafts", draft_label="warranty_trend_reports",
        draft_path="warranty-trend-reports", models=models,
        get_op=("get_warranty_scope", "Get one warranty trend scope as held",
                "Read one warranty trend scope as held: id, name, item_id, component_threshold, lots with the units built "
                "in each, and manager_id. Nothing is worked out here. Saved reports are not part of this read: "
                "drafts_on_file only counts them. An id the QMS does not hold answers 404 with the id written out."),
        case_op=("get_warranty_trend_report", "Get one warranty trend scope with its trend worked out",
                 "Read one warranty trend scope whole, in one call. First the scope as held. Then, under "
                 "added_by_the_company: the company date and the first day of the six months; the headline sentence, "
                 "which names the claims before the six months as not counted; check_rows: each failed component with its "
                 "claims and their months in service against the component threshold (WT-2), the claims with no failed "
                 "component recorded (WT-4), and each build lot with its claim rate against the units built (WT-3), each "
                 "with the rule, a standing, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; "
                 "and the sentence on who decides. It accepts or rejects no claim. An id the QMS does not hold answers 404 "
                 "with the id written out."),
        list_op=("list_warranty_trend_reports", "List the reports saved on a warranty trend scope",
                 "Read every report saved on one scope, oldest first, each with its version number, who wrote it and when, "
                 "its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_warranty_trend_report", "Save a warranty trend report for the quality manager (draft)",
                 "Save the report of one scope: one row for each row the system gives, each with what the records show, "
                 "the rule, the source and a mark (" + ", ".join(WT_MARKS) + "), then the proposal and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. "
                 "It changes nothing else: no claim is accepted or rejected. Refused with 422, and nothing saved, when a "
                 "mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="No claim is accepted or rejected.")
