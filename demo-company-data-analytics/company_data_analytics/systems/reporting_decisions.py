"""Reporting and metrics, the decisions part: the change a member of staff makes in this system, a dashboard retired or
kept, and the rules of who decides. The helper of every change is decisions.py.
"""

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, conflict, not_found, reg
from ..seed_common import long_date
from ..seed_register import named
from ..seed_reporting_decisions import SET
from . import decisions as D

END = "Nothing was changed."


class DashboardDecision(D.StaffBody):
    decision: Literal["retire", "keep"] = Field(..., description="retire or keep.")
    draft_version: D.Version
    reason: D.Reason = Field("", description="Why, in at least 10 characters. Needed to retire a dashboard with no owner on "
                                             "file.")
    note: D.Note = ""


def install(app, ctx: Ctx):
    st = ctx.store

    def decide_dashboard_retirement(
            body: DashboardDecision,
            retirement_review_id: str = Path(..., description="The retirement review's id, for example DTRV-305."),
            dashboard_id: str = Path(..., description="The dashboard's id, for example DTB-9.")):
        with st.lock:
            d = st.data
            review = D.record_or_404(d["rp_retirement_reviews"], "retirement review", retirement_review_id, END)
            board = D.record_or_404(d["rp_dashboards"], "dashboard", dashboard_id, END)
            bid = board["id"]
            if bid not in review["dashboards"]:
                raise not_found("dashboard", bid, f"{review['id']} holds no dashboard with that id. {END}")
            D.person_or_404(d, body.decided_by, END)
            D.once(d, review, END, field="dashboard_decisions", item=bid)
            if board.get("retired_on"):
                raise conflict(f"{bid} {board['name']} was retired on {long_date(board['retired_on'])}, so {review['id']} holds "
                               f"nothing to decide on it. {END}")
            first = next((x for x in review.get("approvals", []) if x["item"] == bid), None)
            owner = board["owner_id"]
            lead = D.holders(d, D.authority_rules(d)["DT-AU-31"], board)[0]["employee_id"]
            if first:
                D.given_once(d, review, body.decided_by, END, item=bid)
                held_as = D.must_hold(d, "DT-AU-31", board, body.decided_by, END, roles=("dashboard owner",))
            elif body.decided_by == owner != lead:
                raise conflict(f"{named(d, owner)} owns {bid} and confirms its retirement once the BI lead, {named(d, lead)}, "
                               f"has decided on it (DT-AU-31). {END}")
            else:
                held_as = D.must_hold(d, "DT-AU-31", board, body.decided_by, END)
            draft = D.saved_draft(review, "retirement_drafts", body.draft_version, "dashboard retirement list", END)
            if first and first["draft_version"] != draft["version"]:
                raise conflict(f"The BI lead decided on version {first['draft_version']} of the list, and {bid} is confirmed on "
                               f"the same version. {END}")
            measures = D.measured(app, "get_retirement_review", review["id"])["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, END, item=bid)
            m = next(m for m in measures if m["item"] == bid)
            if body.decision == "retire" and m["standing"] == "in use":
                raise conflict(f"{m['sentence']} It is in use, and a dashboard in use is not retired (DT-DR-1). {END}")
            if body.decision == "retire" and not owner and not body.reason:
                raise conflict(f"{m['sentence']} To retire a dashboard with no owner on file, the BI lead gives a reason "
                               f"(DT-DR-2, DT-AU-31). {END}")
            waits = body.decision == "retire" and not first and owner not in (None, lead)
            where: dict = {"field": "approvals"} if waits else {
                "field": "dashboard_decisions",
                "items": [x["item"] for x in measures
                          if x["standing"] != "in use" and not d["rp_dashboards"][x["item"]].get("retired_on")]}
            if body.decision == "retire" and not waits:
                board["retired_on"] = st.settings.company_today.isoformat()
            also = ""
            if board.get("retired_on"):
                def still_open(r: dict) -> list:
                    done = {x["item"] for x in r.get("dashboard_decisions", [])}
                    rows = D.measured(app, "get_retirement_review", r["id"])["added_by_the_company"]["measures"]
                    return [x["item"] for x in rows if x["standing"] != "in use" and x["item"] not in done
                            and not d["rp_dashboards"][x["item"]].get("retired_on")]

                also = D.decided_elsewhere([r for r in d["rp_retirement_reviews"].values()
                                            if bid in r["dashboards"] and r is not review], still_open)
            made = D.decide(st, review, decision=body.decision, decided_by=body.decided_by, held_as=held_as,
                            rule_ids=["DT-AU-31"], draft_version=body.draft_version, reason=body.reason, note=body.note,
                            item=bid, **where)
            if waits:
                said = (f"{bid} is not retired yet: its owner, {named(d, owner)}, confirms or keeps it. get_retirement_review "
                        "shows the approval.")
            elif body.decision == "retire":
                said = (f"{bid} is retired and stays in the inventory; nothing is deleted. get_dashboard and list_dashboards "
                        "show retired_on.")
            else:
                said = f"{bid} is kept, and the dashboard is unchanged. get_retirement_review shows the decision."
            return {"applied": True, "kind": "change", "retirement_review_id": review["id"], "dashboard_id": bid,
                    "decision": made, "dashboard": dict(board), "review_status": review["status"],
                    "message": f"The decision on {bid} is recorded in the simulated company. {said}{also}"}

    reg(app, "post", "/retirement-reviews/{retirement_review_id}/dashboards/{dashboard_id}/decision",
        "decide_dashboard_retirement", "Retire or keep a dashboard (change)",
        "Decide one dashboard of a retirement review, resting on a saved retirement list (DT-AU-31). The BI lead decides first. "
        "To keep it ends the matter. To retire a dashboard with an owner other than the BI lead is an approval, "
        "kept in approvals of the review, and the owner then confirms with retire, or keeps the dashboard, on the same "
        "version of the list. With no owner on file the BI lead retires it alone and gives a reason, whatever its use (DT-DR-2). The last decision is added to "
        "dashboard_decisions of the review, and a dashboard retired carries retired_on; it stays in the inventory and nothing "
        "is deleted. The review's status is decided once every dashboard not in use has its last decision or was retired on "
        "another review, also where that retirement is made after the other decisions. "
        + D.refused_when("retirement review, or the review no such dashboard,", END, "the dashboard has its last decision",
                         "the dashboard is already retired", "the BI lead has already approved and decides again",
                         "the owner decides before the BI lead", "the person is neither the BI lead nor, after the BI lead, "
                         "the dashboard's owner", "the draft version is not saved, is not the one the BI lead decided on, or its "
                         "row on the dashboard no longer agrees with the records",
                         "a dashboard marked in use is to be retired (DT-DR-1)",
                         "a dashboard with no owner on file is to be retired with no reason (DT-DR-2)")
        )(decide_dashboard_retirement)

    D.authority_read(app, st, "reporting", SET)
