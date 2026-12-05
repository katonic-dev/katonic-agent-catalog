"""ERP, the completed production orders (Production Order Completion Variance), against the rules FV-1 to FV-5.
Registered on the ERP app by erp.build.

For a completed production order the system works out, from its bill of materials and routing, the materials issued, the
labour booked and the quantities completed and scrapped, one row for each component, each operation and the yield, each
with its variance and a standing in the words of the marks, and the proposal the rules give. Nothing here closes an order
or posts a correction.
"""

from __future__ import annotations

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, figure, measure, plural, register_check

FV_MARKS = ("within", "outside tolerance", "missing", "cannot tell")
FV_MISSING = "for the production manager, confirmations missing before closing"
FV_OUTSIDE = "for the production manager, variances to explain before closing"
FV_UNTOLD = "for the production manager, cannot tell: records missing"
FV_READY = "for the production manager, ready to close within tolerance"
FV_PROPOSALS = (FV_MISSING, FV_OUTSIDE, FV_UNTOLD, FV_READY)
MATERIAL_TOLERANCE, LABOUR_TOLERANCE, SCRAP_ALLOWED = 5.0, 10.0, 2.0


def pct(actual, standard) -> float:
    """The variance as a percentage of the standard, to two places."""
    return round((actual - standard) / standard * 100, 2) if standard else 0.0


def hours_words(n) -> str:
    return f"{figure(n)} hour" + ("" if n == 1 else "s")


def variance_of(d: dict, o: dict) -> dict:
    rows: list[dict] = []
    oid, q = o["id"], o["quantity"]
    bom = d.get("erp_boms", {}).get(f"{o['item_id']}/{o['bom_revision']}")
    routing = d.get("erp_routings", {}).get(f"{o['item_id']}/{o['routing_revision']}")
    issues = [x for x in d.get("erp_material_issues", {}).values() if x["order_id"] == oid]
    labour = [x for x in d.get("erp_labour_bookings", {}).values() if x["order_id"] == oid]
    if bom is None:
        rows.append(measure("materials", "FV-4", "cannot tell",
                            f"The bill of materials {o['item_id']}/{o['bom_revision']} is not held.", oid, standard=None))
    for line in (bom or {}).get("lines", []):
        cid = line["component_id"]
        standard = line["quantity_per"] * q
        got = [x for x in issues if x["component_id"] == cid]
        issued = sum(x["quantity"] for x in got)
        if not got:
            rows.append(measure(f"material {cid}", "FV-1", "missing",
                                f"{who(d, cid)}: standard {figure(standard)}; nothing issued to {oid}.", oid,
                                standard=standard, actual=None, variance=None, tolerance=MATERIAL_TOLERANCE))
            continue
        v = pct(issued, standard)
        standing = "within" if abs(v) <= MATERIAL_TOLERANCE else "outside tolerance"
        rows.append(measure(f"material {cid}", "FV-1", standing,
                            f"{who(d, cid)}: standard {figure(standard)}, issued {figure(issued)}, a variance of "
                            f"{figure(v)} per cent against a tolerance of {figure(MATERIAL_TOLERANCE)} per cent.",
                            got[0]["id"], standard=standard, actual=issued, variance=v, tolerance=MATERIAL_TOLERANCE))
    if routing is None:
        rows.append(measure("labour", "FV-4", "cannot tell",
                            f"The routing {o['item_id']}/{o['routing_revision']} is not held, so the standard hours cannot "
                            f"be told.", oid, standard=None))
    for op in (routing or {}).get("operations", []):
        standard = round(op["setup_hours"] + op["run_hours_per_unit"] * q, 2)
        got = [x for x in labour if x["operation"] == op["operation"]]
        hours = round(sum(x["hours"] for x in got), 2)
        label = f"{op['operation']} {op['name']}"
        if not got:
            rows.append(measure(f"operation {op['operation']}", "FV-2", "missing",
                                f"{label}: standard {hours_words(standard)}; no hours booked, so the operation is not "
                                f"confirmed.", oid, standard=standard, actual=None, variance=None, tolerance=LABOUR_TOLERANCE))
            continue
        v = pct(hours, standard)
        standing = "within" if abs(v) <= LABOUR_TOLERANCE else "outside tolerance"
        rows.append(measure(f"operation {op['operation']}", "FV-2", standing,
                            f"{label}: standard {hours_words(standard)}, booked {figure(hours)}, a variance of "
                            f"{figure(v)} per cent against a tolerance of {figure(LABOUR_TOLERANCE)} per cent.", got[0]["id"],
                            standard=standard, actual=hours, variance=v, tolerance=LABOUR_TOLERANCE))
    done, scrap = o.get("quantity_completed"), o.get("quantity_scrapped")
    unaccounted = q - (done or 0) - (scrap or 0)
    scrap_pct = round((scrap or 0) / q * 100, 2)
    if unaccounted != 0:
        standing = "missing"
        s = f"{figure(done)} completed and {figure(scrap)} scrapped of {q}: {figure(unaccounted)} not accounted for."
    else:
        standing = "within" if scrap_pct <= SCRAP_ALLOWED else "outside tolerance"
        s = (f"{figure(done)} completed and {figure(scrap)} scrapped of {q}: scrap of {figure(scrap_pct)} per cent against "
             f"{figure(SCRAP_ALLOWED)} per cent allowed.")
    rows.append(measure("yield", "FV-3", standing, s, oid, quantity=q, completed=done, scrapped=scrap,
                        unaccounted=unaccounted, scrap_pct=scrap_pct, allowed=SCRAP_ALLOWED))
    marks = [x["standing"] for x in rows]
    proposal = (FV_MISSING if "missing" in marks else FV_OUTSIDE if "outside tolerance" in marks else
                FV_UNTOLD if "cannot tell" in marks else FV_READY)
    return {
        "headline": (f"{oid}: {q} of {who(d, o['item_id'])}, completed {long_date(o['completed_on'])}; "
                     f"{plural(len(issues), 'material issue')} and {plural(len(labour), 'labour booking')}."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": f"The production manager {who(d, 'EMP-414')} closes the order.",
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def completed(x):
        o = d().get("erp_production_orders", {}).get(x)
        return o if o and o["status"] == "completed" else None

    @reg(app, "get", "/fv-rules", "get_variance_rules", "Get the completion variance rules FV-1 to FV-5",
         "Read the rules of a completion variance check, FV-1 to FV-5, each with its id, title and words: materials, labour, "
         "yield, records and the proposal. It judges no order.")
    def get_variance_rules():
        return listing(list(d().get("erp_fv_rules", {}).values()), sentence="The variance rules are FV-1 to FV-5.")

    @reg(app, "get", "/material-issues", "list_material_issues", "List the materials issued to orders",
         "List the material issues as held: id, order_id, component_id, quantity and issued_on. It reads only.")
    def list_material_issues():
        items = list(d().get("erp_material_issues", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'material issue')}.")

    @reg(app, "get", "/labour-bookings", "list_labour_bookings", "List the labour booked to orders",
         "List the labour bookings as held: id, order_id, operation, hours, booked_by and booked_on. It reads only.")
    def list_labour_bookings():
        items = list(d().get("erp_labour_bookings", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'labour booking')}.")

    models = draft_models(
        "CompletionVariance", FV_MARKS, FV_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: material ITM-0000; operation OP-10; yield.",
        rule_example="FV-1", source_help="The record the fact comes from, by id: the issue, booking or order.",
        proposal_help="The first that applies: " + "; ".join(FV_PROPOSALS) + ".",
        summary_help="The few lines of summary for the production manager. May be left empty.")
    register_check(
        app, ctx, path="completed-orders/{id}", param="order_id",
        param_help="The completed production order's id, for example PRO-7231.",
        kind="completed production order", holder="ERP", lookup=completed,
        whole=lambda o: variance_of(d(), o), draft_field="variance_drafts", draft_label="completion_variances",
        draft_path="completion-variances", models=models, hide=("readiness_drafts",),
        get_op=("get_completed_order", "Get one completed production order as held",
                "Read one completed production order as held: id, item_id, quantity, bom_revision, routing_revision, "
                "plant_id, completed_on, quantity_completed and quantity_scrapped. Nothing is worked out here. Saved "
                "variance checks are not part of this read: drafts_on_file only counts them. An id the ERP does not hold "
                "as a completed order answers 404 with the id written out."),
        case_op=("get_completion_variance", "Get one completed production order with its variances worked out",
                 "Read one completed production order whole, in one call. First the order as held. Then, under "
                 "added_by_the_company: the headline sentence; check_rows: each component of the bill of materials with "
                 "its standard, the quantity issued and the variance (FV-1), each operation of the routing with its "
                 "standard hours, the hours booked and the variance (FV-2), and the yield (FV-3), each with the rule, a "
                 "standing, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; and the "
                 "sentence on who decides. It closes nothing. An id the ERP does not hold as a completed order answers "
                 "404 with the id written out."),
        list_op=("list_completion_variances", "List the variance checks saved on a completed order",
                 "Read every variance check saved on one completed order, oldest first, each with its version number, who "
                 "wrote it and when, its rows, its proposal and its summary. With none saved the list is empty and a "
                 "sentence says so."),
        save_op=("save_completion_variance", "Save a completion variance check for the production manager (draft)",
                 "Save the variance check of one completed order: one row for each row the system gives, each with what "
                 "the records show, the rule, the source and a mark (" + ", ".join(FV_MARKS) + "), then the proposal and "
                 "an optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier "
                 "versions kept. It changes nothing else: the order is not closed and no correction is posted. Refused "
                 "with 422, and nothing saved, when a mark or the proposal is not one of the words above or no row is "
                 "sent."),
        saved_sentence="The order is not closed and no correction is posted.")
