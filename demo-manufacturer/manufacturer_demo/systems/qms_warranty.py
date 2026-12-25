"""QMS, one warranty claim (Warranty Claim Assessment), with the warranty rules WC-1 to WC-5. Registered on the QMS app
by qms.build.

For a claim the system holds the failure to the unit's two-year warranty from shipping, the claim to 30 days from the
failure, the unit's commissioning to whether it is recorded, and the unit's component lots to the non-conformance
reports on them, and gives the proposal the rules give. An assessment accepts or rejects nothing: the decision is
recorded in qms_decisions.py.
"""

from __future__ import annotations

from datetime import date

from ..common import Ctx, listing, reg
from ..seed_common import days_between, long_date
from ..seed_erp import name_of, who
from ..seed_qms_warranty import CLAIM_DAYS, WARRANTY_YEARS
from .checks import draft_models, join, measure, plural, register_check

MARKS = ("in warranty", "out of warranty", "in time", "late", "recorded", "cannot tell", "linked", "none")
OUT = "for the warranty administrator, out of warranty"
LATE = "for the warranty administrator, claim made late"
UNTOLD = "for the warranty administrator, cannot tell: commissioning not recorded"
LINKED = "for the warranty administrator, in warranty, with a non-conformance on the build"
IN = "for the warranty administrator, in warranty, nothing else to look at"
PROPOSALS = (OUT, LATE, UNTOLD, LINKED, IN)


def warranty_end(shipped_on: str) -> str:
    day = date.fromisoformat(shipped_on)
    try:
        return day.replace(year=day.year + WARRANTY_YEARS).isoformat()
    except ValueError:  # shipped on 29 Feb
        return day.replace(year=day.year + WARRANTY_YEARS, day=28).isoformat()


def assessment_of(d: dict, c: dict) -> dict:
    u = d["qms_units"][c["serial"]]
    rows = []
    end = warranty_end(u["shipped_on"])
    inside = c["failed_on"] <= end
    last = " (the warranty's last day, which counts)" if c["failed_on"] == end else ""
    rows.append(measure("warranty", "WC-1", "in warranty" if inside else "out of warranty",
                        f"{u['id']} shipped {long_date(u['shipped_on'])} to {u['customer_id']} {name_of(d, u['customer_id'])}; "
                        f"the warranty runs to {long_date(end)}; the failure on {long_date(c['failed_on'])}{last} is "
                        f"{'in' if inside else 'out of'} warranty.", u["id"], shipped_on=u["shipped_on"], warranty_end=end,
                        failed_on=c["failed_on"]))
    days = days_between(c["failed_on"], c["claimed_on"])
    on_time = days <= CLAIM_DAYS
    rows.append(measure("claim", "WC-2", "in time" if on_time else "late",
                        f"Failed {long_date(c['failed_on'])}, claimed {long_date(c['claimed_on'])}: "
                        f"{plural(days, 'day')} after, {'within' if on_time else 'more than'} {CLAIM_DAYS} days"
                        f"{' (exactly 30 days is in time)' if days == CLAIM_DAYS else ''}.", c["id"], days=days))
    if u["commissioned_on"]:
        rows.append(measure("commissioning", "WC-3", "recorded",
                            f"Commissioned {long_date(u['commissioned_on'])} by {u['commissioned_by']}.", u["id"],
                            recorded=True))
    else:
        rows.append(measure("commissioning", "WC-3", "cannot tell",
                            f"No commissioning is recorded for {u['id']}, so whether it was installed to the manual cannot "
                            f"be told.", u["id"], recorded=False))
    found = sorted((n for n in d.get("qms_ncrs", {}).values() if n.get("lot") in u["component_lots"]), key=lambda n: n["id"])
    if found:
        s = ("Non-conformance reports on the unit's component lots: " + "; ".join(
            f"{n['id']} on {n['item_id']} {name_of(d, n['item_id'])}, lot {n['lot']}, raised {long_date(n['raised_on'])}, "
            f"{n['status']}" for n in found) + ".")
    elif u["component_lots"]:
        s = f"No non-conformance report is held on the unit's component lots {join(u['component_lots'])}."
    else:
        s = "The unit's build records no component lot, and no non-conformance report is linked."
    rows.append(measure("non-conformances", "WC-4", "linked" if found else "none", s,
                        found[0]["id"] if found else u["id"], count=len(found), ids=[n["id"] for n in found]))

    done = c.get("decision")
    marks = [r["standing"] for r in rows]
    if "out of warranty" in marks:
        proposal = OUT
    elif "late" in marks:
        proposal = LATE
    elif "cannot tell" in marks:
        proposal = UNTOLD
    elif "linked" in marks:
        proposal = LINKED
    else:
        proposal = IN
    return {
        "headline": (f"{c['id']}: unit {u['id']}, {u['item_id']} {name_of(d, u['item_id'])}, of {u['customer_id']} "
                     f"{name_of(d, u['customer_id'])}, logged by {who(d, c['logged_by'])}; the failure as claimed: "
                     f"\"{c['failure_words']}\""),
        "check_rows": rows,
        "standing_by_row": {r["item"]: r["standing"] for r in rows},
        "proposal_the_rules_give": proposal,
        "decides": (f"The claim is {c['status']}, by {who(d, done['by'])} on {long_date(done['on'])}." if done else
                    f"The warranty administrator {who(d, 'EMP-412')} decides whether the claim is accepted."),
    }


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    @reg(app, "get", "/wc-rules", "get_wc_rules", "Get the warranty rules WC-1 to WC-5",
         "Read the rules of a warranty claim assessment, WC-1 to WC-5, each with its id, title and words. It judges no claim.")
    def get_wc_rules():
        return listing(list(d().get("qms_wc_rules", {}).values()), sentence="The warranty rules are WC-1 to WC-5.")

    @reg(app, "get", "/units", "list_shipped_units", "List the units shipped",
         "List the units shipped: id (the serial number), item_id, customer_id, shipped_on, commissioned_on (empty when not "
         "recorded), commissioned_by and component_lots. It reads only.")
    def list_shipped_units():
        items = list(d().get("qms_units", {}).values())
        return listing(items, sentence=f"{plural(len(items), 'unit')}.")

    models = draft_models(
        "WarrantyAssessment", MARKS, PROPOSALS,
        point_help="The point, in the order of the system's rows: warranty; claim; commissioning; non-conformances.",
        rule_example="WC-1", source_help="The record the fact comes from, by id: the unit, the claim, a non-conformance report.",
        proposal_help="The first that applies: " + "; ".join(PROPOSALS) + ".",
        summary_help="The few lines of summary for the warranty administrator. May be left empty.")
    register_check(
        app, ctx, path="warranty-claims/{id}", param="claim_id", param_help="The claim's id, for example WCL-9101.",
        kind="warranty claim", holder="QMS", lookup=lambda x: d().get("qms_warranty_claims", {}).get(x),
        whole=lambda c: assessment_of(d(), c), draft_field="assessment_drafts", draft_label="warranty_assessments",
        draft_path="assessments", models=models,
        get_op=("get_warranty_claim", "Get one warranty claim as held",
                "Read one warranty claim as held: id, serial, failed_on, claimed_on, failure_words, logged_by and status, "
                "and the decision once made. "
                "Nothing is worked out here. Saved assessments are not part of this read: drafts_on_file only counts them. "
                "An id the QMS does not hold answers 404 with the id written out."),
        case_op=("get_warranty_assessment", "Get one warranty claim with its assessment worked out",
                 "Read one warranty claim whole, in one call. First the claim as held. Then, under added_by_the_company: the "
                 "headline sentence; check_rows: the failure against the unit's two-year warranty from shipping (WC-1; the "
                 "last day counts), the claim against 30 days from the failure (WC-2; exactly 30 is in time), the unit's "
                 "commissioning (WC-3) and the non-conformance reports on the unit's component lots (WC-4), each with the "
                 "rule, a standing, a sentence, a source and the facts; standing_by_row; proposal_the_rules_give; and the "
                 "sentence on who decides. An id the QMS does not hold answers 404 with the id written out."),
        list_op=("list_warranty_assessments", "List the assessments saved on a warranty claim",
                 "Read every assessment saved on one warranty claim, oldest first, each with its version number, who wrote "
                 "it and when, its rows, its proposal and its summary. With none saved the list is empty and a sentence "
                 "says so."),
        save_op=("save_warranty_assessment", "Save a warranty assessment for the warranty administrator (draft)",
                 "Save the assessment of one warranty claim: one row for each row the system gives, each with what the "
                 "records show, the rule, the source and a mark (" + ", ".join(MARKS) + "), then the proposal and an "
                 "optional summary. This is a draft: stored with who wrote it, a time and a version number, earlier versions "
                 "kept. It changes nothing else: the claim is neither accepted nor rejected and nothing is sent to the "
                 "customer. Refused with 422, and nothing saved, when a mark or the proposal is not one of the words above "
                 "or no row is sent."),
        saved_sentence="The claim was neither accepted nor rejected and nothing was sent to the customer.")
