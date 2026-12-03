"""MES, one shift's handover (Production Shift Handover), with the handover rules SH-1 to SH-4. Registered on the MES app
by mes.build.

For a shift the system sets each line of the plant against its plan, marks a line with a stoppage still open at the end
of the shift as stopped, carries over each quality hold open at the end of the shift, and gives the proposal the rules
give. Nothing here changes a count, a stoppage or a hold.
"""

from __future__ import annotations

from ..common import Ctx, listing, reg
from ..seed_common import long_time
from ..seed_erp import name_of, who
from ..seed_mes_shift import ON_PLAN_PERCENT
from .checks import draft_models, measure, plural, register_check

MARKS = ("on plan", "behind plan", "stopped", "cannot tell", "on hold")
STOPPED = "for the incoming shift supervisor, a line stopped to pick up"
UNTOLD = "for the incoming shift supervisor, cannot tell: output counts missing"
BEHIND = "for the incoming shift supervisor, lines behind plan"
HOLDS = "for the incoming shift supervisor, holds to carry over"
ON_PLAN = "for the incoming shift supervisor, every line on plan"
PROPOSALS = (STOPPED, UNTOLD, BEHIND, HOLDS, ON_PLAN)


def handover_of(d: dict, s: dict) -> dict:
    rows = []
    for ln in s["lines"]:
        lid, planned, made = ln["line_id"], ln["planned"], ln["made"]
        head = f"{lid} {name_of(d, lid)}"
        stop = ln["open_stoppage"]
        facts = dict(planned=planned, made=made, stopped=bool(stop))
        if stop:
            shown = f"{made} made of {planned} planned" if made is not None else f"no count of {planned} planned"
            rows.append(measure(lid, "SH-2", "stopped",
                                f"{head}: a stoppage open since {long_time(stop['started_at'])} at the end of the shift: "
                                f"\"{stop['words']}\" ({shown}).", s["id"], **facts))
        elif made is None:
            rows.append(measure(lid, "SH-1", "cannot tell",
                                f"{head}: no count recorded against {planned} planned, so the output cannot be told.",
                                s["id"], **facts))
        else:
            percent = round(made * 100 / planned, 1)
            on = made * 100 >= ON_PLAN_PERCENT * planned
            edge = " (exactly 95 per cent is on plan)" if made * 100 == ON_PLAN_PERCENT * planned else ""
            rows.append(measure(lid, "SH-1", "on plan" if on else "behind plan",
                                f"{head}: {made} made of {planned} planned, {percent:g} per cent, "
                                f"{'at least' if on else 'below'} {ON_PLAN_PERCENT} per cent{edge}.", s["id"],
                                percent=percent, **facts))
    lines = {ln["line_id"] for ln in s["lines"]}
    for h in sorted(d.get("mes_holds", {}).values(), key=lambda h: h["raised_at"]):
        if h["line_id"] in lines and h["raised_at"] <= s["ends_at"] and not (h["released_at"] and h["released_at"] <= s["ends_at"]):
            rows.append(measure(h["id"], "SH-3", "on hold",
                                f"{h['id']} on {h['line_id']} {name_of(d, h['line_id'])}, raised {long_time(h['raised_at'])} "
                                f"by {who(d, h['raised_by'])}, open at the end of the shift: \"{h['words']}\"", h["id"],
                                open_at_end=True))
    marks = [r["standing"] for r in rows]
    if "stopped" in marks:
        proposal = STOPPED
    elif "cannot tell" in marks:
        proposal = UNTOLD
    elif "behind plan" in marks:
        proposal = BEHIND
    elif "on hold" in marks:
        proposal = HOLDS
    else:
        proposal = ON_PLAN
    return {
        "headline": (f"{s['id']}: the {s['shift']} shift at {s['plant_id']} {name_of(d, s['plant_id'])}, "
                     f"{long_time(s['starts_at'])} to {long_time(s['ends_at'])}, supervisor {who(d, s['supervisor'])}; the "
                     f"handover note: \"{s['handover_words']}\""),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The incoming shift supervisor {who(d, s['handed_to'])} decides what the shift picks up first.",
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/sh-rules", "get_sh_rules", "Get the handover rules SH-1 to SH-4",
         "Read the rules of a production shift handover, SH-1 to SH-4, each with its id, title and words. It judges no shift.")
    def get_sh_rules():
        return listing(list(d().get("mes_sh_rules", {}).values()), sentence="The handover rules are SH-1 to SH-4.")

    @reg(app, "get", "/holds", "list_quality_holds", "List the quality holds on the lines",
         "List the quality holds: id, line_id, raised_at, words, raised_by, released_at (empty while open) and status. It "
         "reads only.")
    def list_quality_holds():
        items = list(d().get("mes_holds", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'hold')}.")

    @reg(app, "get", "/shifts", "list_shifts", "List the shifts",
         "List the shifts as held: id, plant_id, shift (early, late, night), starts_at, ends_at, supervisor, handed_to, lines "
         "and handover_words. Saved handovers are not listed. It reads only.")
    def list_shifts():
        items = [{k: v for k, v in x.items() if k != "handover_drafts"} for x in d().get("mes_shifts", {}).values()]
        return listing(items, sentence=f"{plural(len(items), 'shift')}.")

    models = draft_models(
        "ShiftHandover", MARKS, PROPOSALS,
        point_help="The point, in the order of the system's rows: each line by its id, then each hold by its id.",
        rule_example="SH-1", source_help="The record the fact comes from, by id: the shift, or the hold.",
        proposal_help="The first that applies: " + "; ".join(PROPOSALS) + ".",
        summary_help="The few lines of summary for the incoming shift supervisor. May be left empty.")
    register_check(
        app, ctx, path="shifts/{id}", param="shift_id", param_help="The shift's id, for example SFT-3101.",
        kind="shift", holder="MES", lookup=lambda x: d().get("mes_shifts", {}).get(x),
        whole=lambda s: handover_of(d(), s), draft_field="handover_drafts", draft_label="shift_handovers",
        draft_path="handovers", models=models,
        get_op=("get_shift", "Get one shift as held",
                "Read one shift as held: id, plant_id, shift, starts_at, ends_at, supervisor, handed_to, lines (each with "
                "line_id, planned, made, empty when not recorded, and open_stoppage) and handover_words. Nothing is worked out "
                "here. Saved handovers are not part of this read: drafts_on_file only counts them. An id the MES does not "
                "hold answers 404 with the id written out."),
        case_op=("get_shift_handover", "Get one shift with its handover worked out",
                 "Read one shift whole, in one call. First the shift as held. Then, under added_by_the_company: the headline "
                 "sentence; check_rows: each line against its plan (SH-1; at least 95 per cent is on plan; no count cannot be "
                 "told), stopped where a stoppage is still open at the end of the shift (SH-2), then each quality hold open "
                 "at the end of the shift (SH-3), each with the rule, a standing, a sentence, a source and the facts; "
                 "standing_by_row; proposal_the_rules_give; and the sentence on who decides. An id the MES does not hold "
                 "answers 404 with the id written out."),
        list_op=("list_shift_handovers", "List the handovers saved on a shift",
                 "Read every handover saved on one shift, oldest first, each with its version number, who wrote it and when, "
                 "its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_shift_handover", "Save a shift handover for the incoming shift supervisor (draft)",
                 "Save the handover of one shift: one row for each row the system gives, each with what the records show, the "
                 "rule, the source and a mark (" + ", ".join(MARKS) + "), then the proposal and an optional summary. This is "
                 "a draft: stored with who wrote it, a time and a version number, earlier versions kept. It changes nothing "
                 "else: no count, stoppage or hold is changed. Refused with 422, and nothing saved, when a mark or the "
                 "proposal is not one of the words above or no row is sent."),
        saved_sentence="No count, stoppage or hold was changed.")
