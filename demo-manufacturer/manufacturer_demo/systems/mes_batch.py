"""MES, one batch record (Batch Record Check), with the batch rules BR-1 to BR-4. Registered on the MES app by mes.build.

For a batch record the system holds each step of the master recipe to its signatures, each raw material lot used to its
release on the day of the batch, and each test of the master recipe to its limits, and gives the proposal the rules give.
The reviewer's decision on the batch is recorded in mes_decisions.py. Nothing signs a step or changes a result.
"""

from __future__ import annotations

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import name_of, who
from .checks import draft_models, figure, measure, plural, register_check

MARKS = ("signed", "unsigned", "released", "not released", "within", "outside", "cannot tell")
OUTSIDE = "for the quality assurance reviewer, a test outside its limits"
INCOMPLETE = "for the quality assurance reviewer, record incomplete"
MISSING = "for the quality assurance reviewer, cannot tell: test results missing"
COMPLETE = "for the quality assurance reviewer, record complete, ready for review"
PROPOSALS = (OUTSIDE, INCOMPLETE, MISSING, COMPLETE)
AGAINST = ("unsigned", "not released", "outside", "cannot tell")  # the standings that keep a batch from its release
DONE = {"release": "released", "reject": "rejected", "send back": "sent back for correction"}  # a decision, once taken


def _unit(t: dict) -> str:
    return f" {t['unit']}" if t["unit"] else ""


def decided(d: dict, b: dict) -> str:
    """The decision held on a batch record, in a sentence."""
    x = b["batch_decision"]
    reason = f" The reason given: \"{x['reason']}\"" if x["reason"] else ""
    return (f"{b['id']} is {DONE[x['decision']]} by {who(d, x['by'])} on {long_date(x['on'])}, on version "
            f"{x['draft_version']} of the check.{reason}")


def check_of(d: dict, b: dict) -> dict:
    recipe = d["mes_recipes"][b["recipe_id"]]
    rows = []
    done = {s["no"]: s for s in b["steps"]}
    for step in recipe["steps"]:
        s = done.get(step["no"], {"done_by": None, "checked_by": None, "signed_at": None})
        head = f"Step {step['no']}, {step['name']}"
        facts = dict(critical=step["critical"], done_by=s["done_by"], checked_by=s["checked_by"])
        if not s["done_by"]:
            rows.append(measure(f"step {step['no']}", "BR-1", "unsigned",
                                f"{head}: not signed by the person who did it.", b["id"], **facts))
        elif not step["critical"]:
            rows.append(measure(f"step {step['no']}", "BR-1", "signed",
                                f"{head}: signed by {who(d, s['done_by'])}.", b["id"], **facts))
        elif not s["checked_by"]:
            rows.append(measure(f"step {step['no']}", "BR-1", "unsigned",
                                f"{head}, a critical step: signed by {who(d, s['done_by'])} and by no second person.",
                                b["id"], **facts))
        elif s["checked_by"] == s["done_by"]:
            rows.append(measure(f"step {step['no']}", "BR-1", "unsigned",
                                f"{head}, a critical step: signed by {who(d, s['done_by'])}, and the second signature is by "
                                f"the same person, so it has no second signature.", b["id"], **facts))
        else:
            rows.append(measure(f"step {step['no']}", "BR-1", "signed",
                                f"{head}, a critical step: signed by {who(d, s['done_by'])} and checked by "
                                f"{who(d, s['checked_by'])}.", b["id"], **facts))
    for lid in b["lots_used"]:
        lot = d["mes_material_lots"][lid]
        head = f"{lid}, {lot['material']}"
        on_time = lot["status"] == "released" and lot["released_on"] and lot["released_on"] <= b["made_on"]
        if on_time:
            same = " (the day of the batch, which counts)" if lot["released_on"] == b["made_on"] else ""
            s = f"{head}: released {long_date(lot['released_on'])}{same}, on or before the batch on {long_date(b['made_on'])}."
        elif lot["status"] != "released":
            s = f"{head}: {lot['status']}, not released."
        else:
            s = f"{head}: released {long_date(lot['released_on'])}, after the batch on {long_date(b['made_on'])}."
        rows.append(measure(f"lot {lid}", "BR-2", "released" if on_time else "not released", s, lid,
                            released=bool(on_time), status=lot["status"]))
    for t in recipe["tests"]:
        value = b["results"].get(t["name"])
        limits = f"limits {figure(t['low'])} to {figure(t['high'])}{_unit(t)}"
        if value is None:
            rows.append(measure(f"test {t['name']}", "BR-3", "cannot tell",
                                f"No {t['name']} result is recorded ({limits}), so it cannot be told.", b["id"],
                                value=None, low=t["low"], high=t["high"]))
            continue
        inside = t["low"] <= value <= t["high"]
        edge = " exactly on a limit, which is within" if value in (t["low"], t["high"]) else ""
        rows.append(measure(f"test {t['name']}", "BR-3", "within" if inside else "outside",
                            f"{t['name'].capitalize()} {figure(value)}{_unit(t)}, {limits}: "
                            f"{'within' if inside else 'outside'} the limits{(',' + edge) if edge else ''}.", b["id"],
                            value=value, low=t["low"], high=t["high"]))
    marks = [r["standing"] for r in rows]
    if "outside" in marks:
        proposal = OUTSIDE
    elif "unsigned" in marks or "not released" in marks:
        proposal = INCOMPLETE
    elif "cannot tell" in marks:
        proposal = MISSING
    else:
        proposal = COMPLETE
    return {
        "headline": (f"{b['id']}: batch {b['batch_lot']} of {b['item_id']} {name_of(d, b['item_id'])}, {b['quantity_kg']} kg "
                     f"on {b['work_centre_id']} {name_of(d, b['work_centre_id'])}, made {long_date(b['made_on'])} to "
                     f"{recipe['id']} revision {recipe['revision']}, closed by {who(d, b['closed_by'])}."),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": (decided(d, b) if b.get("batch_decision") else
                    f"The quality assurance reviewer {who(d, 'EMP-413')} decides whether the batch is released."),
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/br-rules", "get_br_rules", "Get the batch rules BR-1 to BR-4",
         "Read the rules of a batch record check, BR-1 to BR-4, each with its id, title and words. It judges no batch.")
    def get_br_rules():
        return listing(list(d().get("mes_br_rules", {}).values()), sentence="The batch rules are BR-1 to BR-4.")

    @reg(app, "get", "/recipes", "list_recipes", "List the master recipes",
         "List the master recipes: id, item_id, revision, steps (each with its number, name and whether it is critical) and "
         "tests (each with its name, unit and limits). It reads only.")
    def list_recipes():
        items = list(d().get("mes_recipes", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'master recipe')}.")

    @reg(app, "get", "/material-lots", "list_material_lots", "List the raw material lots",
         "List the raw material lots: id, material, status (released, quarantined) and released_on. It reads only.")
    def list_material_lots():
        items = list(d().get("mes_material_lots", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'lot')}.")

    models = draft_models(
        "BatchCheck", MARKS, PROPOSALS,
        point_help="The point, in the order of the system's rows: each step (step 1), each lot used (lot LOT-7701), each "
                   "test (test hardness).",
        rule_example="BR-3", source_help="The record the fact comes from, by id: the batch record, or the lot.",
        proposal_help="The first that applies: " + "; ".join(PROPOSALS) + ".",
        summary_help="The few lines of summary for the quality assurance reviewer. May be left empty.")
    register_check(
        app, ctx, path="batch-records/{id}", param="batch_record_id", param_help="The batch record's id, for example BR-4101.",
        kind="batch record", holder="MES", lookup=lambda x: d().get("mes_batch_records", {}).get(x),
        whole=lambda b: check_of(d(), b), draft_field="check_drafts", draft_label="batch_record_checks",
        draft_path="checks", models=models,
        get_op=("get_batch_record", "Get one batch record as held",
                "Read one batch record as held: id, item_id, recipe_id, batch_lot, work_centre_id, made_on, quantity_kg, "
                "steps (each with its number, done_by, checked_by and signed_at), lots_used, results (by test name; empty "
                "when not recorded), closed_by, status and, once the reviewer has decided, batch_decision (decision, "
                "draft_version, reason, by, on). Nothing is worked out here. Saved checks are not part of this read: "
                "drafts_on_file only counts them. An id the MES does not hold answers 404 with the id written out."),
        case_op=("get_batch_record_check", "Get one batch record with its check worked out",
                 "Read one batch record whole, in one call. First the record as held. Then, under added_by_the_company: the "
                 "headline sentence; check_rows: each step of the master recipe against its signatures (BR-1; a critical step "
                 "needs a second person), each lot used against its release on the day of the batch (BR-2; released that "
                 "day counts), and each test against its limits (BR-3; exactly on a limit is within; no result cannot be "
                 "told), each with the rule, a standing, a sentence, a source and the facts; standing_by_row; "
                 "proposal_the_rules_give; and the sentence on who decides, or on the decision once it is recorded. An id "
                 "the MES does not hold answers 404 with the id written out."),
        list_op=("list_batch_record_checks", "List the checks saved on a batch record",
                 "Read every check saved on one batch record, oldest first, each with its version number, who wrote it and "
                 "when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_batch_record_check", "Save a batch record check for the quality assurance reviewer (draft)",
                 "Save the check of one batch record: one row for each row the system gives, each with what the records "
                 "show, the rule, the source and a mark (" + ", ".join(MARKS) + "), then the proposal and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. It "
                 "changes nothing else: the batch is not released, no step is signed and no result is changed. Refused with "
                 "422, and nothing saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="The batch was not released, no step was signed and no result was changed.")
