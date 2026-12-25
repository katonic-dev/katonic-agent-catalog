"""QMS, non-conformance reports against their specification, inspection measurements and gauges (Quality
Non-Conformance Review), with the rules NC-1 to NC-8. Registered on the QMS app by qms.build.

For a report the system works out one row for each measurement (within, outside, or cannot tell when the gauge was out
of calibration), the class of the characteristic, the quantity, the containment, the rework instruction and the earlier
reports on the same part and characteristic, each with a standing in the words of the marks, and the proposal the rules
give. A review dispositions nothing: the disposition and the containment are recorded in qms_decisions.py.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from fastapi import Query

from ..common import Ctx, listing, reg
from ..seed_common import days_between, long_date
from ..seed_erp import name_of, who
from .checks import draft_models, flat, measure, plural, register_check

MARKS = ("within", "outside", "cannot tell", "recorded", "missing", "on file", "none on file", "counted", "not counted")
UNCLEAR = "for the quality engineer, cannot tell from the records"
NONE_OUT = "for the quality engineer, no measurement outside the specification"
CONTAIN = "for the quality engineer, containment to record first"
BOARD = "for the quality engineer, a critical characteristic: the review board decides"
REWORK = "for the quality engineer, disposition to decide, rework instruction on file"
DECIDE = "for the quality engineer, disposition to decide, no rework instruction on file"
PROPOSALS = (UNCLEAR, NONE_OUT, CONTAIN, BOARD, REWORK, DECIDE)
EARLIER_DAYS = 90


def limits(spec: dict) -> tuple[Decimal, Decimal]:
    n = Decimal(spec["nominal"])
    return n - Decimal(spec["minus"]), n + Decimal(spec["plus"])


def gauge_of(d: dict, m: dict) -> tuple[bool, str]:
    """Whether the gauge of a measurement was in calibration on the day, and the day its calibration was due, in words."""
    g = d.get("qms_gauges", {}).get(m["gauge_id"])
    return (g["calibration_due"] >= m["measured_on"], long_date(g["calibration_due"])) if g else (False, "not recorded")


def review_of(d: dict, r: dict) -> dict:
    rows: list[dict] = []
    nid = r["id"]
    spec = d["qms_specifications"].get(r["specification_id"])
    if spec:
        low, high = limits(spec)
        unit = spec["unit"]
        band = f"{low} to {high} {unit}"
    gone = f"The QMS holds no specification {r['specification_id']}, so"

    # NC-1 and NC-2 measurements
    for m in r["measurements"]:
        if spec is None:
            rows.append(measure(f"measurement {m['id']}", "NC-1", "cannot tell",
                                f"{m['sample']}: {m['value']} by {who(d, m['by'])} on {long_date(m['measured_on'])} with "
                                f"{m['gauge_id']}. {gone} the value cannot be held to it.", m["id"], value=m["value"],
                                spec_held=False))
            continue
        ok_gauge, due = gauge_of(d, m)
        v = Decimal(m["value"])
        head = f"{m['sample']}: {m['value']} {unit} by {who(d, m['by'])} on {long_date(m['measured_on'])} with {m['gauge_id']}"
        if not ok_gauge:
            rows.append(measure(f"measurement {m['id']}", "NC-2", "cannot tell",
                                f"{head}; the gauge was due for calibration on {due}, before the measurement, so the value "
                                f"cannot be held to {band} either way.", m["id"], value=m["value"], low=str(low),
                                high=str(high), gauge_in_calibration=False))
            continue
        if low <= v <= high:
            edge = ", exactly on the limit, which is within" if v in (low, high) else ""
            s, standing = f"{head}; within {band}{edge}.", "within"
        else:
            by = (v - high) if v > high else (low - v)
            s, standing = f"{head}; outside {band}, by {by} {unit} {'over' if v > high else 'under'}.", "outside"
        rows.append(measure(f"measurement {m['id']}", "NC-1", standing, s, m["id"], value=m["value"], low=str(low),
                            high=str(high), gauge_in_calibration=True))

    # NC-3 class
    if spec:
        rows.append(measure("class", "NC-3", "recorded",
                            f"{spec['characteristic'].capitalize()} of {spec['item_id']} is a {spec['class']} characteristic "
                            f"({spec['id']}: {spec['nominal']} {unit}, minus {spec['minus']}, plus {spec['plus']})."
                            + (" A non-conformance on it goes to the material review board." if spec["class"] == "critical"
                               else ""), spec["id"], characteristic_class=spec["class"]))
    else:
        rows.append(measure("class", "NC-3", "cannot tell", f"{gone} the class of the characteristic cannot be told.", nid,
                            spec_held=False))

    # NC-4 quantity
    rows.append(measure("quantity", "NC-4", "recorded",
                        f"{r['quantity_affected']} of {r['lot_quantity']} in lot {r['lot']} affected, as the report records.",
                        nid, affected=r["quantity_affected"], lot=r["lot_quantity"]))

    # NC-5 containment
    c = r.get("containment")
    if c:
        rows.append(measure("containment", "NC-5", "recorded", f"Containment recorded: {c['action'].rstrip('.')}, by {who(d, c['by'])}.",
                            nid, containment=True))
    else:
        rows.append(measure("containment", "NC-5", "missing", "No containment is recorded on the report.", nid,
                            containment=False))

    # NC-6 rework instruction
    rwi = [x for x in d.get("qms_rework_instructions", {}).values()
           if spec and x["item_id"] == spec["item_id"] and flat(x["characteristic"]) == flat(spec["characteristic"])]
    released = [x for x in rwi if x["status"] == "released"]
    if spec is None:
        rows.append(measure("rework instruction", "NC-6", "cannot tell",
                            f"{gone} whether a rework instruction is on file for the characteristic cannot be told.", nid,
                            spec_held=False))
    elif released:
        rows.append(measure("rework instruction", "NC-6", "on file",
                            f"Rework instruction {released[0]['id']} for {spec['characteristic']} of {spec['item_id']} is "
                            "released.", released[0]["id"], released=True))
    else:
        extra = f" {rwi[0]['id']} is in {rwi[0]['status']}, not released." if rwi else ""
        rows.append(measure("rework instruction", "NC-6", "none on file",
                            f"No released rework instruction for {spec['characteristic']} of {spec['item_id']}.{extra}",
                            rwi[0]["id"] if rwi else spec["id"], released=False))

    # NC-7 earlier reports
    start = (date.fromisoformat(r["raised_on"]) - timedelta(days=EARLIER_DAYS)).isoformat()
    earlier = sorted((x for x in d["qms_ncrs"].values() if x["id"] != nid and x["item_id"] == r["item_id"]
                      and x["specification_id"] == r["specification_id"] and x["raised_on"] < r["raised_on"]),
                     key=lambda x: x["raised_on"]) if spec else []
    counted = [x for x in earlier if x["raised_on"] >= start]
    parts = [f"{x['id']}, raised {long_date(x['raised_on'])}, {plural(days_between(x['raised_on'], r['raised_on']), 'day')} "
             f"before: {'counted' if x in counted else 'not counted, before ' + long_date(start)}" for x in earlier]
    if spec is None:
        s = f"{gone} earlier reports on the same characteristic cannot be told."
    elif earlier:
        s = (f"{plural(len(counted), 'earlier report')} on {spec['characteristic']} of {spec['item_id']} counted in the "
             f"{EARLIER_DAYS} days from {long_date(start)}: " + "; ".join(parts) + ".")
    else:
        s = f"No earlier report on {spec['characteristic']} of {spec['item_id']}: none counted."
    if spec is None:
        rows.append(measure("earlier non-conformances", "NC-7", "cannot tell", s, nid, spec_held=False))
    else:
        rows.append(measure("earlier non-conformances", "NC-7", "counted" if counted else "not counted", s, nid,
                            count=len(counted), ids=[x["id"] for x in earlier]))

    marks = [x["standing"] for x in rows]
    if "cannot tell" in marks:
        proposal = UNCLEAR
    elif "outside" not in marks:
        proposal = NONE_OUT
    elif "missing" in marks:
        proposal = CONTAIN
    elif spec["class"] == "critical":
        proposal = BOARD
    elif "on file" in marks:
        proposal = REWORK
    else:
        proposal = DECIDE
    done = r.get("disposition")
    about = (f"{spec['characteristic']} ({spec['id']}, {band})" if spec
             else f"specification {r['specification_id']}, which the QMS does not hold")
    return {
        "headline": (f"{nid}: {r['item_id']} {name_of(d, r['item_id'])}, lot {r['lot']}, {about}, raised by "
                     f"{who(d, r['raised_by'])} on {long_date(r['raised_on'])} at {r['work_centre_id']} {name_of(d, r['work_centre_id'])}; status {r['status']}."),
        "check_rows": rows,
        "standing_by_row": {x["item"]: x["standing"] for x in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The disposition is recorded: {done['disposition']}, by {who(d, done['by'])} on "
                    f"{long_date(done['on'])}." if done else
                    f"The material review board decides the disposition, and the quality manager {who(d, 'EMP-415')} records it "
                    "(DR-5)." if spec and spec["class"] == "critical" else
                    f"The quality engineer {who(d, r['raised_by'])} decides the disposition."),
        "specification": spec,
        "earlier_window_starts": long_date(start),
        "reporter_words": r["description"],
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/nc-rules", "get_nc_rules", "Get the non-conformance rules NC-1 to NC-8",
         "Read the non-conformance rules NC-1 to NC-8, each with its id, title and words: measurements, gauges, the class of "
         "the characteristic, the quantity, containment, rework instructions, earlier non-conformances and the proposal. It "
         "judges no report: the check read of a report does that.")
    def get_nc_rules():
        return listing(list(d().get("qms_nc_rules", {}).values()), sentence="The non-conformance rules are NC-1 to NC-8.")

    @reg(app, "get", "/specifications", "list_specifications", "List the specifications of inspected characteristics",
         "List the specifications: id, item_id, characteristic, nominal, minus and plus tolerance, unit and class (critical, "
         "major, minor). An item id gives only that item's. It reads only.")
    def list_specifications(item_id: str | None = Query(None, description="Only this item, for example ITM-2201.")):
        items = [x for x in d().get("qms_specifications", {}).values() if not item_id or x["item_id"] == item_id.strip().upper()]
        return listing(items, sentence=f"Found {plural(len(items), 'specification')}.")

    @reg(app, "get", "/non-conformances", "list_non_conformances", "List the non-conformance reports",
         "List the non-conformance reports as held: id, item_id, specification_id, lot, quantities, raised_on, raised_by, "
         "work_centre_id, status (open, closed), description, containment and measurements, and the disposition and the "
         "supplier notice once recorded. Filters, both optional: an item "
         "and a status. Saved reviews are not listed. It reads only.")
    def list_non_conformances(item_id: str | None = Query(None, description="Only this item, for example ITM-2201."),
                              status: str | None = Query(None, description="open or closed.")):
        items = [{k: v for k, v in x.items() if k not in ("review_drafts", "notice_drafts")} for x in d().get("qms_ncrs", {}).values()
                 if (not item_id or x["item_id"] == item_id.strip().upper()) and (not status or flat(x["status"]) == flat(status))]
        return listing(items, sentence=f"Found {plural(len(items), 'report')}.")

    models = draft_models(
        "NcReview", MARKS, PROPOSALS,
        point_help="The point, in the order of the system's rows, for example: measurement INS-8101-1; class; quantity; "
                   "containment; rework instruction; earlier non-conformances.",
        rule_example="NC-1", source_help="The record the fact comes from, by id: a measurement, a specification, the report.",
        proposal_help="The first that applies: " + "; ".join(PROPOSALS) + ".",
        summary_help="The few lines of summary for the quality engineer. May be left empty.")
    register_check(
        app, ctx, path="non-conformances/{id}", param="ncr_id", param_help="The report's id, for example NCR-8101.",
        kind="non-conformance report", holder="QMS", lookup=lambda x: d().get("qms_ncrs", {}).get(x),
        whole=lambda r: review_of(d(), r), draft_field="review_drafts", draft_label="non_conformance_reviews",
        draft_path="reviews", models=models, hide=("notice_drafts",),
        get_op=("get_non_conformance", "Get one non-conformance report as held",
                "Read one non-conformance report as held: id, item_id, specification_id, lot, quantity_affected, lot_quantity, "
                "raised_on, raised_by, work_centre_id, status, description, containment (empty when none is recorded) and the "
                "measurements, each with its sample, value, gauge, day and who took it. The disposition and the supplier "
                "notice are there once recorded. Nothing is worked out here. Saved "
                "reviews are not part of this read: drafts_on_file only counts them. An id the QMS does not hold answers 404 "
                "with the id written out."),
        case_op=("get_non_conformance_review", "Get one non-conformance report with its review worked out",
                 "Read one non-conformance report whole, in one call. First the report as held. Then, under "
                 "added_by_the_company: the headline sentence; check_rows, one for each measurement (NC-1 within or outside "
                 "the specification, a value exactly on a limit within; NC-2 cannot tell when the gauge was out of "
                 "calibration on the day), then the class of the characteristic (NC-3), the quantity (NC-4), the "
                 "containment (NC-5), the rework instruction (NC-6) and the earlier reports on the same part and "
                 "characteristic in the 90 days before (NC-7), each with the rule, a standing, a sentence, a source and the "
                 "facts; standing_by_row; proposal_the_rules_give; the specification; and the sentence on who decides. Where "
                 "the QMS does not hold the specification the report names, the rows that need it cannot be told and the "
                 "specification is empty. It dispositions nothing. An id the QMS does not hold answers 404 with the id "
                 "written out."),
        list_op=("list_non_conformance_reviews", "List the reviews saved on a non-conformance report",
                 "Read every review saved on one non-conformance report, oldest first, each with its version number, who wrote "
                 "it and when, its rows, its proposal and its summary. With none saved the list is empty and a sentence says so."),
        save_op=("save_non_conformance_review", "Save a non-conformance review for the quality engineer (draft)",
                 "Save the review of one non-conformance report, the paper the quality engineer decides the disposition from: "
                 "one row for each row the system gives, each with what the records show, the rule, the source and a mark ("
                 + ", ".join(MARKS) + "), then the proposal and an optional summary. This is a draft: stored with who wrote "
                 "it, a time and a version number, earlier versions kept. It changes nothing else: no disposition is set and "
                 "the report stays open. Refused with 422, and nothing saved, when a mark or the proposal is not one of the "
                 "words above or no row is sent."),
        saved_sentence="The report is unchanged and no disposition was set.")
