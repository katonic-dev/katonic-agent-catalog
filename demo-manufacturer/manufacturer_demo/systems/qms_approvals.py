"""QMS, the part approval packages suppliers submit (Production Part Approval Check), against the rules PA-1 to PA-5.
Registered on the QMS app by qms.build.

For a part approval package the system works out, from the drawing it names and the elements its submission level
requires, one row for the drawing and one for each element the level requires, each with a standing in the words of the
marks, and the proposal the rules give. Nothing here approves or rejects a part or writes to a supplier.
"""

from __future__ import annotations

from decimal import Decimal

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, measure, register_check

PA_MARKS = ("present", "missing", "failing", "cannot tell")
PA_FAIL = "for the supplier quality engineer, elements failing the drawing"
PA_MISSING = "for the supplier quality engineer, elements missing for the level"
PA_UNTOLD = "for the supplier quality engineer, cannot tell: records missing"
PA_READY = "for the supplier quality engineer, complete for the level, ready to decide"
PA_PROPOSALS = (PA_FAIL, PA_MISSING, PA_UNTOLD, PA_READY)
CPK_NEEDED = Decimal("1.67")
SIMPLE = {"warrant": "PA-2", "control plan": "PA-2", "process flow": "PA-2"}


def dimensional_row(p: dict, drawing) -> dict:
    if drawing is None:
        return measure("dimensional results", "PA-3", "cannot tell",
                       f"The drawing {p['drawing_id']} is not held, so the results cannot be held to it.", p["id"],
                       outside=None, without=None)
    got = {x["balloon"]: x["value"] for x in p.get("dimensional_results", [])}
    parts, outside, without = [], [], []
    for ch in drawing["characteristics"]:
        b = ch["balloon"]
        low = Decimal(ch["nominal"]) - Decimal(ch["minus"])
        high = Decimal(ch["nominal"]) + Decimal(ch["plus"])
        if b not in got:
            without.append(b)
            parts.append(f"balloon {b} {ch['characteristic']}, {low} to {high}: no result")
            continue
        inside = low <= Decimal(got[b]) <= high
        if not inside:
            outside.append(b)
        parts.append(f"balloon {b} {ch['characteristic']}, {low} to {high}: {got[b]}, {'inside' if inside else 'outside'}")
    standing = "failing" if outside else "missing" if without else "present"
    return measure("dimensional results", "PA-3", standing, "; ".join(parts) + ".", p["documents"].get("dimensional results")
                   or p["id"], outside=outside, without=without)


def capability_row(p: dict, drawing) -> dict:
    doc = p["documents"].get("capability study")
    if drawing is None:
        return measure("capability study", "PA-4", "cannot tell",
                       f"The drawing {p['drawing_id']} is not held, so its key characteristics cannot be told.", p["id"],
                       below=None, without=None, document=doc)
    if not doc:
        return measure("capability study", "PA-4", "missing", "The package holds no capability study.", p["id"],
                       below=[], without=[], document=None)
    got = {x["balloon"]: x["cpk"] for x in p.get("capability", [])}
    parts, below, without = [], [], []
    for ch in (c for c in drawing["characteristics"] if c["key"]):
        b = ch["balloon"]
        if b not in got:
            without.append(b)
            parts.append(f"key balloon {b} {ch['characteristic']}: no index")
        else:
            ok = Decimal(got[b]) >= CPK_NEEDED
            if not ok:
                below.append(b)
            parts.append(f"key balloon {b} {ch['characteristic']}: {got[b]}, {'at least' if ok else 'below'} {CPK_NEEDED}")
    standing = "failing" if below else "missing" if without else "present"
    return measure("capability study", "PA-4", standing, f"{doc}: " + "; ".join(parts) + ".", doc, below=below,
                   without=without, document=doc)


def approval_of(d: dict, p: dict) -> dict:
    rows: list[dict] = []
    drawing = d.get("qms_drawings", {}).get(p["drawing_id"])
    if drawing is None:
        rows.append(measure("drawing", "PA-1", "cannot tell", f"The QMS holds no drawing {p['drawing_id']}.", p["id"],
                            held=False, current=None, made_to=p["drawing_revision"]))
    else:
        ok = drawing["revision"] == p["drawing_revision"]
        s = (f"{drawing['id']} for {who(d, drawing['item_id'])}: the package is made to revision {p['drawing_revision']}"
             + (", the current revision." if ok else f"; the current revision is {drawing['revision']}."))
        rows.append(measure("drawing", "PA-1", "present" if ok else "failing", s, drawing["id"], held=True,
                            current=drawing["revision"], made_to=p["drawing_revision"]))
    level = d.get("qms_submission_levels", {}).get(str(p["level"]), {"elements": []})
    for element in level["elements"]:
        doc = p["documents"].get(element)
        if element in SIMPLE:
            rows.append(measure(element, SIMPLE[element], "present" if doc else "missing",
                                f"{element.capitalize()}: {doc} on file." if doc else
                                f"The package holds no {element}; level {p['level']} requires it.", doc or p["id"],
                                document=doc))
        elif element == "dimensional results":
            rows.append(dimensional_row(p, drawing))
        elif element == "material results":
            m = p.get("material_result")
            if not m:
                rows.append(measure(element, "PA-3", "missing",
                                    f"The package holds no material results; level {p['level']} requires them.", p["id"],
                                    result=None))
            else:
                rows.append(measure(element, "PA-3", "present" if m["result"] == "pass" else "failing",
                                    f"Material results, {m['standard']}: {m['result']}.", doc or p["id"], result=m["result"]))
        elif element == "capability study":
            rows.append(capability_row(p, drawing))
    marks = [x["standing"] for x in rows]
    proposal = (PA_FAIL if "failing" in marks else PA_MISSING if "missing" in marks else
                PA_UNTOLD if "cannot tell" in marks else PA_READY)
    return {
        "headline": (f"{p['id']}: level {p['level']} part approval package for {who(d, p['item_id'])} from "
                     f"{who(d, p['supplier_id'])}, submitted {long_date(p['submitted_on'])}; the level requires "
                     f"{', '.join(level['elements'])}."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The supplier quality engineer {who(d, 'EMP-408')} approves or rejects the part.",
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/pa-rules", "get_part_approval_rules", "Get the part approval rules PA-1 to PA-5",
         "Read the rules of a part approval check, PA-1 to PA-5, each with its id, title and words: the drawing, the "
         "elements of the level, the dimensional and material results, capability and the proposal. It judges no package.")
    def get_part_approval_rules():
        return listing(list(d().get("qms_pa_rules", {}).values()), sentence="The part approval rules are PA-1 to PA-5.")

    @reg(app, "get", "/drawings", "list_drawings", "List the drawings with their ballooned characteristics",
         "List the drawings as held: id, item_id, revision and characteristics, each with its balloon, characteristic, "
         "nominal, minus, plus and whether it is a key characteristic. It reads only.")
    def list_drawings():
        items = list(d().get("qms_drawings", {}).values())
        return listing(items, sentence=f"{len(items)} drawings.")

    models = draft_models(
        "PartApproval", PA_MARKS, PA_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: drawing; warrant; dimensional results.",
        rule_example="PA-2", source_help="The record the fact comes from, by id: the drawing, the document or the package.",
        proposal_help="The first that applies: " + "; ".join(PA_PROPOSALS) + ".",
        summary_help="The few lines of summary for the supplier quality engineer. May be left empty.")
    register_check(
        app, ctx, path="part-approvals/{id}", param="package_id",
        param_help="The part approval package's id, for example PAP-7901.",
        kind="part approval package", holder="QMS", lookup=lambda x: d().get("qms_part_approvals", {}).get(x),
        whole=lambda p: approval_of(d(), p), draft_field="approval_drafts", draft_label="part_approval_checks",
        draft_path="part-approval-checks", models=models,
        get_op=("get_part_approval", "Get one part approval package as held",
                "Read one part approval package as held: id, supplier_id, item_id, drawing_id, drawing_revision, level, "
                "submitted_on, status, documents, dimensional_results, material_result and capability. Nothing is worked "
                "out here. Saved checks are not part of this read: drafts_on_file only counts them. An id the QMS does not "
                "hold answers 404 with the id written out."),
        case_op=("get_part_approval_check", "Get one part approval package with its elements worked out",
                 "Read one part approval package whole, in one call. First the package as held. Then, under "
                 "added_by_the_company: the headline sentence, with the elements the level requires; check_rows: the "
                 "drawing at its current revision (PA-1) and each element the level requires (PA-2), the dimensional and "
                 "material results held to the drawing (PA-3) and the capability of each key characteristic (PA-4), each "
                 "with the rule, a standing, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; "
                 "and the sentence on who decides. It approves nothing. An id the QMS does not hold answers 404 with the "
                 "id written out."),
        list_op=("list_part_approval_checks", "List the checks saved on a part approval package",
                 "Read every check saved on one part approval package, oldest first, each with its version number, who "
                 "wrote it and when, its rows, its proposal and its summary. With none saved the list is empty and a "
                 "sentence says so."),
        save_op=("save_part_approval_check", "Save a part approval check for the supplier quality engineer (draft)",
                 "Save the check of one part approval package: one row for each row the system gives, each with what the "
                 "records show, the rule, the source and a mark (" + ", ".join(PA_MARKS) + "), then the proposal and an "
                 "optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier "
                 "versions kept. It changes nothing else: the part is not approved or rejected and nothing is sent to the "
                 "supplier. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above "
                 "or no row is sent."),
        saved_sentence="The part is not approved or rejected and nothing is sent to the supplier.")
