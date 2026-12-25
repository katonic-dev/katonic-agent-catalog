"""QMS, the non-conformance reports caused by supplier material (Supplier Non-Conformance Notice Draft), against the rules
SN-1 to SN-5. Registered on the QMS app by qms.build.

For a report that records the supplier of the material the system works out, from the report, the supplier lot and goods
receipt, the specification and the costs recorded, one row for the supplier, the lot, the measurements, the cost and the
request, each with a standing in the words of the marks, and the proposal the rules give. A saved notice sends
nothing and charges no one: send_supplier_notice, in qms_decisions.py, records the notice as sent.
"""

from __future__ import annotations

from decimal import Decimal

from ..common import Ctx, listing, reg
from ..seed_common import add_working_days, long_date
from ..seed_erp import supplier_of, who
from .checks import draft_models, measure, plural, register_check
from .qms_ncr import gauge_of, limits

SN_MARKS = ("listed", "missing", "cannot tell")
SN_MISSING = "for the supplier quality engineer, evidence missing before the notice"
SN_UNTOLD = "for the supplier quality engineer, cannot tell: records missing"
SN_READY = "for the supplier quality engineer, notice ready to send"
SN_PROPOSALS = (SN_MISSING, SN_UNTOLD, SN_READY)
CONTAIN_DAYS, ANSWER_DAYS = 2, 10


def notice_of(d: dict, r: dict, today: str) -> dict:
    rows: list[dict] = []
    nid, sup = r["id"], r["supplier_id"]
    held = supplier_of(d, sup) is not None
    rows.append(measure("supplier", "SN-1", "listed" if held else "cannot tell",
                        f"The material came from {who(d, sup)}." if held else
                        f"The report names the supplier {sup}, which the ERP does not hold, so the notice cannot be "
                        f"addressed.", nid, supplier_id=sup, held=held))
    rec = next((x for x in d.get("qms_supplier_receipts", {}).values() if x["ncr_id"] == nid), {})
    lot, grn = rec.get("supplier_lot"), rec.get("receipt_id")
    qty = f"{r['quantity_affected']} affected of a lot of {r['lot_quantity']}"
    if lot and grn:
        s = f"Supplier lot {lot}, received on goods receipt {grn} on {long_date(rec['received_on'])}; {qty}."
    else:
        gone = " and ".join(x for x, v in (("supplier lot", lot), ("goods receipt", grn)) if not v)
        s = f"The {gone} the material came in on {'is' if ' and ' not in gone else 'are'} not recorded; {qty}."
    rows.append(measure("lot", "SN-2", "listed" if lot and grn else "missing", s, grn or nid, supplier_lot=lot,
                        receipt_id=grn, quantity_affected=r["quantity_affected"], lot_quantity=r["lot_quantity"]))
    spec = d.get("qms_specifications", {}).get(r["specification_id"])
    if spec is None:
        rows.append(measure("measurements", "SN-2", "cannot tell",
                            f"The QMS holds no specification {r['specification_id']}, so the measurements cannot be held "
                            f"to it.", nid, spec_held=False, outside=None,
                            gauge_out_of_calibration=None))
    else:
        low, high = limits(spec)
        out = [m for m in r["measurements"] if not (low <= Decimal(m["value"]) <= high)]
        listed = "; ".join(f"{m['id']} {m['sample']}: {m['value']} {spec['unit']}" for m in out)
        s = (f"{spec['characteristic'].capitalize()} of {who(d, spec['item_id'])}, {low} to {high} {spec['unit']}: "
             + (f"{plural(len(out), 'measurement')} outside, {listed}." if out else "no measurement outside."))
        doubtful = [m for m in out if not gauge_of(d, m)[0]]
        for m in doubtful:
            s += (f" {m['id']} was taken on {long_date(m['measured_on'])} with {m['gauge_id']}, due for calibration on "
                  f"{gauge_of(d, m)[1]}, before the measurement: the non-conformance review holds that it cannot be told, and "
                  f"the sender writes why the evidence stands.")
        rows.append(measure("measurements", "SN-2", "listed" if out else "missing", s, out[0]["id"] if out else spec["id"],
                            spec_held=True, outside=[m["id"] for m in out],
                            gauge_out_of_calibration=[m["id"] for m in doubtful]))
    costs = sorted((c for c in d.get("qms_nc_costs", {}).values() if c["ncr_id"] == nid), key=lambda c: c["id"])
    if costs:
        total = sum(Decimal(c["amount"]) for c in costs)
        s = "; ".join(f"{c['id']} {c['kind']}, {c['words']}: {c['currency']} {c['amount']}" for c in costs)
        rows.append(measure("cost", "SN-3", "listed", f"{s}; total {costs[0]['currency']} {total:.2f}.", costs[0]["id"],
                            count=len(costs), total=f"{total:.2f}"))
    else:
        rows.append(measure("cost", "SN-3", "missing", "No cost is recorded against the report.", nid, count=0, total=None))
    contain, answer = add_working_days(today, CONTAIN_DAYS), add_working_days(today, ANSWER_DAYS)
    rows.append(measure("request", "SN-4", "listed",
                        f"Contain the stock at the supplier's works by {long_date(contain)} and answer with a corrective "
                        f"action by {long_date(answer)}.", nid, contain_by=contain, answer_by=answer))
    sent = r.get("supplier_notice")
    marks = [x["standing"] for x in rows]
    proposal = SN_MISSING if "missing" in marks else SN_UNTOLD if "cannot tell" in marks else SN_READY
    return {
        "company_date": today,
        "headline": (f"Notice of non-conformance {nid} to {who(d, sup)}: {r['quantity_affected']} of "
                     f"{who(d, r['item_id'])} found at {who(d, r['work_centre_id'])} on {long_date(r['raised_on'])}. "
                     f"{r['description']}"),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The notice was sent by {who(d, sent['by'])} on {long_date(sent['on'])} and opened {sent['request_id']}; "
                    "it is not sent again." if sent else
                    f"The supplier quality engineer {who(d, 'EMP-408')} sends the notice and decides any charge."),
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    def today() -> str:
        return st.settings.plant_today.isoformat()

    def from_supplier(x):
        r = d().get("qms_ncrs", {}).get(x)
        return r if r and r.get("supplier_id") else None

    @reg(app, "get", "/sn-rules", "get_supplier_notice_rules", "Get the supplier notice rules SN-1 to SN-5",
         "Read the rules of a supplier non-conformance notice, SN-1 to SN-5, each with its id, title and words: the "
         "supplier, the evidence, the cost, the request and the proposal. It judges no report.")
    def get_supplier_notice_rules():
        return listing(list(d().get("qms_sn_rules", {}).values()), sentence="The supplier notice rules are SN-1 to SN-5.")

    @reg(app, "get", "/non-conformance-costs", "list_non_conformance_costs", "List the costs recorded against reports",
         "List the costs recorded against non-conformance reports as held: id, ncr_id, kind, words, amount and currency. "
         "It reads only.")
    def list_non_conformance_costs():
        items = list(d().get("qms_nc_costs", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'cost')}.")

    models = draft_models(
        "SupplierNotice", SN_MARKS, SN_PROPOSALS,
        point_help="The point, in the order of the system's rows: supplier; lot; measurements; cost; request.",
        rule_example="SN-2", source_help="The record the fact comes from, by id: the report, receipt, measurement or cost.",
        proposal_help="The first that applies: " + "; ".join(SN_PROPOSALS) + ".",
        summary_help="The notice and request to the supplier, in a few lines, for the supplier quality engineer. May be left "
                     "empty.")
    register_check(
        app, ctx, path="supplier-non-conformances/{id}", param="ncr_id",
        param_help="The id of a non-conformance report caused by supplier material, for example NCR-7821.",
        kind="non-conformance report caused by supplier material", holder="QMS", lookup=from_supplier,
        whole=lambda r: notice_of(d(), r, today()), draft_field="notice_drafts", draft_label="supplier_notices",
        draft_path="supplier-notices", models=models, hide=("review_drafts",),
        get_op=("get_supplier_non_conformance", "Get one non-conformance report caused by supplier material as held",
                "Read one non-conformance report that records the supplier of the material, as held: id, item_id, "
                "specification_id, lot, quantity_affected, lot_quantity, raised_on, work_centre_id, status, description, "
                "measurements and supplier_id, and the supplier notice once sent. Nothing is worked out here. Saved notices are not part of this read: "
                "drafts_on_file only counts them. An id the QMS does not hold, or a report with no supplier recorded, "
                "answers 404 with the id written out."),
        case_op=("get_supplier_notice", "Get one report caused by supplier material with its notice worked out",
                 "Read one non-conformance report caused by supplier material whole, in one call. First the report as "
                 "held. Then, under added_by_the_company: the company date; the headline, the opening of the notice; "
                 "check_rows: the supplier (SN-1), the supplier lot and goods receipt with the quantity affected and each "
                 "measurement outside its specification, with a word where its gauge was out of calibration (SN-2), each cost recorded with the total (SN-3) and the request "
                 "with its days (SN-4), each with the rule, a standing, a sentence, a source and the facts; "
                 "standing_by_row; proposal_the_rules_give; and the sentence on who decides. It sends nothing. An id the "
                 "QMS does not hold, or a report with no supplier recorded, answers 404 with the id written out."),
        list_op=("list_supplier_notices", "List the notices saved on a report caused by supplier material",
                 "Read every notice saved on one report, oldest first, each with its version number, who wrote it and "
                 "when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_supplier_notice", "Save a supplier non-conformance notice for the supplier quality engineer (draft)",
                 "Save the notice of one report caused by supplier material: one row for each row the system gives, each "
                 "with what the records show, the rule, the source and a mark (" + ", ".join(SN_MARKS) + "), then the "
                 "proposal and an optional summary. This is a draft: stored with who wrote it, a time and a version "
                 "number, earlier versions kept. It changes nothing else: nothing is sent to the supplier and no one is "
                 "charged. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above "
                 "or no row is sent."),
        saved_sentence="Nothing is sent to the supplier and no one is charged.")
