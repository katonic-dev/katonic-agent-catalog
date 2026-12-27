"""Security monitoring, the decisions part: the changes a member of staff makes in this system, and the rules of
who decides. The helper of every change is decisions.py.

settle_alert closes a new alert as expected activity or opens a case on it, and decide_containment_ask approves or
refuses a containment ask. Each rests on an agent's saved draft, which is compared with the review read as it stands.
Both write in this system alone: no host is isolated, no account is disabled and nobody is told.
"""

from typing import Annotated, ClassVar, Literal

from fastapi import Path
from pydantic import Field, model_validator

from ..common import Ctx, conflict, reg
from ..seed_common import long_time
from ..seed_monitoring_decisions import SET
from ..seed_monitoring_playbooks import STATUS, THE_ALERT
from . import decisions as D
from .shared import join

NOT_DECIDED = "Nothing was decided."
NOT_SETTLED = "Nothing was settled."
FIRST_CASE = 6991  # of the cases a decision opens or closes
ROLE_FOR = {"critical": "head of information security", "high": "incident response lead"}
SOC_LEAD = "security operations lead"  # for a target of any other criticality, and one not in the register of targets
CLOSE, OPEN = "close as expected activity", "open a case"


class ContainmentDecision(D.StaffBody):
    reason_needed_to: ClassVar[tuple] = ("refuse",)
    draft_version: D.Version
    decision: Literal["approve", "refuse"] = Field(..., description="approve or refuse. To refuse needs a reason.")
    reason: D.Reason = ""
    note: D.Note = ""


class AlertDecision(D.StaffBody):
    draft_version: D.Version
    picks: D.Picks
    decision: Literal["close as expected activity", "open a case"] = Field(..., description=(
        "close as expected activity, or open a case. To open a case needs a playbook."))
    playbook_id: Annotated[D.Note, Field(examples=["SEPB-3"], description=(
        "The playbook the analyst works the case by, for example SEPB-3. Needed to open a case, and left out to close "
        "the alert."))] = ""
    at: D.Clock
    reason: Annotated[D.Reason, Field(description=(
        f"Why, in at least {D.FEWEST_CHARACTERS} characters. Needed where the verdict is not worked out, and to open a "
        "case on an alert proposed as benign."))] = ""
    note: D.Note = ""

    @model_validator(mode="after")
    def _playbook_given(self):
        if self.decision == OPEN and not self.playbook_id:
            raise ValueError(f"playbook_id: to open a case needs a playbook. {D.CLOSING}")
        return self


def without_drafts(record: dict) -> dict:
    return {k: v for k, v in record.items() if not k.endswith("_drafts")}


def install(app, ctx: Ctx):
    st = ctx.store
    D.authority_read(app, st, "monitoring", SET)

    def decide_containment_ask(body: ContainmentDecision, ask_id: str = Path(
            ..., description="The containment ask's id, for example SECQ-9805.")):
        with st.lock:
            d, end = st.data, NOT_DECIDED
            ask = D.record_or_404(d["mo_containment_asks"], "containment ask", ask_id, end)
            D.person_or_404(d, body.decided_by, end)
            D.once(d, ask, end)
            target = next((t for t in d["mo_containment_targets"].values() if t["name"] == ask["target"]), {})
            held_as, rule_ids = D.must_decide(
                d, ("SE-AU-31",), ask, {"asked_by": f"asked for {ask['id']}"}, body.decided_by, end,
                roles=(ROLE_FOR.get(target.get("criticality"), SOC_LEAD),))
            draft = D.saved_draft(ask, "request_drafts", body.draft_version, "containment request", end)
            measures = D.measured(app, "get_containment_ask_request", ask["id"])["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, end)
            if body.decision == "approve":
                for m in measures:
                    if m["standing"] == "not ready":
                        raise conflict(f"{ask['id']} is not ready to be approved. {m['sentence']} ({m['item']}) {end}")
            ask["status"] = "approved" if body.decision == "approve" else "refused"
            made = D.decide(st, ask, decision=body.decision, decided_by=body.decided_by, held_as=held_as,
                            rule_ids=rule_ids, draft_version=body.draft_version, reason=body.reason, note=body.note)
            return {"applied": True, "kind": "change", "ask_id": ask["id"], "decision": made,
                    "containment_ask": without_drafts(ask),
                    "message": f"{ask['id']} is {ask['status']}: the ask to {ask['action']}, for {ask['target']}. The "
                               "decision is recorded in the simulated company, and no host is isolated and no account "
                               "is disabled. get_containment_ask_request shows it."}

    reg(app, "post", "/containment-asks/{ask_id}/decision", "decide_containment_ask",
        "Approve or refuse a containment request (change)",
        "Approve or refuse one containment ask, in the name of the member of staff whose decision it is, on a saved "
        "containment request. By SE-AU-31 the head of information security decides for a critical target, the incident "
        "response lead for one of high criticality and the security operations lead for any other; where that person "
        "made the ask, their line manager decides (SE-AU-1). To approve, every containment rule SE-CT-1 to SE-CT-4 is "
        "ready; exactly two pieces of evidence is enough. An ask that is not ready may be refused. The ask then reads "
        "approved or refused, with the decision on it. No host is isolated, no account is disabled and nobody is told. "
        + D.refused_when("containment ask", NOT_DECIDED, "the ask is decided already", "the person does not hold the "
                         "decision", "the person made the ask", "the draft version is not saved on the ask",
                         "a mark of the draft differs from the records as they stand",
                         "a containment rule is not ready and the decision is to approve"))(decide_containment_ask)

    def settle_alert(body: AlertDecision, alert_id: str = Path(
            ..., description="The alert's id, for example SEA-7264.")):
        with st.lock:
            d, end = st.data, NOT_SETTLED
            alert = D.record_or_404(d["mo_alerts"], "alert", alert_id, end)
            aid = alert["id"]
            D.person_or_404(d, body.decided_by, end)
            playbook = D.record_or_404(d["mo_playbooks"], "playbook", body.playbook_id, end) if body.playbook_id else None
            D.once(d, alert, end)
            if alert["status"] != "new":
                raise conflict(f"{aid} is {alert['status']}, and only a new alert is settled. {end}")
            on_it = [c["id"] for c in d["mo_cases"].values() if c["alert_id"] == aid]
            if on_it:
                raise conflict(f"{aid} is settled already: {join(on_it)} is open on it. {end}")
            held_as, rule_ids = D.must_decide(d, ("SE-AU-32",), alert, {"account": f"is the account holder {aid} names"},
                                              body.decided_by, end)
            draft = D.saved_draft(alert, "triage_drafts", body.draft_version, "alert triage note", end)
            measures = D.measured(app, "get_alert_triage_review", aid,
                                  answer=D.answer_of(body.picks))["added_by_the_company"]["measures"]
            D.draft_agrees(draft, measures, end)
            D.rests_on_the_picks(draft, measures, end)
            verdict = next(m for m in measures if m["item"] == "SE-AT-6")
            severity = next(m for m in measures if m["item"] == "SE-AT-7")["facts"].get("severity")
            why = f"{verdict['sentence']} (SE-AT-6)"
            closes = body.decision == CLOSE
            if closes and playbook:
                raise conflict(f"A playbook is for a case, and the decision is to {body.decision}: leave out playbook_id. "
                               f"{end}")
            if closes and verdict["standing"] == "true positive":
                raise conflict(f"{why} An alert proposed as a true positive is not closed as expected activity. A case "
                               f"is opened on it. {end}")
            if verdict["standing"] != ("benign" if closes else "true positive") and not body.reason:
                raise conflict(f"{why} To {body.decision} here needs a reason. {end}")
            when = D.on_the_day(st, body.at)
            if when < alert["raised_at"]:
                raise conflict(f"{aid} was raised {long_time(alert['raised_at'])}, after the time given, "
                               f"{long_time(when)}. {end}")
            cid = st.next_free("security_case", FIRST_CASE, {**d["mo_cases"], **d["mo_closed_cases"]}, "SEC-{}".format)
            if closes:
                record = d["mo_closed_cases"][cid] = {
                    "id": cid, "rule_id": alert["rule_id"], "host": alert["host"], "account": alert["account"],
                    "disposition": "expected activity", "closed_on": st.settings.company_today.isoformat(),
                    "closed_at": when, "alert_id": aid}
                alert["status"] = "closed as expected activity"
                said = (f"{aid} is closed as expected activity, and {cid} keeps it among the closed cases. An alert of "
                        "the same rule on the same host or account, raised later, finds it there. "
                        "get_alert_triage_review shows the status.")
            else:
                record = d["mo_cases"][cid] = {
                    "id": cid, "alert_id": aid, "playbook_id": playbook["id"], "analyst_id": body.decided_by,
                    "opened_at": when, "status": STATUS,
                    "evidence": [{"code": e["code"], "source": aid, "collected_at": when}
                                 for e in playbook["evidence_required"] if e["what"] == THE_ALERT]}
                alert["status"] = "in a case"
                said = (f"{cid} is open on {aid}, with {playbook['id']} and the analyst who opened it. "
                        + ("The alert is its first piece of evidence. " if record["evidence"] else
                           "It holds no evidence yet: the playbook asks for none that the alert itself gives. ")
                        + "No response step is taken. get_case_evidence_check shows what the playbook still asks for.")
            made = D.decide(st, alert, decision=body.decision, decided_by=body.decided_by, held_as=held_as,
                            rule_ids=[*rule_ids, "SE-AT-6"], draft_version=body.draft_version, reason=body.reason,
                            note=body.note, at=when, verdict=verdict["standing"], severity=severity, case_id=cid)
            return {"applied": True, "kind": "change", "alert_id": aid, "decision": made, "alert": without_drafts(alert),
                    "closed_case" if closes else "case": record, "message": said}

    reg(app, "post", "/alerts/{alert_id}/settle", "settle_alert",
        "Close an alert as expected activity, or open a case on it (change)",
        "Settle one new alert, in the name of a security analyst or a senior security analyst (SE-AU-32), on a saved "
        "alert triage note and the picks it rests on, which are measured again; each row on a pick "
        "names the choice sent, in the words of its list. "
        "An alert proposed as benign is closed as "
        "expected activity, one proposed as a true positive is never closed, and a case is opened on it, and "
        "one whose verdict is not worked out is closed or opened as a case, either with a reason. To open a case on an alert "
        "proposed as benign needs a reason too. To close writes a closed case with the alert, its rule, host and "
        "account, and the time given, which later alerts find and earlier ones do not. A case opened has the playbook "
        "named, the analyst who decides and the time given; the alert is its first piece of evidence where the playbook "
        "asks for the endpoint alert (SEPB-3). No response step is taken and no "
        "severity is set on the case. A playbook the system does not hold answers 404 as well. "
        + D.refused_when("alert", NOT_SETTLED, "the alert is settled already: decided, not new, or with an open case",
                         "the person does not hold the decision", "the alert names the person's own account",
                         "the draft version is not saved on the alert",
                         "a mark of the draft differs from the records measured with the picks sent",
                         "a row of the draft does not name the choice sent for it, in the words of its list",
                         "a playbook is named to close the alert",
                         "an alert proposed as a true positive is to be closed (SE-AT-6)",
                         "a reason is needed and none is given", "the time is before the alert was raised"))(settle_alert)
