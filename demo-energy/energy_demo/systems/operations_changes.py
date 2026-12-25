"""Operations, part 3: the review of a change against the management of change procedure MC-1 to MC-6 (Management of Change
Review).

For a change the system works out the reviews and the approvals its risk class needs and which are recorded, how long a
temporary change runs, whether the documents to update are listed, and whether a change put into use has its pre-start-up
review. It approves nothing and puts nothing into use.
"""

from __future__ import annotations

from fastapi import Path

from ..common import reg
from ..seed_common import days_between, long_date
from ..seed_operations import APPROVALS_BY_CLASS, REVIEWS_BY_CLASS
from .decisions import held_or_404
from .shared import Check, join, measure, register_check, who

SILENT = "for the change authority, the procedure is silent"
MISSING = "for the change authority, items missing before decision"
READY = "for the change authority, ready for decision"
MARKS = ("met", "complete", "missing", "not met", "does not apply", "rules silent")


def build(d: dict, r: dict, today: str) -> dict:
    cid, ms, risk = r["id"], [], r.get("risk_class")
    # MC-1 risk class
    if risk:
        ms.append(measure("Risk class", "MC-1", "met", f"The change is given the risk class {risk}.", cid))
    else:
        ms.append(measure("Risk class", "MC-1", "rules silent", "No risk class is recorded. The reviews and approvals follow "
                          "from the class, so which ones the change needs cannot be told.", cid))
    # MC-2 reviews and MC-3 approvals
    for rule, kind, needed_by, held_key, field in (("MC-2", "review", REVIEWS_BY_CLASS, "review", "reviews"),
                                                   ("MC-3", "approval", APPROVALS_BY_CLASS, "approval", "approvals")):
        if not risk:
            ms.append(measure(f"{kind.capitalize()}s", rule, "rules silent", f"With no risk class, the {kind}s the change needs "
                              "cannot be told from the procedure.", cid))
            continue
        held = {x[held_key]: x for x in r.get(field) or []}
        for need in needed_by[risk]:
            if need in held:
                x = held[need]
                ms.append(measure(f"{kind.capitalize()} by {need}", rule, "complete", f"A {risk} risk change needs the {kind} "
                                  f"by {need}: recorded by {who(d, x['by'])} on {long_date(x['on'])}.", x["by"]))
            else:
                ms.append(measure(f"{kind.capitalize()} by {need}", rule, "missing", f"A {risk} risk change needs the {kind} by "
                                  f"{need}: none is recorded.", cid))
    # MC-4 temporary change
    if r["change_type"] == "temporary":
        n = days_between(r["starts_on"], r["ends_on"])
        span = f"A temporary change from {long_date(r['starts_on'])} to {long_date(r['ends_on'])}: {n} days"
        if n <= 90:
            exact = "; exactly 90 days is within the rule" if n == 90 else ""
            ms.append(measure("Temporary change", "MC-4", "met", f"{span}, no more than 90 days{exact}.", cid, days=n))
        else:
            ms.append(measure("Temporary change", "MC-4", "not met", f"{span}, more than 90 days.", cid, days=n))
    else:
        ms.append(measure("Temporary change", "MC-4", "does not apply", "A permanent change has no end date.", cid))
    # MC-5 documents
    docs = r.get("documents_to_update") or []
    if docs:
        ms.append(measure("Documents to update", "MC-5", "met", f"Listed: {join(docs)}.", cid, documents=docs))
    else:
        ms.append(measure("Documents to update", "MC-5", "missing", "No drawing or procedure to update is listed.", cid))
    # MC-6 pre-start-up review
    if r["status"] != "in use":
        ms.append(measure("Pre-start-up review", "MC-6", "does not apply", f"The change is {r['status']}, not yet in use.", cid))
    elif r.get("pre_start_up_review"):
        p = r["pre_start_up_review"]
        ms.append(measure("Pre-start-up review", "MC-6", "complete", f"The change is in use; a pre-start-up review is recorded "
                          f"by {who(d, p['by'])} on {long_date(p['on'])}.", p["by"]))
    else:
        ms.append(measure("Pre-start-up review", "MC-6", "missing", f"The change is in use since {long_date(r['starts_on'])} "
                          "and no pre-start-up review is recorded.", cid))
    kind = f"{r['change_type']}, {risk} risk" if risk else f"{r['change_type']}, no risk class recorded"
    headline = (f"{cid}: {r['title'][:1].lower() + r['title'][1:]} on {r['asset_id']} ({kind}); owner {who(d, r['owner'])}; "
                f"raised {long_date(r['raised_on'])}; status {r['status']}.")
    return {"headline": headline, "rule_measures": ms, "owner": who(d, r["owner"])}


CHECK = Check(
    name="change review", op="change_review", records="op_changes", path="/changes/{change_id}/review",
    id_param="change_id", id_example="MOC-3101", kind="change request", system_words="operations system", marks=MARKS,
    proposals=((SILENT, ("rules silent",)), (MISSING, ("missing", "not met"))), default=READY,
    unchanged="The change is unchanged: nothing was approved, rejected or put into use.", build=build,
    case_description=("the owner by name; the reviews and the approvals the risk class needs, each recorded or not; the days a "
                      "temporary change runs; the documents to update; and whether a change in use has its pre-start-up review"),
    who="the change authority", rules_words="the management of change procedure MC-1 to MC-6")


def register(app, ctx) -> None:
    st = ctx.store

    @reg(app, "get", "/changes/{change_id}", "get_change", "Get one change request as held",
         "Read one change request as held: id, title, change type (permanent or temporary), risk class, asset, owner, start "
         "and end dates, status, each review and approval recorded with who and when, the documents to update and any "
         "pre-start-up review. Nothing is worked out here: the review read does that. An id the system does not hold answers "
         "404 with the id written out.")
    def get_change(change_id: str = Path(..., description="The change's id, for example MOC-3101.")):
        r = held_or_404(st.data, "op_changes", change_id, "change request", "operations system")
        return {k: v for k, v in r.items() if not k.endswith("_drafts")}

    register_check(app, st, CHECK, lambda: st.settings.energy_today.isoformat())
