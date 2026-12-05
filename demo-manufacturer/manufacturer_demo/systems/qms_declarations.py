"""QMS, the substance declaration gaps of a compliance scope (Material Compliance Declaration Gap List), against the rules
MC-1 to MC-5. Registered on the QMS app by qms.build.

For a compliance scope the system works out, for each finished item, the components of its released bill of materials
and the declaration held for each, and gives one row for each finished item with the components whose declaration is
failing, expired, missing or incomplete, each with a standing in the words of the marks, and the proposal the rules give.
Nothing here writes to a supplier or holds a shipment.
"""

from __future__ import annotations

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, join, measure, plural, register_check

MC_MARKS = ("failing", "expired", "missing", "cannot tell", "declared")
MC_GAPS = "for the quality manager, finished items with a declaration failing, expired or missing to follow up"
MC_UNTOLD = "for the quality manager, cannot tell: declarations incomplete"
MC_CLEAR = "for the quality manager, every finished item declared"
MC_PROPOSALS = (MC_GAPS, MC_UNTOLD, MC_CLEAR)


def released_bill(d: dict, item_id: str):
    bills = [b for b in d.get("erp_boms", {}).values() if b["item_id"] == item_id and b["status"] == "released"]
    return max(bills, key=lambda b: b["revision"]) if bills else None


def _declaration(d: dict, component_id: str):
    held = [x for x in d.get("qms_declarations", {}).values() if x["component_id"] == component_id]
    return max(held, key=lambda x: x["valid_to"]) if held else None


def _item_row(d: dict, item_id: str, today: str) -> dict:
    limits = {s["substance"]: s["limit_ppm"] for s in d.get("qms_restricted_substances", {}).values()}
    bill = released_bill(d, item_id)
    if bill is None:
        return measure(f"item {item_id}", "MC-1", "cannot tell", f"{who(d, item_id)} has no released bill of materials, so "
                                                                 "its components cannot be told.", item_id,
                       components=0, failing=[], expired=[], missing=[], incomplete=[], no_bill=True)
    gaps = {"failing": [], "expired": [], "missing": [], "incomplete": []}
    words = {"failing": [], "expired": [], "missing": [], "incomplete": []}
    for line in bill["lines"]:
        comp = line["component_id"]
        x = _declaration(d, comp)
        if x is None:
            gaps["missing"].append(comp)
            words["missing"].append(f"{who(d, comp)} (no declaration held)")
            continue
        over = [r for r in x["results"] if r["substance"] in limits and r["ppm"] >= limits[r["substance"]]]
        given = {r["substance"] for r in x["results"]}
        absent = [s for s in limits if s not in given]
        if over:
            gaps["failing"].append(comp)
            words["failing"].append(f"{who(d, comp)} ({x['id']}, " + join(
                f"{r['substance']} {r['ppm']} ppm, limit {limits[r['substance']]} ppm" for r in over) + ")")
        if x["valid_to"] < today:
            gaps["expired"].append(comp)
            words["expired"].append(f"{who(d, comp)} ({x['id']}, valid to {long_date(x['valid_to'])})")
        if absent:
            gaps["incomplete"].append(comp)
            words["incomplete"].append(f"{who(d, comp)} ({x['id']} gives no result for {join(absent)})")
    head = f"{who(d, item_id)}, bill {bill['revision']}: {plural(len(bill['lines']), 'component')}"
    said = [f"{label}: {'; '.join(words[key])}" for key, label in
            (("failing", "failing"), ("expired", "expired"), ("missing", "missing"), ("incomplete", "cannot tell"))
            if words[key]]
    standing = ("failing" if gaps["failing"] else "expired" if gaps["expired"] else "missing" if gaps["missing"]
                else "cannot tell" if gaps["incomplete"] else "declared")
    sentence = (f"{head}; " + "; ".join(said) + "." if said else
                f"{head}, each with a declaration in date and under every limit.")
    return measure(f"item {item_id}", "MC-5", standing, sentence, f"{item_id}/{bill['revision']}",
                   components=len(bill["lines"]), no_bill=False, **gaps)


def gaps_of(d: dict, scope: dict, today: str) -> dict:
    rows = [_item_row(d, i, today) for i in scope["item_ids"]]
    marks = [r["standing"] for r in rows]
    proposal = (MC_GAPS if set(marks) & {"failing", "expired", "missing"} else MC_UNTOLD if "cannot tell" in marks
                else MC_CLEAR)
    gapped = [r["item"][5:] for r in rows if r["standing"] != "declared"]
    return {
        "company_date": today,
        "headline": (f"{scope['id']} {scope['name']}: {plural(len(rows), 'finished item')} checked on "
                     f"{long_date(today)}; {plural(len(gapped), 'item')} with a gap"
                     + (f" ({join(gapped)})." if gapped else ".")),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The quality manager {who(d, scope['manager_id'])} follows up the declarations; the list writes to no "
                    "supplier."),
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.plant_today.isoformat()

    @reg(app, "get", "/mc-rules", "get_declaration_rules", "Get the declaration rules MC-1 to MC-5",
         "Read the rules of a declaration gap list, MC-1 to MC-5, each with its id, title and words: the components, "
         "missing, expired, failing and incomplete, and the finished item and the proposal. It judges no item.")
    def get_declaration_rules():
        return listing(list(d().get("qms_mc_rules", {}).values()), sentence="The declaration rules are MC-1 to MC-5.")

    @reg(app, "get", "/restricted-substances", "list_restricted_substances", "List the restricted substance list",
         "List the restricted substance list as held: each substance with its id and its limit in parts per million. It "
         "judges no declaration.")
    def list_restricted_substances():
        items = list(d().get("qms_restricted_substances", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'substance')} on the restricted substance list.")

    @reg(app, "get", "/declarations", "list_declarations", "List the substance declarations held",
         "List the substance declarations held for components: id, component_id, supplier_id, valid_to and the result for "
         "each substance in parts per million. It reads only.")
    def list_declarations():
        items = list(d().get("qms_declarations", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'declaration')} held.")

    models = draft_models(
        "DeclarationGaps", MC_MARKS, MC_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: item ITM-0000.",
        rule_example="MC-5", source_help="The record the fact comes from: the finished item and its bill, for example "
                                         "ITM-0000/C.",
        proposal_help="The first that applies: " + "; ".join(MC_PROPOSALS) + ".",
        summary_help="The few lines of summary for the quality manager. May be left empty.")
    register_check(
        app, ctx, path="compliance-scopes/{id}", param="scope_id",
        param_help="The compliance scope's id, for example MCG-9001.",
        kind="compliance scope", holder="QMS", lookup=lambda x: d().get("qms_mc_scopes", {}).get(x),
        whole=lambda s: gaps_of(d(), s, today()), draft_field="gap_drafts", draft_label="declaration_gap_lists",
        draft_path="declaration-gap-lists", models=models,
        get_op=("get_compliance_scope", "Get one compliance scope as held",
                "Read one compliance scope as held: id, name, item_ids and manager_id. Nothing is worked out here. Saved "
                "gap lists are not part of this read: drafts_on_file only counts them. An id the QMS does not hold "
                "answers 404 with the id written out."),
        case_op=("get_declaration_gaps", "Get one compliance scope with its declaration gaps worked out",
                 "Read one compliance scope whole, in one call. First the scope as held. Then, under added_by_the_company: "
                 "the company date; the headline sentence; check_rows: one row for each finished item, with the "
                 "components of its released bill of materials whose declaration is failing, expired, missing or "
                 "incomplete (MC-1 to MC-5), each with the rule, a standing, a sentence, a source and the facts; "
                 "standing_by_row; proposal_the_rules_give; and the sentence on who decides. It writes to no supplier. "
                 "An id the QMS does not hold answers 404 with the id written out."),
        list_op=("list_declaration_gap_lists", "List the gap lists saved on a compliance scope",
                 "Read every gap list saved on one scope, oldest first, each with its version number, who wrote it and "
                 "when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_declaration_gap_list", "Save a declaration gap list for the quality manager (draft)",
                 "Save the gap list of one scope: one row for each row the system gives, each with what the records show, "
                 "the rule, the source and a mark (" + ", ".join(MC_MARKS) + "), then the proposal and an optional "
                 "summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions kept. "
                 "It changes nothing else: nothing is sent to a supplier and no shipment is held. Refused with 422, and "
                 "nothing saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="Nothing is sent to a supplier and no shipment is held.")
