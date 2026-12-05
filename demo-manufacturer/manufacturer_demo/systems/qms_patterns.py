"""QMS, the repeat non-conformance patterns of a quality review area (Repeat Non-Conformance Pattern List), against the
rules RN-1 to RN-5. Registered on the QMS app by qms.build.

For a quality review area the system works out, from the non-conformance reports raised at its work centres in the 90 days up to
the company date, one row for each specification, each work centre and each supplier the reports name, each with its count
against the count the rules set and a standing in the words of the marks, and the proposal the rules give. Nothing here
opens a corrective action or names a cause.
"""

from __future__ import annotations

from datetime import date, timedelta

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, measure, plural, register_check

RN_MARKS = ("pattern", "below the count", "cannot tell", "none")
RN_PROPOSE = "for the quality manager, corrective actions to propose: patterns over the count"
RN_UNTOLD = "for the quality manager, cannot tell: records missing"
RN_NONE = "for the quality manager, no pattern over the counts"
RN_PROPOSALS = (RN_PROPOSE, RN_UNTOLD, RN_NONE)
WINDOW_DAYS = 90
COUNTS = {"characteristic": ("RN-2", 3), "work centre": ("RN-3", 4), "supplier": ("RN-4", 3)}


def group_row(kind: str, key: str, reports: list[dict], label: str, **extra) -> dict:
    rule, count = COUNTS[kind]
    reports = sorted(reports, key=lambda r: (r["raised_on"], r["id"]))
    n = len(reports)
    standing = "pattern" if n >= count else "below the count"
    listed = ", ".join(f"{r['id']} raised {long_date(r['raised_on'])}" for r in reports)
    tail = f"at or over the count of {count}." if standing == "pattern" else f"under the count of {count}."
    s = f"{label}: {plural(n, 'report')} in the {WINDOW_DAYS} days ({listed}), {tail}"
    return measure(f"{kind} {key}", rule, standing, s, reports[-1]["id"], count=n, count_set=count,
                   reports=[r["id"] for r in reports], **extra)


def patterns_of(d: dict, area: dict, today: str) -> dict:
    start = (date.fromisoformat(today) - timedelta(days=WINDOW_DAYS)).isoformat()
    at_works = [r for r in d.get("qms_ncrs", {}).values()
                if r.get("work_centre_id") in area["work_centre_ids"] and r["raised_on"] <= today]
    counted = [r for r in at_works if r["raised_on"] >= start]
    earlier = sorted((r for r in at_works if r["raised_on"] < start), key=lambda r: (r["raised_on"], r["id"]))
    specs = d.get("qms_specifications", {})
    rows: list[dict] = []
    by_spec: dict = {}
    for r in counted:
        by_spec.setdefault(r["specification_id"], []).append(r)
    for sid in sorted(by_spec):
        spec = specs.get(sid)
        group = sorted(by_spec[sid], key=lambda r: (r["raised_on"], r["id"]))
        if spec is None:
            ids = ", ".join(r["id"] for r in group)
            verb = "names" if len(group) == 1 else "name"
            rows.append(measure(f"characteristic {sid}", "RN-2", "cannot tell",
                                f"{ids} {verb} the specification {sid}, which the QMS does not hold, so the characteristic "
                                f"cannot be told.", group[-1]["id"], count=len(group),
                                count_set=COUNTS["characteristic"][1], reports=[r["id"] for r in group], held=False))
            continue
        label = f"{sid} {spec['characteristic']} of {who(d, spec['item_id'])}"
        rows.append(group_row("characteristic", sid, group, label, held=True))
    by_wc: dict = {}
    for r in counted:
        by_wc.setdefault(r["work_centre_id"], []).append(r)
    for wc in sorted(by_wc):
        rows.append(group_row("work centre", wc, by_wc[wc], who(d, wc)))
    by_sup: dict = {}
    for r in counted:
        if r.get("supplier_id"):
            by_sup.setdefault(r["supplier_id"], []).append(r)
    for sup in sorted(by_sup):
        rows.append(group_row("supplier", sup, by_sup[sup], who(d, sup)))
    if not counted:
        rows.append(measure("reports", "RN-1", "none",
                            f"No non-conformance report was raised at {', '.join(who(d, w) for w in area['work_centre_ids'])} "
                            f"from {long_date(start)} to {long_date(today)}.", area["id"], count=0))
    marks = [x["standing"] for x in rows]
    proposal = RN_PROPOSE if "pattern" in marks else RN_UNTOLD if "cannot tell" in marks else RN_NONE
    not_counted = ""
    if earlier:
        not_counted = f"; not counted, raised before {long_date(start)}: " + ", ".join(r["id"] for r in earlier)
    return {
        "company_date": today,
        "window_from": start,
        "headline": (f"{area['id']} {area['name']}, {who(d, area['plant_id'])}: {plural(len(counted), 'report')} raised from "
                     f"{long_date(start)} to {long_date(today)} counted{not_counted}; "
                     f"{plural(marks.count('pattern'), 'pattern')} over the count."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The quality manager {who(d, area['quality_manager_id'])} opens any corrective action; the list opens "
                    f"none and names no cause."),
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.plant_today.isoformat()

    @reg(app, "get", "/rn-rules", "get_pattern_rules", "Get the repeat non-conformance pattern rules RN-1 to RN-5",
         "Read the rules of a repeat non-conformance pattern list, RN-1 to RN-5, each with its id, title and words: the "
         "window, the counts by characteristic, by work centre and by supplier, and the proposal. It judges no report.")
    def get_pattern_rules():
        return listing(list(d().get("qms_rn_rules", {}).values()), sentence="The pattern rules are RN-1 to RN-5.")

    @reg(app, "get", "/review-areas", "list_review_areas", "List the quality review areas",
         "List the quality review areas as held: id, name, plant_id, work_centre_ids and quality_manager_id. Saved pattern "
         "lists are not listed. It reads only.")
    def list_review_areas():
        items = [{k: v for k, v in x.items() if k != "pattern_drafts"} for x in d().get("qms_review_areas", {}).values()]
        return listing(items, sentence=f"{plural(len(items), 'quality review area')}.")

    models = draft_models(
        "PatternList", RN_MARKS, RN_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: characteristic SPC-0000; work centre WC-000; "
                   "supplier SUP-0000.",
        rule_example="RN-2", source_help="The record the fact comes from, by id: the latest report of the group.",
        proposal_help="The first that applies: " + "; ".join(RN_PROPOSALS) + ".",
        summary_help="The few lines of summary for the quality manager. May be left empty.")
    register_check(
        app, ctx, path="review-areas/{id}", param="area_id", param_help="The quality review area's id, for example QRA-7801.",
        kind="quality review area", holder="QMS", lookup=lambda x: d().get("qms_review_areas", {}).get(x),
        whole=lambda a: patterns_of(d(), a, today()), draft_field="pattern_drafts", draft_label="pattern_lists",
        draft_path="pattern-lists", models=models,
        get_op=("get_review_area", "Get one quality review area as held",
                "Read one quality review area as held: id, name, plant_id, work_centre_ids and quality_manager_id. Nothing is "
                "worked out here. Saved pattern lists are not part of this read: drafts_on_file only counts them. An id the QMS does "
                "not hold answers 404 with the id written out."),
        case_op=("get_pattern_list", "Get one quality review area with its repeat patterns worked out",
                 "Read one quality review area whole, in one call. First the area as held. Then, under "
                 "added_by_the_company: the company date and the first day of the 90-day window; the headline sentence, "
                 "which names the reports raised before the window as not counted; check_rows: each specification (RN-2), "
                 "each work centre (RN-3) and each supplier (RN-4) the reports in the window name, with its count, the "
                 "count the rules set and its reports, each with the rule, a standing, a sentence, a source and the facts; "
                 "standing_by_row; proposal_the_rules_give; and the sentence on who decides. It opens nothing. An id the "
                 "QMS does not hold answers 404 with the id written out."),
        list_op=("list_pattern_lists", "List the pattern lists saved on a quality review area",
                 "Read every pattern list saved on one quality review area, oldest first, each with its version number, "
                 "who wrote it and when, its rows, its proposal and its summary. With none saved the list is empty and a "
                 "sentence says so."),
        save_op=("save_pattern_list", "Save a repeat non-conformance pattern list for the quality manager (draft)",
                 "Save the pattern list of one quality review area: one row for each row the system gives, each with what "
                 "the records show, the rule, the source and a mark (" + ", ".join(RN_MARKS) + "), then the proposal and "
                 "an optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier "
                 "versions kept. It changes nothing else: no corrective action is opened and no cause is named. Refused "
                 "with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is "
                 "sent."),
        saved_sentence="No corrective action is opened and no cause is named.")
