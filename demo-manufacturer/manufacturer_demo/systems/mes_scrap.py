"""MES, the scrap and rework of one month (Scrap and Rework Analysis), with the scrap rules SR-1 to SR-4. Registered on
the MES app by mes.build.

For a month the system adds up, for each work centre with an entry, the units scrapped and reworked, divides the units
scrapped by the units produced, marks the rate above or within the work centre's target or cannot tell where no
production count is recorded, and gives the proposal the rules give. Nothing here changes an entry or a count.
"""

from __future__ import annotations

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import name_of, who
from ..seed_mes_scrap import month_of
from .checks import draft_models, measure, plural, register_check

MARKS = ("above target", "within target", "cannot tell")
UNCOUNTED = "for the quality manager, cannot tell: production counts missing"
ABOVE = "for the quality manager, scrap above target to look at"
WITHIN = "for the quality manager, every work centre within target"
PROPOSALS = (UNCOUNTED, ABOVE, WITHIN)


def _percent(per_thousand_or_rate: float) -> str:
    return f"{per_thousand_or_rate:.2f} per cent"


def analysis_of(d: dict, m: dict) -> dict:
    inside = sorted((x for x in d.get("mes_scrap_entries", {}).values() if month_of(x["recorded_on"]) == m["id"]),
                    key=lambda x: x["recorded_on"])
    targets = {t["work_centre_id"]: t["target_per_thousand"] for t in d.get("mes_scrap_targets", {}).values()}
    counts = {c["work_centre_id"]: c for c in d.get("mes_production_counts", {}).values() if c["month"] == m["id"]}
    rows = []
    for wc in sorted({x["work_centre_id"] for x in inside}):
        xs = [x for x in inside if x["work_centre_id"] == wc]
        scrapped, reworked = sum(x["scrapped"] for x in xs), sum(x["reworked"] for x in xs)
        target = targets[wc]
        listed = "; ".join(f"{x['id']} on {long_date(x['recorded_on'])}, {name_of(d, x['item_id'])}: {x['scrapped']} "
                           f"scrapped, {x['reworked']} reworked, \"{x['words']}\"" for x in xs)
        head = (f"{wc} {name_of(d, wc)}: {scrapped} scrapped and {reworked} reworked in "
                f"{plural(len(xs), 'entry', 'entries')}")
        count = counts.get(wc)
        if count is None:
            rows.append(measure(wc, "SR-3", "cannot tell",
                                f"{head}, and no production count is recorded for {m['id']}, so the rate cannot be told. "
                                f"{listed}.", wc, scrapped=scrapped, reworked=reworked, produced=None,
                                target_per_thousand=target, ids=[x["id"] for x in xs]))
            continue
        produced = count["produced"]
        rate = round(scrapped * 100 / produced, 2)
        above = scrapped * 1000 > target * produced
        side = "above" if above else ("exactly" if scrapped * 1000 == target * produced else "within")
        words = {"above": "above the target of", "exactly": "exactly the target of", "within": "within the target of"}[side]
        rows.append(measure(wc, "SR-2", "above target" if above else "within target",
                            f"{head}, of {produced} produced ({count['id']}): a scrap rate of {_percent(rate)}, {words} "
                            f"{_percent(target / 10)}. {listed}.", count["id"], scrapped=scrapped, reworked=reworked,
                            produced=produced, target_per_thousand=target, rate_percent=rate,
                            ids=[x["id"] for x in xs]))
    marks = [r["standing"] for r in rows]
    proposal = UNCOUNTED if "cannot tell" in marks else ABOVE if "above target" in marks else WITHIN
    return {
        "headline": (f"Month {m['id']}, {long_date(m['starts_on'])} to {long_date(m['ends_on'])}: "
                     f"{plural(len(inside), 'scrap entry', 'scrap entries')} on {plural(len(rows), 'work centre')}, "
                     f"{sum(x['scrapped'] for x in inside)} units scrapped and {sum(x['reworked'] for x in inside)} reworked."),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The quality manager {who(d, 'EMP-415')} decides what is done about the scrap and who does it.",
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/sr-rules", "get_sr_rules", "Get the scrap rules SR-1 to SR-4",
         "Read the rules of a scrap and rework analysis, SR-1 to SR-4, each with its id, title and words. It judges no month.")
    def get_sr_rules():
        return listing(list(d().get("mes_sr_rules", {}).values()), sentence="The scrap rules are SR-1 to SR-4.")

    @reg(app, "get", "/scrap-targets", "list_scrap_targets", "List the scrap target of each work centre",
         "List the scrap target of each work centre: id, work_centre_id and target_per_thousand (units scrapped for each "
         "thousand produced; 20 is 2.00 per cent). It reads only.")
    def list_scrap_targets():
        items = list(d().get("mes_scrap_targets", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'target')}.")

    @reg(app, "get", "/scrap-entries", "list_scrap_entries", "List the scrap and rework entries",
         "List the scrap and rework entries as held: id, work_centre_id, item_id, recorded_on, scrapped, reworked, words and "
         "recorded_by. It reads only and works nothing out.")
    def list_scrap_entries():
        items = list(d().get("mes_scrap_entries", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'entry', 'entries')}.")

    @reg(app, "get", "/production-counts", "list_production_counts", "List the production counts",
         "List the units each work centre produced in a month: id, work_centre_id, month (YYYY-MM) and produced. It reads only.")
    def list_production_counts():
        items = list(d().get("mes_production_counts", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'production count')}.")

    models = draft_models(
        "ScrapAnalysis", MARKS, PROPOSALS,
        point_help="The point, in the order of the system's rows: each work centre with an entry, by its id, for example WC-111.",
        rule_example="SR-2", source_help="The record the fact comes from, by id: the production count, or the work centre.",
        proposal_help="The first that applies: " + "; ".join(PROPOSALS) + ".",
        summary_help="The few lines of summary for the quality manager. May be left empty.")
    register_check(
        app, ctx, path="scrap-months/{id}", param="month", param_help="The month, written YYYY-MM, for example 2026-11.",
        kind="scrap month", holder="MES", lookup=lambda x: d().get("mes_scrap_months", {}).get(x),
        whole=lambda m: analysis_of(d(), m), draft_field="analysis_drafts", draft_label="scrap_analyses",
        draft_path="analyses", models=models,
        get_op=("get_scrap_month", "Get one scrap month as held",
                "Read one month the MES holds for scrap analysis: id (YYYY-MM), starts_on and ends_on (the company date for "
                "its own month). Nothing is worked out here. Saved analyses are not part of this read: drafts_on_file only "
                "counts them. A month the MES does not hold answers 404 with the month written out."),
        case_op=("get_scrap_analysis", "Get one month's scrap and rework with the analysis worked out",
                 "Read one month whole, in one call. First the month as held. Then, under added_by_the_company: the headline "
                 "sentence; check_rows: one for each work centre with a scrap or rework entry in the month, with the units "
                 "scrapped and reworked, the units produced and the scrap rate against the work centre's target (SR-2; "
                 "exactly the target is within it), or cannot tell where no production count is recorded (SR-3), each with "
                 "the rule, a standing, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; and "
                 "the sentence on who decides. A month the MES does not hold answers 404 with the month written out."),
        list_op=("list_scrap_analyses", "List the scrap analyses saved on a month",
                 "Read every scrap analysis saved on one month, oldest first, each with its version number, who wrote it and "
                 "when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_scrap_analysis", "Save a scrap analysis for the quality manager (draft)",
                 "Save the scrap analysis of one month: one row for each row the system gives, each with what the records "
                 "show, the rule, the source and a mark (" + ", ".join(MARKS) + "), then the proposal and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It "
                 "changes nothing else: no entry and no count is changed. Refused with 422, and nothing saved, when a mark or "
                 "the proposal is not one of the words above or no row is sent."),
        saved_sentence="No scrap entry and no production count was changed.")
