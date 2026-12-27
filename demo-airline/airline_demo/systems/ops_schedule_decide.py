"""Operations, the decision on a schedule change request: a change made in the name of a member of network planning, on a
saved review, and the read of its rules SCR-1 and SCR-2.

The six constraints are measured again on the live records. The decision is kept on the request under decision. It files
no slot and moves no flight.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from .decisions import (DraftVersion, StaffName, WrittenText, applied, refuse, register_rules, saved_draft, stamp,
                        taken_before)
from .ops_schedule import change_or_404, whole

NOTHING = "Nothing was decided."


class ScheduleDecision(ForgivingModel):
    draft_version: DraftVersion = Field(..., description=(
        "The version of the schedule change review the decision stands on, as list_schedule_change_reviews gives it."))
    decision: Literal["approved", "rejected"] = Field(..., description="One of: approved; rejected.")
    reason: WrittenText = Field(..., description="Why the request is approved or rejected, in the person's words.")
    decided_by: StaffName = Field(..., description="The name of the member of staff who decides.")


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    @reg(app, "post", "/schedule-changes/{change_id}/decision", "decide_schedule_change",
         "Record the decision on a schedule change request (change)",
         "Record that one schedule change request is approved or rejected, with the reason, on a saved review and in the "
         "name of the member of staff who decides. The six constraints of the review are measured again on the records as "
         "they stand (SCR-1 and SCR-2, list_schedule_decision_rules): a change is approved only when each is kept or does "
         "not apply, and may be rejected for any reason given. The answer gives the decision and the standing of each "
         "constraint. It files no slot, gives none back and moves no flight. Answers 404 when the request is not held. "
         "Refused with 409, and nothing decided, when: the request was decided before, with who decided it and when; the "
         "review version is not saved; or an approval is asked while a constraint is broken or cannot be told, each named "
         "with what the records show. Refused with 422 when a field is missing or blank, or the decision is another word.")
    def decide_schedule_change(body: ScheduleDecision,
                               change_id: str = Path(..., description="The change request's id, for example SCH-6101.")):
        with st.lock:
            c = change_or_404(st.data, change_id)
            if c.get("decision"):
                raise taken_before(f"{c['id']} was {c['decision']['decision']}", c["decision"],
                                   f"A request is decided once under SCR-2. {NOTHING}")
            saved_draft(c, "review_drafts", body.draft_version, "schedule change review", NOTHING)
            worked = whole(st.data, c, ctx.settings.airline_today.isoformat())["added_by_the_system"]
            open_rows = [r for r in worked["rows"] if r["standing"] in ("broken", "cannot tell")]
            if body.decision == "approved" and open_rows:
                raise refuse(f"{c['id']} is not approved under SCR-1. " + " ".join(
                    f"{r['item']}, {r['standing']}: {r['sentence']}" for r in open_rows), NOTHING)
            step = stamp(ctx, body.decided_by, decision=body.decision, reason=body.reason, draft_version=body.draft_version)
            c["decision"] = step
            st.save()
            return applied(c["id"], f"{c['id']} is {body.decision} by {body.decided_by}. No slot is filed and no flight is moved.",
                           decision=step, standing_by_item=worked["standing_by_item"],
                           schedule_change={k: v for k, v in c.items() if not k.endswith("_drafts")})

    register_rules(app, ctx, path="/schedule-decision-rules", op="list_schedule_decision_rules",
                   record_set="op_schedule_decision_rules", title="schedule decision rules",
                   about="what the decision on a schedule change request must meet.")
