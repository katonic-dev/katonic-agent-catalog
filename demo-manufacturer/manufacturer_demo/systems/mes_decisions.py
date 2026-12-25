"""MES, the changes named staff make, and the rules they are held to. Registered on the MES app by mes.build."""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from . import mes_batch
from .decisions import (DraftVersion, OptionalText, StaffId, applied, changing, once, person_for, record_of, refuse,
                        register_rules, saved_draft, signed, still_true)

REVIEWER = "quality assurance reviewer"
CHECK = "batch record check"
DECISIONS = ("release", "reject", "send back")
DECISION_FOR = {  # proposal of the check -> the one decision DR-8 allows, and why
    mes_batch.COMPLETE: ("release", "The record is complete, so it is released"),
    mes_batch.OUTSIDE: ("reject", "A test is outside its limits, so the batch is rejected and never released"),
    mes_batch.INCOMPLETE: ("send back", "The record is incomplete, so it goes back for correction and is neither released nor "
                                        "rejected"),
    mes_batch.MISSING: ("send back", "A test result is missing, so the record goes back for correction and is neither "
                                     "released nor rejected"),
}


class BatchDecision(ForgivingModel):
    decision: Literal[DECISIONS] = Field(..., description=(
        "One of: release (the record is complete), reject (a test is outside its limits), send back (the record is "
        "incomplete or a test result is missing)."))
    decided_by: StaffId = Field(..., description=(
        "The quality assurance reviewer who decides, by employee id, for example EMP-413."))
    draft_version: DraftVersion = Field(..., description="The version of the saved batch record check the decision rests on.")
    reason: OptionalText = Field("", description="Why the batch is rejected or the record sent back. Needed for both; may be "
                                                 "left empty for a release.")


def register(app, ctx: Ctx) -> None:
    register_rules(app, ctx, "mes", "MES")

    @reg(app, "post", "/batch-records/{batch_record_id}/decision", "decide_batch_release",
         "Release, reject or send back a closed batch record (change)",
         "Record the quality assurance reviewer's decision on one closed batch record: release, reject or send back for "
         "correction. The record is checked again at the decision against BR-1 to BR-4, and DR-8 allows one decision for "
         "each result: a complete record is released; a batch with a test outside its limits is rejected; a record with a "
         "step unsigned, a lot not released or a test result missing is sent back. The decision is kept on the record as "
         "batch_decision, with the version of the check it rests on, the reason, by whom and on which day. No signature, "
         "lot, result or status is changed. Refused with 409, and nothing changed: the person is not held or is not the "
         "quality assurance reviewer (DR-1); a decision is already recorded (DR-2); the check has no saved version with that "
         "number, or the version holds another proposal than the rules give (DR-3); the decision is not the one DR-8 allows; "
         "a rejection or a record sent back has no reason (DR-8). A batch record the MES does not hold answers 404, and a "
         "body that cannot be read 422.")
    def decide_batch_release(body: BatchDecision,
                             batch_record_id: str = Path(..., description="The batch record's id, for example BR-4101.")):
        with changing(ctx) as d:
            b = record_of(d["mes_batch_records"], batch_record_id, "batch record", "MES")
            person = person_for(d, body.decided_by, REVIEWER)
            once(d, b, "batch_decision", "a decision")
            draft = saved_draft(b, "check_drafts", body.draft_version, CHECK)
            check = mes_batch.check_of(d, b)
            still_true(b["id"], draft, check["proposal_the_rules_give"], CHECK)
            allowed, why = DECISION_FOR[check["proposal_the_rules_give"]]
            if body.decision != allowed:
                found = " ".join(r["sentence"] for r in check["check_rows"] if r["standing"] in mes_batch.AGAINST)
                raise refuse(f"{b['id']} cannot be {mes_batch.DONE[body.decision]}. {found + ' ' if found else ''}{why}", "DR-8")
            if allowed != "release" and not body.reason:
                raise refuse(f"{b['id']} cannot be {mes_batch.DONE[allowed]} without a reason. Give the reason", "DR-8")
            b["batch_decision"] = signed(ctx, person, decision=allowed, draft_version=draft["version"], reason=body.reason)
            return applied("batch_record_id", b["id"], "batch_decision", b["batch_decision"],
                           f"{mes_batch.decided(d, b)} No signature, lot or result was changed.")
