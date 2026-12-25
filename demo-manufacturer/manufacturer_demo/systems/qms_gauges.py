"""QMS, the gauge calibrations (Gauge Calibration Failure Impact), against the rules GI-1 to GI-5. Registered on the QMS
app by qms.build.

For a failed calibration the system works out, from the gauge's calibrations, the inspections taken with it and the lots
those inspections passed, one row for the calibration, one for the last good calibration before it, one for each
inspection taken with the gauge since then and one for each lot an inspection passed, with what was shipped of it, each
with a standing in the words of the marks, and the proposal the rules give. Nothing here quarantines a lot or recalls a
unit.
"""

from __future__ import annotations

from fastapi import Query

from ..common import Ctx, listing, reg
from ..seed_common import long_date
from ..seed_erp import who
from .checks import draft_models, join, measure, plural, register_check

GI_MARKS = ("failed", "passed", "recorded", "cannot tell", "none", "rejected", "shipped", "partly shipped", "in stock")
GI_SHIPPED = "for the quality engineer, shipped units to assess"
GI_MISSING = "for the quality engineer, cannot tell: records missing"
GI_STOCK = "for the quality engineer, lots in stock to assess"
GI_NOTHING = "for the quality engineer, nothing to trace"
GI_PROPOSALS = (GI_SHIPPED, GI_MISSING, GI_STOCK, GI_NOTHING)


def lot_standing(quantity, shipped) -> str:
    """GI-4: shipped when all of the lot is shipped, partly shipped when some is, in stock when none is."""
    if quantity is None:
        return "cannot tell"
    if shipped <= 0:
        return "in stock"
    return "shipped" if shipped >= quantity else "partly shipped"


def gauge_impact_of(d: dict, c: dict) -> dict:
    rows: list[dict] = []
    cid, gid = c["id"], c["gauge_id"]
    g = d.get("qms_gauges", {}).get(gid, {})
    gauge_words = f"{gid} {g.get('name', '')}".strip()
    failed = c["result"] == "fail"
    rows.append(measure("calibration", "GI-1", "failed" if failed else "passed",
                        f"{cid} on {long_date(c['calibrated_on'])} by {who(d, c['calibrated_by'])}: {gauge_words} "
                        f"{'failed' if failed else 'passed'}, as found {c['as_found']}.", cid, result=c["result"]))
    lots_seen: list[str] = []
    if failed:
        good = sorted((x for x in d.get("qms_calibrations", {}).values()
                       if x["gauge_id"] == gid and x["result"] == "pass" and x["calibrated_on"] <= c["calibrated_on"]),
                      key=lambda x: x["calibrated_on"])
        if not good:
            rows.append(measure("last good calibration", "GI-2", "cannot tell",
                                f"No good calibration of {gid} is held before {cid}, so the measurements to trace cannot be "
                                f"told.", gid, since=None))
        else:
            last = good[-1]
            since = last["calibrated_on"]
            rows.append(measure("last good calibration", "GI-2", "recorded",
                                f"The last good calibration of {gid} before {cid} is {last['id']} on {long_date(since)}; "
                                f"measurements from {long_date(since)} to {long_date(c['calibrated_on'])} are traced.",
                                last["id"], since=since))
            found = sorted((x for x in d.get("qms_inspections", {}).values()
                            if x["gauge_id"] == gid and since <= x["inspected_on"] <= c["calibrated_on"]),
                           key=lambda x: (x["inspected_on"], x["id"]))
            if not found:
                rows.append(measure("inspections", "GI-3", "none",
                                    f"No inspection was taken with {gid} from {long_date(since)} to "
                                    f"{long_date(c['calibrated_on'])}.", gid, count=0))
            for x in found:
                rows.append(measure(f"inspection {x['id']}", "GI-3", x["result"],
                                    f"{x['id']} on {long_date(x['inspected_on'])} by {who(d, x['inspected_by'])}: "
                                    f"{x['characteristic']} of {who(d, x['item_id'])}, lot {x['lot_id']}, {x['result']} on "
                                    f"{gid}.", x["id"], result=x["result"], on=x["inspected_on"], since=since,
                                    until=c["calibrated_on"]))
                if x["result"] == "passed" and x["lot_id"] not in lots_seen:
                    lots_seen.append(x["lot_id"])
            for lot_id in lots_seen:
                lot = d.get("qms_lots", {}).get(lot_id)
                if not lot:
                    rows.append(measure(f"lot {lot_id}", "GI-4", "cannot tell",
                                        f"The QMS holds no lot {lot_id}, so what was shipped of it cannot be told.", lot_id,
                                        quantity=None, shipped=None))
                    continue
                ships = lot["shipments"]
                shipped = sum(s["quantity"] for s in ships)
                standing = lot_standing(lot["quantity"], shipped)
                where = (". Shipped " + join(f"{s['quantity']} to {who(d, s['customer_id'])} on "
                                             f"{long_date(s['shipped_on'])}" for s in ships)) if ships else ""
                rows.append(measure(f"lot {lot_id}", "GI-4", standing,
                                    f"{lot_id}, {plural(lot['quantity'], 'unit')} of {who(d, lot['item_id'])} made "
                                    f"{long_date(lot['made_on'])}: {shipped} shipped and {lot['quantity'] - shipped} in "
                                    f"stock{where}.", lot_id, quantity=lot["quantity"], shipped=shipped))

    marks = [x["standing"] for x in rows]
    proposal = (GI_SHIPPED if ("shipped" in marks or "partly shipped" in marks) else
                GI_MISSING if "cannot tell" in marks else
                GI_STOCK if "in stock" in marks else GI_NOTHING)
    return {
        "headline": (f"{cid}: {gauge_words} failed on {long_date(c['calibrated_on'])}; {plural(len(lots_seen), 'lot')} "
                     f"passed on it since its last good calibration." if failed else
                     f"{cid}: {gauge_words} passed on {long_date(c['calibrated_on'])}; nothing to trace."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The quality engineer {who(d, 'EMP-406')} decides on any quarantine, recall or notice to a "
                    f"customer."),
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/gi-rules", "get_calibration_rules", "Get the gauge calibration rules GI-1 to GI-5",
         "Read the rules of a review of a failed gauge calibration, GI-1 to GI-5, each with its id, title and words: the "
         "failed calibration, the last good calibration, the inspections, the lots and shipped units, and the proposal. It "
         "judges no calibration.")
    def get_calibration_rules():
        return listing(list(d().get("qms_gi_rules", {}).values()), sentence="The calibration rules are GI-1 to GI-5.")

    @reg(app, "get", "/inspections", "list_inspections", "List the inspections taken with a gauge",
         "List the inspections as held: id, gauge_id, inspected_on, item_id, lot_id, characteristic, result (passed, "
         "rejected) and inspected_by. Give gauge_id to list one gauge's. It reads only.")
    def list_inspections(gauge_id: str | None = Query(None, description="Only this gauge, for example GAU-312.")):
        items = [x for x in d().get("qms_inspections", {}).values()
                 if not gauge_id or x["gauge_id"] == gauge_id.strip().upper()]
        return listing(items, sentence=f"{plural(len(items), 'inspection')}.")

    @reg(app, "get", "/lots", "list_lots", "List the lots with what was shipped of each",
         "List the lots as held: id, item_id, quantity, made_on and shipments (customer_id, quantity, shipped_on). It "
         "reads only.")
    def list_lots():
        items = list(d().get("qms_lots", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'lot')}.")

    models = draft_models(
        "GaugeImpact", GI_MARKS, GI_PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: calibration; last good calibration; "
                   "inspection INS-7411; lot LOT-7411.",
        rule_example="GI-4", source_help="The record the fact comes from, by id: the calibration, inspection or lot.",
        proposal_help="The first that applies: " + "; ".join(GI_PROPOSALS) + ".",
        summary_help="The few lines of summary for the quality engineer. May be left empty.")
    register_check(
        app, ctx, path="calibrations/{id}", param="calibration_id",
        param_help="The calibration's id, for example GCR-7401.",
        kind="calibration", holder="QMS", lookup=lambda x: d().get("qms_calibrations", {}).get(x),
        whole=lambda c: gauge_impact_of(d(), c), draft_field="impact_drafts", draft_label="gauge_impacts",
        draft_path="gauge-impacts", models=models,
        get_op=("get_calibration", "Get one gauge calibration as held",
                "Read one gauge calibration as held: id, gauge_id, calibrated_on, result (pass, fail), as_found and "
                "calibrated_by. Nothing is worked out here. Saved impact reviews are not part of this read: drafts_on_file "
                "only counts them. An id the QMS does not hold answers 404 with the id written out."),
        case_op=("get_gauge_impact", "Get one gauge calibration with its impact worked out",
                 "Read one calibration whole, in one call. First the calibration as held. Then, under "
                 "added_by_the_company: the headline sentence; check_rows: the calibration (GI-1), the last good "
                 "calibration before it (GI-2), each inspection taken with the gauge since then with its result (GI-3) and "
                 "each lot an inspection passed with what was shipped of it, to whom and when (GI-4), each with the rule, a "
                 "standing, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; and the sentence "
                 "on who decides. It quarantines nothing. An id the QMS does not hold answers 404 with the id written out."),
        list_op=("list_gauge_impacts", "List the impact reviews saved on a calibration",
                 "Read every impact review saved on one calibration, oldest first, each with its version number, who wrote "
                 "it and when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says "
                 "so."),
        save_op=("save_gauge_impact", "Save a gauge calibration impact review for the quality engineer (draft)",
                 "Save the impact review of one failed calibration: one row for each row the system gives, each with what "
                 "the records show, the rule, the source and a mark (" + ", ".join(GI_MARKS) + "), then the proposal and an "
                 "optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions "
                 "kept. It changes nothing else: no lot is quarantined and no unit is recalled. Refused with 422, and "
                 "nothing saved, when a mark or the proposal is not one of the words above or no row is sent."),
        saved_sentence="No lot is quarantined and no unit is recalled.")
