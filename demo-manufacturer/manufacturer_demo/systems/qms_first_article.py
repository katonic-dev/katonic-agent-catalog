"""QMS, the first article reports of new and changed parts (First Article Inspection Check), against the rules FA-1 to
FA-5. Registered on the QMS app by qms.build.

For a first article report the system works out, from the drawing it names, the values measured and the gauges they were
taken with, one row for the drawing revision and one for each ballooned characteristic of the drawing, each with a
standing in the words of the marks, and the proposal the rules give. Nothing here accepts or rejects a first article.
"""

from __future__ import annotations

from decimal import Decimal

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, measure, plural, register_check

FA_MARKS = ("revision checked", "wrong revision", "in tolerance", "out of tolerance", "not measured", "cannot tell")
FA_REVISION = "for the quality engineer, first article inspected to the wrong revision"
FA_OUT = "for the quality engineer, characteristics out of tolerance"
FA_NOT = "for the quality engineer, characteristics not measured"
FA_UNTOLD = "for the quality engineer, cannot tell: records missing"
FA_READY = "for the quality engineer, every characteristic in tolerance, ready to accept"
FA_PROPOSALS = (FA_REVISION, FA_OUT, FA_NOT, FA_UNTOLD, FA_READY)


def first_article_of(d: dict, r: dict) -> dict:
    rows: list[dict] = []
    fid, day = r["id"], r["inspected_on"]
    drawing = d.get("qms_drawings", {}).get(r["drawing_id"])
    if drawing is None:
        rows.append(measure("drawing", "FA-1", "cannot tell",
                            f"The QMS holds no drawing {r['drawing_id']}, so no characteristic can be checked against it.",
                            fid, held=False, current=None, measured_to=r["drawing_revision"]))
    else:
        ok = drawing["revision"] == r["drawing_revision"]
        rows.append(measure("drawing", "FA-1", "revision checked" if ok else "wrong revision",
                            f"{drawing['id']} for {who(d, drawing['item_id'])}: measured to revision {r['drawing_revision']}"
                            + (", the current revision." if ok else f"; the current revision is {drawing['revision']}."),
                            drawing["id"], held=True, current=drawing["revision"], measured_to=r["drawing_revision"]))
    got = {m["balloon"]: m for m in r["measurements"]}
    gauges = d.get("qms_gauges", {})
    for ch in (drawing or {}).get("characteristics", []):
        b = ch["balloon"]
        low = Decimal(ch["nominal"]) - Decimal(ch["minus"])
        high = Decimal(ch["nominal"]) + Decimal(ch["plus"])
        label = f"balloon {b} {ch['characteristic']}, {low} to {high}"
        m = got.get(b)
        if m is None:
            rows.append(measure(f"balloon {b}", "FA-2", "not measured", f"{label}: no value recorded.", fid, value=None,
                                low=str(low), high=str(high), gauge_due=None, inspected_on=day))
            continue
        g = gauges.get(m["gauge_id"])
        due = g.get("calibration_due") if g else None
        if not due or due < day:
            why = (f"the QMS holds no calibration date for {m['gauge_id']}" if not due else
                   f"{m['gauge_id']} was due for calibration on {long_date(due)}, before the inspection on {long_date(day)}")
            rows.append(measure(f"balloon {b}", "FA-3", "cannot tell", f"{label}: {m['value']}, but {why}.", m["gauge_id"],
                                value=m["value"], low=str(low), high=str(high), gauge_due=due, inspected_on=day))
            continue
        inside = low <= Decimal(m["value"]) <= high
        rows.append(measure(f"balloon {b}", "FA-2", "in tolerance" if inside else "out of tolerance",
                            f"{label}: {m['value']}, {'inside' if inside else 'outside'}; {m['gauge_id']} in calibration.",
                            m["gauge_id"], value=m["value"], low=str(low), high=str(high), gauge_due=due, inspected_on=day))
    marks = [x["standing"] for x in rows]
    proposal = (FA_REVISION if "wrong revision" in marks else FA_OUT if "out of tolerance" in marks else
                FA_NOT if "not measured" in marks else FA_UNTOLD if "cannot tell" in marks else FA_READY)
    return {
        "headline": (f"{fid}: first article of {who(d, r['item_id'])}, a {r['reason']}, inspected by "
                     f"{who(d, r['inspector_id'])} on {long_date(day)}; {plural(len(r['measurements']), 'value')} recorded."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The quality engineer {who(d, r['quality_engineer_id'])} accepts or rejects the first article.",
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/fa-rules", "get_first_article_rules", "Get the first article rules FA-1 to FA-5",
         "Read the rules of a first article check, FA-1 to FA-5, each with its id, title and words: the drawing revision, "
         "each characteristic, the gauges, who inspected and the proposal. It judges no report.")
    def get_first_article_rules():
        return listing(list(d().get("qms_fa_rules", {}).values()), sentence="The first article rules are FA-1 to FA-5.")

    models = draft_models(
        "FirstArticle", FA_MARKS, FA_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: drawing; balloon 1; balloon 2.",
        rule_example="FA-2", source_help="The record the fact comes from, by id: the drawing, the gauge or the report.",
        proposal_help="The first that applies: " + "; ".join(FA_PROPOSALS) + ".",
        summary_help="The few lines of summary for the quality engineer. May be left empty.")
    register_check(
        app, ctx, path="first-articles/{id}", param="report_id",
        param_help="The first article report's id, for example FAI-8001.",
        kind="first article report", holder="QMS", lookup=lambda x: d().get("qms_first_articles", {}).get(x),
        whole=lambda r: first_article_of(d(), r), draft_field="first_article_drafts", draft_label="first_article_checks",
        draft_path="first-article-checks", models=models,
        get_op=("get_first_article", "Get one first article report as held",
                "Read one first article report as held: id, item_id, drawing_id, drawing_revision, reason, inspected_on, "
                "inspector_id, quality_engineer_id, status and measurements, each with its balloon, value and gauge_id. "
                "Nothing is worked out here. Saved checks are not part of this read: drafts_on_file only counts them. An id "
                "the QMS does not hold answers 404 with the id written out."),
        case_op=("get_first_article_check", "Get one first article report with its characteristics worked out",
                 "Read one first article report whole, in one call. First the report as held. Then, under "
                 "added_by_the_company: the headline sentence; check_rows: the drawing revision measured to (FA-1) and "
                 "each ballooned characteristic of the drawing with its limits and value (FA-2), its gauge's calibration "
                 "on the day (FA-3), each with the rule, a standing, a sentence, a source and the facts; standing_by_row; "
                 "proposal_the_rules_give; and the sentence on who decides. It accepts nothing. An id the QMS does not "
                 "hold answers 404 with the id written out."),
        list_op=("list_first_article_checks", "List the checks saved on a first article report",
                 "Read every check saved on one first article report, oldest first, each with its version number, who "
                 "wrote it and when, its rows, its proposal and its summary. With none saved the list is empty and a "
                 "sentence says so."),
        save_op=("save_first_article_check", "Save a first article check for the quality engineer (draft)",
                 "Save the check of one first article report: one row for each row the system gives, each with what the "
                 "records show, the rule, the source and a mark (" + ", ".join(FA_MARKS) + "), then the proposal and an "
                 "optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier "
                 "versions kept. It changes nothing else: the first article is not accepted or rejected. Refused with 422, "
                 "and nothing saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="The first article is not accepted or rejected.")
