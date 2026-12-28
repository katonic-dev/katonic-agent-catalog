"""Exposure management, the decisions part: the changes a member of staff makes in this system, and the rules of
who decides. The helper of every change is decisions.py.

Three changes: an exception request is approved or refused, the fix shortlist of a scan run is accepted, and the result
of a retest is recorded. Each asks the read an agent works from for its measures again, so a change and the read never
say two things. Nothing here fixes a finding, raises a ticket or runs a test.
"""

from typing import ClassVar, Literal

from fastapi import Path
from pydantic import Field, model_validator

from ..common import Ctx, conflict, not_found, reg
from ..seed_common import long_date
from ..seed_exposure_decisions import SET
from ..seed_exposure_remediation import shortlist_record
from ..seed_register import named
from . import decisions as D
from .shared import join, received_only

NOT_GRANTED, NOT_ACCEPTED, NOT_RECORDED = "Nothing was granted.", "Nothing was accepted.", "Nothing was recorded."
FIRST_SHORTLIST = 5991  # the first number of a shortlist made here; the ones that arrive start at 5901


class ExceptionDecision(D.StaffBody):
    reason_needed_to: ClassVar[tuple] = ("refuse",)
    draft_version: D.Version = Field(..., description="The version number of the saved exception review memo the decision rests on.")
    decision: Literal["approve", "refuse"] = Field(..., description="approve or refuse.")
    reason: D.Reason = Field("", description="Why the request is refused, in at least 10 characters. An approval needs none.")
    note: D.Note = ""


class ShortlistAcceptance(D.StaffBody):
    note: D.Note = ""


class RetestResult(D.StaffBody):
    retested_on: D.Day = Field(..., description="The day of the retest, written YYYY-MM-DD: from the day the fix ticket closed to the company date.")
    result: Literal["passed", "failed"] = Field(..., description="passed or failed.")
    reason: D.Reason = Field("", description="What was still found, in at least 10 characters. Needed when the retest failed.")
    note: D.Note = ""

    @model_validator(mode="after")
    def _failure_explained(self):
        if self.result == "failed" and not self.reason:
            raise ValueError(f"reason: a failed retest needs a reason that says what was still found. {D.CLOSING}")
        return self


def install(app, ctx: Ctx):
    st = ctx.store
    D.authority_read(app, st, "exposure", SET)

    def today() -> str:
        return st.settings.company_today.isoformat()

    def measures_of(operation_id: str, *ids) -> list:
        return D.measured(app, operation_id, *ids)["added_by_the_company"]["measures"]

    # -------------------------------------------------------------- an exception request

    def on_critical_system(d: dict, r: dict) -> dict | None:
        """The asset of the request's finding, where it is a critical system."""
        finding = d["ex_findings"].get(r["finding_id"])
        asset = d["ex_assets"].get(finding["asset_id"]) if finding else None
        return asset if asset and asset["criticality"] == "critical" else None

    @reg(app, "post", "/exception-requests/{request_id}/decision", "decide_exception_request",
         "Approve or refuse a security exception (change)",
         "Record a decision on one exception request, in the name of the member of staff who makes it. The vulnerability "
         "management lead decides (SE-AU-21). For a request on an asset of critical criticality the head of information "
         "security approves it as well (SE-AU-22): the two approvals come in either order, each from another person, and the "
         "first is recorded and grants nothing. When every approval needed is given, the exception is granted to the expiry "
         "date the review proposes. A refusal by either is enough, needs a reason (without one it answers 422), and leaves an approval "
         "already given on record. The decision rests on a saved exception review memo, which is compared with the records again. The answer "
         "gives the decision, whether the exception is granted, the approvals still awaited and the request. The finding, the "
         "fix ranking and the remediation requests are unchanged. " + D.refused_when(
             "exception request", NOT_GRANTED, "the request is already granted or refused",
             "the person does not hold the decision", "the person asked for the exception, and then their line manager decides",
             "the person, or another in the same role, has already approved the request", "no memo is saved with that version",
             "a mark of the memo differs from what the records show, a rule has no row in it, or a row is about something else",
             "the request is approved and does not meet one of the rules SE-EX-1 to SE-EX-5"))
    def decide_exception_request(body: ExceptionDecision, request_id: str = Path(
            ..., description="The exception request's id, for example SEXR-9401.")):
        with st.lock:
            d = st.data
            r = D.record_or_404(d["ex_exception_requests"], "exception request", request_id, NOT_GRANTED)
            who = D.person_or_404(d, body.decided_by, NOT_GRANTED)
            D.once(d, r, NOT_GRANTED)
            critical = on_critical_system(d, r)
            rules = ("SE-AU-21", "SE-AU-22") if critical else ("SE-AU-21",)
            role, rule_ids = D.must_decide(d, rules, r, {"requested_by": f"asked for {r['id']}"}, who["id"], NOT_GRANTED)
            D.approval_open(d, r, who["id"], role, NOT_GRANTED)
            draft = D.saved_draft(r, "memo_drafts", body.draft_version, "exception review memo", NOT_GRANTED)
            measures = measures_of("get_exception_request_review", r["id"])
            D.draft_agrees(draft, measures, NOT_GRANTED)
            made = dict(decision=body.decision, decided_by=who["id"], held_as=role, rule_ids=rule_ids,
                        draft_version=body.draft_version, reason=body.reason, note=body.note)
            if body.decision == "refuse":
                decision, granted, awaited = D.decide(st, r, **made), False, []
                r["status"] = "refused"
                said = (f"{r['id']} is refused by {named(d, who['id'])}, {role}, in the simulated company. No exception is "
                        "granted.")
            else:
                unmet = [m for m in measures if m["standing"] == "not met"]
                if unmet:
                    raise conflict(f"{r['id']} cannot be approved. " + " ".join(
                        f"{m['item']} is not met: {m['sentence']}" for m in unmet) + f" {NOT_GRANTED}")
                needed = tuple(h["as"] for i in rules for h in D.authority_rules(d)[i]["held_by"])
                decision = D.decide(st, r, field="approvals", one_of_several=True, **made)
                awaited = D.approvals_awaited(r, needed)
                granted = not awaited
                if granted:
                    until = next(m for m in measures if m["item"] == "SE-EX-6")["facts"]["expiry"]
                    ids = list(dict.fromkeys(i for a in r["approvals"] for i in a["rule_ids"]))
                    decision = D.decide(st, r, **{**made, "rule_ids": ids}, granted_to=until)
                    r["status"] = "granted"
                    said = (f"{r['id']} is granted to {long_date(until)} in the simulated company, approved by "
                            f"{join(named(d, a['decided_by']) for a in r['approvals'])}. The finding {r['finding_id']} stays "
                            "open.")
                else:
                    r["status"] = "approved in part"
                    said = (f"The approval of {named(d, who['id'])}, {role}, is recorded on {r['id']} in the simulated company. "
                            f"The exception is not granted yet: {critical['id']} {critical['name']} is a critical system, and "
                            f"the approval of the {join(awaited)} is awaited (SE-AU-22).")
            st.save()
            return {"applied": True, "kind": "change", "request_id": r["id"], "decision": decision, "granted": granted,
                    "approvals_awaited": awaited, "exception_request": received_only(r, {"memo_drafts": "exception_review_memos"}),
                    "message": f"{said} get_exception_request_review shows it."}

    # -------------------------------------------------------------- the fix shortlist of a scan run

    @reg(app, "post", "/scan-runs/{scan_run_id}/shortlists/{version}/accept", "accept_fix_shortlist",
         "Accept a fix shortlist (change)",
         "Accept one saved fix shortlist of a scan run, in the name of the vulnerability management lead (SE-AU-24). The saved "
         "version is compared with the ranking again: every open finding of the run has its row, with the rank the records show. "
         "It makes the accepted shortlist, with the rank of each finding and the company date as the day of acceptance, from "
         "which the due dates of the fixes are counted. A scan run has one accepted shortlist. The answer gives the decision, "
         "the accepted shortlist and the scan run. No fix is applied, no ticket is raised and no owner is written to. "
         + D.refused_when(
             "scan run", NOT_ACCEPTED, "a shortlist of the scan run is already accepted", "the person does not hold the decision",
             "no shortlist is saved with that version",
             "a rank of the shortlist differs from the ranking the records show, an open finding has no row in it, or a row is "
             "about a finding the run does not hold"))
    def accept_fix_shortlist(
            body: ShortlistAcceptance,
            scan_run_id: str = Path(..., description="The scan run's id, for example SESR-5101."),
            version: int = Path(..., ge=1, description="The version number of the saved fix shortlist, for example 1.")):
        with st.lock:
            d = st.data
            run = D.record_or_404(d["ex_scan_runs"], "scan run", scan_run_id, NOT_ACCEPTED)
            who = D.person_or_404(d, body.decided_by, NOT_ACCEPTED)
            held = d["ex_accepted_shortlists"]
            earlier = next((held[i] for i in sorted(held) if held[i]["scan_run_id"] == run["id"]), None)
            if earlier:
                raise conflict(f"The fix shortlist of {run['id']} is already accepted as {earlier['id']}, by "
                               f"{named(d, earlier['accepted_by'])} on {long_date(earlier['accepted_on'])}. {NOT_ACCEPTED}")
            role, rule_ids = D.must_decide(d, ("SE-AU-24",), run, {}, who["id"], NOT_ACCEPTED)
            draft = D.saved_draft(run, "shortlist_drafts", version, "fix shortlist", NOT_ACCEPTED)
            measures = measures_of("get_scan_run_ranking", run["id"])
            D.draft_agrees(draft, measures, NOT_ACCEPTED)
            sid = st.next_free("accepted_shortlist", FIRST_SHORTLIST, held, lambda n: f"SESL-{n}")
            held[sid] = shortlist_record(st.settings.company_today, sid, run["id"], 0, who["id"],
                                         [(m["item"], m["standing"]) for m in measures])
            run["status"] = f"shortlist accepted as {sid}"
            decision = D.decide(st, run, decision="accept", decided_by=who["id"], held_as=role, rule_ids=rule_ids,
                                draft_version=version, note=body.note, shortlist_id=sid)
            return {"applied": True, "kind": "change", "scan_run_id": run["id"], "shortlist_id": sid, "decision": decision,
                    "accepted_shortlist": dict(held[sid]), "scan_run": received_only(run, {"shortlist_drafts": "fix_shortlists"}),
                    "message": f"Version {version} of the fix shortlist of {run['id']} is accepted as {sid} by "
                               f"{named(d, who['id'])}, {role}, in the simulated company. No ticket is raised and no owner is "
                               "written to. get_accepted_shortlist_requests shows it with the due date of each finding."}

    # -------------------------------------------------------------- the result of a retest

    @reg(app, "post", "/test-reports/{report_id}/findings/{finding_id}/retest", "record_retest_result",
         "Record the result of a retest (change)",
         "Record the day and the result of the retest of one penetration test finding, in the name of the vulnerability "
         "management lead (SE-AU-23). A finding is ready for retest when its fix ticket is closed and no retest is recorded "
         "since (SE-PT-4). A retest that passed closes the finding; one that failed reopens it (SE-PT-5) and needs a reason that "
         "says what was still found. A retest on the day the ticket closed and one on the company date are both taken. The "
         "answer gives the decision and the finding. The fix ticket is unchanged and no test is run. A failed retest with no "
         "reason answers 422. " + D.refused_when(
             "test report or finding of it", NOT_RECORDED,
             "a retest of the finding is already recorded since its fix ticket closed", "the person does not hold the decision",
             "the finding is on something that is not in the asset register, so it has no owner",
             "the finding has no closed fix ticket", "the day is before the fix ticket closed or after the company date"))
    def record_retest_result(
            body: RetestResult,
            report_id: str = Path(..., description="The test report's id, for example SEPT-904."),
            finding_id: str = Path(..., description="The id of a finding of that report, for example SEPF-9401.")):
        with st.lock:
            d = st.data
            report = D.record_or_404(d["ex_pentest_reports"], "test report", report_id, NOT_RECORDED)
            fid = finding_id.strip().upper()
            if fid not in report["finding_ids"]:
                raise not_found("test finding", fid, f"The report {report['id']} holds no finding with that id. {NOT_RECORDED}")
            f = d["ex_pentest_findings"][fid]
            who = D.person_or_404(d, body.decided_by, NOT_RECORDED)
            now = next(m for m in measures_of("get_test_report_findings", report["id"]) if m["item"] == fid)
            if now["standing"] in ("closed", "retest failed"):
                raise conflict(f"The retest of {fid} is already recorded, made on {long_date(f['retested_on'])}: "
                               f"{f['retest_result']}. {NOT_RECORDED}")
            role, rule_ids = D.must_decide(d, ("SE-AU-23",), f, {}, who["id"], NOT_RECORDED)
            if now["standing"] != "ready for retest":
                rule = "SE-PT-1" if now["standing"] == "no owner" else "SE-PT-4"
                raise conflict(f"{fid} is not ready for retest ({rule}). {now['sentence']} {NOT_RECORDED}")
            ticket = next(t for t in d["ex_pentest_tickets"].values() if t["finding_id"] == fid)
            if body.retested_on < ticket["closed_on"]:
                raise conflict(f"The retest of {long_date(body.retested_on)} is before the fix ticket {ticket['id']} closed, on "
                               f"{long_date(ticket['closed_on'])}, and a retest counts from that day (SE-PT-4). {NOT_RECORDED}")
            if body.retested_on > today():
                raise conflict(f"The retest of {long_date(body.retested_on)} is after the company date, "
                               f"{long_date(today())}, so it has no result. {NOT_RECORDED}")
            f["retested_on"], f["retest_result"] = body.retested_on, body.result
            decision = D.decide(st, f, decision="record", decided_by=who["id"], held_as=role, rule_ids=rule_ids,
                                reason=body.reason, note=body.note, result=body.result, retested_on=body.retested_on)
            after = "The finding is closed" if body.result == "passed" else "The finding is open again, to return to its owner"
            return {"applied": True, "kind": "change", "report_id": report["id"], "finding_id": fid, "decision": decision,
                    "finding": dict(f),
                    "message": f"The retest of {fid} on {long_date(body.retested_on)} is recorded as {body.result} by "
                               f"{named(d, who['id'])}, {role}, in the simulated company. {after}. The fix ticket "
                               f"{ticket['id']} is unchanged. get_test_report_findings shows it."}
