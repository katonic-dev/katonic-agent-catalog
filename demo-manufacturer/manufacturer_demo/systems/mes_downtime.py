"""MES, the stoppages of one week (Downtime Cause Review), with the downtime rules DT-1 to DT-4. Registered on the MES
app by mes.build.

For a week the system adds up the minutes of the stoppages with the same reason code on the same line, marks each cause
above or within the limit of 120 minutes, gives each stoppage without a reason code a row of its own that cannot be
told, and gives the proposal the rules give. Nothing here changes a stoppage or a reason code.
"""

from __future__ import annotations

from ..common import Ctx, listing, reg
from ..seed_common import long_date, long_time
from ..seed_erp import name_of, who
from ..seed_mes_downtime import LIMIT_MINUTES, week_of
from .checks import draft_models, measure, plural, register_check

MARKS = ("above limit", "within limit", "cannot tell")
UNCODED = "for the production manager, cannot tell: stoppages without a reason code"
ABOVE = "for the production manager, causes above the limit to look at"
NONE = "for the production manager, no cause above the limit"
PROPOSALS = (UNCODED, ABOVE, NONE)


def _one(x: dict) -> str:
    return f"{x['id']} ({x['minutes']} minutes from {long_time(x['started_at'])}: \"{x['operator_words']}\")"


def review_of(d: dict, w: dict) -> dict:
    inside = sorted((x for x in d.get("mes_stoppages", {}).values() if week_of(x["started_at"]) == w["id"]),
                    key=lambda x: x["started_at"])
    groups: dict = {}
    for x in inside:
        if x["reason_code"]:
            groups.setdefault((x["line_id"], x["reason_code"]), []).append(x)
    rows = []
    for (line, code), xs in sorted(groups.items()):
        minutes = sum(x["minutes"] for x in xs)
        cause = d["mes_reason_codes"][code]["name"]
        above = minutes >= LIMIT_MINUTES
        side = f"at least the limit of {LIMIT_MINUTES} minutes" if above else f"below the limit of {LIMIT_MINUTES} minutes"
        rows.append(measure(f"{line} {code}", "DT-2", "above limit" if above else "within limit",
                            f"{line} {name_of(d, line)}, {code} {cause}: {plural(len(xs), 'stoppage')}, {minutes} minutes, "
                            f"{side}: " + "; ".join(_one(x) for x in xs) + ".", line, minutes=minutes, count=len(xs),
                            limit=LIMIT_MINUTES, reason_code=code, ids=[x["id"] for x in xs]))
    for x in inside:
        if not x["reason_code"]:
            rows.append(measure(x["id"], "DT-3", "cannot tell",
                                f"{x['id']} on {x['line_id']} {name_of(d, x['line_id'])}: {x['minutes']} minutes from "
                                f"{long_time(x['started_at'])}, closed by {who(d, x['closed_by'])} with no reason code; the "
                                f"operator wrote: \"{x['operator_words']}\". The cause cannot be told.", x["id"],
                                minutes=x["minutes"], count=1, limit=LIMIT_MINUTES, reason_code=None, ids=[x["id"]]))
    marks = [r["standing"] for r in rows]
    proposal = UNCODED if "cannot tell" in marks else ABOVE if "above limit" in marks else NONE
    lines = sorted({x["line_id"] for x in inside})
    total = sum(x["minutes"] for x in inside)
    return {
        "headline": (f"Week {w['id']}, {long_date(w['starts_on'])} to {long_date(w['ends_on'])}: "
                     f"{plural(len(inside), 'stoppage')} on {plural(len(lines), 'line')}, {total} minutes in all."),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The production manager {who(d, 'EMP-414')} decides which causes to act on and who acts.",
        "minutes_in_all": total,
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/dt-rules", "get_dt_rules", "Get the downtime rules DT-1 to DT-4",
         "Read the rules of a downtime cause review, DT-1 to DT-4, each with its id, title and words. It judges no week.")
    def get_dt_rules():
        return listing(list(d().get("mes_dt_rules", {}).values()), sentence="The downtime rules are DT-1 to DT-4.")

    @reg(app, "get", "/reason-codes", "list_reason_codes", "List the stoppage reason codes",
         "List the reason codes an operator closes a stoppage with: id and name. It reads only.")
    def list_reason_codes():
        items = list(d().get("mes_reason_codes", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'reason code')}.")

    @reg(app, "get", "/stoppages", "list_stoppages", "List the stoppages",
         "List the stoppages as held: id, line_id, work_centre_id, started_at, minutes, reason_code (empty when the operator "
         "gave none), operator_words and closed_by. It reads only and works nothing out.")
    def list_stoppages():
        items = list(d().get("mes_stoppages", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'stoppage')}.")

    models = draft_models(
        "DowntimeReview", MARKS, PROPOSALS,
        point_help="The point, in the order of the system's rows: a line and a reason code, for example LN-11 RC-MECH, then "
                   "each stoppage without a reason code by its id.",
        rule_example="DT-2", source_help="The record the fact comes from, by id: the line, or the stoppage.",
        proposal_help="The first that applies: " + "; ".join(PROPOSALS) + ".",
        summary_help="The few lines of summary for the production manager. May be left empty.")
    register_check(
        app, ctx, path="downtime-weeks/{id}", param="week", param_help="The week, written YYYY-Wnn, for example 2026-W48.",
        kind="downtime week", holder="MES", lookup=lambda x: d().get("mes_downtime_weeks", {}).get(x),
        whole=lambda w: review_of(d(), w), draft_field="review_drafts", draft_label="downtime_reviews",
        draft_path="reviews", models=models,
        get_op=("get_downtime_week", "Get one downtime week as held",
                "Read one week the MES holds for downtime review: id (YYYY-Wnn), starts_on (its first day) and ends_on "
                "(its last day). Nothing is worked out here. Saved reviews are not part of this read: drafts_on_file only counts "
                "them. A week the MES does not hold answers 404 with the week written out."),
        case_op=("get_downtime_review", "Get one week's stoppages with the downtime review worked out",
                 "Read one week whole, in one call. First the week as held. Then, under added_by_the_company: the headline "
                 "sentence; check_rows: one for each line and reason code with the minutes of its stoppages added up, above "
                 "the limit at 120 minutes or more and within it below (DT-2), then one for each stoppage without a reason "
                 "code, which cannot be told (DT-3), each with the rule, a standing, a sentence, a source and the facts; "
                 "standing_by_row; proposal_the_rules_give; and the sentence on who decides. A stoppage counts in the week "
                 "it starts (DT-1). A week the MES does not hold answers 404 with the week written out."),
        list_op=("list_downtime_reviews", "List the downtime reviews saved on a week",
                 "Read every downtime review saved on one week, oldest first, each with its version number, who wrote it "
                 "and when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_downtime_review", "Save a downtime review for the production manager (draft)",
                 "Save the downtime review of one week: one row for each row the system gives, each with what the records "
                 "show, the rule, the source and a mark (" + ", ".join(MARKS) + "), then the proposal and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It "
                 "changes nothing else: no stoppage and no reason code is changed. Refused with 422, and nothing saved, when "
                 "a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="No stoppage and no reason code was changed.")
