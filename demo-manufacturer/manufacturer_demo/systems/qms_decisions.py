"""QMS, the changes named staff make, and the rules they are held to: the containment and the disposition of a
non-conformance report, the notice to a supplier, the effectiveness check of a corrective action and the decision on a
warranty claim. Registered on the QMS app by qms.build.

Each change reads the facts again through the check of its record (review_of, notice_of, assessment_of), so that no rule is
kept twice, makes every check, and only then writes.
"""

from __future__ import annotations

from typing import Literal

from fastapi import Path
from pydantic import Field

from ..common import Ctx, ForgivingModel, reg
from ..seed_common import add_working_days, long_date
from ..seed_erp import supplier_of, who
from .checks import join, plural
from .decisions import (DraftVersion, OptionalText, StaffId, WrittenText, applied, changing, once, person_for, plant_at,
                        record_of, refuse, register_rules, saved_draft, signed, still_true)
from .qms_ncr import review_of
from .qms_notices import SN_READY, notice_of
from .qms_warranty import assessment_of

NOT_SENT = "Nothing was sent."
AGAIN_DAYS = 10  # working days a supplier has after an answer found not effective
ENGINEER, MANAGER = "quality engineer", "quality manager"
SUPPLIER_ENGINEER, ADMINISTRATOR = "supplier quality engineer", "warranty administrator"
RELEASE = "release the lot"


class Containment(ForgivingModel):
    action: WrittenText = Field(..., description="What was held and where, for example: lot held in the quarantine cage at "
                                                 "Fenmarch Works.")
    recorded_by: StaffId = Field(..., description="The quality engineer who records it, by employee id, for example EMP-407.")


class Disposition(ForgivingModel):
    disposition: Literal["rework", "scrap", "use as is", "return to supplier", RELEASE] = Field(
        ..., description="One of: rework, scrap, use as is, return to supplier, release the lot.")
    decided_by: StaffId = Field(..., description="Who records the disposition, by employee id, for example EMP-406: the "
                                                 "quality engineer of the plant, or the quality manager on a critical "
                                                 "characteristic.")
    draft_version: DraftVersion = Field(..., description="The version of the saved non-conformance review it rests on.")
    grounds: OptionalText = Field("", description="Why the disposition is right. Needed for use as is.")
    board_minute: OptionalText = Field("", description="The reference of the material review board's minute. Needed on a "
                                                       "critical characteristic.")


class SupplierNotice(ForgivingModel):
    sent_by: StaffId = Field(..., description="The supplier quality engineer who sends it, by employee id, for example "
                                              "EMP-408.")
    draft_version: DraftVersion = Field(..., description="The version of the saved supplier notice that is sent.")
    problem: WrittenText = Field(..., description="The problem in one line, as the corrective action request will give it.")
    evidence_note: OptionalText = Field("", description="Why the evidence stands. Needed where a measurement listed was "
                                                        "taken with a gauge out of calibration.")


class EffectivenessCheck(ForgivingModel):
    result: Literal["effective", "not effective"] = Field(..., description="One of: effective, not effective.")
    verified_by: StaffId = Field(..., description="The supplier quality engineer who made the check, by employee id, for "
                                                  "example EMP-408.")
    findings: WrittenText = Field(..., description="What the check found, in a line or two.")


class ClaimDecision(ForgivingModel):
    decision: Literal["accept", "reject"] = Field(..., description="One of: accept, reject.")
    decided_by: StaffId = Field(..., description="The warranty administrator, by employee id, for example EMP-412.")
    draft_version: DraftVersion = Field(..., description="The version of the saved warranty assessment it rests on.")
    reason: OptionalText = Field("", description="Why the claim is rejected. Needed to reject.")
    non_conformances: list[WrittenText] = Field([], max_length=50, description=(
        "The ids of the non-conformance reports on the unit's build that the decision names, for example NCR-8112. Needed "
        "to accept a claim whose assessment links any."))


def told(rows: list[dict]) -> str:
    return "; ".join(r["sentence"].rstrip(".") for r in rows)


def of_standing(case: dict, standing: str) -> list[dict]:
    return [r for r in case["check_rows"] if r["standing"] == standing]


def register(app, ctx: Ctx) -> None:
    register_rules(app, ctx, "qms", "QMS")
    st = ctx.store

    def today() -> str:
        return ctx.settings.plant_today.isoformat()

    def not_closed(d: dict, r: dict, what: str) -> None:
        if r["status"] != "open":
            raise refuse(f"{r['id']} is {r['status']}, and {what} is recorded only on an open report", "DR-4")

    # ------------------------------------------------------------ containment
    @reg(app, "post", "/non-conformances/{ncr_id}/containment", "record_containment",
         "Record the containment of a non-conforming lot (change)",
         "Record what was held, and where, for a non-conformance report with no containment on it. This is a change, made in "
         "the name of the quality engineer of the plant where the report was raised. The report then holds the containment "
         "with who recorded it and on which day, and its review no longer asks for it first. The status and the lot's "
         "quantities stay as they are. Refused with 409, and nothing changed, when the person is not that quality engineer "
         "(DR-1), when a containment is already recorded (DR-2), or when the report is closed (DR-4). A blank action or a blank "
         "name answers 422. An id the QMS does not hold answers 404.")
    def record_containment(body: Containment, ncr_id: str = Path(..., description="The report's id, for example NCR-8103.")):
        with changing(ctx) as d:
            r = record_of(d["qms_ncrs"], ncr_id, "non-conformance report", "QMS")
            person = person_for(d, body.recorded_by, ENGINEER, plant_at(d, r["work_centre_id"]))
            once(d, r, "containment", "a containment")
            not_closed(d, r, "a containment")
            r["containment"] = signed(ctx, person, action=body.action)
            return applied("ncr_id", r["id"], "containment", r["containment"],
                           f"The containment of {r['id']} is recorded by {who(d, person['id'])} on {long_date(today())}: "
                           f"{body.action.rstrip('.')}. No disposition was set.")

    # ------------------------------------------------------------ disposition
    @reg(app, "post", "/non-conformances/{ncr_id}/disposition", "record_disposition",
         "Record the disposition of a non-conformance report (change)",
         "Record what is done with the lot of an open non-conformance report: rework, scrap, use as is, return to supplier, "
         "or release the lot. This is a change, made in the name of the quality engineer of the plant where the report was "
         "raised or, on a critical characteristic, of the quality manager with the reference of the review board's minute. It "
         "rests on a saved review, named by its version. The disposition is written with who and when; the report stays "
         "open. Refused with 409, and nothing changed: another role or plant (DR-1); a disposition already recorded "
         "(DR-2); a review version not saved, or one whose proposal is not what the rules give (DR-3); a closed report; "
         "a measurement or a specification that cannot be told; no measurement outside and a disposition other than release of "
         "the lot; release of the lot with a measurement outside; no containment recorded; rework with no released rework "
         "instruction; return with no supplier recorded that the ERP holds; use as is with no grounds (DR-4); a critical "
         "characteristic without the quality manager or without the board's minute (DR-5). A blank name answers 422. An id "
         "the QMS does not hold answers 404.")
    def record_disposition(body: Disposition, ncr_id: str = Path(..., description="The report's id, for example NCR-8101.")):
        with changing(ctx) as d:
            r = record_of(d["qms_ncrs"], ncr_id, "non-conformance report", "QMS")
            spec = d["qms_specifications"].get(r["specification_id"]) or {}
            critical = spec.get("class") == "critical"
            if critical:
                person = person_for(d, body.decided_by, MANAGER, rule="DR-5")
            else:
                person = person_for(d, body.decided_by, ENGINEER, plant_at(d, r["work_centre_id"]))
            once(d, r, "disposition", "a disposition")
            not_closed(d, r, "a disposition")
            draft = saved_draft(r, "review_drafts", body.draft_version, "non-conformance review")
            case = review_of(d, r)
            still_true(r["id"], draft, case["proposal_the_rules_give"], "non-conformance review")
            wanted = body.disposition
            untold, out = of_standing(case, "cannot tell"), of_standing(case, "outside")
            if untold:
                raise refuse(f"No disposition can be recorded on {r['id']} while the records cannot tell: {told(untold)}", "DR-4")
            if not out and wanted != RELEASE:
                raise refuse(f"No measurement of {r['id']} is outside the specification, so the only disposition is "
                             f"{RELEASE}, not {wanted}", "DR-4")
            if out and wanted == RELEASE:
                raise refuse(f"{r['id']} has {plural(len(out), 'measurement')} outside the specification, so the lot is not "
                             f"released: {told(out)}", "DR-4")
            if not r.get("containment"):
                raise refuse(f"No containment is recorded on {r['id']}, and it comes before a disposition", "DR-4")
            if critical and not body.board_minute:
                raise refuse(f"{spec['characteristic'].capitalize()} of {spec['item_id']} is a critical characteristic: give "
                             f"the reference of the material review board's minute", "DR-5")
            if wanted == "rework" and not of_standing(case, "on file"):
                raise refuse(f"Rework is not open on {r['id']}: {told(of_standing(case, 'none on file'))}", "DR-4")
            if wanted == "return to supplier" and supplier_of(d, r.get("supplier_id")) is None:
                raise refuse(f"{r['id']} names the supplier {r['supplier_id']}, which the ERP does not hold"
                             if r.get("supplier_id") else f"{r['id']} records no supplier to return the lot to", "DR-4")
            if wanted == "use as is" and not body.grounds:
                raise refuse(f"Use as is on {r['id']} needs its grounds written out", "DR-4")
            r["disposition"] = signed(ctx, person, disposition=wanted, draft_version=draft["version"], grounds=body.grounds,
                                      board_minute=body.board_minute)
            return applied("ncr_id", r["id"], "disposition", r["disposition"],
                           f"The disposition of {r['id']} is recorded by {who(d, person['id'])} on {long_date(today())}: "
                           f"{wanted}, {plural(r['quantity_affected'], 'part')} of lot {r['lot']}. The report stays open.")

    # ------------------------------------------------------------ the notice to a supplier
    @reg(app, "post", "/supplier-non-conformances/{ncr_id}/notice", "send_supplier_notice",
         "Send a saved supplier notice and open the corrective action request (change)",
         "Send the saved notice of a non-conformance report caused by supplier material, and open one corrective action "
         "request to the supplier with the same day to answer by. This is a change, made in the name of the supplier quality "
         "engineer. The notice is recorded on the report with who sent it and when, and the request, from SCA-8551 upward, is "
         "then listed by the supplier's follow-up. No one is charged. Refused with 409, and nothing sent: another role "
         "(DR-1); a notice already sent (DR-2); a notice version not saved, or one whose proposal is not what the rules give "
         "(DR-3); a row of the notice missing or that cannot be told; a listed measurement taken with a gauge out of "
         "calibration and no evidence note (DR-6). A closed report is no reason to refuse. A blank problem or a blank name "
         "answers 422. An id the QMS does not hold, or a report with no supplier recorded, answers 404.")
    def send_supplier_notice(body: SupplierNotice, ncr_id: str = Path(
            ..., description="The id of a report caused by supplier material, for example NCR-7824.")):
        with changing(ctx) as d:
            r = record_of({k: v for k, v in d["qms_ncrs"].items() if v.get("supplier_id")}, ncr_id,
                          "non-conformance report caused by supplier material", "QMS", end=NOT_SENT)
            person = person_for(d, body.sent_by, SUPPLIER_ENGINEER, end=NOT_SENT)
            once(d, r, "supplier_notice", "a supplier notice", end=NOT_SENT)
            draft = saved_draft(r, "notice_drafts", body.draft_version, "supplier notice", end=NOT_SENT)
            case = notice_of(d, r, today())
            still_true(r["id"], draft, case["proposal_the_rules_give"], "supplier notice", end=NOT_SENT)
            if case["proposal_the_rules_give"] != SN_READY:
                raise refuse(f"The notice of {r['id']} is not ready to send: "
                             f"{told(of_standing(case, 'missing') + of_standing(case, 'cannot tell'))}", "DR-6", NOT_SENT)
            rows = {x["item"]: x for x in case["check_rows"]}
            doubtful = rows["measurements"]["facts"]["gauge_out_of_calibration"]
            if doubtful and not body.evidence_note:
                raise refuse(f"{join(doubtful)} of {r['id']} {'was' if len(doubtful) == 1 else 'were'} taken with a gauge out "
                             f"of calibration, so the sender writes in evidence_note why the evidence stands", "DR-6", NOT_SENT)
            days = rows["request"]["facts"]
            sid = st.next_free("corrective-action", 8551, d["qms_scars"], lambda n: f"SCA-{n}")
            request = {"id": sid, "supplier_id": r["supplier_id"], "ncr_id": r["id"], "problem": body.problem,
                       "raised_on": today(), "response_due": days["answer_by"], "response_received_on": None,
                       "response": None, "verified_on": None, "verified_by": None, "status": "open"}
            d["qms_scars"][sid] = request
            r["supplier_notice"] = signed(ctx, person, supplier_id=r["supplier_id"], draft_version=draft["version"],
                                          problem=body.problem, evidence_note=body.evidence_note,
                                          contain_by=days["contain_by"], answer_by=days["answer_by"], request_id=sid)
            return applied("ncr_id", r["id"], "supplier_notice", r["supplier_notice"],
                           f"The notice of {r['id']} is recorded as sent to {who(d, r['supplier_id'])} by "
                           f"{who(d, person['id'])} on {long_date(today())}. It opens {sid}: contain the stock by "
                           f"{long_date(days['contain_by'])}, answer by {long_date(days['answer_by'])}. No one was charged.",
                           corrective_action_request=request)

    # ------------------------------------------------------------ the effectiveness check
    @reg(app, "post", "/corrective-actions/{request_id}/effectiveness", "record_effectiveness_check",
         "Record the effectiveness check of a corrective action (change)",
         "Record whether the corrective action a supplier answered with works. This is a change, made in the name of the "
         "supplier quality engineer. Effective closes the request. Not effective keeps it open: the answer moves to "
         "earlier_responses with the day it was due, the day it came and the findings, and the supplier has 10 working days "
         "for another. Nothing is sent to the supplier. Refused with 409, and nothing changed: another role "
         "(DR-1); a request that is closed (DR-2); a request the supplier has not answered, or a check before the day of the answer "
         "(DR-7). Blank findings or a blank name answer 422. An id the QMS does not hold answers 404.")
    def record_effectiveness_check(body: EffectivenessCheck, request_id: str = Path(
            ..., description="The corrective action request's id, for example SCA-8505.")):
        with changing(ctx) as d:
            x = record_of(d["qms_scars"], request_id, "corrective action request", "QMS")
            person = person_for(d, body.verified_by, SUPPLIER_ENGINEER)
            if x["status"] != "open" or x["verified_on"]:
                raise refuse(f"{x['id']} is closed: its effectiveness was verified by {who(d, x['verified_by'])} on "
                             f"{long_date(x['verified_on'])}", "DR-2")
            if not x["response_received_on"]:
                raise refuse(f"{who(d, x['supplier_id'])} has not answered {x['id']}, so there is no action to verify", "DR-7")
            if today() < x["response_received_on"]:
                raise refuse(f"The answer to {x['id']} is of {long_date(x['response_received_on'])}, after the company date "
                             f"{long_date(today())}", "DR-7")
            check = signed(ctx, person, result=body.result, findings=body.findings)
            if body.result == "effective":
                x["effectiveness"] = check
                x["verified_on"], x["verified_by"], x["status"] = today(), person["id"], "closed"
                said = "The request is closed."
            else:
                x.setdefault("earlier_responses", []).append(
                    {"response": x["response"], "response_due": x["response_due"],
                     "response_received_on": x["response_received_on"], "effectiveness": check})
                x["response"], x["response_received_on"] = None, None
                x["response_due"] = add_working_days(today(), AGAIN_DAYS)
                said = f"The request stays open and another answer is due on {long_date(x['response_due'])}. Nothing was sent."
            return applied("request_id", x["id"], "corrective_action_request", x,
                           f"The action of {who(d, x['supplier_id'])} on {x['id']} is recorded as {body.result} by "
                           f"{who(d, person['id'])} on {long_date(today())}. {said}")

    # ------------------------------------------------------------ the warranty claim
    @reg(app, "post", "/warranty-claims/{claim_id}/decision", "decide_warranty_claim",
         "Accept or reject a warranty claim (change)",
         "Record the decision on an open warranty claim, accept or reject. This is a change, made in the name of the warranty "
         "administrator. It rests on a saved assessment, named by its version. The claim's status becomes accepted or "
         "rejected, and the decision is kept with who and when. No credit or repair is worked out and nothing is sent to the "
         "customer. Refused with 409, and nothing changed: another role (DR-1); a claim already decided (DR-2); an "
         "assessment version not saved, or one whose proposal is not what the rules give (DR-3); accept when the claim is out "
         "of warranty, made late, or has no commissioning recorded; accept without naming every non-conformance report the "
         "assessment links; a report named that is not on the unit's build; reject with no reason; reject when the claim is "
         "in warranty, in time and commissioned; reject when only the commissioning cannot be told (DR-15). A blank name "
         "answers 422. An id the QMS does not hold answers 404.")
    def decide_warranty_claim(body: ClaimDecision, claim_id: str = Path(..., description="The claim's id, for example WCL-9101.")):
        with changing(ctx) as d:
            c = record_of(d["qms_warranty_claims"], claim_id, "warranty claim", "QMS")
            person = person_for(d, body.decided_by, ADMINISTRATOR)
            once(d, c, "decision", "a decision")
            if c["status"] != "open":
                raise refuse(f"{c['id']} is {c['status']}, not open", "DR-2")
            draft = saved_draft(c, "assessment_drafts", body.draft_version, "warranty assessment")
            case = assessment_of(d, c)
            still_true(c["id"], draft, case["proposal_the_rules_give"], "warranty assessment")
            against = of_standing(case, "out of warranty") + of_standing(case, "late")
            untold = of_standing(case, "cannot tell")
            linked = next(x for x in case["check_rows"] if x["item"] == "non-conformances")["facts"]["ids"]
            named = sorted({x.upper() for x in body.non_conformances})
            if body.decision == "accept" and against + untold:
                raise refuse(f"{c['id']} is not accepted: {told(against + untold)}", "DR-15")
            if body.decision == "reject" and not against:
                raise refuse(f"{c['id']} is not rejected while the records cannot tell: {told(untold)}" if untold else
                             f"{c['id']} is in warranty, made in time and the unit's commissioning is recorded, so it is not "
                             f"rejected", "DR-15")
            strange = [x for x in named if x not in linked]
            if strange:
                raise refuse(f"{join(strange)} {'is' if len(strange) == 1 else 'are'} not on the build of unit {c['serial']}, "
                             f"which has {join(linked)}", "DR-15")
            left_out = [x for x in linked if x not in named]
            if body.decision == "accept" and left_out:
                raise refuse(f"The build of unit {c['serial']} has a non-conformance: name {join(left_out)} in "
                             f"non_conformances to accept {c['id']}", "DR-15")
            if body.decision == "reject" and not body.reason:
                raise refuse(f"Give the reason {c['id']} is rejected", "DR-15")
            c["decision"] = signed(ctx, person, decision=body.decision, draft_version=draft["version"], reason=body.reason,
                                   non_conformances=named)
            c["status"] = {"accept": "accepted", "reject": "rejected"}[body.decision]
            return applied("claim_id", c["id"], "decision", c["decision"],
                           f"Claim {c['id']} on unit {c['serial']} is {c['status']} by {who(d, person['id'])} on "
                           f"{long_date(today())}{', naming ' + join(named) if named else ''}. No credit was worked out and "
                           "nothing was sent to the customer.")
